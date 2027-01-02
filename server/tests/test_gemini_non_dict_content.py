from __future__ import annotations

import ast
import unittest
from collections.abc import AsyncIterator, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

TARGET = Path(__file__).resolve().parents[1] / "src" / "trameo" / "ai" / "providers" / "gemini.py"
TARGET_FUNCS = {"chat", "image"}


class _Done:
    def __init__(self, usage: Any) -> None:
        self.usage = usage


class _Usage:
    def __init__(self) -> None:
        self.input_tokens = 0
        self.output_tokens = 0


class _ProviderError(Exception):
    pass


def _load_functions(payload: dict[str, Any]) -> dict[str, Any]:
    source = TARGET.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(TARGET))
    selected = [
        node
        for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name in TARGET_FUNCS
    ]
    module = ast.Module(body=selected, type_ignores=[])

    async def _stream_payloads(*_args: Any, **_kwargs: Any) -> AsyncIterator[tuple[str, dict[str, Any]]]:
        yield ("", payload)

    async def _post_json(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return payload

    ns: dict[str, Any] = {
        "Any": Any,
        "AsyncIterator": AsyncIterator,
        "Calls": lambda calls: calls,
        "Delta": lambda text: text,
        "Done": _Done,
        "Endpoint": Any,
        "GeneratedImage": Any,
        "Message": Any,
        "ProviderError": _ProviderError,
        "Sequence": Sequence,
        "Shape": Any,
        "StreamEvent": Any,
        "ToolCall": Any,
        "ToolSpec": Any,
        "Usage": _Usage,
        "_GEMINI_RATIOS": {"square": "1:1"},
        "_IMAGEN_RATIOS": {"square": "1:1"},
        "_call": lambda _part, _count: None,
        "_contents": lambda _messages: [],
        "_headers": lambda _endpoint: {},
        "decode_image": lambda data, usage: (data, usage),
        "int_of": lambda value: int(value or 0),
        "post_json": _post_json,
        "stream_payloads": _stream_payloads,
    }
    exec(compile(module, filename=str(TARGET), mode="exec"), ns)
    return ns


class GeminiNonDictContentTests(unittest.IsolatedAsyncioTestCase):
    async def test_chat_ignores_non_dict_content(self) -> None:
        endpoint = SimpleNamespace(base_url="https://example.test")
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(content=bad):
                ns = _load_functions({"candidates": [{"content": bad}]})
                events = [e async for e in ns["chat"](endpoint, "gemini-test", "sys", [])]
                self.assertEqual(len(events), 1)
                self.assertIsInstance(events[0], _Done)

    async def test_image_ignores_non_dict_content(self) -> None:
        endpoint = SimpleNamespace(base_url="https://example.test")
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(content=bad):
                ns = _load_functions({"candidates": [{"content": bad}]})
                with self.assertRaises(_ProviderError) as ctx:
                    await ns["image"](endpoint, "gemini-image", "cat", "square")
                self.assertEqual(str(ctx.exception), "no_image")


if __name__ == "__main__":
    unittest.main()
