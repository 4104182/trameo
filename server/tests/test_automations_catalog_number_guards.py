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
        / "automations"
        / "catalog.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _number\(value: Any\) -> float \| None:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_number not found in automations/catalog.py"
    body = match.group(0)
    # Support running the real function body on Python 3.13 as well as 3.14.
    body = re.sub(
        r"except TypeError, ValueError:",
        "except (TypeError, ValueError):",
        body,
    )
    ns: dict[str, Any] = {"Any": Any}
    if re.search(r"^import math\b", source, re.MULTILINE):
        ns["math"] = math
    exec(body, ns)
    return ns["_number"]


class TestAutomationsCatalogNumberGuards(unittest.TestCase):
    def test_accepts_finite_numbers_and_strings(self):
        num = _load_number()
        self.assertEqual(num(0), 0.0)
        self.assertEqual(num(42), 42.0)
        self.assertEqual(num(-3.5), -3.5)
        self.assertEqual(num("12.5"), 12.5)

    def test_rejects_bool_and_invalid_values(self):
        num = _load_number()
        for bad in (True, False, None, "abc", [], {}):
            with self.subTest(value=bad):
                self.assertIsNone(num(bad))

    def test_rejects_non_finite_and_overflow_values(self):
        num = _load_number()
        for bad in (float("inf"), float("-inf"), float("nan"), "inf", "-inf", "NaN", 10**400):
            with self.subTest(value=bad):
                self.assertIsNone(num(bad))


if __name__ == "__main__":
    unittest.main()
