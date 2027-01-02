import math
import pathlib
import re
import unittest

DEFAULT_COVER_POSITION = 50.0


def _load_position():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "documents"
        / "covers.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _position\(value: object\) -> float:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_position not found in documents/covers.py"
    ns = {"math": math, "DEFAULT_COVER_POSITION": DEFAULT_COVER_POSITION}
    exec(match.group(0), ns)
    return ns["_position"]


class TestDocumentsCoversNumberOverflow(unittest.TestCase):
    def test_valid_and_clamped_positions(self):
        pos = _load_position()
        self.assertEqual(pos(0), 0.0)
        self.assertEqual(pos(25.34), 25.3)
        self.assertEqual(pos(100), 100.0)
        self.assertEqual(pos(-5), 0.0)
        self.assertEqual(pos(150.5), 100.0)

    def test_rejects_bool_non_numeric_and_non_finite(self):
        pos = _load_position()
        for bad in (True, False, None, "50", float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=bad):
                self.assertEqual(pos(bad), DEFAULT_COVER_POSITION)

    def test_handles_overflow_int(self):
        pos = _load_position()
        self.assertEqual(pos(10**400), DEFAULT_COVER_POSITION)


if __name__ == "__main__":
    unittest.main()
