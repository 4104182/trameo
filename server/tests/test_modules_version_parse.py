from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import Any


def _load_parse():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "core" / "modules" / "version.py"
    source = src_path.read_text(encoding="utf-8")
    ns: dict[str, Any] = {}
    exec(source, ns)
    return ns["_parse"], ns["RangeError"]


class TestModulesVersionParse(unittest.TestCase):
    def setUp(self) -> None:
        self.parse, self.range_error = _load_parse()

    def test_parses_standard_versions(self) -> None:
        self.assertEqual(self.parse("1.2.3"), ((1, 2, 3), 3))
        self.assertEqual(self.parse("2.0"), ((2, 0, 0), 2))
        self.assertEqual(self.parse("3"), ((3, 0, 0), 1))

    def test_rejects_oversized_and_non_ascii_digits_with_range_error(self) -> None:
        with self.assertRaises(self.range_error):
            self.parse("1." + "9" * 5000)
        with self.assertRaises(self.range_error):
            self.parse("\u0661.\u0662.\u0663")


if __name__ == "__main__":
    unittest.main()
