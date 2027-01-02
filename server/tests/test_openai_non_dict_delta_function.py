from __future__ import annotations

import ast
import unittest
from collections.abc import AsyncIterator, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

TARGET = Path(__file__).resolve().parents[1] / "src" / "trameo" / "ai" / "providers" / "openai.py"


class _Done:
    def __init__(self, usage: Any) -> None:
        self.usage = usage


class _Usage:
    def __init__(self, input_tokens: int = 0, output_tokens: int = 0, estimated: bool = False) -> None:
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.estimated = estimated


class _ToolParts:
    def __init__(self) -> None:
        self.added: list[tuple[int, Any, Any, Any]] = []

    def add(self, index: int, *, id: Any = None, name: Any = None, arguments: Any = None) -> None:
        self.added.append((index, id, name, arguments))

    def calls(self) -> tuple[Any, ...]:
        return ()


def _load_chat(payload: dict[str, Any]) -> Any:
    source = TARGET.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(TARGET))
    selected = [
        node
        for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "chat"
    ]
    module = ast.Module(body=selected, type_ignores=[])

    async def _stream_payloads(*_args: Any, **_kwargs: Any) -> AsyncIterator[tuple[str, dict[str, Any]]]:
        yield ("", payload)

    ns: dict[str, Any] = {
        "Any": Any,
        "AsyncIterator": AsyncIterator,
        "Calls": lambda calls: calls,
        "Delta": lambda text: text,
        "Done": _Done,
        "Endpoint": Any,
        "Message": Any,
        "Sequence": Sequence,
        "StreamEvent": Any,
        "ToolParts": _ToolParts,
        "ToolSpec": Any,
        "Usage": _Usage,
        "_chat_body": lambda *_args, **_kwargs: {},
        "_headers": lambda _endpoint: {},
        "estimate_tokens": lambda _text: 0,
        "int_of": lambda value: int(value or 0),
        "stream_payloads": _stream_payloads,
    }
    exec(compile(module, filename=str(TARGET), mode="exec"), ns)
    return ns["chat"]


class OpenAINonDictDeltaFunctionTests(unittest.IsolatedAsyncioTestCase):
    async def test_chat_ignores_non_dict_delta(self) -> None:
        endpoint = SimpleNamespace(base_url="https://example.test")
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(delta=bad):
                chat = _load_chat({"choices": [{"delta": bad}]})
                events = [e async for e in chat(endpoint, "gpt-test", "sys", [])]
                self.assertEqual(len(events), 1)
                self.assertIsInstance(events[0], _Done)

    async def test_chat_ignores_non_dict_tool_call_function(self) -> None:
        endpoint = SimpleNamespace(base_url="https://example.test")
        for bad in (["bad"], "oops", 42, True):
            with self.subTest(function=bad):
                chat = _load_chat(
                    {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": bad}]}}]}
                )
                events = [e async for e in chat(endpoint, "gpt-test", "sys", [])]
                self.assertEqual(len(events), 1)
                self.assertIsInstance(events[0], _Done)


if __name__ == "__main__":
    unittest.main()
