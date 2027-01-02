from __future__ import annotations

import re
import unittest
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from uuid import UUID


def _load_helpers():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "page_links.py"
    source = src_path.read_text(encoding="utf-8")
    ta_start = source.index("def _text_attr(")
    ta_end = source.index("\ndef ", ta_start + 1)
    lt_start = source.index("def _link_target(")
    lt_end = source.index("\ndef ", lt_start + 1)

    def _uuid(raw: Any) -> UUID | None:
        if not isinstance(raw, str):
            return None
        try:
            return UUID(raw)
        except ValueError:
            return None

    ns: dict[str, Any] = {
        "Mapping": Mapping,
        "Node": Mapping[str, Any],
        "UUID": UUID,
        "_uuid": _uuid,
        "_APP_LINK": re.compile(r"^(?:https?://[^/\s]+)?/p/([0-9a-fA-F-]{36})(?:[#?].*)?$"),
    }
    exec(source[ta_start:ta_end] + "\n\n" + source[lt_start:lt_end], ns)
    return ns["_text_attr"], ns["_link_target"]


class TestPageLinksNonMappingAttrs(unittest.TestCase):
    def setUp(self) -> None:
        self._text_attr, self._link_target = _load_helpers()
        self.uid = "11111111-2222-3333-4444-555555555555"

    def test_valid_attrs(self) -> None:
        self.assertEqual(self._text_attr({"attrs": {"label": "Home"}}, "label"), "Home")
        self.assertEqual(
            self._link_target({"type": "pageLink", "attrs": {"pageId": self.uid}}),
            UUID(self.uid),
        )
        self.assertEqual(
            self._link_target(
                {"type": "text", "marks": [{"type": "link", "attrs": {"href": f"/p/{self.uid}"}}]}
            ),
            UUID(self.uid),
        )

    def test_non_mapping_attrs_return_empty_or_none(self) -> None:
        for bad in (["bad"], "oops", 42):
            with self.subTest(bad=bad):
                self.assertEqual(self._text_attr({"attrs": bad}, "label"), "")
                self.assertIsNone(self._link_target({"type": "pageLink", "attrs": bad}))
                self.assertIsNone(
                    self._link_target({"type": "text", "marks": [{"type": "link", "attrs": bad}]})
                )


if __name__ == "__main__":
    unittest.main()
