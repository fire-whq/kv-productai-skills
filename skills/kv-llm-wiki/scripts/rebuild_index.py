#!/usr/bin/env python3
"""Rebuild the machine-readable catalog for the Markdown Wiki."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from wiki_common import ensure_structure, iter_pages, read_page


def build_catalog(root: Path) -> list[dict[str, object]]:
    catalog: list[dict[str, object]] = []
    for path in sorted(iter_pages(root)):
        meta, body = read_page(path)
        if not meta.get("wiki_id"):
            continue
        catalog.append(
            {
                "wiki_id": meta.get("wiki_id"),
                "title": meta.get("title"),
                "entity_type": meta.get("entity_type"),
                "activity_tier": meta.get("activity_tier"),
                "activity_score": meta.get("activity_score"),
                "status": meta.get("status"),
                "tags": meta.get("tags", []),
                "aliases": meta.get("aliases", []),
                "related_ids": meta.get("related_ids", []),
                "source_system": meta.get("source_system"),
                "source_id": meta.get("source_id"),
                "updated_at": meta.get("updated_at"),
                "path": str(path.relative_to(root)),
                "preview": " ".join(body.split())[:240],
            }
        )
    return catalog


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    args = parser.parse_args()
    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    catalog = build_catalog(root)
    output = root / "indexes" / "catalog.json"
    output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{output}: {len(catalog)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
