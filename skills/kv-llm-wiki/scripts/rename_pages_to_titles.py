#!/usr/bin/env python3
"""Rename Wiki Markdown files from wiki_id names to readable page titles."""

from __future__ import annotations

import argparse
import uuid
from collections import defaultdict
from pathlib import Path

from rebuild_index import build_catalog
from wiki_common import ensure_structure, iter_pages, page_dir, read_page, safe_title_stem
import json


def build_plan(root: Path) -> list[tuple[Path, Path]]:
    grouped: dict[tuple[Path, str], list[tuple[Path, dict[str, object]]]] = defaultdict(list)
    for old_path in iter_pages(root):
        meta, _ = read_page(old_path)
        if not meta.get("wiki_id") or not meta.get("title") or not meta.get("entity_type"):
            continue
        entity_type = str(meta["entity_type"])
        tier = str(meta.get("activity_tier") or "cold")
        directory = page_dir(root, entity_type, tier)
        stem = safe_title_stem(str(meta["title"]))
        grouped[(directory, stem.casefold())].append((old_path, meta))

    plan: list[tuple[Path, Path]] = []
    for (directory, _), pages in grouped.items():
        pages.sort(key=lambda item: str(item[1].get("wiki_id") or ""))
        base_stem = safe_title_stem(str(pages[0][1]["title"]))
        for index, (old_path, _) in enumerate(pages, 1):
            suffix = "" if index == 1 else f"-{index}"
            target = directory / f"{base_stem}{suffix}.md"
            plan.append((old_path, target))
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    plan = build_plan(root)
    changed = [(old, new) for old, new in plan if old != new]

    for old, new in changed:
        print(f"{old.relative_to(root)} -> {new.relative_to(root)}")
    if args.dry_run:
        print(f"renames={len(changed)} dry_run=True")
        return 0

    temporary_moves: list[tuple[Path, Path]] = []
    for old, new in changed:
        temporary = old.with_name(f".rename-{uuid.uuid4().hex}.tmp")
        old.rename(temporary)
        temporary_moves.append((temporary, new))
    for temporary, new in temporary_moves:
        new.parent.mkdir(parents=True, exist_ok=True)
        temporary.rename(new)

    catalog = build_catalog(root)
    (root / "indexes" / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"renames={len(changed)} dry_run=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
