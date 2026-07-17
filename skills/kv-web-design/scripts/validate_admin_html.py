#!/usr/bin/env python3
"""Lightweight checks for KV Web Design single-file HTML prototypes."""

from __future__ import annotations

import re
import sys
from pathlib import Path


REQUIRED_TAGS = ("html", "head", "body")
SEMANTIC_HINTS = ("main", "section", "header", "table", "form", "dialog")
STATE_HINTS = (
    "loading",
    "加载",
    "empty",
    "空",
    "error",
    "错误",
    "失败",
    "disabled",
    "禁用",
    "permission",
    "权限",
)


def fail(message: str) -> None:
    print(f"[FAIL] {message}")


def warn(message: str) -> None:
    print(f"[WARN] {message}")


def ok(message: str) -> None:
    print(f"[OK] {message}")


def count_hex_colors(text: str) -> int:
    return len(re.findall(r"#[0-9a-fA-F]{3,8}\b", text))


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: validate_admin_html.py <prototype.html>")
        return 2

    path = Path(sys.argv[1])
    if not path.exists():
        fail(f"File not found: {path}")
        return 1

    text = path.read_text(encoding="utf-8", errors="replace")
    lower = text.lower()
    failures = 0

    for tag in REQUIRED_TAGS:
        if f"<{tag}" not in lower:
            fail(f"Missing <{tag}> tag")
            failures += 1
    if failures == 0:
        ok("HTML shell tags exist")

    if not any(f"<{tag}" in lower for tag in SEMANTIC_HINTS):
        fail("Missing semantic page structure hints such as main, section, table, form, or dialog")
        failures += 1
    else:
        ok("Semantic structure hints exist")

    if not any(hint.lower() in lower for hint in STATE_HINTS):
        fail("No visible state hints found; include loading, empty, error, disabled, or permission states")
        failures += 1
    else:
        ok("State coverage hints exist")

    if "button" not in lower:
        fail("No button semantics found")
        failures += 1
    else:
        ok("Button semantics exist")

    if "aria-label" not in lower and "title=" not in lower:
        warn("No aria-label/title hints found for icon-only or compact controls")

    hex_count = count_hex_colors(text)
    if hex_count > 40 and ":root" not in lower:
        warn(f"Found {hex_count} hex colors without an obvious :root token block")
    else:
        ok("Color usage looks token-friendly")

    primary_matches = re.findall(r"(primary|btn primary|type=[\"']primary[\"'])", lower)
    if len(primary_matches) > 12:
        warn("Many primary action markers found; verify each operation area has only one primary action")

    if failures:
        print(f"\nResult: failed with {failures} blocking issue(s)")
        return 1

    print("\nResult: passed lightweight KV Web Design checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
