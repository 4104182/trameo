import math
import time
import unittest
from pathlib import Path
from typing import Any


def _load_watched_connection():
    src = Path(__file__).resolve().parents[1] / "src" / "trameo" / "core" / "network.py"
    text = src.read_text(encoding="utf-8")
    start = text.index("def _watched_connection(")
    end = text.index("\n\ndef _guarded_send(", start)
    func_src = text[start:end]
    ns: dict[str, Any] = {
        "Any": Any,
        "SocketGuard": Any,
        "math": math,
        "time": time,
        "_original_create_connection": None,
    }
    exec(func_src, ns)
    return ns


class _DummyGuard:
    def __init__(self, remaining: float = 10.0) -> None:
        self.deadline = time.monotonic() + remaining
        self.watched = []

    def watch(self, connection: Any) -> None:
        self.watched.append(connection)


class WatchedConnectionTimeoutTest(unittest.TestCase):
    def _call_with_timeout(self, timeout: Any) -> Any:
        ns = _load_watched_connection()
        captured: dict[str, Any] = {}

        def fake_create(address: Any, to: Any, *args: Any, **kwargs: Any) -> Any:
            captured["timeout"] = to
            return object()

        ns["_original_create_connection"] = fake_create
        guard = _DummyGuard(remaining=10.0)
        ns["_watched_connection"](guard, ("127.0.0.1", 80), timeout)
        return captured["timeout"]

    def test_rejects_bool_timeout(self) -> None:
        for bad in (True, False):
            actual = self._call_with_timeout(bad)
            self.assertGreater(
                actual,
                5.0,
                f"bool timeout={bad!r} should fall back to min(left, 30.0), got {actual!r}",
            )

    def test_rejects_nan_and_inf_timeout(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf")):
            actual = self._call_with_timeout(bad)
            self.assertTrue(
                math.isfinite(actual) and actual > 5.0,
                f"non-finite timeout={bad!r} should fall back to min(left, 30.0), got {actual!r}",
            )

    def test_caps_valid_numeric_timeout(self) -> None:
        self.assertAlmostEqual(self._call_with_timeout(2.5), 2.5, delta=0.5)
        self.assertLessEqual(self._call_with_timeout(60.0), 10.0)


if __name__ == "__main__":
    unittest.main()
