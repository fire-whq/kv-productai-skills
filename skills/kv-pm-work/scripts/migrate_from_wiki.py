#!/usr/bin/env python3
"""Migrate legacy Markdown work records from the LLM Wiki into SQLite."""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Any

from product_work_common import (
    WORK_ENTITY_TYPES,
    add_event,
    add_relation,
    compact,
    connect,
    date_only,
    init_storage,
    infer_next_step,
    meaningful_body,
    normalize,
    now_iso,
    parse_page,
    record_id,
    risk_summary,
    root_path,
    safe_slug,
    upsert_customer,
    write_json,
)


SOURCE_DIRS = (
    "work-todos",
    "version-tracking",
    "issues-and-requests",
    "request-pool",
    "customer-customizations",
)


def iter_source_pages(wiki_root: Path) -> list[Path]:
    pages: list[Path] = []
    for dirname in SOURCE_DIRS:
        base = wiki_root / dirname
        if not base.exists():
            continue
        pages.extend(path for path in base.rglob("*.md") if path.name != "_index.md")
    return sorted(pages)


def related_ids(meta: dict[str, Any], body: str) -> list[str]:
    values: list[str] = []
    raw = meta.get("related_ids", [])
    if isinstance(raw, list):
        values.extend(str(item).strip() for item in raw if str(item).strip())
    values.extend(match.strip() for match in re.findall(r"`([^`]+)`", body) if "-" in match)
    seen: dict[str, None] = {}
    for value in values:
        seen.setdefault(value, None)
    return list(seen)


def source_issue_ids(meta: dict[str, Any], body: str) -> str:
    candidates = [item for item in related_ids(meta, body) if item.startswith("issues-and-requests-")]
    return ",".join(candidates)


