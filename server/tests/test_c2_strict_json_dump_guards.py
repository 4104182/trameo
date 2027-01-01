"""C2 regression guard: all json.dump/json.dumps calls in server/src/trameo enforce allow_nan=False."""
from __future__ import annotations

import ast
from pathlib import Path
import re
import unittest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC_ROOT = _REPO_ROOT / "server" / "src" / "trameo"
_CALL_RE = re.compile(r"\bjson\.dumps?\s*\(")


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


def _find_matching_paren(text: str, open_idx: int) -> int:
    depth = 0
    in_str: str | None = None
    i = open_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if in_str is not None:
            if ch == "\\":
                i += 2
                continue
            if text.startswith(in_str, i):
                i += len(in_str)
                in_str = None
                continue
            i += 1
            continue
        if text.startswith(('"""', "'''"), i):
            in_str = text[i : i + 3]
            i += 3
            continue
        if ch in ('"', "'"):
            in_str = ch
            i += 1
            continue
        if ch == "#":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _scan_file(path: Path, rel: str) -> list[str]:
    text = path.read_text(encoding="utf-8")
    findings: list[str] = []
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError:
        # Python 3.15 syntax (e.g. PEP 758 unparenthesized except) when scanned under older Python.
        for m in _CALL_RE.finditer(text):
            open_idx = m.end() - 1
            close_idx = _find_matching_paren(text, open_idx)
            if close_idx == -1:
                continue
            args = text[open_idx + 1 : close_idx]
            if not re.search(r"\ballow_nan\s*=\s*False\b", args):
                lineno = text.count("\n", 0, m.start()) + 1
                findings.append(f"{rel}:{lineno}: json.dump(s) missing allow_nan=False")
        return findings

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        dotted = _dotted_name(node.func)
        if dotted not in {"json.dumps", "json.dump"}:
            continue
        kw = {k.arg: k.value for k in node.keywords if k.arg is not None}
        val = kw.get("allow_nan")
        if not (isinstance(val, ast.Constant) and val.value is False):
            findings.append(f"{rel}:{node.lineno}: {dotted} missing allow_nan=False")
    return findings


class TestC2StrictJsonDumpGuards(unittest.TestCase):
    def test_server_src_enforces_allow_nan_false(self) -> None:
        findings: list[str] = []
        for path in sorted(_SRC_ROOT.rglob("*.py")):
            rel = path.relative_to(_REPO_ROOT).as_posix()
            findings.extend(_scan_file(path, rel))
        self.assertEqual(findings, [], f"C2 strict JSON dump violations:\n" + "\n".join(findings))


if __name__ == "__main__":
    unittest.main()
