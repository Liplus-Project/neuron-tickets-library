"""Exercise the verified Windows release publish path against a fake GitHub CLI."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGING = Path(__file__).resolve().parents[1] / "packaging" / "windows"
sys.path.insert(0, str(PACKAGING))
import release_verified as rv  # noqa: E402

REPO = "owner/ntl"
COMMIT = "a" * 40
VERSION = "0.6.0"
DEFAULT_BRANCH = "release/trunk"
RELEASE_WORKFLOW = ".github/workflows/release.yml"
PACKAGE_WORKFLOW = ".github/workflows/windows-package.yml"


def installer(flavor: str) -> bytes:
    return f"installer-{flavor}".encode()


def digest(flavor: str) -> str:
    return hashlib.sha256(installer(flavor)).hexdigest()


def record_body(**overrides: str) -> str:
    lines = {"commit": COMMIT, "cpu": digest("cpu"), "cuda": digest("cuda"), "verdict": "passed"}
    lines.update(overrides)
    return "結果\n" + "\n".join(f"{key}: {value}" for key, value in lines.items()) + "\n"


class FakeGh:
    def __init__(self) -> None:
        self.comment = {"author_association": "MEMBER", "body": record_body(),
                        "issue_url": f"https://api.github.com/repos/{REPO}/issues/9",
                        "html_url": f"https://github.com/{REPO}/issues/9#issuecomment-1"}
        self.issue = {"number": 9, "labels": [{"name": "acceptance"}], "body": f"candidate: {COMMIT}\n"}
        self.version = VERSION
        self.tags: list[str] = []
        self.releases: list[str] = []
        self.runs = [{"id": 7, "head_sha": COMMIT, "event": "workflow_dispatch", "head_branch": "main",
                      "conclusion": "success", "html_url": "run-7"}]
        self.artifacts = {7: [{"name": "ntl-windows-cpu", "expired": False},
                              {"name": "ntl-windows-cuda", "expired": False}]}
        self.downloads: dict[str, bytes] = {}
        self.candidate_workflows = {RELEASE_WORKFLOW: "release-blob", PACKAGE_WORKFLOW: "package-blob"}
        self.default_workflows = self.candidate_workflows.copy()
        self.truncated_default_tree = False
        self.created: dict | None = None
        self.uploaded: list[str] = []
        self.published = False
        self.deleted: list[str] = []
        self.calls: list[tuple[str, ...]] = []

    def _write_artifact(self, run_id: str, name: str, directory: Path) -> None:
        flavor = name.removeprefix("ntl-windows-")
        directory.mkdir(parents=True, exist_ok=True)
        content = self.downloads.get(flavor, installer(flavor))
        setup = f"NTL-{VERSION}-windows-x64-{flavor}-setup.exe"
        (directory / setup).write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        (directory / f"{setup}.sha256").write_text(f"{sha} *{setup}\n", encoding="ascii")
        (directory / "package-manifest.json").write_text(json.dumps({
            "schema": "ntl.windows-package/v1", "version": VERSION, "flavor": flavor,
            "setup_file": setup, "sha256": sha, "size": len(content)}), encoding="utf-8")

    def __call__(self, *args: str) -> bytes:
        self.calls.append(args)
        if args[0] == "run" and args[1] == "download":
            self._write_artifact(args[2], args[args.index("-n") + 1], Path(args[args.index("-D") + 1]))
            return b""
        target = next(a for a in args[1:] if a.startswith(("repos/", "https://uploads.")))
        method = args[args.index("--method") + 1] if "--method" in args else "GET"
        if target == f"repos/{REPO}":
            return json.dumps({"default_branch": DEFAULT_BRANCH}).encode()
        candidate_tree = f"repos/{REPO}/git/trees/{COMMIT}?recursive=1"
        default_tree = f"repos/{REPO}/git/trees/refs%2Fheads%2Frelease%2Ftrunk?recursive=1"
        if target in (candidate_tree, default_tree):
            candidate = target == candidate_tree
            workflows = self.candidate_workflows if candidate else self.default_workflows
            tree = [{"path": path, "type": "blob", "sha": sha} for path, sha in workflows.items()]
            tree.append({"path": "README.md", "type": "blob", "sha": f"readme-{candidate}"})
            return json.dumps({"tree": tree, "truncated": not candidate and self.truncated_default_tree}).encode()
        if target == f"repos/{REPO}/issues/comments/1":
            return json.dumps(self.comment).encode()
        if target == f"repos/{REPO}/issues/9":
            return json.dumps(self.issue).encode()
        if target.startswith(f"repos/{REPO}/contents/packaging/windows/release-version.txt"):
            return f"{self.version}\n".encode()
        if target.startswith(f"repos/{REPO}/git/matching-refs/tags/"):
            return json.dumps([{"ref": f"refs/tags/{t}"} for t in self.tags]).encode()
        if target.startswith(f"repos/{REPO}/actions/workflows/windows-package.yml/runs"):
            return json.dumps({"workflow_runs": self.runs}).encode()
        if target.startswith(f"repos/{REPO}/actions/runs/"):
            run_id = int(target.split("/")[5])
            return json.dumps({"artifacts": self.artifacts.get(run_id, [])}).encode()
        if target.startswith(f"repos/{REPO}/releases?"):
            return "\n".join(self.releases).encode()
        if target == f"repos/{REPO}/releases" and method == "POST":
            fields = dict(a.split("=", 1) for a in args if "=" in a and not a.startswith("http"))
            self.created = {"id": 55, **fields}
            return json.dumps({"id": 55}).encode()
        if target.startswith("https://uploads."):
            path = Path(args[args.index("--input") + 1])
            self.uploaded.append(path.name)
            return json.dumps({"digest": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()}).encode()
        if target == f"repos/{REPO}/releases/55" and method == "PATCH":
            self.published = True
            return json.dumps({"draft": False, "html_url": "release-url"}).encode()
        if target == f"repos/{REPO}/releases/55" and method == "DELETE":
            self.deleted.append("55")
            return b""
        if target == f"repos/{REPO}/releases/55":
            return b"false\n" if self.published else b"true\n"
        raise AssertionError(f"unexpected gh call: {args}")


class ReleaseVerifiedTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name)
        self.gh = FakeGh()

    def _release(self, record: str = "1") -> dict:
        return rv.release(self.gh, REPO, self.work, record, log=lambda _message: None)

    def _rejects(self, message: str, record: str = "1") -> None:
        with self.assertRaises(Exception) as caught:
            self._release(record)
        self.assertIn(message, str(caught.exception))
        self.assertFalse(self.gh.published)

    def test_publishes_matching_installers_on_new_tag_at_commit(self) -> None:
        self._release(f"https://github.com/{REPO}/issues/9#issuecomment-1")
        self.assertEqual(self.gh.created["tag_name"], "v0.6.0")
        self.assertEqual(self.gh.created["target_commitish"], COMMIT)
        self.assertEqual(self.gh.created["draft"], "true")
        self.assertEqual(sorted(self.gh.uploaded), sorted([
            "NTL-0.6.0-windows-x64-cpu-setup.exe", "NTL-0.6.0-windows-x64-cpu-setup.exe.sha256",
            "NTL-0.6.0-windows-x64-cuda-setup.exe", "NTL-0.6.0-windows-x64-cuda-setup.exe.sha256"]))
        self.assertTrue(self.gh.published)
        self.assertFalse((self.work / rv.MARKER).exists())
        self.assertFalse(any(call[:2] == ("workflow", "run") for call in self.gh.calls))

    def test_rejects_hash_mismatch_and_deletes_nothing_published(self) -> None:
        self.gh.downloads["cuda"] = b"rebuilt"
        self._rejects("the acceptance record says")
        self.assertIsNone(self.gh.created)

    def test_default_branch_only_workflow_does_not_block_release(self) -> None:
        self.gh.default_workflows[".github/workflows/new.yml"] = "new-blob"
        self._release()
        self.assertTrue(self.gh.published)

    def test_workflow_mismatches_name_only_candidate_differences_before_draft(self) -> None:
        removed = ".github/workflows/old.yml"
        self.gh.candidate_workflows[removed] = "old-blob"
        self.gh.default_workflows[RELEASE_WORKFLOW] = "changed-release-blob"
        self.gh.default_workflows[".github/workflows/new.yml"] = "new-blob"

        with self.assertRaises(rv.ReleaseError) as caught:
            self._release()

        message = str(caught.exception)
        self.assertIn(f"{removed}, {RELEASE_WORKFLOW}", message)
        self.assertIn(f"Choose a newer commit on {DEFAULT_BRANCH} as the candidate", message)
        self.assertIn("verify its installers again on a real device", message)
        self.assertNotIn(PACKAGE_WORKFLOW, message)
        self.assertNotIn(".github/workflows/new.yml", message)
        self.assertNotIn("README.md", message)
        self.assertIsNone(self.gh.created)
        self.assertEqual(self.gh.uploaded, [])
        self.assertFalse(self.gh.published)
        self.assertFalse((self.work / rv.MARKER).exists())

    def test_incomplete_workflow_file_list_stops_before_draft(self) -> None:
        self.gh.truncated_default_tree = True
        self._rejects("workflow files cannot be compared")
        self.assertIsNone(self.gh.created)

    def test_rejects_record_fields(self) -> None:
        cases = {
            "verdict": ("verdict is not", record_body(verdict="failed")),
            "missing cuda": ('exactly one "cuda:" line', record_body().replace("cuda:", "gpu:")),
            "bad cpu": ('"cpu:" line is not a SHA-256', record_body(cpu="abc")),
            "short commit": ("full 40-digit SHA", record_body(commit="abc")),
        }
        for label, (message, body) in cases.items():
            with self.subTest(label):
                self.gh = FakeGh()
                self.gh.comment["body"] = body
                self._rejects(message)

    def test_rejects_record_outside_acceptance_issue(self) -> None:
        self.gh.issue["labels"] = []
        self._rejects("is not labelled acceptance")

    def test_rejects_non_member_record(self) -> None:
        self.gh.comment["author_association"] = "NONE"
        self._rejects("not written by a member")

    def test_rejects_record_for_earlier_candidate(self) -> None:
        self.gh.issue["body"] = f"candidate: {'b' * 40}\n"
        self._rejects("current candidate is")

    def test_rejects_record_from_other_repository(self) -> None:
        self._rejects("is in other/repo", "https://github.com/other/repo/issues/9#issuecomment-1")

    def test_rejects_existing_tag_or_release(self) -> None:
        self.gh.tags = ["v0.6.0"]
        self._rejects("the tag v0.6.0 already exists")
        self.gh = FakeGh()
        self.gh.releases = ["v0.6.0"]
        self._rejects("already exists")

    def test_rejects_missing_or_expired_artifacts(self) -> None:
        self.gh.artifacts = {7: [{"name": "ntl-windows-cpu", "expired": False}]}
        self._rejects("publish_artifacts=true")
        self.gh = FakeGh()
        self.gh.artifacts[7][1]["expired"] = True
        self._rejects("have expired")
        self.gh = FakeGh()
        self.gh.runs[0]["head_branch"] = "feature"
        self._rejects("publish_artifacts=true")

    def test_deletes_draft_when_attachment_digest_differs(self) -> None:
        original = self.gh.__call__

        def broken(*args: str) -> bytes:
            if any(a.startswith("https://uploads.") for a in args):
                return json.dumps({"digest": "sha256:" + "0" * 64}).encode()
            return original(*args)

        self.gh.__call__ = broken  # type: ignore[method-assign]
        with self.assertRaises(rv.ReleaseError) as caught:
            rv.release(broken, REPO, self.work, "1", log=lambda _message: None)
        self.assertIn("has digest", str(caught.exception))
        self.assertEqual(self.gh.deleted, ["55"])
        self.assertFalse(self.gh.published)
        self.assertFalse((self.work / rv.MARKER).exists())

    def test_cleanup_without_marker_does_nothing(self) -> None:
        self.assertFalse(rv.cleanup(self.gh, REPO, self.work, log=lambda _message: None))
        self.assertEqual(self.gh.calls, [])


if __name__ == "__main__":
    unittest.main()
