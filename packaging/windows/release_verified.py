"""Publish the Windows installers the acceptance check passed, without rebuilding them.

Run by .github/workflows/release.yml (workflow_dispatch):
    python packaging/windows/release_verified.py            match, draft, attach, publish
    python packaging/windows/release_verified.py cleanup    delete the draft a killed run left

Inputs come from the environment: ACCEPTANCE_RECORD, GITHUB_REPOSITORY,
RUNNER_TEMP. `gh` reads GH_TOKEN itself.

The only input is the acceptance result comment. The candidate commit and the
SHA-256 of both installers are read from it. The installers are taken from the
successful main `workflow_dispatch` run of windows-package.yml at that commit
(the run that uploaded them with publish_artifacts=true). The tag is
`v<version>` from packaging/windows/release-version.txt at that commit, created
on that commit. Nothing is published before every match: the release is created
as a draft, every file is attached, and only then is it published as Latest.
Any failure deletes the draft this run made and exits non-zero with the reason.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_artifacts import verify_version  # noqa: E402

FLAVORS = ("cpu", "cuda")
RECORD_AUTHORS = ("OWNER", "MEMBER", "COLLABORATOR")
PACKAGE_WORKFLOW = "windows-package.yml"
VERSION_FILE = "packaging/windows/release-version.txt"
MARKER = "release-draft-id"

Gh = Callable[..., bytes]


class ReleaseError(Exception):
    pass


def fail(message: str) -> None:
    raise ReleaseError(message)


def read_input(record: str) -> dict:
    record = (record or "").strip()
    url = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/issues/\d+#issuecomment-(\d+)", record)
    if url:
        return {"comment_repo": url.group(1), "comment_id": url.group(2)}
    if re.fullmatch(r"\d+", record):
        return {"comment_repo": None, "comment_id": record}
    fail(f'the acceptance record is neither a comment URL nor a comment id: "{record}"')


def _one_line(text: str, key: str) -> str:
    hits = re.findall(rf"^{re.escape(key)}:[ \t]*(.*?)[ \t]*$", text, flags=re.M)
    if len(hits) != 1:
        fail(f'the acceptance record must have exactly one "{key}:" line (found {len(hits)})')
    return hits[0]


def parse_record(body: str) -> dict:
    """The result lines of an acceptance comment (docs/specifications/windows-package.md):

        commit: <40-digit SHA>
        cpu: <SHA-256 of NTL-<version>-windows-x64-cpu-setup.exe>
        cuda: <SHA-256 of NTL-<version>-windows-x64-cuda-setup.exe>
        verdict: passed
    """
    text = (body or "").replace("\r\n", "\n").replace("\r", "\n")
    commit = _one_line(text, "commit").lower()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        fail(f'the record\'s commit is not a full 40-digit SHA: "{commit}"')
    digests = {}
    for flavor in FLAVORS:
        digest = re.fullmatch(r"(?:sha256:)?([0-9a-fA-F]{64})", _one_line(text, flavor))
        if not digest:
            fail(f'the record\'s "{flavor}:" line is not a SHA-256')
        digests[flavor] = digest.group(1).lower()
    if _one_line(text, "verdict") != "passed":
        fail('the record\'s verdict is not "passed"')
    return {"commit": commit, "sha256": digests}


def _json(gh: Gh, *args: str):
    return json.loads(gh(*args).decode("utf-8"))


def read_record(gh: Gh, repo: str, comment_id: str, comment_repo: str | None) -> dict:
    if comment_repo and comment_repo.lower() != repo.lower():
        fail(f"the acceptance record is in {comment_repo}, not {repo}")
    try:
        comment = _json(gh, "api", f"repos/{repo}/issues/comments/{comment_id}")
    except Exception as error:  # noqa: BLE001 - any read failure stops the release
        fail(f"the acceptance record comment {comment_id} could not be read in {repo}: {error}")
    if comment.get("author_association") not in RECORD_AUTHORS:
        fail(f"the acceptance record comment {comment_id} was not written by a member of the repository")
    issue_url = str(comment.get("issue_url", ""))
    prefix = f"https://api.github.com/repos/{repo}/issues/"
    if not issue_url.lower().startswith(prefix.lower()):
        fail(f"the acceptance record comment {comment_id} is not on an issue of {repo}")
    issue = _json(gh, "api", issue_url[len("https://api.github.com/"):])
    if issue.get("pull_request"):
        fail(f"the acceptance record comment {comment_id} is on a pull request, not an issue")
    labels = [label.get("name") if isinstance(label, dict) else label for label in issue.get("labels", [])]
    if "acceptance" not in labels:
        fail(f"issue #{issue.get('number')}, which holds the acceptance record, is not labelled acceptance")
    parsed = parse_record(comment.get("body", ""))
    body = str(issue.get("body") or "").replace("\r\n", "\n")
    candidates = re.findall(r"^candidate:[ \t]*([0-9a-fA-F]{40})[ \t]*$", body, flags=re.M)
    if len(candidates) != 1:
        fail(f'issue #{issue.get("number")} must name the current candidate in exactly one "candidate: <40-digit SHA>" line (found {len(candidates)})')
    if parsed["commit"] != candidates[0].lower():
        fail(f"the acceptance record is for {parsed['commit']}, but issue #{issue.get('number')}'s current candidate is {candidates[0].lower()}")
    return {**parsed, "issue": issue.get("number"), "url": comment.get("html_url")}


def read_version(gh: Gh, repo: str, commit: str) -> str:
    content = gh("api", "-H", "Accept: application/vnd.github.raw", f"repos/{repo}/contents/{VERSION_FILE}?ref={commit}")
    version = content.decode("utf-8").strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        fail(f'{VERSION_FILE} at {commit} is not MAJOR.MINOR.PATCH: "{version}"')
    return version


def package_run(gh: Gh, repo: str, commit: str) -> dict:
    """The newest successful main workflow_dispatch run of the package workflow at
    `commit` that kept both installers (only publish_artifacts=true uploads them)."""
    runs = _json(
        gh, "api",
        f"repos/{repo}/actions/workflows/{PACKAGE_WORKFLOW}/runs?head_sha={commit}&event=workflow_dispatch&branch=main&status=success&per_page=100",
    ).get("workflow_runs") or []
    runs = sorted(
        (r for r in runs if r.get("head_sha") == commit and r.get("event") == "workflow_dispatch"
         and r.get("head_branch") == "main" and r.get("conclusion") == "success"),
        key=lambda r: r["id"], reverse=True,
    )
    for run in runs:
        artifacts = _json(gh, "api", f"repos/{repo}/actions/runs/{run['id']}/artifacts?per_page=100").get("artifacts") or []
        by_name = {a.get("name"): a for a in artifacts}
        wanted = [by_name.get(f"ntl-windows-{flavor}") for flavor in FLAVORS]
        if all(wanted):
            expired = [a["name"] for a in wanted if a.get("expired")]
            if expired:
                fail(f"the artifacts {', '.join(expired)} of {PACKAGE_WORKFLOW} run {run['id']} have expired")
            return run
    fail(f"no successful main workflow_dispatch run of {PACKAGE_WORKFLOW} with publish_artifacts=true for {commit}")


def tag_absent(gh: Gh, repo: str, tag: str) -> None:
    refs = _json(gh, "api", f"repos/{repo}/git/matching-refs/tags/{tag}")
    if any(ref.get("ref") == f"refs/tags/{tag}" for ref in refs):
        fail(f"the tag {tag} already exists")
    tags = gh("api", "--paginate", f"repos/{repo}/releases?per_page=100", "--jq", ".[].tag_name").decode("utf-8").split()
    if tag in tags:
        fail(f"a release (or draft) for {tag} already exists")


def workflow_files(gh: Gh, repo: str, ref: str) -> dict[str, str]:
    tree = _json(gh, "api", f"repos/{repo}/git/trees/{quote(ref, safe='')}?recursive=1")
    if tree["truncated"]:
        fail(f"the file list at {ref} is incomplete, so its workflow files cannot be compared")
    return {
        entry["path"]: entry["sha"]
        for entry in tree["tree"]
        if entry["type"] == "blob" and entry["path"].startswith(".github/workflows/")
    }


def check_workflows(gh: Gh, repo: str, commit: str) -> None:
    """Check the workflow files that the candidate adds or modifies relative to the default branch."""
    branch = _json(gh, "api", f"repos/{repo}")["default_branch"]
    candidate = workflow_files(gh, repo, commit)
    current = workflow_files(gh, repo, f"refs/heads/{branch}")
    differing = sorted(path for path, sha in candidate.items() if current.get(path) != sha)
    if differing:
        fail(
            f"the candidate {commit} has workflow files that differ from {branch} or are missing on it: "
            f"{', '.join(differing)}. GITHUB_TOKEN cannot create a release at this commit. "
            f"Choose a newer commit on {branch} as the candidate, verify its installers again on a real device, "
            "and rerun this workflow with the new acceptance record"
        )


def release(gh: Gh, repo: str, work_dir: Path, record: str, log=print) -> dict:
    rec = read_record(gh, repo, **read_input(record))
    commit = rec["commit"]
    log(f"acceptance record: {rec['url'] or record} (issue #{rec['issue']}), commit {commit}")

    # 1. Version and tag come from the candidate commit; the tag is new.
    version = read_version(gh, repo, commit)
    tag = f"v{version}"
    tag_absent(gh, repo, tag)

    # 2. The package run that kept both installers at that commit, not expired.
    run = package_run(gh, repo, commit)
    log(f"{PACKAGE_WORKFLOW} run: {run.get('html_url') or run['id']}")

    # 3. Download both artifacts, check them as the package run's verify job did,
    #    and match each installer against the acceptance record.
    root = work_dir / "artifacts"
    shutil.rmtree(root, ignore_errors=True)
    for flavor in FLAVORS:
        name = f"ntl-windows-{flavor}"
        gh("run", "download", str(run["id"]), "-R", repo, "-n", name, "-D", str(root / name))
    actual = verify_version(root, version)
    files = []
    for flavor in FLAVORS:
        name = f"NTL-{version}-windows-x64-{flavor}-setup.exe"
        if actual[flavor] != rec["sha256"][flavor]:
            fail(f"{name} has SHA-256 {actual[flavor]}, the acceptance record says {rec['sha256'][flavor]}")
        log(f"{name}: SHA-256 matches the acceptance record")
        directory = root / f"ntl-windows-{flavor}"
        files.append((directory / name, rec["sha256"][flavor]))
        files.append((directory / f"{name}.sha256", None))

    # 4. Read the default branch just before creating the draft.
    check_workflows(gh, repo, commit)

    # 5. Draft on a new tag at the commit, attach every file, then publish as Latest.
    marker = work_dir / MARKER
    created = _json(
        gh, "api", "--method", "POST", f"repos/{repo}/releases",
        "-f", f"tag_name={tag}", "-f", f"target_commitish={commit}", "-f", f"name={tag}",
        "-F", "draft=true", "-F", "generate_release_notes=true",
    )
    marker.write_text(str(created["id"]), encoding="utf-8")
    try:
        for path, expected in files:
            url = f"https://uploads.github.com/repos/{repo}/releases/{created['id']}/assets?name={quote(path.name)}"
            asset = _json(gh, "api", "--method", "POST", "-H", "Content-Type: application/octet-stream", url, "--input", str(path))
            if expected and asset.get("digest") != f"sha256:{expected}":
                fail(f"the attached {path.name} has digest {asset.get('digest')}, expected sha256:{expected}")
            log(f"attached {path.name}")
        published = _json(gh, "api", "--method", "PATCH", f"repos/{repo}/releases/{created['id']}", "-F", "draft=false", "-f", "make_latest=true")
        if published.get("draft") is not False:
            fail(f"the release {tag} is still a draft after publishing")
        marker.unlink(missing_ok=True)
        log(f"published {published.get('html_url') or tag} as Latest")
        return published
    except Exception:
        try:
            cleanup(gh, repo, work_dir, log)
        except Exception as error:  # noqa: BLE001
            log(f"the draft could not be deleted here (the workflow's cleanup step retries): {error}")
        raise


def cleanup(gh: Gh, repo: str, work_dir: Path, log=print) -> bool:
    """Deletes the draft this run created, if one is left. A published release is never touched."""
    marker = work_dir / MARKER
    if not marker.exists():
        return False
    release_id = marker.read_text(encoding="utf-8").strip()
    draft = gh("api", f"repos/{repo}/releases/{release_id}", "--jq", ".draft").decode("utf-8").strip() == "true"
    if draft:
        gh("api", "--method", "DELETE", f"repos/{repo}/releases/{release_id}")
        log(f"deleted the draft release {release_id}")
    marker.unlink(missing_ok=True)
    return draft


def run_gh(*args: str) -> bytes:
    result = subprocess.run(("gh", *args), capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip() or f"gh exited {result.returncode}")
    return result.stdout


def main(argv: list[str]) -> int:
    repo = os.environ["GITHUB_REPOSITORY"]
    work_dir = Path(os.environ.get("RUNNER_TEMP") or ".") / "ntl-release"
    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        if argv[1:2] == ["cleanup"]:
            cleanup(run_gh, repo, work_dir)
        else:
            release(run_gh, repo, work_dir, os.environ.get("ACCEPTANCE_RECORD", ""))
    except Exception as error:  # noqa: BLE001 - every stop names its reason
        print(f"release stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
