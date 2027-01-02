from __future__ import annotations

import pathlib
import unittest
from collections.abc import Mapping
from typing import Any

PATH = pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "transfer" / "link_rewrite.py"


def _load_position():
    src = PATH.read_text(encoding="utf-8")
    start = src.index("def _position(")
    end = src.index("\n\nclass _Commented:", start)
    ns: dict[str, Any] = {"Any": Any, "Mapping": Mapping}
    exec(compile(src[start:end], "link_rewrite.py", "exec"), ns)
    return ns["_position"]


class TestLinkRewritePositionGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.position = staticmethod(_load_position())

    def test_rejects_bool_client_or_clock(self) -> None:
        for client, clock in ((True, 0), (0, False), (True, True)):
            with self.subTest(client=client, clock=clock):
                self.assertIsNone(self.position({"item": {"client": client, "clock": clock}}))

    def test_accepts_valid_numeric_position(self) -> None:
        self.assertEqual(
            self.position({"item": {"client": 12.0, "clock": 3.0}, "assoc": -1}),
            {"item": {"client": 12, "clock": 3}, "assoc": -1},
        )


if __name__ == "__main__":
    unittest.main()
