"""Permanent AST static security guards from C1 audit."""
import ast
import pathlib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
IGNORED_DIRS = {".git", "__pycache__", ".venv", "venv", "archive", "tests", "node_modules"}

HARDENED_JSON_FILES = (
    "server/src/trameo/ai/mcp_client.py",
    "server/src/trameo/ai/providers/base.py",
    "server/src/trameo/plugins/package.py",
    "server/src/trameo/plugins/service.py",
    "server/src/trameo/api/v1/hooks.py",
)


def _iter_parseable_active_py_files():
    for path in sorted(REPO_ROOT.rglob("*.py")):
        rel = path.relative_to(REPO_ROOT)
        if any(part in IGNORED_DIRS for part in rel.parts) or rel.name.startswith("test_"):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(rel))
        except SyntaxError:
            # Skip Python 3.14 PEP 758 syntax when running under Python 3.13
            continue
        yield rel, tree


def _dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def _has_kw(call, name):
    return any(kw.arg == name for kw in call.keywords)


def _kw_is_true(call, name):
    return any(
        kw.arg == name and isinstance(kw.value, ast.Constant) and kw.value.value is True
        for kw in call.keywords
    )


class TestC1StaticSecurityGuards(unittest.TestCase):
    def test_hardened_files_require_json_parse_constant(self):
        violations = []
        for rel in HARDENED_JSON_FILES:
            path = REPO_ROOT / rel
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _dotted_name(node.func)
                if name in {"json.loads", "json.load"} and not _has_kw(node, "parse_constant"):
                    violations.append(f"{rel}:{node.lineno} {name}")
        self.assertEqual(violations, [], f"missing parse_constant: {violations}")

    def test_no_unbounded_subprocess_http_or_unsafe_calls(self):
        subp_missing = []
        http_missing = []
        unsafe_hits = []
        for rel, tree in _iter_parseable_active_py_files():
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _dotted_name(node.func)
                if name in {"subprocess.run", "subprocess.check_output", "subprocess.check_call"}:
                    if not _has_kw(node, "timeout"):
                        subp_missing.append(f"{rel}:{node.lineno} {name}")
                if name in {"urllib.request.urlopen", "urlopen"} or (
                    name.startswith("requests.")
                    and name.split(".")[-1] in {"get", "post", "put", "delete", "patch", "head", "request"}
                ):
                    if not _has_kw(node, "timeout"):
                        http_missing.append(f"{rel}:{node.lineno} {name}")
                if name in {"eval", "exec", "pickle.load", "pickle.loads", "os.system"}:
                    unsafe_hits.append(f"{rel}:{node.lineno} {name}")
                elif name == "yaml.load":
                    loader_kw = next((kw for kw in node.keywords if kw.arg == "Loader"), None)
                    loader_name = _dotted_name(loader_kw.value) if loader_kw else ""
                    if "SafeLoader" not in loader_name:
                        unsafe_hits.append(f"{rel}:{node.lineno} {name}")
                elif name.startswith("subprocess.") and _kw_is_true(node, "shell"):
                    unsafe_hits.append(f"{rel}:{node.lineno} {name}(shell=True)")

        self.assertEqual(subp_missing, [], f"subprocess without timeout=: {subp_missing}")
        self.assertEqual(http_missing, [], f"HTTP without timeout=: {http_missing}")
        self.assertEqual(unsafe_hits, [], f"unsafe calls: {unsafe_hits}")


    def test_all_parseable_active_files_require_json_parse_constant(self):
        violations = []
        for rel, tree in _iter_parseable_active_py_files():
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = _dotted_name(node.func)
                if name in {"json.loads", "json.load"} and not _has_kw(node, "parse_constant"):
                    violations.append(f"{rel}:{node.lineno} {name}")
        self.assertEqual(violations, [], f"missing parse_constant: {violations}")

if __name__ == "__main__":
    unittest.main()
