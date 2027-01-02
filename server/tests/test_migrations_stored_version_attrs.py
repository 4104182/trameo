from __future__ import annotations

import unittest
from collections.abc import Mapping
from pathlib import Path
from typing import Any


def _load_stored_version():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "blocks" / "migrations.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def stored_version(")
    end = source.index("\ndef ", start + 1)
    ns: dict[str, Any] = {
        "Node": Mapping[str, Any],
        "Mapping": Mapping,
        "VERSION_ATTR": "blockVersion",
    }
    exec(source[start:end], ns)
    return ns["stored_version"]


class TestStoredVersionAttrs(unittest.TestCase):
    def setUp(self) -> None:
        self.stored_version = _load_stored_version()

    def test_valid_and_missing_attrs(self) -> None:
        self.assertEqual(self.stored_version({"type": "p"}), 1)
        self.assertEqual(self.stored_version({"type": "p", "attrs": None}), 1)
        self.assertEqual(self.stored_version({"type": "p", "attrs": {"blockVersion": 3}}), 3)
        self.assertEqual(self.stored_version({"type": "p", "attrs": {"blockVersion": 2.0}}), 2)
        self.assertEqual(self.stored_version({"type": "p", "attrs": {"blockVersion": True}}), 1)

    def test_non_mapping_attrs_returns_default_version(self) -> None:
        for bad_attrs in (["bad"], "oops", 42):
            with self.subTest(bad_attrs=bad_attrs):
                self.assertEqual(self.stored_version({"type": "p", "attrs": bad_attrs}), 1)


if __name__ == "__main__":
    unittest.main()
