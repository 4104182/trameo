from __future__ import annotations

import unittest
from pathlib import Path
from typing import Any
from uuid import UUID


def _load_sync_id():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "blocks" / "synced.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def sync_id(")
    end = source.index("\ndef ", start + 1)
    ns: dict[str, Any] = {
        "Any": Any,
        "UUID": UUID,
        "SYNC_ATTR": "syncId",
    }
    exec(source[start:end], ns)
    return ns["sync_id"]


class TestBlocksSyncedSyncIdAttrs(unittest.TestCase):
    def setUp(self) -> None:
        self.sync_id = _load_sync_id()

    def test_valid_and_empty_attrs(self) -> None:
        uid = "11111111-2222-3333-4444-555555555555"
        self.assertEqual(self.sync_id({"syncId": uid}), UUID(uid))
        self.assertIsNone(self.sync_id(None))
        self.assertIsNone(self.sync_id({}))
        self.assertIsNone(self.sync_id({"syncId": "not-a-uuid"}))

    def test_non_mapping_attrs_returns_none(self) -> None:
        for bad_attrs in (["bad"], "oops", 42):
            with self.subTest(bad_attrs=bad_attrs):
                self.assertIsNone(self.sync_id(bad_attrs))


if __name__ == "__main__":
    unittest.main()
