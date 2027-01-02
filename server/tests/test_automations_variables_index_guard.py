import pathlib
import re
import unittest
from collections.abc import Mapping
from typing import Any

MISSING = object()


def _load_lookup():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "automations"
        / "variables.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def lookup\(variables: Mapping\[str, Any\], path: str\) -> Any:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "lookup not found in automations/variables.py"
    ns: dict[str, Any] = {"Any": Any, "Mapping": Mapping, "MISSING": MISSING}
    exec(match.group(0), ns)
    return ns["lookup"]


class TestAutomationsVariablesIndexGuard(unittest.TestCase):
    def test_valid_list_index(self):
        fn = _load_lookup()
        self.assertEqual(fn({"items": ["a", "b"]}, "items.1"), "b")
        self.assertIs(fn({"items": ["a", "b"]}, "items.5"), MISSING)

    def test_non_ascii_digit_and_oversized_index(self):
        fn = _load_lookup()
        for bad in ("items.\xb2", "items.\xb3", "items.\xb9", "items." + "9" * 5000):
            with self.subTest(path=bad[:16]):
                self.assertIs(fn({"items": ["a", "b"]}, bad), MISSING)


if __name__ == "__main__":
    unittest.main()
