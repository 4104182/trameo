import base64
import binascii
import pathlib
import re
import unittest
from typing import Any


class _FakeSealed:
    def __init__(self, master_id: str, data: bytes):
        self.master_id = master_id
        self.data = data


class _FakeBox:
    def open(self, value: _FakeSealed, _ctx: str) -> bytes:
        return value.data


def _load_open_sealed():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "notifications"
        / "sealed.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def open_sealed\(.*?\n(?:    .*\n)+",
        source,
        re.MULTILINE,
    )
    assert match is not None, "open_sealed not found in notifications/sealed.py"
    ns: dict[str, Any] = {
        "Any": Any,
        "Mapping": dict,
        "UUID": str,
        "KeyBox": _FakeBox,
        "Sealed": _FakeSealed,
        "Unreadable": RuntimeError,
        "base64": base64,
        "channel_context": lambda cid: f"ch:{cid}",
        "kind_context": lambda kind: f"kind:{kind}",
    }
    exec(match.group(0), ns)
    return ns["open_sealed"]


class TestNotificationsSealedB64Validate(unittest.TestCase):
    def test_decodes_valid_base64(self):
        fn = _load_open_sealed()
        encoded = base64.b64encode(b"secret").decode("ascii")
        self.assertEqual(fn(_FakeBox(), {"master_id": "m1", "data": encoded}, "id", "smtp"), b"secret")

    def test_rejects_invalid_base64_characters(self):
        fn = _load_open_sealed()
        encoded = base64.b64encode(b"secret").decode("ascii")
        for bad in (encoded + "!", " " + encoded, encoded[:4] + "\n" + encoded[4:]):
            with self.subTest(data=bad):
                with self.assertRaises(binascii.Error):
                    fn(_FakeBox(), {"master_id": "m1", "data": bad}, "id", "smtp")


if __name__ == "__main__":
    unittest.main()
