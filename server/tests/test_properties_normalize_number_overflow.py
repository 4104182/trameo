from __future__ import annotations

import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any


def _load_normalize_value():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "properties.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def normalize_value(")
    end = source.index("\ndef ", start + 1)
    fn_src = source[start:end]
    ns: dict[str, Any] = {
        "Any": Any,
        "PropertyDef": object,
        "math": math,
        "MAX_TEXT_VALUE": 10_000,
        "_is_date": lambda v: False,
    }
    exec(fn_src, ns)
    return ns["normalize_value"]


class TestNormalizeValueNumberOverflow(unittest.TestCase):
    def setUp(self) -> None:
        self.normalize_value = _load_normalize_value()
        self.prop = SimpleNamespace(type="number", names=())

    def test_valid_and_non_finite_numbers(self) -> None:
        self.assertEqual(self.normalize_value(self.prop, 42), 42)
        self.assertEqual(self.normalize_value(self.prop, 3.5), 3.5)
        self.assertIsNone(self.normalize_value(self.prop, True))
        self.assertIsNone(self.normalize_value(self.prop, float("inf")))
        self.assertIsNone(self.normalize_value(self.prop, float("nan")))

    def test_huge_int_returns_none_instead_of_overflow(self) -> None:
        self.assertIsNone(self.normalize_value(self.prop, 10**400))
        self.assertIsNone(self.normalize_value(self.prop, -(10**400)))


if __name__ == "__main__":
    unittest.main()
