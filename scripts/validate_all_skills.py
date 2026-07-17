#!/usr/bin/env python3
"""Validate basic structure for all skills in this repository."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from common import SKILLS_ROOT, is_ignored


NAME_RE = re.compile(r"^[a-z0-9-]{1,63}$")


def parse_frontmatter(path: Path) -> tuple[dict[str, str], list[str]]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    if not text.startswith("---\n"):
        return {}, ["missing opening frontmatter marker"]
    try:
        _, yaml_text, _ = text.split("---", 2)
    except ValueError:
        return {}, ["missing closing frontmatter marker"]

    values: dict[str, str] = {}
    for raw in yaml_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if ":" not in line:
            errors.append(f"invalid frontmatter line: {line}")
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip().strip('"')
    return values, errors


def main() -> int:
    errors: list[str] = []
    if not SKILLS_ROOT.exists():
        print(f"Missing skills root: {SKILLS_ROOT}")
        return 1

    skill_dirs = [p for p in sorted(SKILLS_ROOT.iterdir()) if p.is_dir() and not is_ignored(p.relative_to(SKILLS_ROOT))]
    if not skill_dirs:
        errors.append("no skill directories found")

    for skill_dir in skill_dirs:
        name = skill_dir.name
        skill_md = skill_dir / "SKILL.md"
        if not NAME_RE.match(name):
            errors.append(f"{name}: invalid folder name")
        if not skill_md.exists():
            errors.append(f"{name}: missing SKILL.md")
            continue

        values, frontmatter_errors = parse_frontmatter(skill_md)
        for err in frontmatter_errors:
            errors.append(f"{name}: {err}")
        if values.get("name") != name:
            errors.append(f"{name}: frontmatter name does not match folder name")
        if not values.get("description"):
            errors.append(f"{name}: missing description")
        if not (skill_dir / "agents" / "openai.yaml").exists():
            errors.append(f"{name}: missing agents/openai.yaml")

    if errors:
        print("Skill validation failed:")
        for err in errors:
            print(f"- {err}")
        return 1

    print(f"Validated {len(skill_dirs)} skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

