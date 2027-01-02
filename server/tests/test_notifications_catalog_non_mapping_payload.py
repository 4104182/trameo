from __future__ import annotations

import ast
import contextlib
import unittest
from collections.abc import Mapping
from pathlib import Path
from typing import Any

TARGET = Path(__file__).resolve().parents[1] / "src" / "trameo" / "notifications" / "catalog.py"
TARGET_FUNCS = {
    "_payload",
    "_excerpt",
    "_failing",
    "_automation_message",
    "_automation_failed",
    "_automation_suspended",
}


class _Rendered:
    def __init__(self, title: str, body: str = "") -> None:
        self.title = title
        self.body = body


def _load_functions() -> dict[str, Any]:
    source = TARGET.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(TARGET))
    selected = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in TARGET_FUNCS
    ]
    module = ast.Module(body=selected, type_ignores=[])
    ns: dict[str, Any] = {
        "Any": Any,
        "Mapping": Mapping,
        "Rendered": _Rendered,
        "kind_name": lambda kind: kind or "channel",
        "speaking": lambda _lang: contextlib.nullcontext(),
        "tr": lambda text, **kwargs: text.format(**kwargs) if kwargs else text,
    }
    exec(compile(module, filename=str(TARGET), mode="exec"), ns)
    return ns


class NotificationCatalogNonMappingPayloadTests(unittest.TestCase):
    def test_excerpt_ignores_non_mapping_payload(self) -> None:
        ns = _load_functions()
        excerpt = ns["_excerpt"]
        self.assertEqual(excerpt({"payload": {"excerpt": "hello"}}), "hello")
        self.assertEqual(excerpt({"payload": None}), "")
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(payload=bad):
                self.assertEqual(excerpt({"payload": bad}), "")

    def test_renderers_ignore_non_mapping_payload(self) -> None:
        ns = _load_functions()
        renderers = (
            "_failing",
            "_automation_message",
            "_automation_failed",
            "_automation_suspended",
        )
        for name in renderers:
            fn = ns[name]
            for bad in (["bad"], "oops", 42, True):
                with self.subTest(renderer=name, payload=bad):
                    rendered = fn({"payload": bad}, {}, "en")
                    self.assertIsInstance(rendered, _Rendered)


if __name__ == "__main__":
    unittest.main()
