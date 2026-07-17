#!/usr/bin/env python3
"""Compare standalone skills with ProductAI, WorkBuddy, and Codex mirrors."""

from __future__ import annotations

import argparse
from pathlib import Path

from common import (
    DEFAULT_CODEX_SKILLS,
    DEFAULT_PRODUCTAI_SKILLS,
    DEFAULT_WORKBUDDY_SKILLS,
    SKILLS_ROOT,
    compare_roots,
)


def print_diff(label: str, root: Path) -> None:
    print(f"\n{label}: {root}")
    if not root.exists():
        print("  missing")
        return
    diff = compare_roots(SKILLS_ROOT, root)
    has_diff = False
    for key, values in diff.items():
        if values:
            has_diff = True
            print(f"  {key}: {len(values)}")
            for value in values[:20]:
                print(f"    {value}")
            if len(values) > 20:
                print(f"    ... {len(values) - 20} more")
    if not has_diff:
        print("  aligned")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--productai-skills", type=Path, default=DEFAULT_PRODUCTAI_SKILLS)
    parser.add_argument("--workbuddy-skills", type=Path, default=DEFAULT_WORKBUDDY_SKILLS)
    parser.add_argument("--codex-skills", type=Path, default=DEFAULT_CODEX_SKILLS)
    args = parser.parse_args()

    print(f"Source: {SKILLS_ROOT}")
    print_diff("ProductAI", args.productai_skills)
    print_diff("WorkBuddy", args.workbuddy_skills)
    print_diff("Codex", args.codex_skills)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

