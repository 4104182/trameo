from __future__ import annotations

import asyncio
import pathlib
import unittest
from dataclasses import dataclass
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "ai" / "providers" / "openai.py"


@dataclass
class _Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    estimated: bool = False


class _Used:
    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []

    def add(self, index: int, *, id: Any, name: Any, arguments: Any) -> None:
        self.items.append({"index": index, "id": id, "name": name, "arguments": arguments})

    def calls(self) -> list[dict[str, Any]]:
        return self.items


class _Delta:
    def __init__(self, text: str) -> None:
        self.text = text


class _Calls:
    def __init__(self, calls: Any) -> None:
        self.calls = calls


def _load_stream_loop_fn():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("    written: list[str] = []\n")
    end = src.index("    if calls := used.calls():\n", start)
    lines = src[start:end].splitlines()
    body = "async def _run(stream_payloads):\n"
    body += "    endpoint = type('E', (), {'base_url': 'http://x'})()\n"
    body += "    body = {}\n"
    body += "    usage = Usage()\n"
    body += "    used = Used()\n"
    body += "    messages = []\n"
    body += "    system = ''\n"
    body += "    events = []\n"
    for line in lines:
        if "yield Delta(text)" in line:
            body += line.replace("yield Delta(text)", "events.append(Delta(text))") + "\n"
        else:
            body += line + "\n"
    body += "    return events, used.calls()\n"
    ns: dict[str, Any] = {
        "Usage": _Usage,
        "Used": _Used,
        "Delta": _Delta,
        "Calls": _Calls,
        "_headers": lambda _e: {},
        "int_of": lambda v: v if isinstance(v, int) and not isinstance(v, bool) else 0,
        "estimate_tokens": lambda s: len(s or ""),
    }
    exec(compile(body, "openai.py", "exec"), ns)
    return ns["_run"]


class TestAiOpenaiStreamGuards(unittest.TestCase):
    def test_ignores_non_dict_delta_function_and_non_list_containers(self) -> None:
        run = _load_stream_loop_fn()

        async def fake_stream(*_a: Any, **_kw: Any):
            yield (None, {"choices": "bad"})
            yield (None, {"choices": [{"delta": "not-a-dict"}]})
            yield (
                None,
                {
                    "choices": [
                        {
                            "delta": {
                                "content": "hi",
                                "tool_calls": [
                                    {"index": 0, "id": "c1", "function": "not-a-dict"},
                                    {"index": 1, "id": "c2", "function": {"name": "ping", "arguments": "{}"}},
                                ],
                            }
                        }
                    ]
                },
            )

        events, calls = asyncio.run(run(fake_stream))
        self.assertEqual([e.text for e in events], ["hi"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["name"], "ping")


if __name__ == "__main__":
    unittest.main()
