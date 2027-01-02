from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterable


def _load_find_price():
    src_path = Path(__file__).resolve().parents[1] / "src" / "trameo" / "ai" / "prices.py"
    source = src_path.read_text(encoding="utf-8")
    start = source.index("def find_price(")
    end = source.index("\ndef ", start + 1)
    fn_src = source[start:end]
    ns: dict[str, Any] = {
        "Iterable": Iterable,
        "Price": object,
    }
    exec(fn_src, ns)
    return ns["find_price"]


class TestFindPriceAsciiDigit(unittest.TestCase):
    def setUp(self) -> None:
        self.find_price = _load_find_price()
        self.base = SimpleNamespace(provider="openai", model="gpt-4o")
        self.prices = [self.base]

    def test_matches_exact_and_ascii_numbered_versions(self) -> None:
        self.assertIs(self.find_price(self.prices, "openai", "gpt-4o"), self.base)
        self.assertIs(self.find_price(self.prices, "openai", "gpt-4o-2024-08-06"), self.base)
        self.assertIs(self.find_price(self.prices, "openai", "gpt-4o:1"), self.base)
        self.assertIsNone(self.find_price(self.prices, "openai", "gpt-4o-mini"))

    def test_rejects_non_ascii_unicode_digits(self) -> None:
        for model in ("gpt-4o-\u00b2", "gpt-4o-\u0661", "gpt-4o.\u0967"):
            with self.subTest(model=model):
                self.assertIsNone(self.find_price(self.prices, "openai", model))


if __name__ == "__main__":
    unittest.main()
