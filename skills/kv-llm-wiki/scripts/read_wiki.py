#!/usr/bin/env python3
"""Read a Wiki page by stable wiki_id or path and record real usage."""

from __future__ import annotations

import argparse
from pathlib import Path

from wiki_common import ensure_structure, find_page_by_id, load_access, now_iso, read_page, save_access


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--id")
    target.add_argument("--path")
    parser.add_argument("--no-record", action="store_true")
    args = parser.parse_args()

    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    path = find_page_by_id(root, args.id) if args.id else Path(args.path).resolve()
    if not path or not path.exists():
        raise SystemExit("Wiki page not found")
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise SystemExit("Refusing to read a path outside --wiki-root") from exc
    meta, _ = read_page(path)
    wiki_id = str(meta.get("wiki_id") or "")
    if not args.no_record and wiki_id:
        access = load_access(root)
        current = access.get(wiki_id, {}) if isinstance(access.get(wiki_id), dict) else {}
        access[wiki_id] = {
            "count": int(current.get("count", 0)) + 1,
            "last_accessed_at": now_iso(),
        }
        save_access(root, access)
    print(path.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
