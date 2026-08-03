#!/usr/bin/env python3
"""Sync ProductAI skills to ProductAI/.workbuddy/skills."""

from __future__ import annotations

import argparse
from pathlib import Path

from common import DEFAULT_PRODUCTAI_SKILLS, DEFAULT_WORKBUDDY_SKILLS, copy_tree, print_plan


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_PRODUCTAI_SKILLS)
    parser.add_argument("--target", type=Path, default=DEFAULT_WORKBUDDY_SKILLS)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--skill", action="append", dest="skills", help="Sync only one named skill; repeat as needed.")
    args = parser.parse_args()

    if args.skills:
        planned = []
        for name in args.skills:
            planned.extend(copy_tree(args.source / name, args.target / name, args.apply))
    else:
        planned = copy_tree(args.source, args.target, args.apply)
    print_plan(f"Sync {args.source} -> {args.target}", planned, args.apply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
