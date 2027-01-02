from __future__ import annotations

import pathlib
import unittest
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "ai" / "providers" / "gemini.py"


def _load_image_extract():
    src = PATH.read_text(encoding="utf-8")
    img_start = src.index("async def image(")
    start = src.index("    usage = Usage()\n", img_start)
    end = src.index("    # A refusal (safety, for example) comes as text only.\n", start)
    body = "def _extract(payload):\n"
    body += src[start:end]
    body += "    raise ProviderError('no_image')\n"
    ns: dict[str, Any] = {
        "Usage": lambda: type("U", (), {"input_tokens": 0, "output_tokens": 0})(),
        "int_of": lambda v: v if isinstance(v, int) and not isinstance(v, bool) else 0,
        "decode_image": lambda data, usage: (data, usage),
        "ProviderError": RuntimeError,
    }
    exec(compile(body, "gemini.py", "exec"), ns)
    return ns["_extract"]


def _load_chat_extract():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("        counts = payload.get(\"usageMetadata\")\n")
    end = src.index("    if calls:\n", start)
    lines = src[start:end].splitlines()
    body = "def _extract_chat(payload):\n"
    body += "    usage = type('U', (), {'input_tokens': 0, 'output_tokens': 0})()\n"
    body += "    calls = []\n"
    body += "    out = []\n"
    for line in lines:
        trimmed = line[4:] if line.startswith("    ") else line
        if "yield Delta(text)" in trimmed:
            body += trimmed.replace("yield Delta(text)", "out.append(text)") + "\n"
        else:
            body += trimmed + "\n"
    body += "    return out, calls\n"
    ns: dict[str, Any] = {
        "int_of": lambda v: v if isinstance(v, int) and not isinstance(v, bool) else 0,
        "_call": lambda _part, _idx: None,
    }
    exec(compile(body, "gemini.py", "exec"), ns)
    return ns["_extract_chat"]


class TestAiGeminiPayloadGuards(unittest.TestCase):
    def test_chat_ignores_malformed_candidates_content_and_parts(self) -> None:
        fn = _load_chat_extract()
        for payload in (
            {"candidates": "not-a-list"},
            {"candidates": [{"content": "not-a-dict"}]},
            {"candidates": [{"content": {"parts": "not-a-list"}}]},
        ):
            with self.subTest(payload=payload):
                self.assertEqual(fn(payload), ([], []))
        ok = {"candidates": [{"content": {"parts": [{"text": "hello"}]}}]}
        self.assertEqual(fn(ok), (["hello"], []))

    def test_image_ignores_malformed_candidates_content_and_parts(self) -> None:
        fn = _load_image_extract()
        for payload in (
            {"candidates": "not-a-list"},
            {"candidates": [{"content": "not-a-dict"}]},
            {"candidates": [{"content": {"parts": "not-a-list"}}]},
        ):
            with self.subTest(payload=payload):
                with self.assertRaisesRegex(RuntimeError, "no_image"):
                    fn(payload)
        ok = {"candidates": [{"content": {"parts": [{"inlineData": {"data": "abc"}}]}}]}
        data, _ = fn(ok)
        self.assertEqual(data, "abc")


if __name__ == "__main__":
    unittest.main()
