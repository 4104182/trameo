import pathlib
import re
import unittest
from datetime import UTC, datetime

MAX_TIME_MS = 253_402_300_799_999


def _load_time():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "api"
        / "v1"
        / "comments.py"
    ).read_text(encoding="utf-8")
    m_at = re.search(r"^def _at\(ms: float\) -> datetime:\n(?:    .*\n)+", source, re.MULTILINE)
    m_time = re.search(
        r"^def _time\(ms: float \| None\) -> datetime \| None:\n(?:    .*\n)+",
        source,
        re.MULTILINE,
    )
    assert m_at is not None and m_time is not None, "_at/_time not found in api/v1/comments.py"
    ns = {"UTC": UTC, "datetime": datetime, "MAX_TIME_MS": MAX_TIME_MS}
    exec(m_at.group(0) + "\n" + m_time.group(0), ns)
    return ns["_time"]


class TestCommentsApiTimeGuard(unittest.TestCase):
    def test_accepts_valid_timestamps(self):
        fn = _load_time()
        self.assertIsNone(fn(None))
        self.assertEqual(fn(1_700_000_000_000), datetime.fromtimestamp(1_700_000_000, tz=UTC))

    def test_rejects_bool_non_finite_and_out_of_range(self):
        fn = _load_time()
        for bad in (True, False, -1, float("inf"), float("-inf"), float("nan"), 10**400, MAX_TIME_MS + 1):
            with self.subTest(ms=bad):
                self.assertIsNone(fn(bad))


if __name__ == "__main__":
    unittest.main()
