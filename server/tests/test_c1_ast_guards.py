"""C1 AST regression and permanent guard tests for active non-test Python files."""

from __future__ import annotations

import ast
import json
import pathlib
import subprocess
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
REQUEST_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "request"}
PATCHED_JSON_FILES = (
    "server/src/trameo/ai/mcp_client.py",
    "server/src/trameo/api/v1/hooks.py",
    "server/src/trameo/automations/webhook.py",
    "server/src/trameo/core/webhooks.py",
    "server/src/trameo/plugins/package.py",
)


def _active_python_files() -> list[str]:
    out = subprocess.check_output(
        ["git", "ls-files", "*.py"],
        cwd=REPO_ROOT,
        text=True,
        timeout=15,
    )
    return [
        f
        for f in out.splitlines()
        if not f.startswith("tests/")
        and "/tests/" not in f
        and not pathlib.Path(f).name.startswith("test_")
    ]


def _parse_tree(rel: str) -> ast.Module | None:
    try:
        return ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8", errors="replace"), filename=rel)
    except SyntaxError:
        # Skip files using Python syntax newer than the running interpreter (e.g. PEP 758).
        return None


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def _has_keyword(call: ast.Call, name: str) -> bool:
    return any(kw.arg == name for kw in call.keywords)


def _keyword_value(call: ast.Call, name: str) -> ast.AST | None:
    for kw in call.keywords:
        if kw.arg == name:
            return kw.value
    return None


class C1AstGuardTests(unittest.TestCase):
    def test_patched_json_files_require_parse_constant(self) -> None:
        violations: list[str] = []
        for rel in PATCHED_JSON_FILES:
            tree = _parse_tree(rel)
            self.assertIsNotNone(tree, f"Expected {rel} to parse cleanly")
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _dotted_name(node.func)
                if name in ("json.loads", "json.load") and not _has_keyword(node, "parse_constant"):
                    violations.append(f"{rel}:{node.lineno} {name}")
        self.assertEqual(violations, [], f"json.load/loads without parse_constant: {violations}")

    def test_no_subprocess_calls_without_timeout(self) -> None:
        violations: list[str] = []
        for rel in _active_python_files():
            tree = _parse_tree(rel)
            if tree is None:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _dotted_name(node.func)
                if name in (
                    "subprocess.run",
                    "subprocess.check_output",
                    "subprocess.check_call",
                ) and not _has_keyword(node, "timeout"):
                    violations.append(f"{rel}:{node.lineno} {name}")
        self.assertEqual(violations, [], f"subprocess calls without timeout=: {violations}")

    def test_no_http_calls_without_timeout(self) -> None:
        violations: list[str] = []
        for rel in _active_python_files():
            tree = _parse_tree(rel)
            if tree is None:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _dotted_name(node.func)
                is_urlopen = name in ("urlopen", "urllib.request.urlopen")
                is_requests = name.startswith("requests.") and name.split(".")[-1] in REQUEST_METHODS
                if (is_urlopen or is_requests) and not _has_keyword(node, "timeout"):
                    violations.append(f"{rel}:{node.lineno} {name}")
        self.assertEqual(violations, [], f"HTTP calls without timeout=: {violations}")

    def test_no_dangerous_constructs(self) -> None:
        violations: list[str] = []
        for rel in _active_python_files():
            tree = _parse_tree(rel)
            if tree is None:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _dotted_name(node.func)
                if name in ("eval", "exec", "pickle.load", "pickle.loads", "os.system"):
                    violations.append(f"{rel}:{node.lineno} {name}")
                if name == "yaml.load":
                    loader = _keyword_value(node, "Loader")
                    if loader is None or _dotted_name(loader) not in (
                        "yaml.SafeLoader",
                        "SafeLoader",
                        "yaml.CSafeLoader",
                        "CSafeLoader",
                    ):
                        violations.append(f"{rel}:{node.lineno} yaml.load(unsafe)")
                if name.startswith("subprocess.") or name == "Popen":
                    shell_kw = _keyword_value(node, "shell")
                    if isinstance(shell_kw, ast.Constant) and shell_kw.value is True:
                        violations.append(f"{rel}:{node.lineno} {name}(shell=True)")
        self.assertEqual(violations, [], f"Dangerous constructs found: {violations}")

    def test_reject_json_constant_behavior(self) -> None:
        def _reject(value: str) -> object:
            raise ValueError(f"non-finite JSON constant: {value}")

        for bad in ("NaN", "Infinity", "-Infinity"):
            with self.assertRaises(ValueError):
                json.loads(f'{{"x": {bad}}}', parse_constant=_reject)
        self.assertEqual(json.loads('{"x": 1.0}', parse_constant=_reject), {"x": 1.0})


if __name__ == "__main__":
    unittest.main()
