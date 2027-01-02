from __future__ import annotations

import base64
import re
import unittest
from pathlib import Path
from uuid import uuid4


def _load_written_online():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "ai" / "service.py"
    source = src_path.read_text(encoding="utf-8")
    match = re.search(
        r"(    def written_online\(self,.*?\n)(?=\n    async def |\n    def |\Z)",
        source,
        re.S,
    )
    if not match:
        raise AssertionError("Could not locate written_online in ai/service.py")
    method_src = match.group(1)
    # Normalize PEP 758 syntax for Python 3.13 compatibility in this isolated test.
    method_src = method_src.replace(
        "except Unreadable, ValueError:",
        "except (Unreadable, ValueError):",
    )
    wrapper = "class _Probe:\n" + method_src

    class Unreadable(Exception):
        pass

    class Sealed:
        def __init__(self, master_id: str, data: bytes) -> None:
            self.master_id = master_id
            self.data = data

    def _proposal_context(user_id, proposal: str) -> bytes:
        return f"{user_id}:{proposal}".encode()

    ns = {
        "base64": base64,
        "Unreadable": Unreadable,
        "Sealed": Sealed,
        "_proposal_context": _proposal_context,
        "UUID": object,
    }
    exec(wrapper, ns)
    return ns["_Probe"], Sealed


class _FakeBox:
    def __init__(self, expected_data: bytes) -> None:
        self.expected_data = expected_data

    def open(self, sealed, context: bytes) -> str:
        return "online" if sealed.data == self.expected_data else "other"


class TestWrittenOnlineBase64Validation(unittest.TestCase):
    def setUp(self) -> None:
        probe_cls, _ = _load_written_online()
        self.probe = probe_cls()
        self.raw = b"\xfb\xff\xfeonline-proposal-proof"
        self.probe._box = _FakeBox(self.raw)
        self.user_id = uuid4()
        self.encoded = base64.urlsafe_b64encode(self.raw).decode()

    def test_accepts_valid_urlsafe_base64_proof(self) -> None:
        proof = f"k1.{self.encoded}"
        self.assertTrue(self.probe.written_online(self.user_id, "proposal", proof))

    def test_rejects_non_base64_and_whitespace_characters(self) -> None:
        bad_proofs = [
            f"k1.{self.encoded}!",
            f"k1. {self.encoded}",
            f"k1.{self.encoded[:4]}\n{self.encoded[4:]}",
        ]
        for proof in bad_proofs:
            with self.subTest(proof=proof):
                self.assertFalse(self.probe.written_online(self.user_id, "proposal", proof))


if __name__ == "__main__":
    unittest.main()
