from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from neuron_tickets_library import NeuronTicketsLibrary
from neuron_tickets_library.decision_wiki_import import (
    DecisionWikiImportError,
    WikiSource,
    build_payload,
    deterministic_json,
    import_atomically,
)
from tools import import_decision_wikis, import_decision_wikis_incremental
from tools.import_decision_wikis import publish_bundle


def _source(root: Path, repository: str, rows: str, pages: dict[str, str]) -> WikiSource:
    clone = root / repository.rsplit("/", 1)[-1]
    clone.mkdir()
    index = clone / "Decision-Structure.md"
    index.write_text(
        "# Decision Structure\n\n| Node | State | Current resolution |\n"
        "| --- | --- | --- |\n" + rows,
        encoding="utf-8",
    )
    for slug, page in pages.items():
        (clone / f"{slug}.md").write_text(page, encoding="utf-8")
    return WikiSource(repository, clone, index, "a" * 40)


class DecisionWikiImportTests(unittest.TestCase):
    def test_namespace_relations_lifecycle_and_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = _source(
                root, "Example/one",
                "| [same](https://github.com/Example/one/wiki/same) | archived | Old |\n",
                {"same": "## Current resolution\n\nOld\n\n## Edges\n\n- **depends on** none\n"},
            )
            second = _source(
                root, "Example/two",
                "| [same](https://github.com/Example/two/wiki/same) | active | New |\n"
                "| [next](https://github.com/Example/two/wiki/next) | active | Next |\n",
                {
                    "same": "## Current resolution\n\nNew\n\n## Edges\n\n- **informs** [next](next)\n",
                    "next": "## Current resolution\n\nNext\n\n## Edges\n\n- **supersedes** [same](same)\n",
                },
            )
            payload, manifest = build_payload((first, second))
            by_id = {item["judgment_id"]: item for item in payload["judgments"]}
            self.assertEqual(set(by_id), {"one:same", "two:same", "two:next"})
            self.assertEqual(by_id["two:same"]["superseded_by"], "two:next")
            self.assertEqual(by_id["two:same"]["lifecycle"], "archived")
            self.assertEqual(by_id["two:next"]["relations"][0]["relation_type"], "supersedes")
            self.assertEqual(by_id["one:same"]["provenance"]["wiki_commit"], "a" * 40)
            self.assertEqual(manifest["judgment_count"], 3)
            self.assertEqual(manifest["relation_count"], 2)

    def test_relates_to_and_target_first_form_are_imported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = _source(
                Path(directory), "Example/one",
                "| [source](https://github.com/Example/one/wiki/source) | active | Source |\n"
                "| [near-one](https://github.com/Example/one/wiki/near-one) | active | Near |\n"
                "| [base-one](https://github.com/Example/one/wiki/base-one) | active | Base |\n",
                {
                    "source": "## Edges\n\n- **relates to** [near-one](near-one) — prose\n"
                    "- `base-one` に **depends on** — target-first\n",
                    "near-one": "## Edges\n\n- `source` に relates to —— plain label\n",
                    "base-one": "## Edges\n\n- **informs** none\n",
                },
            )
            payload, _ = build_payload((source,))
            relations = {
                item["judgment_id"]: sorted((r["relation_type"], r["target_id"]) for r in item["relations"])
                for item in payload["judgments"]
            }
            self.assertEqual(relations["one:source"], [("depends_on", "one:base-one"), ("informs", "one:near-one")])
            self.assertEqual(relations["one:near-one"], [("informs", "one:source")])
            self.assertEqual(relations["one:base-one"], [])

    def test_unknown_relation_target_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = _source(
                Path(directory), "Example/one",
                "| [source](https://github.com/Example/one/wiki/source) | active | Source |\n",
                {"source": "## Edges\n\n- **depends on** [missing](missing)\n"},
            )
            with self.assertRaisesRegex(DecisionWikiImportError, "unknown relation target"):
                build_payload((source,))

    def test_duplicate_index_identity_and_ambiguous_edge_fail(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = _source(
                root, "Example/one",
                "| [same](https://github.com/Example/one/wiki/same) | active | Same |\n"
                "| [same](https://github.com/Example/one/wiki/same) | active | Same again |\n",
                {"same": "## Edges\n\n- **depends on** none\n"},
            )
            with self.assertRaisesRegex(DecisionWikiImportError, "duplicate"):
                build_payload((source,))
            source.index.write_text(
                "| [same](https://github.com/Example/one/wiki/same) | active | Same |\n"
                "| [other](https://github.com/Example/one/wiki/other) | active | Other |\n",
                encoding="utf-8",
            )
            (source.clone / "same.md").write_text(
                "## Edges\n\n- **depends on** [other](other) and [same](same)\n", encoding="utf-8"
            )
            (source.clone / "other.md").write_text("## Edges\n\n- **informs** none\n", encoding="utf-8")
            with self.assertRaisesRegex(DecisionWikiImportError, "multiple targets"):
                build_payload((source,))

    def test_atomic_import_refuses_overwrite_and_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload = {
                "format": "ntl-judgment-graph/v1",
                "judgments": [{
                    "judgment_id": "one:a", "revision": 1, "statement": "A",
                    "rationale": "Reason", "provenance": {"source": "wiki"},
                    "lifecycle": "active", "superseded_by": None, "relations": [],
                }],
            }
            destination = root / "pilot.sqlite"
            import_atomically(destination, payload)
            with NeuronTicketsLibrary(destination) as engine:
                first = deterministic_json(engine.judgments.export())
                second = deterministic_json(engine.judgments.export())
            self.assertEqual(first, second)
            before = destination.read_bytes()
            with self.assertRaises(FileExistsError):
                import_atomically(destination, payload)
            self.assertEqual(destination.read_bytes(), before)
            broken = root / "broken.sqlite"
            invalid = {"format": "ntl-judgment-graph/v1", "judgments": [{"judgment_id": "bad"}]}
            with self.assertRaises(Exception):
                import_atomically(broken, invalid)
            self.assertFalse(broken.exists())

    def test_bundle_failure_after_export_leaves_no_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = _source(
                root, "Example/one",
                "| [source](https://github.com/Example/one/wiki/source) | active | Source |\n",
                {"source": "## Current resolution\n\nSource\n\n## Edges\n\n- **informs** none\n"},
            )
            outputs = (
                root / "decisions.sqlite",
                root / "decisions.export.json",
                root / "decisions.backup.sqlite",
                root / "decisions.manifest.json",
            )

            for failure_stage in ("after_export", "published:decisions.sqlite"):
                with self.subTest(failure_stage=failure_stage):
                    def fail(stage: str) -> None:
                        if stage == failure_stage:
                            raise RuntimeError("injected bundle failure")

                    with self.assertRaisesRegex(RuntimeError, "injected"):
                        publish_bundle((source,), *outputs, failure_hook=fail)
                    self.assertEqual([path for path in outputs if path.exists()], [])
                    self.assertEqual(list(root.glob(".*.tmp")), [])

            publish_bundle((source,), *outputs)
            self.assertTrue(all(path.exists() for path in outputs))
            manifest = json.loads(outputs[3].read_text(encoding="utf-8"))
            self.assertEqual(manifest["judgment_count"], 1)
            self.assertEqual(manifest["integrity"]["sqlite_integrity"], "ok")


class RenamedRepositoryTests(unittest.TestCase):
    """NTL's own Wiki, linked by the current repository name, through both command lines."""

    OLD = "https://github.com/Liplus-Project/neuron-graph-rag/wiki"
    NEW = "https://github.com/Liplus-Project/neuron-tickets-library/wiki"

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.liplus = _source(
            self.root, "Liplus-Project/liplus-language",
            "| [rule](https://github.com/Liplus-Project/liplus-language/wiki/rule) | active | Rule |\n",
            {"rule": f"## Edges\n\n- **informs** [base]({self.NEW}/base)\n"},
        )
        self.ntl = _source(self.root, "Liplus-Project/neuron-tickets-library", "", {
            "base": "## Edges\n\n- **depends on** none\n",
            "next": f"## Edges\n\n- **depends on** [base]({self.OLD}/base)\n",
            "fresh": f"## Edges\n\n- **refines** [next]({self.NEW}/next)\n",
        })
        self.database = self.root / "decisions.sqlite"

    def _index(self, wiki: str, **resolutions: str) -> None:
        self.ntl.index.write_text(
            "| Node | State | Current resolution |\n| --- | --- | --- |\n"
            + "".join(f"| [{slug}]({wiki}/{slug}) | active | {text} |\n" for slug, text in resolutions.items()),
            encoding="utf-8",
        )

    def _wikis(self) -> list[str]:
        return ["--liplus-wiki", str(self.liplus.clone), "--ntl-wiki", str(self.ntl.clone),
                "--database", str(self.database)]

    def _import(self) -> None:
        arguments = ["import_decision_wikis.py", *self._wikis()]
        for name in ("export", "backup", "manifest"):
            arguments += [f"--{name}", str(self.root / f"out.{name}")]
        with patch.object(sys, "argv", arguments), patch.object(
            import_decision_wikis, "_commit", return_value="a" * 40
        ):
            import_decision_wikis.main()

    def _increment(self) -> dict:
        output = StringIO()
        with redirect_stdout(output), patch.object(
            import_decision_wikis_incremental, "_commit", return_value="b" * 40
        ):
            import_decision_wikis_incremental.main([*self._wikis(), "--write"])
        return json.loads(output.getvalue())

    def _judgments(self) -> dict[str, dict]:
        with NeuronTicketsLibrary(self.database) as engine:
            return {item["judgment_id"]: item for item in engine.judgments.export()["judgments"]}

    def test_current_index_imports_under_the_recorded_identity(self) -> None:
        self._index(self.NEW, base="Base", next="Next")
        self._import()
        stored = self._judgments()
        self.assertEqual(
            set(stored), {"liplus-language:rule", "neuron-graph-rag:base", "neuron-graph-rag:next"}
        )
        for source in ("liplus-language:rule", "neuron-graph-rag:next"):
            self.assertEqual(
                [item["target_id"] for item in stored[source]["relations"]], ["neuron-graph-rag:base"]
            )
        with NeuronTicketsLibrary(self.database) as engine:
            provenance = engine.judgments.get("neuron-graph-rag:base")["provenance"]
        self.assertEqual(provenance["repository"], "Liplus-Project/neuron-graph-rag")
        self.assertEqual(provenance["wiki_url"], f"{self.NEW}/base")

    def test_store_imported_before_the_rename_gets_no_duplicates(self) -> None:
        self._index(self.OLD, base="Base", next="Next")
        self._import()
        before = self._judgments()

        self._index(self.NEW, base="Base", next="Next")
        renamed = self._increment()
        self.assertEqual((renamed["written"], renamed["blocked"], renamed["absent_from_index"]), ([], [], []))
        self.assertEqual(self._judgments(), before)

        self._index(self.NEW, base="Base", next="Next, revised", fresh="Fresh")
        changed = self._increment()
        self.assertEqual(
            sorted((item["action"], item["judgment_id"]) for item in changed["written"]),
            [("add", "neuron-graph-rag:fresh"), ("revise", "neuron-graph-rag:next")],
        )
        after = self._judgments()
        self.assertEqual(set(after), {*before, "neuron-graph-rag:fresh"})
        self.assertEqual(after["neuron-graph-rag:base"], before["neuron-graph-rag:base"])

        self._index(self.NEW, base="Base", next="Next, revised")
        self.assertEqual(self._increment()["absent_from_index"], ["neuron-graph-rag:fresh"])


if __name__ == "__main__":
    unittest.main()
