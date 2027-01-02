from __future__ import annotations

import unittest
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from uuid import UUID


def _load_file_id():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "blocks" / "files.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def file_id(")
    end = source.index("\ndef ", start + 1)
    ns: dict[str, Any] = {
        "Mapping": Mapping,
        "Any": Any,
        "UUID": UUID,
        "FILE_ATTR": "fileId",
    }
    exec(source[start:end], ns)
    return ns["file_id"]


class TestBlocksFilesFileIdAttrs(unittest.TestCase):
    def setUp(self) -> None:
        self.file_id = _load_file_id()

    def test_valid_and_empty_attrs(self) -> None:
        uid = "11111111-2222-3333-4444-555555555555"
        self.assertEqual(self.file_id({"fileId": uid}), UUID(uid))
        self.assertIsNone(self.file_id(None))
        self.assertIsNone(self.file_id({}))
        self.assertIsNone(self.file_id({"fileId": "not-a-uuid"}))

    def test_non_mapping_attrs_returns_none(self) -> None:
        for bad_attrs in (["bad"], "oops", 42):
            with self.subTest(bad_attrs=bad_attrs):
                self.assertIsNone(self.file_id(bad_attrs))


if __name__ == "__main__":
    unittest.main()
