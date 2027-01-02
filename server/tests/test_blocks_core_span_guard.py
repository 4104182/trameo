import math
import pathlib
import re
import unittest
from typing import Any


def _load_span():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "blocks"
        / "core.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _span\(cell: Node\) -> int:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_span not found in blocks/core.py"
    ns: dict[str, Any] = {
        "Node": dict[str, Any],
        "_attr": lambda node, key, default=None: (node.get("attrs") or {}).get(key, default),
    }
    if re.search(r"^import math\b", source, re.MULTILINE):
        ns["math"] = math
    exec(match.group(0), ns)
    return ns["_span"]


class TestBlocksCoreSpanGuard(unittest.TestCase):
    def test_valid_and_clamped_colspan(self):
        span = _load_span()
        self.assertEqual(span({}), 1)
        self.assertEqual(span({"attrs": {"colspan": 1}}), 1)
        self.assertEqual(span({"attrs": {"colspan": 3}}), 3)
        self.assertEqual(span({"attrs": {"colspan": 4.0}}), 4)
        self.assertEqual(span({"attrs": {"colspan": 5000}}), 1000)
        self.assertEqual(span({"attrs": {"colspan": -2}}), 1)
        self.assertEqual(span({"attrs": {"colspan": 2.5}}), 1)

    def test_rejects_bool_and_non_numeric_colspan(self):
        span = _load_span()
        self.assertEqual(span({"attrs": {"colspan": True}}), 1)
        self.assertEqual(span({"attrs": {"colspan": False}}), 1)
        self.assertEqual(span({"attrs": {"colspan": "3"}}), 1)
        self.assertEqual(span({"attrs": {"colspan": None}}), 1)

    def test_rejects_non_finite_float_colspan(self):
        span = _load_span()
        for bad in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(colspan=bad):
                self.assertEqual(span({"attrs": {"colspan": bad}}), 1)


if __name__ == "__main__":
    unittest.main()
