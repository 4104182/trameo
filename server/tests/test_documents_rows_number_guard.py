import math
import pathlib
import re
import unittest


def _load_number():
    numbers_src = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "core"
        / "numbers.py"
    ).read_text(encoding="utf-8")
    ns = {"math": math}
    exec(numbers_src, ns)

    rows_src = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "documents"
        / "rows.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _number\(value: object\) -> float \| None:\n(?:    .*\n|\n)*",
        rows_src,
        re.MULTILINE,
    )
    assert match is not None, "_number not found in documents/rows.py"
    exec(match.group(0), ns)
    return ns["_number"]


class TestDocumentsRowsNumberGuard(unittest.TestCase):
    def test_accepts_finite_numbers(self):
        num = _load_number()
        for good in (0, 1, -42, 3.14, -0.5, 1e10):
            with self.subTest(value=good):
                self.assertEqual(num(good), float(good))

    def test_rejects_bool_and_non_numeric(self):
        num = _load_number()
        for bad in (True, False, "1", None, [], {}):
            with self.subTest(value=bad):
                self.assertIsNone(num(bad))

    def test_rejects_non_finite_floats_and_overflow_int(self):
        num = _load_number()
        for bad in (float("inf"), float("-inf"), float("nan"), 10**400):
            with self.subTest(value=bad):
                self.assertIsNone(num(bad))


if __name__ == "__main__":
    unittest.main()
