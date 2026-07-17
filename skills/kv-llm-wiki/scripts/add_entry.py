#!/usr/bin/env python3
"""Add a manual Wiki knowledge page."""

from __future__ import annotations

import argparse
from pathlib import Path

from rebuild_index import build_catalog
from wiki_common import (
    PLAIN_TYPES,
    STATE_TYPES,
    TIERED_TYPES,
    activity_score,
    checksum,
    ensure_structure,
    format_related_links,
    now_iso,
    render_page,
    resolve_page_path,
    safe_slug,
    split_tags,
    tier_for_score,
)
import json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--type", required=True, choices=sorted(set(TIERED_TYPES) | set(STATE_TYPES) | set(PLAIN_TYPES)))
    parser.add_argument("--title", required=True)
    parser.add_argument("--content")
    parser.add_argument("--content-file")
    parser.add_argument("--source", default="manual")
    parser.add_argument("--source-id")
    parser.add_argument("--source-url", default="")
    parser.add_argument("--status", default="")
    parser.add_argument("--priority", default="")
    parser.add_argument("--customer-name", default="")
    parser.add_argument("--sales-owner", default="")
    parser.add_argument("--planned-month", default="")
    parser.add_argument("--planned-version", default="")
    parser.add_argument("--todo-type", default="")
    parser.add_argument("--planned-date", default="")
    parser.add_argument("--due-at", default="")
    parser.add_argument("--reminder-at", default="")
    parser.add_argument("--completed-at", default="")
    parser.add_argument("--version", default="")
    parser.add_argument("--version-progress", default="")
    parser.add_argument("--target-release-date", default="")
    parser.add_argument("--tapd-version-id", default="")
    parser.add_argument("--updated-at")
    parser.add_argument("--tags", default="")
    parser.add_argument("--related-ids", default="")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--no-refresh-dashboard", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if bool(args.content) == bool(args.content_file):
        parser.error("Provide exactly one of --content or --content-file")

    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    content = args.content if args.content is not None else Path(args.content_file).read_text(encoding="utf-8")
    source_id = args.source_id or safe_slug(args.title)
    wiki_id = safe_slug(f"{args.type}-{args.source}-{source_id}")
    updated_at = args.updated_at or now_iso()
    score = activity_score(updated_at, args.status, args.priority)
    meta = {
        "wiki_id": wiki_id,
        "title": args.title.strip(),
        "entity_type": args.type,
        "source_system": args.source.strip(),
        "source_id": source_id,
        "source_url": args.source_url.strip(),
        "status": args.status.strip(),
        "priority": args.priority.strip(),
        "todo_type": args.todo_type.strip(),
        "planned_date": args.planned_date.strip(),
        "due_at": args.due_at.strip(),
        "reminder_at": args.reminder_at.strip(),
        "completed_at": args.completed_at.strip(),
        "version": args.version.strip(),
        "version_progress": args.version_progress.strip(),
        "target_release_date": args.target_release_date.strip(),
        "tapd_version_id": args.tapd_version_id.strip(),
        "customer_name": args.customer_name.strip(),
        "sales_owner": args.sales_owner.strip(),
        "planned_month": args.planned_month.strip(),
        "planned_version": args.planned_version.strip(),
        "created_at": updated_at,
        "updated_at": updated_at,
        "synced_at": now_iso(),
        "tags": split_tags(args.tags),
        "aliases": [],
        "related_ids": split_tags(args.related_ids),
        "content_checksum": checksum(content),
    }
    if args.type in TIERED_TYPES:
        meta["activity_score"] = score
        meta["activity_tier"] = tier_for_score(score)

    target = resolve_page_path(root, meta)
    target.parent.mkdir(parents=True, exist_ok=True)
    related_links = format_related_links(root, meta["related_ids"], target)
    body = (
        f"# {args.title.strip()}\n\n"
        "## 来源\n\n"
        f"- 来源系统：{args.source}\n"
        f"- 来源 ID：{source_id}\n"
        f"- 来源链接：{args.source_url or '[无]'}\n\n"
        "## 跟踪字段\n\n"
        f"- 状态：{args.status or '[未填写]'}\n"
        f"- 优先级：{args.priority or '[未填写]'}\n"
        f"- 待办类型：{args.todo_type or '[不适用/未填写]'}\n"
        f"- 计划日期：{args.planned_date or '[不适用/未填写]'}\n"
        f"- 截止时间：{args.due_at or '[不适用/未填写]'}\n"
        f"- 提醒时间：{args.reminder_at or '[不适用/未填写]'}\n"
        f"- 完成时间：{args.completed_at or '[不适用/未填写]'}\n"
        f"- 关联版本：{args.version or '[不适用/未填写]'}\n"
        f"- 版本进度：{args.version_progress or '[不适用/未填写]'}\n"
        f"- 目标发布日期：{args.target_release_date or '[不适用/未填写]'}\n"
        f"- TAPD 版本 ID：{args.tapd_version_id or '[不适用/未填写]'}\n"
        f"- 客户名称：{args.customer_name or '[不适用/未填写]'}\n"
        f"- 销售负责人：{args.sales_owner or '[不适用/未填写]'}\n"
        f"- 规划月份：{args.planned_month or '[不适用/未填写]'}\n"
        f"- 规划版本：{args.planned_version or '[不适用/未填写]'}\n\n"
        "## 完整内容\n\n"
        f"{content.strip()}\n\n"
        "## 关系与检索线索\n\n"
        + related_links
        + "\n"
    )
    if target.exists() and not args.force:
        raise SystemExit(f"Refusing to overwrite existing page: {target}. Use --force to update.")
    target.write_text(render_page(meta, body), encoding="utf-8")
    catalog = build_catalog(root)
    (root / "indexes" / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
