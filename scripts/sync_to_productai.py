#!/usr/bin/env python3
"""Sync repository skills to ProductAI/skills."""

from __future__ import annotations

import argparse
from pathlib import Path

from common import DEFAULT_PRODUCTAI_SKILLS, SKILLS_ROOT, copy_tree, print_plan


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=Path, default=DEFAULT_PRODUCTAI_SKILLS)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--skill", action="append", dest="skills", help="Sync only one named skill; repeat as needed.")
    args = parser.parse_args()

    if args.skills:
        planned = []
        for name in args.skills:
            planned.extend(copy_tree(SKILLS_ROOT / name, args.target / name, args.apply))
    else:
        planned = copy_tree(SKILLS_ROOT, args.target, args.apply)
    print_plan(f"Sync {SKILLS_ROOT} -> {args.target}", planned, args.apply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
