import math
import pathlib
import re
import unittest
from datetime import UTC, datetime


def _load_time_value():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "documents"
        / "properties.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _time_value\(ms: object\) -> dict\[str, str\] \| None:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_time_value not found in documents/properties.py"
    ns = {
        "math": math,
        "datetime": datetime,
        "UTC": UTC,
        "MAX_TIME_MS": 253_402_300_799_999,
    }
    exec(match.group(0), ns)
    return ns["_time_value"]


class TestDocumentsPropertiesTimeOverflow(unittest.TestCase):
    def test_accepts_valid_timestamps(self):
        fn = _load_time_value()
        self.assertEqual(fn(1_700_000_000_000), {"start": "2023-11-14T22:13Z"})

    def test_rejects_bool_non_numeric_and_non_finite(self):
        fn = _load_time_value()
        for bad in (True, False, None, "1000", 0, -1000, float("inf"), float("-inf"), float("nan")):
            with self.subTest(ms=bad):
                self.assertIsNone(fn(bad))

    def test_rejects_overflow_int(self):
        fn = _load_time_value()
        self.assertIsNone(fn(10**400))


if __name__ == "__main__":
    unittest.main()
