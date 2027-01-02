import math
import pathlib
import re
import unittest


def _load_number_text():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "documents"
        / "row_template.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _number_text\(value: float\) -> str:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_number_text not found in documents/row_template.py"
    ns = {"math": math}
    exec(match.group(0), ns)
    return ns["_number_text"]


class TestRowTemplateNumberOverflow(unittest.TestCase):
    def test_formats_finite_numbers(self):
        fn = _load_number_text()
        self.assertEqual(fn(42), "42")
        self.assertEqual(fn(3.0), "3")
        self.assertEqual(fn(-2.5), "-2.5")

    def test_returns_empty_for_non_finite_and_overflow(self):
        fn = _load_number_text()
        for bad in (float("inf"), float("-inf"), float("nan"), 10**400):
            with self.subTest(value=bad):
                self.assertEqual(fn(bad), "")


if __name__ == "__main__":
    unittest.main()
