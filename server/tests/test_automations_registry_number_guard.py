import math
import pathlib
import re
import types
import unittest


def _load_fits():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "automations"
        / "registry.py"
    ).read_text(encoding="utf-8")
    match = re.search(
        r"^def _fits\(setting: Setting, value: object\) -> bool:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert match is not None, "_fits not found in automations/registry.py"
    ns = {
        "Setting": object,
        "SECRET": object(),
        "_uuid": lambda v: isinstance(v, str) and len(v) == 36,
    }
    if re.search(r"^import math\b", source, re.MULTILINE):
        ns["math"] = math
    exec(match.group(0), ns)
    return ns["_fits"]


class TestAutomationsRegistryNumberGuard(unittest.TestCase):
    def test_accepts_finite_numbers(self):
        fits = _load_fits()
        setting = types.SimpleNamespace(kind="number", choices=())
        for good in (0, 1, -42, 3.14, -0.5, 1e10):
            with self.subTest(value=good):
                self.assertTrue(fits(setting, good))

    def test_rejects_bool_and_non_numeric(self):
        fits = _load_fits()
        setting = types.SimpleNamespace(kind="number", choices=())
        for bad in (True, False, "1", None, [], {}):
            with self.subTest(value=bad):
                self.assertFalse(fits(setting, bad))

    def test_rejects_non_finite_floats(self):
        fits = _load_fits()
        setting = types.SimpleNamespace(kind="number", choices=())
        for bad in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=bad):
                self.assertFalse(fits(setting, bad))


if __name__ == "__main__":
    unittest.main()
