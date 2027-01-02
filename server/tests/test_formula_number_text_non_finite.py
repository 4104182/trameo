from __future__ import annotations

import math
import unittest
from decimal import Decimal
from pathlib import Path
from typing import Any


def _load_number_text():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "formula.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def number_text(")
    end = source.index("\ndef ", start + 1)
    ns: dict[str, Any] = {"Decimal": Decimal, "math": math}
    exec(source[start:end], ns)
    return ns["number_text"]


class TestFormulaNumberTextNonFinite(unittest.TestCase):
    def setUp(self) -> None:
        self.number_text = _load_number_text()

    def test_finite_numbers(self) -> None:
        self.assertEqual(self.number_text(0.0), "0")
        self.assertEqual(self.number_text(42.0), "42")
        self.assertEqual(self.number_text(3.5), "3.5")
        self.assertEqual(self.number_text(1e-7), "1e-7")
        self.assertEqual(self.number_text(1e21), "1e+21")

    def test_non_finite_numbers_match_js_string(self) -> None:
        self.assertEqual(self.number_text(float("nan")), "NaN")
        self.assertEqual(self.number_text(float("inf")), "Infinity")
        self.assertEqual(self.number_text(float("-inf")), "-Infinity")


if __name__ == "__main__":
    unittest.main()
