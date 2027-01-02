import math
import pathlib
import re
import unittest
from typing import Any


def _load_cell():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "documents"
        / "markdown_export.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _cell\(value: Any\) -> str:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_cell not found in documents/markdown_export.py"
    ns: dict[str, Any] = {
        "Any": Any,
        "re": re,
        "tr": lambda s: s,
    }
    if re.search(r"^import math\b", source, re.MULTILINE):
        ns["math"] = math
    exec(match.group(0), ns)
    return ns["_cell"]


class TestMarkdownExportCellNonFinite(unittest.TestCase):
    def test_keeps_finite_numbers_and_values(self):
        cell = _load_cell()
        self.assertEqual(cell(42), "42")
        self.assertEqual(cell(3.0), "3")
        self.assertEqual(cell(-2.5), "-2.5")
        self.assertEqual(cell(True), "Yes")
        self.assertEqual(cell(False), "No")
        self.assertEqual(cell(None), "")

    def test_omits_non_finite_floats(self):
        cell = _load_cell()
        for bad in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=bad):
                self.assertEqual(cell(bad), "")


if __name__ == "__main__":
    unittest.main()
