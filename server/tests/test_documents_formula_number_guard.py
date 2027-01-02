import math
import pathlib
import re
import unittest
from typing import Any


def _load_is_number():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "documents"
        / "formula.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _is_number\(value: Value\) -> bool:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_is_number not found in documents/formula.py"
    ns: dict[str, Any] = {"Value": Any}
    if re.search(r"^import math\b", source, re.MULTILINE):
        ns["math"] = math
    exec(match.group(0), ns)
    return ns["_is_number"]


class TestDocumentsFormulaNumberGuard(unittest.TestCase):
    def test_accepts_finite_numbers(self):
        is_number = _load_is_number()
        for good in (0, 1, -42, 3.14, -0.5, 1e10):
            with self.subTest(value=good):
                self.assertTrue(is_number(good))

    def test_rejects_bool_and_non_numeric(self):
        is_number = _load_is_number()
        for bad in (True, False, "1", None, [], {}):
            with self.subTest(value=bad):
                self.assertFalse(is_number(bad))

    def test_rejects_non_finite_floats(self):
        is_number = _load_is_number()
        for bad in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=bad):
                self.assertFalse(is_number(bad))


if __name__ == "__main__":
    unittest.main()
