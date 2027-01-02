from __future__ import annotations

import base64
import re
import unittest
from pathlib import Path
from typing import Any
from uuid import uuid4


def _load_reveal_and_reseal():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "automations" / "service.py"
    source = src_path.read_text(encoding="utf-8")

    reveal_m = re.search(
        r"(    def reveal\(self,.*?\n)(?=\n    async def |\n    def |\Z)",
        source,
        re.S,
    )
    reseal_m = re.search(
        r"(def _reseal\(.*?\n)(?=\ndef |\nclass |\Z)",
        source,
        re.S,
    )
    if not reveal_m or not reseal_m:
        raise AssertionError("Could not locate reveal or _reseal in automations/service.py")

    reveal_src = reveal_m.group(1)
    reseal_src = reseal_m.group(1).replace(
        "except Unreadable, ValueError:",
        "except (Unreadable, ValueError):",
    )

    class Unreadable(Exception):
        pass

    class StepError(Exception):
        pass

    class Sealed:
        def __init__(self, master_id: str, data: bytes) -> None:
            self.master_id = master_id
            self.data = data

    ns: dict[str, Any] = {
        "Any": Any,
        "UUID": object,
        "KeyBox": object,
        "base64": base64,
        "Unreadable": Unreadable,
        "StepError": StepError,
        "Sealed": Sealed,
    }
    exec("class _Probe:\n" + reveal_src + "\n\n" + reseal_src, ns)
    return ns["_Probe"], ns["_reseal"], StepError, Sealed


class _FakeBox:
    current_id = "k2"

    def __init__(self, expected_data: bytes) -> None:
        self.expected_data = expected_data

    def open(self, sealed, context: str) -> str:
        if sealed.data != self.expected_data:
            raise ValueError("wrong bytes")
        return "super-secret"

    def seal(self, secret: str, context: str):
        class _Out:
            master_id = "k2"
            data = self.expected_data
        return _Out()


class TestAutomationsSealedBase64Validation(unittest.TestCase):
    def setUp(self) -> None:
        probe_cls, reseal_fn, step_error, _ = _load_reveal_and_reseal()
        self.probe = probe_cls()
        self.raw = b"secret-automation-bytes"
        self.probe._box = _FakeBox(self.raw)
        self.box = _FakeBox(self.raw)
        self.reseal = reseal_fn
        self.step_error = step_error
        self.encoded = base64.b64encode(self.raw).decode("ascii")
        self.automation_id = uuid4()

    def test_reveal_accepts_valid_and_rejects_corrupted_base64(self) -> None:
        good = {"sealed": self.encoded, "key": "k1"}
        self.assertEqual(self.probe.reveal(self.automation_id, good), "super-secret")

        for bad in (
            f"{self.encoded}!",
            f" {self.encoded}",
            f"{self.encoded[:4]}\n{self.encoded[4:]}",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(self.step_error):
                    self.probe.reveal(self.automation_id, {"sealed": bad, "key": "k1"})

    def test_reseal_accepts_valid_and_marks_corrupted_base64_unreadable(self) -> None:
        good = {"sealed": self.encoded, "key": "k1"}
        out, done, failed = self.reseal(good, self.box, "automation:ctx")
        self.assertEqual((done, failed, out["key"]), (1, 0, "k2"))

        for bad in (
            f"{self.encoded}!",
            f" {self.encoded}",
            f"{self.encoded[:4]}\n{self.encoded[4:]}",
        ):
            with self.subTest(bad=bad):
                val = {"sealed": bad, "key": "k1"}
                out, done, failed = self.reseal(val, self.box, "automation:ctx")
                self.assertEqual((out, done, failed), (val, 0, 1))


if __name__ == "__main__":
    unittest.main()
