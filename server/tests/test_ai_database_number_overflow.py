import math
import pathlib
import re
import unittest
from typing import Any


def _load_number():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "ai"
        / "database.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _number\(_column: ColumnSpec, raw: object\) -> int \| float \| None:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_number not found in ai/database.py"
    ns: dict[str, Any] = {"ColumnSpec": Any, "math": math}
    exec(match.group(0), ns)
    return ns["_number"]


class TestAiDatabaseNumberOverflow(unittest.TestCase):
    def test_accepts_finite_numbers_and_strings(self):
        num = _load_number()
        self.assertEqual(num(None, 42), 42)
        self.assertEqual(num(None, 3.0), 3)
        self.assertEqual(num(None, -2.5), -2.5)
        self.assertEqual(num(None, "12,5%"), 12.5)

    def test_rejects_bool_and_non_finite(self):
        num = _load_number()
        for bad in (True, False, None, "abc", float("inf"), float("-inf"), float("nan")):
            with self.subTest(raw=bad):
                self.assertIsNone(num(None, bad))

    def test_rejects_overflow_int(self):
        num = _load_number()
        self.assertIsNone(num(None, 10**400))


if __name__ == "__main__":
    unittest.main()
