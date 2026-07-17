#!/usr/bin/env python3
"""Scan repository content for obvious material that should not be published."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from common import REPO_ROOT, is_ignored


PATTERNS = {
    "secret assignment": re.compile(
        r"(?i)\b(token|secret|password|passwd|cookie|authorization|bearer|private[_ -]?key|api[_ -]?key)\b"
        r"\s*[:=]\s*['\"]?[A-Za-z0-9_./+=:-]{12,}"
    ),
    "authorization header": re.compile(r"(?i)\bauthorization\s*:\s*(bearer|basic)\s+[A-Za-z0-9_./+=:-]{12,}"),
    "possible phone": re.compile(r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)"),
    "possible email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "possible imei": re.compile(r"(?<!\d)\d{15}(?!\d)"),
    "possible mac": re.compile(r"\b[0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5}\b"),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}

TEXT_SUFFIXES = {
    ".md",
    ".txt",
    ".py",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".csv",
    ".tsv",
    ".html",
    ".css",
    ".js",
}


def should_scan(path: Path) -> bool:
    rel = path.relative_to(REPO_ROOT)
    if is_ignored(rel):
        return False
    if any(part == ".git" for part in rel.parts):
        return False
    return path.suffix.lower() in TEXT_SUFFIXES


def main() -> int:
    findings: list[str] = []
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file() or not should_scan(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(REPO_ROOT)
        for line_no, line in enumerate(text.splitlines(), start=1):
            for label, pattern in PATTERNS.items():
                if pattern.search(line):
                    snippet = line.strip()
                    if len(snippet) > 160:
                        snippet = snippet[:157] + "..."
                    findings.append(f"{rel}:{line_no}: {label}: {snippet}")

    if findings:
        print("Potential publication safety findings:")
        for item in findings:
            print(f"- {item}")
        return 1

    print("No obvious publication safety findings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
