from __future__ import annotations

import pathlib
import sys
import types
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

SCHEDULES_PATH = (
    pathlib.Path(__file__).resolve().parent.parent / "src" / "trameo" / "automations" / "schedules.py"
)


def _load_schedules_module() -> types.ModuleType:
    source = SCHEDULES_PATH.read_text(encoding="utf-8")
    # Compatibility shim for Python <3.14 running files with PEP 758 except syntax.
    source = source.replace(
        "except ZoneInfoNotFoundError, ValueError, OSError:",
        "except (ZoneInfoNotFoundError, ValueError, OSError):",
    )
    stub = types.ModuleType("croniter")

    class CroniterError(Exception):
        pass

    class _FakeCroniter:
        @staticmethod
        def is_valid(_expr: str) -> bool:
            return False

        def __init__(self, _expr: str, _dt: datetime) -> None:
            raise CroniterError("unused")

    stub.CroniterError = CroniterError
    stub.croniter = _FakeCroniter
    prev = sys.modules.get("croniter")
    sys.modules["croniter"] = stub
    try:
        mod = types.ModuleType("trameo_schedules_under_test")
        exec(compile(source, str(SCHEDULES_PATH), "exec"), mod.__dict__)
        return mod
    finally:
        if prev is None:
            sys.modules.pop("croniter", None)
        else:
            sys.modules["croniter"] = prev


class TestSchedulesNumberGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_schedules_module()
        cls.utc = ZoneInfo("UTC")
        cls.now = datetime(2026, 5, 10, 12, 0, tzinfo=timezone.utc)

    def test_monthly_day_rejects_bool_and_nonfinite_floats(self) -> None:
        for bad_day in (True, float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad_day=bad_day):
                with self.assertRaises(self.mod.ScheduleError):
                    self.mod.latest_occurrence({"every": "month", "day": bad_day}, self.now, self.utc)

        ok = self.mod.latest_occurrence({"every": "month", "day": 5}, self.now, self.utc)
        self.assertEqual(ok.day, 5)

    def test_date_moment_ignores_bool_and_nonfinite_days(self) -> None:
        base = self.mod.date_moment("2026-05-10", {"when": "after", "days": 0}, self.utc)
        self.assertIsNotNone(base)
        for bad_days in (True, float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad_days=bad_days):
                got = self.mod.date_moment("2026-05-10", {"when": "after", "days": bad_days}, self.utc)
                self.assertEqual(got, base)

        shifted = self.mod.date_moment("2026-05-10", {"when": "after", "days": 3}, self.utc)
        self.assertEqual(shifted.day, 13)


if __name__ == "__main__":
    unittest.main()
