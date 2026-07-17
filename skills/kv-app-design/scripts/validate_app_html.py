#!/usr/bin/env python3
"""Lightweight checks for KV APP single-file HTML prototypes."""

from __future__ import annotations

import re
import sys
from pathlib import Path


STRUCTURE_HINTS = ("viewport", "device", "phone", "mockup", "view", "screen", "app")
MOBILE_HINTS = ("max-width", "375", "390", "430", "812", "safe-area", "bottom", "top")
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
    "offline",
    "离线",
    "timeout",
    "超时",
    "permission",
    "权限",
)
ACTION_HINTS = ("button", "onclick", "addEventListener", "tap", "click")


def out(level: str, message: str) -> None:
    print(f"[{level}] {message}")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: validate_app_html.py <prototype.html>")
        return 2

    path = Path(sys.argv[1])
    if not path.exists():
        out("FAIL", f"File not found: {path}")
        return 1

    text = path.read_text(encoding="utf-8", errors="replace")
    lower = text.lower()
    failures = 0

    for tag in ("html", "head", "body"):
        if f"<{tag}" not in lower:
            out("FAIL", f"Missing <{tag}> tag")
            failures += 1
    if failures == 0:
        out("OK", "HTML shell tags exist")

    if 'name="viewport"' not in lower:
        out("FAIL", "Missing mobile viewport meta tag")
        failures += 1
    else:
        out("OK", "Mobile viewport exists")

    if not any(h in lower for h in STRUCTURE_HINTS):
        out("FAIL", "Missing APP/device/screen structure hints")
        failures += 1
    else:
        out("OK", "APP structure hints exist")

    if not any(h in lower for h in MOBILE_HINTS):
        out("FAIL", "Missing mobile sizing or safe-area hints")
        failures += 1
    else:
        out("OK", "Mobile sizing hints exist")

    if not any(h in lower for h in STATE_HINTS):
        out("FAIL", "No visible state hints found; include loading, empty, error, offline, timeout, disabled, or permission states")
        failures += 1
    else:
        out("OK", "State coverage hints exist")

    if not any(h in lower for h in ACTION_HINTS):
        out("FAIL", "No obvious interactive action semantics found")
        failures += 1
    else:
        out("OK", "Interaction hints exist")

    button_count = len(re.findall(r"<button\b", lower))
    if button_count and "aria-label" not in lower and "title=" not in lower:
        out("WARN", "Buttons exist but no aria-label/title hints found for compact or icon-only controls")

    if failures:
        print(f"\nResult: failed with {failures} blocking issue(s)")
        return 1

    print("\nResult: passed lightweight KV APP checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
