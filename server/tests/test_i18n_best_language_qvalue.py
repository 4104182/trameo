import math
import pathlib
import re
import unittest

LANGUAGES = ("en", "fr")


def _load_best_language():
    source = (
        pathlib.Path(__file__).resolve().parents[1]
        / "src"
        / "trameo"
        / "core"
        / "i18n.py"
    ).read_text(encoding="utf-8")
    m_lang = re.search(
        r"^def language_of\(locale: str \| None\) -> str \| None:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    m_best = re.search(
        r"^def best_language\(accept_language: str \| None\) -> str \| None:\n(?:    .*\n|\n)*",
        source,
        re.MULTILINE,
    )
    assert m_lang is not None and m_best is not None, "functions not found in core/i18n.py"
    ns = {"LANGUAGES": LANGUAGES}
    if re.search(r"^import math\b", source, re.MULTILINE):
        ns["math"] = math
    exec(m_lang.group(0) + "\n" + m_best.group(0), ns)
    return ns["best_language"]


class TestI18nBestLanguageQValue(unittest.TestCase):
    def test_valid_qvalues(self):
        best = _load_best_language()
        self.assertEqual(best("fr;q=0.5, en;q=0.9"), "en")
        self.assertEqual(best("fr-CH, en;q=0.8"), "fr")
        self.assertIsNone(best("fr;q=0, en;q=0.0"))

    def test_rejects_non_finite_and_out_of_range_qvalues(self):
        best = _load_best_language()
        self.assertEqual(best("fr;q=inf, en;q=1.0"), "en")
        self.assertEqual(best("fr;q=2.0, en;q=1.0"), "en")
        self.assertIsNone(best("fr;q=inf"))
        self.assertIsNone(best("fr;q=nan"))
        self.assertIsNone(best("fr;q=-inf"))
        self.assertIsNone(best("fr;q=1.5"))


if __name__ == "__main__":
    unittest.main()
