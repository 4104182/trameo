"""Regression guard tests for AMO fetch timeout and PEP 758 strict JSON loads."""

from __future__ import annotations

import pathlib
import re
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]


class StrictJsonAndAddonFetchGuardsTest(unittest.TestCase):
    def test_addon_sign_fetch_uses_abort_signal_timeout(self) -> None:
        src = (REPO / "apps/addon/sign.mjs").read_text(encoding="utf-8")
        self.assertRegex(
            src,
            r"fetch\(url,\s*\{[\s\S]{0,250}signal:\s*AbortSignal\.timeout\(",
            "apps/addon/sign.mjs fetch(url, ...) must pass signal: AbortSignal.timeout(...)",
        )

    def test_untrusted_pep758_json_loads_reject_nonfinite_constants(self) -> None:
        targets = (
            ("server/src/trameo/api/mcp.py", r'json\.loads\(base64\.urlsafe_b64decode\(str\(cursor\)\.encode\(\)\),\s*parse_constant='),
            ("server/src/trameo/api/mcp.py", r"json\.loads\(raw,\s*parse_constant="),
            ("server/src/trameo/plugins/loader.py", r'json\.loads\(archive\.read\("trameo-module\.json"\),\s*parse_constant='),
            ("server/src/trameo/transfer/workspace_archive.py", r"json\.loads\(raw,\s*parse_constant="),
        )
        for rel, pattern in targets:
            src = (REPO / rel).read_text(encoding="utf-8")
            self.assertRegex(src, pattern, f"{rel} missing parse_constant= for {pattern}")


if __name__ == "__main__":
    unittest.main()
