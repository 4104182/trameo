from __future__ import annotations

import ast
import math
import unittest
from pathlib import Path
from typing import Any


def _load_rollup_helpers():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "rollup.py"
    source = src_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    docstring = ast.get_docstring(tree)

    is_num_start = source.index("def _is_number(")
    is_num_end = source.index("\ndef ", is_num_start + 1)
    key_start = source.index("def _item_key(")
    key_end = source.index("\ndef ", key_start + 1)

    class _FakeFormula:
        @staticmethod
        def number_text(v: float) -> str:
            return str(v)

    ns: dict[str, Any] = {"Any": Any, "math": math, "formula": _FakeFormula}
    exec(source[is_num_start:is_num_end] + "\n\n" + source[key_start:key_end], ns)
    return docstring, ns["_is_number"], ns["_item_key"]


class TestRollupHugeIntAndDocstring(unittest.TestCase):
    def setUp(self) -> None:
        self.docstring, self._is_number, self._item_key = _load_rollup_helpers()

    def test_module_docstring_is_preserved(self) -> None:
        self.assertIsNotNone(self.docstring)
        self.assertIn("Rollup columns", self.docstring or "")

    def test_huge_int_does_not_raise_overflow(self) -> None:
        self.assertFalse(self._is_number(10**400))
        self.assertEqual(self._item_key(10**400), f"string:{10**400}")


if __name__ == "__main__":
    unittest.main()
