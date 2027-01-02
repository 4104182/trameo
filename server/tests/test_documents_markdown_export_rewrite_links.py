from __future__ import annotations

import ast
import re
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import uuid4


EXPORT_PATH = (
    Path(__file__).resolve().parents[1] / "src" / "trameo" / "documents" / "markdown_export.py"
)


def _load_rewrite_links():
    source = EXPORT_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(EXPORT_PATH))
    selected = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "rewrite_links"
    ]
    mod = ast.Module(body=selected, type_ignores=[])
    ns: dict[str, Any] = {
        "Callable": Callable,
        "Node": dict[str, Any],
        "_APP_LINK": re.compile(r"^/p/([0-9a-fA-F-]{36})(?:#(.*))?$"),
    }
    exec(compile(mod, str(EXPORT_PATH), "exec"), ns)
    return ns["rewrite_links"]


class TestMarkdownExportRewriteLinksGuards(unittest.TestCase):
    def test_rewrite_links_tolerates_malformed_nodes_marks_attrs_and_content(self) -> None:
        rewrite_links = _load_rewrite_links()
        pid = str(uuid4())
        doc = {
            "type": "doc",
            "content": [
                "not-a-dict",
                {"type": "paragraph", "marks": 99, "content": 123},
                {
                    "type": "text",
                    "text": "ok",
                    "marks": [
                        "bad-mark",
                        {"type": "link", "attrs": "bad-attrs"},
                        {"type": "link", "attrs": {"href": f"/p/{pid}#sec"}},
                    ],
                },
            ],
        }
        out = rewrite_links(doc, lambda page_id, anchor: f"./{page_id}.md#{anchor}")
        self.assertEqual(
            out["content"][2]["marks"][2]["attrs"]["href"],
            f"./{pid}.md#sec",
        )
        self.assertEqual(rewrite_links("bad", lambda *_: None), "bad")


if __name__ == "__main__":
    unittest.main()
