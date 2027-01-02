import base64
import binascii
import pathlib
import re
import unittest


def _load_b64_helpers():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "core"
        / "webpush.py"
    ).read_text(encoding="utf-8")
    m_enc = re.search(r"^def b64url\(data: bytes\) -> str:\n(?:    .*\n)+", source, re.MULTILINE)
    m_dec = re.search(r"^def unb64url\(text: str\) -> bytes:\n(?:    .*\n)+", source, re.MULTILINE)
    assert m_enc is not None and m_dec is not None, "b64url/unb64url not found in core/webpush.py"
    ns = {"base64": base64}
    exec(m_enc.group(0) + "\n" + m_dec.group(0), ns)
    return ns["b64url"], ns["unb64url"]


class TestWebpushUnb64urlValidate(unittest.TestCase):
    def test_roundtrip_valid_b64url(self):
        enc, dec = _load_b64_helpers()
        for raw in (b"", b"a", b"ab", b"abc", b"\xfb\xff\xfe\x00"):
            with self.subTest(raw=raw):
                self.assertEqual(dec(enc(raw)), raw)

    def test_rejects_invalid_b64url_characters(self):
        _, dec = _load_b64_helpers()
        for bad in ("ab!cd", "ab cd", "ab+cd", "ab/cd", "ab\ncd"):
            with self.subTest(text=bad):
                with self.assertRaises(binascii.Error):
                    dec(bad)


if __name__ == "__main__":
    unittest.main()
