from __future__ import annotations

import math
import unittest
from pathlib import Path
from typing import Any


def _load_is_number():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "rollup.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def _is_number(")
    end = source.index("\ndef ", start + 1)
    ns: dict[str, Any] = {"Any": Any, "math": math}
    exec(source[start:end], ns)
    return ns["_is_number"]


class TestRollupIsNumberNonFinite(unittest.TestCase):
    def setUp(self) -> None:
        self._is_number = _load_is_number()

    def test_accepts_finite_numbers_and_rejects_bool(self) -> None:
        self.assertTrue(self._is_number(0))
        self.assertTrue(self._is_number(42))
        self.assertTrue(self._is_number(3.5))
        self.assertFalse(self._is_number(True))
        self.assertFalse(self._is_number("42"))
        self.assertFalse(self._is_number(None))

    def test_rejects_non_finite_floats(self) -> None:
        self.assertFalse(self._is_number(float("nan")))
        self.assertFalse(self._is_number(float("inf")))
        self.assertFalse(self._is_number(float("-inf")))


if __name__ == "__main__":
    unittest.main()
