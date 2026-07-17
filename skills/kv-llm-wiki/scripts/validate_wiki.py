#!/usr/bin/env python3
"""Validate metadata, stable links, tiers, and catalog consistency."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from rebuild_index import build_catalog
from wiki_common import (
    REQUIRED_META,
    STATE_TYPES,
    TIERED_TYPES,
    ensure_structure,
    iter_pages,
    read_page,
    safe_title_stem,
    state_dir_for,
)


LOCAL_MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\n]+)\)")
FENCED_CODE_BLOCK_RE = re.compile(r"```.*?```", re.S)


def strip_fenced_code_blocks(body: str) -> str:
    return FENCED_CODE_BLOCK_RE.sub("", body)


def markdown_local_targets(body: str) -> list[str]:
    targets: list[str] = []
    for raw_target in LOCAL_MARKDOWN_LINK_RE.findall(strip_fenced_code_blocks(body)):
        target = raw_target.strip().strip("<>")
        if not target:
            continue
        parsed = urlparse(target)
        if parsed.scheme in {"http", "https", "mailto", "data", "tel"}:
            continue
        if target.startswith("#"):
            continue
        target = target.split("#", 1)[0].split("?", 1)[0].strip()
        if target:
            targets.append(unquote(target))
    return targets


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    args = parser.parse_args()
    root = Path(args.wiki_root).resolve()
    ensure_structure(root)

    errors: list[str] = []
    warnings: list[str] = []
    ids: dict[str, Path] = {}
    links: list[tuple[Path, str]] = []
    local_links: list[tuple[Path, str]] = []
    for path in iter_pages(root):
        meta, body = read_page(path)
        for key in REQUIRED_META:
            if meta.get(key) in (None, ""):
                errors.append(f"{path}: missing {key}")
        wiki_id = str(meta.get("wiki_id") or "")
        if wiki_id in ids:
            errors.append(f"duplicate wiki_id {wiki_id}: {ids[wiki_id]} and {path}")
        elif wiki_id:
            ids[wiki_id] = path
        if meta.get("entity_type") in TIERED_TYPES:
            tier = str(meta.get("activity_tier") or "")
            if tier not in ("hot", "warm", "cold"):
                errors.append(f"{path}: invalid activity_tier {tier!r}")
            elif tier not in path.relative_to(root).parts:
                errors.append(f"{path}: tier metadata/path mismatch ({tier})")
        if meta.get("entity_type") in STATE_TYPES:
            state_dir = state_dir_for(str(meta.get("entity_type") or ""), meta.get("status"))
            if state_dir not in path.relative_to(root).parts:
                errors.append(f"{path}: state metadata/path mismatch ({state_dir})")
        expected_stem = safe_title_stem(str(meta.get("title") or ""))
        if path.stem != expected_stem and not re.fullmatch(re.escape(expected_stem) + r"-\d+", path.stem):
            errors.append(f"{path}: filename must use title, expected {expected_stem}.md")
        related = meta.get("related_ids", [])
        if isinstance(related, list):
            links.extend((path, str(item)) for item in related if item)
        links.extend((path, match) for match in re.findall(r"\[\[([^\]]+)\]\]", body))
        local_links.extend((path, target) for target in markdown_local_targets(body))

    for path, target in links:
        if target not in ids:
            warnings.append(f"{path}: dangling link [[{target}]]")

    for path, target in local_links:
        candidate = (path.parent / target).resolve() if not Path(target).is_absolute() else Path(target)
        if not candidate.exists():
            errors.append(f"{path}: broken local link {target}")

    expected = build_catalog(root)
    catalog_path = root / "indexes" / "catalog.json"
    if catalog_path.exists():
        try:
            actual = json.loads(catalog_path.read_text(encoding="utf-8"))
            if actual != expected:
                errors.append(f"{catalog_path}: catalog is stale; run rebuild_index.py")
        except json.JSONDecodeError:
            errors.append(f"{catalog_path}: invalid JSON")
    else:
        errors.append(f"{catalog_path}: missing catalog")

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    print(f"pages={len(ids)} warnings={len(warnings)} errors={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
