import csv
import io
import math
import pathlib
import re
import types
import unittest
from collections.abc import Iterator
from typing import Any


def _load_csv_lines(col, row):
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "api"
        / "v1"
        / "pages.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def csv_lines\(.*?(?=^def database_csv\()",
        source,
        re.MULTILINE | re.DOTALL,
    )
    assert match is not None, "csv_lines not found in api/v1/pages.py"
    stub_type = type("Stub", (), {"__class_getitem__": classmethod(lambda cls, _item: cls)})
    ns: dict[str, Any] = {
        "csv": csv,
        "io": io,
        "Any": Any,
        "Iterator": Iterator,
        "Doc": stub_type,
        "UUID": Any,
        "LinkedColumns": Any,
        "tr": lambda s: s,
        "csv_cell": lambda s: s,
        "database_rows": lambda _root, _db_id: [row],
        "database_columns": lambda _db, _linked: [col],
        "page_titles": lambda _root: {},
        "ValueReader": lambda _cols: object(),
        "root_entry": lambda _root, _id: None,
        "page_values": lambda _db, row_id, _entry, **_kw: list(row_id),
        "readable_value": lambda _prop, value, _people, _titles: value,
    }
    if re.search(r"^import math\b", source, re.MULTILINE):
        ns["math"] = math
    exec(match.group(0), ns)
    return ns["csv_lines"]


class TestPagesCsvNonFiniteGuard(unittest.TestCase):
    def _render_cell(self, value):
        col = types.SimpleNamespace(id="c1", name="Num")
        row = types.SimpleNamespace(id=[(col, value)], title="R1")
        csv_lines = _load_csv_lines(col, row)
        lines = list(csv_lines(None, None, "db1"))
        parsed = list(csv.reader(io.StringIO("".join(lines))))
        return parsed[1][1]

    def test_keeps_finite_numbers(self):
        self.assertEqual(self._render_cell(42), "42")
        self.assertEqual(self._render_cell(3.0), "3")
        self.assertEqual(self._render_cell(-2.5), "-2.5")

    def test_omits_non_finite_floats(self):
        for bad in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=bad):
                self.assertEqual(self._render_cell(bad), "")


if __name__ == "__main__":
    unittest.main()
