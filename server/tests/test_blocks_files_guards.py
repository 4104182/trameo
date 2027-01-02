from __future__ import annotations

import sys
import types
import unittest
from pathlib import Path
from uuid import UUID, uuid4

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

# Stub `trameo.blocks.content` so `files.py` can be imported without optional runtime deps.
if "trameo.blocks.content" not in sys.modules:
    mod = types.ModuleType("trameo.blocks.content")
    mod.Node = dict[str, object]
    sys.modules["trameo.blocks.content"] = mod

from trameo.blocks.files import collect_file_ids, file_id, file_names


class TestBlocksFilesGuards(unittest.TestCase):
    def test_file_id_ignores_non_mapping_attrs(self) -> None:
        fid = uuid4()
        self.assertEqual(file_id({"fileId": str(fid)}), fid)
        for bad in (None, 123, "bad", ["fileId"]):
            with self.subTest(attrs=bad):
                self.assertIsNone(file_id(bad))  # type: ignore[arg-type]

    def test_collect_file_ids_tolerates_malformed_nodes_marks_and_content(self) -> None:
        node_fid = uuid4()
        mark_fid = uuid4()
        doc = {
            "type": "doc",
            "attrs": 42,
            "marks": [123, {"attrs": "bad"}, {"attrs": {"fileId": str(mark_fid)}}],
            "content": [
                "not-a-dict",
                {"type": "file", "attrs": {"fileId": str(node_fid)}, "marks": "bad", "content": 99},
            ],
        }
        self.assertEqual(collect_file_ids(doc), {node_fid, mark_fid})
        self.assertEqual(collect_file_ids({"type": "doc", "marks": 123}), set())
        self.assertEqual(collect_file_ids({"type": "doc", "content": "bad"}), set())
        self.assertEqual(collect_file_ids("bad"), set())  # type: ignore[arg-type]

    def test_file_names_tolerates_malformed_nodes_attrs_and_content(self) -> None:
        fid = uuid4()
        doc = {
            "type": "doc",
            "attrs": ["not-a-dict"],
            "content": [
                None,
                {"type": "file", "attrs": {"fileId": str(fid), "name": "report.pdf"}, "content": 7},
            ],
        }
        self.assertEqual(file_names(doc), {fid: {"report.pdf"}})
        self.assertEqual(file_names({"type": "doc", "content": "bad"}), {})
        self.assertEqual(file_names("bad"), {})  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
