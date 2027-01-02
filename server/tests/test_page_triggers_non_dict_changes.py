from __future__ import annotations

import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

TARGET = Path(__file__).resolve().parents[1] / "src" / "trameo" / "api" / "page_triggers.py"


def _load_dispatch() -> Any:
    source = TARGET.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(TARGET))
    method = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.AsyncFunctionDef) and item.name == "_dispatch":
                    method = item
                    break
    assert method is not None, "_dispatch not found"
    module = ast.Module(body=[method], type_ignores=[])
    ns: dict[str, Any] = {
        "ChangedUpdate": Any,
        "PAGE_CREATED": "page_created",
        "PROPERTY_CHANGED": "property_changed",
        "PROP_PREFIX": "prop:",
        "UUID": UUID,
        "_shown": lambda value, _options: value,
        "ancestors_of": lambda _nodes, _page_id: [],
        "read_properties": lambda _root: [],
        "read_tree": lambda _root: [],
        "root_doc_id": lambda workspace_id: workspace_id,
    }
    exec(compile(module, filename=str(TARGET), mode="exec"), ns)
    return ns["_dispatch"]


def _make_watcher() -> Any:
    dispatched: list[Any] = []

    async def _settle(_workspace_id: Any) -> None:
        return None

    async def _load_doc(_doc_id: Any) -> Any:
        return None

    async def _dispatch(*args: Any, **kwargs: Any) -> None:
        dispatched.append((args, kwargs))

    async def _workspace(_doc_id: Any) -> str:
        return "ws-1"

    async def _source(_update: Any) -> str:
        return "ui"

    return SimpleNamespace(
        dispatched=dispatched,
        services=SimpleNamespace(
            projector=SimpleNamespace(settle=_settle),
            load_doc=_load_doc,
            automations=SimpleNamespace(dispatch=_dispatch),
        ),
        _workspace=_workspace,
        _source=_source,
    )


class PageTriggersNonDictChangesTests(unittest.IsolatedAsyncioTestCase):
    async def test_dispatch_ignores_non_dict_created(self) -> None:
        dispatch = _load_dispatch()
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(created=bad):
                watcher = _make_watcher()
                update = SimpleNamespace(id="u1", doc_id="d1", author_id="a1", changes={"created": bad})
                await dispatch(watcher, update)
                self.assertEqual(watcher.dispatched, [])

    async def test_dispatch_ignores_non_dict_props(self) -> None:
        dispatch = _load_dispatch()
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(props=bad):
                watcher = _make_watcher()
                update = SimpleNamespace(id="u1", doc_id="d1", author_id="a1", changes={"props": bad})
                await dispatch(watcher, update)
                self.assertEqual(watcher.dispatched, [])


if __name__ == "__main__":
    unittest.main()
