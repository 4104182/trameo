import asyncio
import pathlib
import re
import types
import unittest
from typing import Any


class _FakeApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class _FakeRequest:
    def __init__(self, content_length: str | None, chunks: list[bytes] = ()):
        self.headers = {} if content_length is None else {"content-length": content_length}
        self._chunks = list(chunks)

    async def stream(self):
        for chunk in self._chunks:
            yield chunk


def _load_body():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "api"
        / "v1"
        / "hooks.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^async def _body\(request: Request\) -> bytes:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_body not found in api/v1/hooks.py"
    ns: dict[str, Any] = {
        "Request": Any,
        "MAX_BODY": 100,
        "ApiError": _FakeApiError,
        "status": types.SimpleNamespace(HTTP_413_CONTENT_TOO_LARGE=413),
    }
    exec(match.group(0), ns)
    return ns["_body"]


class TestHooksContentLengthGuard(unittest.TestCase):
    def test_valid_content_length(self):
        body = _load_body()
        self.assertEqual(asyncio.run(body(_FakeRequest("5", [b"hello"]))), b"hello")
        with self.assertRaises(_FakeApiError) as ctx:
            asyncio.run(body(_FakeRequest("101", [b"x"])))
        self.assertEqual(ctx.exception.status_code, 413)

    def test_non_ascii_digit_does_not_crash(self):
        body = _load_body()
        for bad in ("\xb2", "\xb3", "\xb9"):
            with self.subTest(header=bad):
                self.assertEqual(asyncio.run(body(_FakeRequest(bad, [b"ok"]))), b"ok")

    def test_oversized_digit_string_returns_413(self):
        body = _load_body()
        with self.assertRaises(_FakeApiError) as ctx:
            asyncio.run(body(_FakeRequest("9" * 5000, [b"ok"])))
        self.assertEqual(ctx.exception.status_code, 413)


if __name__ == "__main__":
    unittest.main()
