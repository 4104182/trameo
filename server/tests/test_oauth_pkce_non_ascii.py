from __future__ import annotations

import base64
import hashlib
import re
import secrets
import unittest
from pathlib import Path
from typing import Any


def _load_pkce_ok():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "identity" / "oauth.py"
    source = src_path.read_text(encoding="utf-8")
    ver_m = re.search(r"^_VERIFIER = .*$", source, re.M)
    if not ver_m:
        raise AssertionError("Could not locate _VERIFIER in identity/oauth.py")
    start = source.index("def _pkce_ok(")
    end = source.index("\ndef ", start + 1)
    ns: dict[str, Any] = {
        "re": re,
        "hashlib": hashlib,
        "base64": base64,
        "secrets": secrets,
    }
    exec(ver_m.group(0) + "\n\n" + source[start:end], ns)
    return ns["_pkce_ok"]


class TestOAuthPkceNonAscii(unittest.TestCase):
    def setUp(self) -> None:
        self.pkce_ok = _load_pkce_ok()
        self.verifier = "a" * 43
        self.challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(self.verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )

    def test_accepts_matching_challenge_and_rejects_mismatch(self) -> None:
        self.assertTrue(self.pkce_ok(self.verifier, self.challenge))
        self.assertFalse(self.pkce_ok(self.verifier, "b" * 43))

    def test_rejects_non_ascii_challenge_without_type_error(self) -> None:
        bad_challenge = "\u00e9" + self.challenge[1:]
        self.assertFalse(self.pkce_ok(self.verifier, bad_challenge))


if __name__ == "__main__":
    unittest.main()
