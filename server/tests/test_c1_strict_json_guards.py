"""C1 AST regression guard: strict JSON parsing and serialization in webhook modules."""
from __future__ import annotations

import ast
from pathlib import Path
import unittest


_REPO_ROOT = Path(__file__).resolve().parents[2]
_GUARDED_FILES = (
    "server/src/trameo/api/v1/hooks.py",
    "server/src/trameo/automations/webhook.py",
    "server/src/trameo/core/webhooks.py",
    "server/src/trameo/notifications/webhook_channel.py",
)


def _dotted_name(func: ast.AST) -> str | None:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        parts: list[str] = []
        cur: ast.AST = func
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
            return ".".join(reversed(parts))
    return None


def _scan_file(path: Path, rel: str) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
    findings: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        dotted = _dotted_name(node.func)
        kw = {k.arg: k.value for k in node.keywords if k.arg is not None}
        if dotted in {"json.loads", "json.load"} and "parse_constant" not in kw:
            findings.append(f"{rel}:{node.lineno}: {dotted} missing parse_constant")
        if dotted in {"json.dumps", "json.dump"}:
            val = kw.get("allow_nan")
            if not (isinstance(val, ast.Constant) and val.value is False):
                findings.append(f"{rel}:{node.lineno}: {dotted} missing allow_nan=False")
    return findings


class TestC1WebhookStrictJsonGuards(unittest.TestCase):
    def test_webhook_modules_enforce_strict_json(self) -> None:
        findings: list[str] = []
        for rel in _GUARDED_FILES:
            findings.extend(_scan_file(_REPO_ROOT / rel, rel))
        self.assertEqual(findings, [], f"C1 strict JSON violations: {findings}")


if __name__ == "__main__":
    unittest.main()
