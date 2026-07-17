#!/usr/bin/env python3
"""Search the local Markdown Wiki by weighted keywords."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from wiki_common import ensure_structure, iter_pages, read_page


def terms(query: str) -> list[str]:
    values = [query.strip()]
    values.extend(part for part in re.split(r"[\s,，;；|/]+", query.strip()) if part)
    result: list[str] = []
    for value in values:
        lowered = value.lower()
        if lowered and lowered not in result:
            result.append(lowered)
    return result


def text_of(value: Any) -> str:
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return str(value or "")


def score_page(meta: dict[str, Any], body: str, query_terms: list[str]) -> tuple[int, str]:
    fields = {
        "title": text_of(meta.get("title")).lower(),
        "aliases": text_of(meta.get("aliases")).lower(),
        "tags": text_of(meta.get("tags")).lower(),
        "meta": " ".join(text_of(meta.get(key)) for key in ("status", "owner", "source_id", "iteration_id")).lower(),
        "body": body.lower(),
    }
    score = 0
    matched: list[str] = []
    for index, term in enumerate(query_terms):
        multiplier = 2 if index == 0 else 1
        term_score = (
            fields["title"].count(term) * 40
            + fields["aliases"].count(term) * 30
            + fields["tags"].count(term) * 24
            + fields["meta"].count(term) * 12
            + min(5, fields["body"].count(term)) * 5
        ) * multiplier
        if term_score:
            score += term_score
            matched.append(term)
    return score, ", ".join(matched)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--query", required=True)
    parser.add_argument("--type", dest="entity_type")
    parser.add_argument("--tier", choices=("hot", "warm", "cold"))
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--paths-only", action="store_true")
    args = parser.parse_args()

    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    query_terms = terms(args.query)
    results: list[dict[str, Any]] = []
    for path in iter_pages(root):
        meta, body = read_page(path)
        if args.entity_type and meta.get("entity_type") != args.entity_type:
            continue
        if args.tier and meta.get("activity_tier") != args.tier:
            continue
        score, matched = score_page(meta, body, query_terms)
        if score <= 0:
            continue
        results.append(
            {
                "score": score,
                "wiki_id": meta.get("wiki_id"),
                "title": meta.get("title"),
                "entity_type": meta.get("entity_type"),
                "activity_tier": meta.get("activity_tier"),
                "status": meta.get("status"),
                "updated_at": meta.get("updated_at"),
                "matched": matched,
                "path": str(path),
                "preview": " ".join(body.split())[:220],
            }
        )
    results.sort(key=lambda item: (-int(item["score"]), str(item.get("updated_at") or ""), str(item["wiki_id"])))
    results = results[: max(1, args.limit)]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif args.paths_only:
        for item in results:
            print(item["path"])
    else:
        for index, item in enumerate(results, 1):
            print(
                f"{index}. [{item['score']}] {item['title']} "
                f"({item['wiki_id']}, {item['entity_type']}, {item.get('activity_tier') or '-'})"
            )
            print(f"   path: {item['path']}")
            print(f"   matched: {item['matched']} | status: {item.get('status') or '-'} | updated: {item.get('updated_at') or '-'}")
            print(f"   {item['preview']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
