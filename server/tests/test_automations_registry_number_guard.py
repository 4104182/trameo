from __future__ import annotations

import math
import pathlib
import unittest
from dataclasses import dataclass
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "automations" / "registry.py"


@dataclass
class _Setting:
    kind: str
    choices: tuple[Any, ...] = ()


def _load_fits():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("def _fits(")
    end = src.index("\n\ndef ", start)
    ns: dict[str, Any] = {
        "math": math,
        "Setting": _Setting,
        "SECRET": object(),
        "_uuid": lambda _v: False,
    }
    exec(compile(src[start:end], "registry.py", "exec"), ns)
    return ns["_fits"]


class TestAutomationsRegistryNumberGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fits = staticmethod(_load_fits())

    def test_number_setting_rejects_bool_and_nonfinite(self) -> None:
        setting = _Setting(kind="number")
        for bad in (True, False, float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                self.assertFalse(self.fits(setting, bad))
        self.assertTrue(self.fits(setting, 10))
        self.assertTrue(self.fits(setting, 2.5))


if __name__ == "__main__":
    unittest.main()
