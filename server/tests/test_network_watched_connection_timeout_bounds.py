from __future__ import annotations

import math
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any


def _load_watched_connection():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "core" / "network.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def _watched_connection(")
    end = source.index("\ndef ", start + 1)
    fn_src = source[start:end]

    seen: list[float] = []

    def _fake_create_connection(address, timeout, *args, **kwargs):
        seen.append(timeout)
        return object()

    ns: dict[str, Any] = {
        "Any": Any,
        "SocketGuard": object,
        "time": time,
        "math": math,
        "_original_create_connection": _fake_create_connection,
    }
    exec(fn_src, ns)
    return ns["_watched_connection"], seen


class TestWatchedConnectionTimeoutBounds(unittest.TestCase):
    def setUp(self) -> None:
        self.fn, self.seen = _load_watched_connection()
        self.guard = SimpleNamespace(deadline=time.monotonic() + 10.0, watch=lambda c: None)

    def test_valid_positive_timeout_is_clamped_to_deadline(self) -> None:
        self.fn(self.guard, ("example.com", 443), 2.5)
        self.assertAlmostEqual(self.seen[-1], 2.5, delta=0.1)

        self.fn(self.guard, ("example.com", 443), 120.0)
        self.assertLessEqual(self.seen[-1], 10.0)

    def test_negative_timeout_falls_back_to_default(self) -> None:
        self.fn(self.guard, ("example.com", 443), -5.0)
        self.assertGreater(self.seen[-1], 0.0)
        self.assertLessEqual(self.seen[-1], 10.0)

    def test_huge_int_timeout_falls_back_instead_of_overflow(self) -> None:
        self.fn(self.guard, ("example.com", 443), 10**400)
        self.assertGreater(self.seen[-1], 0.0)
        self.assertLessEqual(self.seen[-1], 10.0)


if __name__ == "__main__":
    unittest.main()
