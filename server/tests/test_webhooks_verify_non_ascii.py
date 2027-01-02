from __future__ import annotations

import hashlib
import hmac
import unittest
from pathlib import Path
from typing import Any


def _load_sign_and_verify():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "core" / "webhooks.py"
    source = src_path.read_text(encoding="utf-8")
    sign_start = source.index("def sign(")
    sign_end = source.index("\ndef ", sign_start + 1)
    verify_start = source.index("def verify(")
    verify_end = source.index("\nasync def ", verify_start + 1)
    ns: dict[str, Any] = {
        "hmac": hmac,
        "hashlib": hashlib,
    }
    exec(source[sign_start:sign_end] + "\n\n" + source[verify_start:verify_end], ns)
    return ns["sign"], ns["verify"]


class TestWebhooksVerifyNonAscii(unittest.TestCase):
    def setUp(self) -> None:
        self.sign, self.verify = _load_sign_and_verify()
        self.secret = "whsec_test"
        self.body = b'{"ok":true}'
        self.now = 1_700_000_000

    def test_accepts_valid_signature(self) -> None:
        header = self.sign(self.secret, self.body, self.now)
        self.assertTrue(self.verify(self.secret, self.body, header, now=self.now))

    def test_rejects_non_ascii_header_without_type_error(self) -> None:
        bad_header = f"t={self.now},v1=\u00e9" + "0" * 63
        self.assertFalse(self.verify(self.secret, self.body, bad_header, now=self.now))


if __name__ == "__main__":
    unittest.main()
