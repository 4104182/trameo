from __future__ import annotations

import math
import unittest
from pathlib import Path
from typing import Any


def _load_num():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "formula.py"
    source = src_path.read_text(encoding="utf-8")
    is_num_start = source.index("def _is_number(")
    is_num_end = source.index("\ndef ", is_num_start + 1)
    num_start = source.index("def _num(")
    num_end = source.index("\ndef ", num_start + 1)
    fin_start = source.index("def _finite(")
    fin_end = source.index("\ndef ", fin_start + 1)

    class FormulaError(Exception):
        pass

    ns: dict[str, Any] = {
        "Value": Any,
        "math": math,
        "FormulaError": FormulaError,
        "_describe": lambda v: type(v).__name__,
    }
    exec(
        source[is_num_start:is_num_end]
        + "\n\n"
        + source[fin_start:fin_end]
        + "\n\n"
        + source[num_start:num_end],
        ns,
    )
    return ns["_num"], FormulaError


class TestFormulaNumOverflow(unittest.TestCase):
    def setUp(self) -> None:
        self._num, self.formula_error = _load_num()

    def test_valid_and_invalid_types(self) -> None:
        self.assertIsNone(self._num(None))
        self.assertEqual(self._num(42), 42.0)
        self.assertEqual(self._num(3.5), 3.5)
        with self.assertRaises(self.formula_error):
            self._num("abc")
        with self.assertRaises(self.formula_error):
            self._num(True)

    def test_huge_int_raises_formula_error_instead_of_overflow(self) -> None:
        with self.assertRaises(self.formula_error):
            self._num(10**400)
        with self.assertRaises(self.formula_error):
            self._num(-(10**400))


if __name__ == "__main__":
    unittest.main()
