#!/usr/bin/env python3
"""Recompute activity scores and move tiered pages between hot/warm/cold."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rebuild_index import build_catalog
from wiki_common import (
    TIERED_TYPES,
    activity_score,
    ensure_structure,
    iter_pages,
    load_access,
    read_page,
    render_page,
    resolve_page_path,
    tier_for_score,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    access = load_access(root)
    changes = 0
    for old_path in list(iter_pages(root)):
        meta, body = read_page(old_path)
        if meta.get("entity_type") not in TIERED_TYPES:
            continue
        usage = access.get(str(meta.get("wiki_id")), {})
        if not isinstance(usage, dict):
            usage = {}
        old_score = meta.get("activity_score")
        score = activity_score(
            meta.get("updated_at"),
            meta.get("status"),
            meta.get("priority"),
            meta.get("iteration_id"),
            int(usage.get("count", 0)),
            usage.get("last_accessed_at"),
        )
        tier = tier_for_score(score)
        meta["activity_score"] = score
        meta["activity_tier"] = tier
        new_path = resolve_page_path(root, meta, old_path)
        if old_path != new_path or score != old_score:
            changes += 1
        print(f"{meta.get('wiki_id')}: {old_path.relative_to(root)} -> {new_path.relative_to(root)} score={score}")
        if args.dry_run:
            continue
        new_path.parent.mkdir(parents=True, exist_ok=True)
        new_path.write_text(render_page(meta, body), encoding="utf-8")
        if old_path != new_path and old_path.exists():
            old_path.unlink()

    if not args.dry_run:
        catalog = build_catalog(root)
        (root / "indexes" / "catalog.json").write_text(
            json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"processed_changes={changes} dry_run={args.dry_run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
