"""AST-based safeguards for generated and user-edited integration code."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field


@dataclass
class SecurityScanResult:
    passed: bool
    violations: list[str] = field(default_factory=list)


BLOCKED_CALLS = {"eval", "exec", "popen", "system"}
BLOCKED_METHODS = {"delete", "put", "patch"}
SECRET_PATTERNS = (
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}"),
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*['\"][^'\"]+['\"]"),
)


def static_security_scan(source: str) -> SecurityScanResult:
    """Return exact, user-facing reasons for every detected policy violation."""

    violations: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return SecurityScanResult(False, [f"Syntax error at line {exc.lineno}: {exc.msg}"])

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ""
            if name in BLOCKED_CALLS:
                violations.append(f"Blocked call '{name}()' at line {node.lineno}.")
            if name == "request" and node.args and isinstance(node.args[0], ast.Constant):
                method = str(node.args[0].value).lower()
                if method in BLOCKED_METHODS:
                    violations.append(f"Blocked non-GET HTTP method '{method.upper()}' at line {node.lineno}.")
            if isinstance(node.func, ast.Attribute) and node.func.attr.lower() in BLOCKED_METHODS:
                violations.append(f"Blocked non-GET HTTP method '{node.func.attr.upper()}' at line {node.lineno}.")

    for pattern in SECRET_PATTERNS:
        for match in pattern.finditer(source):
            line = source.count("\n", 0, match.start()) + 1
            violations.append(f"Hardcoded token or secret detected at line {line}.")

    deduped = list(dict.fromkeys(violations))
    return SecurityScanResult(not deduped, deduped)