def migrate_page(conn, wiki_root: Path, path: Path) -> dict[str, Any] | None:
    meta, raw_body = parse_page(path)
    entity_type = normalize(meta.get("entity_type"))
    record_type = WORK_ENTITY_TYPES.get(entity_type)
    if not record_type:
        return None

    body = meaningful_body(raw_body)
    title = normalize(meta.get("title") or path.stem)
    old_wiki_id = normalize(meta.get("wiki_id"))
    item_id = record_id(record_type, title, old_wiki_id)
    created_at = normalize(meta.get("created_at")) or normalize(meta.get("updated_at")) or now_iso()
    updated_at = normalize(meta.get("updated_at")) or created_at
    status = normalize(meta.get("status"))
    priority = normalize(meta.get("priority"))
    customer_name = normalize(meta.get("customer_name"))
    sales_owner = normalize(meta.get("sales_owner"))
    customer_id = upsert_customer(conn, customer_name, sales_owner)
    next_step = infer_next_step(body)
    rel_source_path = path.relative_to(wiki_root).as_posix()

    if record_type == "todo":
        conn.execute(
            """
            INSERT OR REPLACE INTO todos(
              id, source_wiki_id, title, status, priority, todo_type, planned_date, due_at, reminder_at,
              completed_at, version, customer_id, sales_owner, next_step, body, source_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                old_wiki_id,
                title,
                status,
                priority,
                normalize(meta.get("todo_type")),
                date_only(meta.get("planned_date")),
                normalize(meta.get("due_at")),
                normalize(meta.get("reminder_at")),
                normalize(meta.get("completed_at")),
                normalize(meta.get("version")),
                customer_id,
                sales_owner,
                next_step,
                body,
                rel_source_path,
                created_at,
                updated_at,
            ),
        )
    elif record_type == "version":
        risk = risk_summary(status, priority, body, target_release_date=normalize(meta.get("target_release_date")))
        conn.execute(
            """
            INSERT OR REPLACE INTO versions(
              id, source_wiki_id, title, status, priority, progress, planned_month, target_release_date,
              tapd_version_id, risk, next_step, body, source_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                old_wiki_id,
                title,
                status,
                priority,
                normalize(meta.get("version_progress")),
                normalize(meta.get("planned_month")),
                date_only(meta.get("target_release_date")),
                normalize(meta.get("tapd_version_id")),
                risk,
                next_step,
                body,
                rel_source_path,
                created_at,
                updated_at,
            ),
        )
    elif record_type == "issue":
        conn.execute(
            """
            INSERT OR REPLACE INTO issues(
              id, source_wiki_id, title, status, priority, source_system, source_id, customer_id,
              sales_owner, planned_version, next_step, body, source_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                old_wiki_id,
                title,
                status,
                priority,
                normalize(meta.get("source_system")),
                normalize(meta.get("source_id")),
                customer_id,
                sales_owner,
                normalize(meta.get("planned_version")),
                next_step,
                body,
                rel_source_path,
                created_at,
                updated_at,
            ),
        )
    elif record_type == "request":
        conn.execute(
            """
            INSERT OR REPLACE INTO requests(
              id, source_wiki_id, title, status, priority, planned_month, planned_version, source_issue_ids,
              customer_id, next_step, body, source_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                old_wiki_id,
                title,
                status,
                priority,
                normalize(meta.get("planned_month")),
                normalize(meta.get("planned_version")),
                source_issue_ids(meta, body),
                customer_id,
                next_step,
                body,
                rel_source_path,
                created_at,
                updated_at,
            ),
        )
    elif record_type == "customization":
        conn.execute(
            """
            INSERT OR REPLACE INTO customizations(
              id, source_wiki_id, title, status, priority, customer_id, sales_owner, version, due_at,
              next_step, body, source_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_id,
                old_wiki_id,
                title,
                status,
                priority,
                customer_id,
                sales_owner,
                normalize(meta.get("version") or meta.get("planned_version")),
                normalize(meta.get("due_at") or meta.get("target_release_date")),
                next_step,
                body,
                rel_source_path,
                created_at,
                updated_at,
            ),
        )

    conn.execute(
        """
        INSERT OR REPLACE INTO legacy_id_map(old_wiki_id, entity_type, table_name, new_id, source_path)
        VALUES (?, ?, ?, ?, ?)
        """,
        (old_wiki_id, record_type, record_type + "s", item_id, rel_source_path),
    )
    if customer_id:
        add_relation(conn, record_type, item_id, "belongs_to_customer", "customer", customer_id)
    add_event(conn, "migrate_record", record_type, item_id, {"source_path": rel_source_path, "old_wiki_id": old_wiki_id})
    return {
        "record_type": record_type,
        "id": item_id,
        "old_wiki_id": old_wiki_id,
        "title": title,
        "path": rel_source_path,
        "related_ids": related_ids(meta, body),
        "version": normalize(meta.get("version") or meta.get("planned_version")),
    }


def link_relations(conn, records: list[dict[str, Any]]) -> int:
    by_old_id = {record["old_wiki_id"]: record for record in records if record.get("old_wiki_id")}
    count = 0
    for record in records:
        for old_id in record.get("related_ids", []):
            target = by_old_id.get(old_id)
            if not target:
                continue
            add_relation(conn, record["record_type"], record["id"], "related_to", target["record_type"], target["id"])
            count += 1

    versions = [record for record in records if record["record_type"] == "version"]
    for record in records:
        if record["record_type"] == "version":
            continue
        version_value = record.get("version") or ""
        if not version_value:
            continue
        for version in versions:
            if version_value in version["title"] or version_value == version.get("version"):
                add_relation(conn, record["record_type"], record["id"], "tracks_version", "version", version["id"])
                count += 1
                break
    return count


def dry_run_report(wiki_root: Path, pages: list[Path]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    missing_customer = 0
    for path in pages:
        meta, _ = parse_page(path)
        entity_type = normalize(meta.get("entity_type"))
        record_type = WORK_ENTITY_TYPES.get(entity_type, "unknown")
        counts[record_type] = counts.get(record_type, 0) + 1
        if record_type in {"issue", "customization", "todo"} and not normalize(meta.get("customer_name")):
            missing_customer += 1
    return {
        "wiki_root": str(wiki_root),
        "source_pages": len(pages),
        "counts": counts,
        "missing_customer_fields": missing_customer,
    }


def archive_sources(wiki_root: Path, root: Path) -> list[str]:
    moved: list[str] = []
    for dirname in SOURCE_DIRS:
        source = wiki_root / dirname
        if not source.exists():
            continue
        target = root / "archive" / "migrated-markdown" / dirname
        if target.exists():
            target = target.with_name(f"{dirname}-{safe_slug(now_iso())}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        moved.append(f"{source} -> {target}")

    dashboard = wiki_root / "work-dashboard"
    if dashboard.exists():
        target = root / "archive" / "old-work-dashboard" / "work-dashboard"
        if target.exists():
            target = target.with_name(f"work-dashboard-{safe_slug(now_iso())}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dashboard), str(target))
        moved.append(f"{dashboard} -> {target}")
    return moved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--archive", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    wiki_root = Path(args.wiki_root).resolve()
    root = root_path(args.root)
    pages = iter_source_pages(wiki_root)
    report = dry_run_report(wiki_root, pages)
    if args.dry_run:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    init_storage(root)
    with connect(root) as conn:
        records = [record for path in pages if (record := migrate_page(conn, wiki_root, path))]
        relation_count = link_relations(conn, records)
        add_event(conn, "migration_complete", "", "", {"record_count": len(records), "relation_count": relation_count})
        conn.commit()

    report.update(
        {
            "migrated_records": len(records),
            "linked_relations": relation_count,
            "archived": [],
        }
    )
    if args.archive:
        report["archived"] = archive_sources(wiki_root, root)
    write_json(root / "data" / "migration-report.json", report)
    print(root / "data" / "migration-report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
