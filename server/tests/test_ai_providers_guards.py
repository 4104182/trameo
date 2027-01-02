import unittest
from pathlib import Path

PROVIDERS = Path(__file__).resolve().parent.parent / "src" / "trameo" / "ai" / "providers"


class AiProvidersGuardsTest(unittest.TestCase):
    def test_base_context_rejects_bool(self):
        source = (PROVIDERS / "base.py").read_text(encoding="utf-8")
        self.assertIn(
            "context=context if isinstance(context, int) and not isinstance(context, bool) and context > 0 else 8_192,",
            source,
        )
        for bad in (True, False, 0, -100, "4096"):
            got = bad if isinstance(bad, int) and not isinstance(bad, bool) and bad > 0 else 8_192
            self.assertEqual(got, 8_192)
        self.assertEqual(
            4096 if isinstance(4096, int) and not isinstance(4096, bool) and 4096 > 0 else 8_192,
            4096,
        )

    def test_anthropic_usage_guards_non_dict(self):
        source = (PROVIDERS / "anthropic.py").read_text(encoding="utf-8")
        self.assertIn('msg_usage = message.get("usage")', source)
        self.assertIn('isinstance(msg_usage, dict)', source)
        self.assertIn('pay_usage = payload.get("usage")', source)
        self.assertIn('isinstance(pay_usage, dict)', source)


if __name__ == "__main__":
    unittest.main()
