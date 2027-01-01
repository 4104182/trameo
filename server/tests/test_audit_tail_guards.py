"""Regression guards for remaining strict json.loads and e2e/screenshot fetch timeouts."""

from __future__ import annotations

import pathlib
import re
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
JSON_LOAD_CALL = re.compile(r"\bjson\.loads?\((?:[^()\n]|\([^()\n]*\))*\)")


class AuditTailGuardsTest(unittest.TestCase):
    def test_all_server_json_loads_require_parse_constant(self) -> None:
        violations: list[str] = []
        for path in sorted((REPO / "server/src/trameo").rglob("*.py")):
            rel = path.relative_to(REPO)
            text = path.read_text(encoding="utf-8")
            for lineno, line in enumerate(text.splitlines(), 1):
                if re.search(r"\bjson\.loads?\(", line):
                    if "parse_constant=" not in line:
                        violations.append(f"{rel}:{lineno}: {line.strip()}")
        self.assertEqual(violations, [], f"json.load(s) without parse_constant=: {violations}")

    def test_e2e_and_screenshot_fetch_calls_have_timeout_or_abort_signal(self) -> None:
        targets = (
            ("scripts/docs-screenshots/shoot.mjs", r"route\.fetch\(\{\s*timeout:\s*\d"),
            ("scripts/e2e/browser-add-on.mjs", r'fetch\("/api/v1/auth/login",[\s\S]{0,220}AbortSignal\.timeout\('),
            ("scripts/e2e/reading-list.mjs", r'fetch\("/api/v1/workspaces",\s*\{\s*signal:\s*AbortSignal\.timeout\('),
            ("scripts/e2e/reading-list.mjs", r'fetch\(`/api/v1/search\?q=paragraph&workspace_id=\$\{me\[0\]\.id\}`,\s*\{\s*signal:\s*AbortSignal\.timeout\('),
            ("scripts/e2e/unsent-changes.mjs", r'fetch\(`\$\{BASE\}/api/v1/auth/logout`,\s*\{[\s\S]{0,180}AbortSignal\.timeout\('),
            ("scripts/e2e/webdriver.mjs", r'fetch\(`http://127\.0\.0\.1:\$\{port\}\$\{path\}`,\s*\{[\s\S]{0,180}AbortSignal\.timeout\('),
        )
        for rel, pattern in targets:
            src = (REPO / rel).read_text(encoding="utf-8")
            self.assertRegex(src, pattern, f"{rel} missing timeout/AbortSignal for {pattern}")

        shoot_src = (REPO / "scripts/docs-screenshots/shoot.mjs").read_text(encoding="utf-8")
        self.assertEqual(
            len(re.findall(r"route\.fetch\(\{\s*timeout:\s*\d", shoot_src)),
            2,
            "Both route.fetch calls in scripts/docs-screenshots/shoot.mjs must specify timeout",
        )


if __name__ == "__main__":
    unittest.main()
