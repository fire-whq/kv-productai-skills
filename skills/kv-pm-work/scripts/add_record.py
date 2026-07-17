#!/usr/bin/env python3
"""Add a product work record to SQLite."""

from __future__ import annotations

import argparse
import re

from product_work_common import (
    RECORD_TABLES,
    add_event,
    add_relation,
    connect,
    init_storage,
    now_iso,
    record_id,
    root_path,
    upsert_customer,
)


VERSION_RE = re.compile(r"\bV\d+(?:\.\d+){1,4}\b", re.IGNORECASE)


def version_numbers(*values: str) -> list[str]:
    seen: set[str] = set()
    numbers: list[str] = []
    for value in values:
        for match in VERSION_RE.findall(value or ""):
            normalized = match.upper()
            if normalized not in seen:
                seen.add(normalized)
                numbers.append(normalized)
    return numbers


def append_detail(existing: str, addition: str) -> str:
    existing = (existing or "").strip()
    addition = (addition or "").strip()
    if not addition or addition in existing:
        return existing
    if not existing:
        return addition
    return existing + "\n\n" + addition


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--type", required=True, choices=sorted(RECORD_TABLES))
    parser.add_argument("--title", required=True)
    parser.add_argument("--body", default="")
    parser.add_argument("--status", default="待处理")
    parser.add_argument("--priority", default="P2")
    parser.add_argument("--customer-name", default="")
    parser.add_argument("--sales-owner", default="")
    parser.add_argument("--version", default="")
    parser.add_argument("--planned-month", default="")
    parser.add_argument("--planned-version", default="")
    parser.add_argument("--planned-date", default="")
    parser.add_argument("--due-at", default="")
    parser.add_argument("--reminder-at", default="")
    parser.add_argument("--todo-type", default="")
    parser.add_argument("--progress", default="")
    parser.add_argument("--target-release-date", default="")
    parser.add_argument("--next-step", default="")
    parser.add_argument("--related", action="append", default=[], help="Relation as type:id, e.g. issue:issue-xxx")
    args = parser.parse_args()

    root = root_path(args.root)
    init_storage(root)
    now = now_iso()
    with connect(root) as conn:
        if args.type == "version":
            numbers = version_numbers(args.title, args.body, args.version, args.planned_version)
            if len(numbers) != 1:
                raise SystemExit(
                    "版本号不明确：请先确认是追加到已有版本，还是新增一个明确版本号后再记录。"
                )
            version_number = numbers[0]
            existing = conn.execute(
                """
                SELECT * FROM versions
                WHERE upper(title) LIKE ? OR upper(body) LIKE ? OR upper(tapd_version_id) LIKE ?
                ORDER BY updated_at DESC
                LIMIT 1
                """,
                (f"%{version_number}%", f"%{version_number}%", f"%{version_number}%"),
            ).fetchone()
            if existing:
                updates = {
                    "body": append_detail(existing["body"], args.body),
                    "updated_at": now,
                }
                if args.progress:
                    updates["progress"] = args.progress
                if args.planned_month:
                    updates["planned_month"] = args.planned_month
                if args.target_release_date:
                    updates["target_release_date"] = args.target_release_date
                if args.next_step:
                    updates["next_step"] = args.next_step
                if args.status != parser.get_default("status"):
                    updates["status"] = args.status
                if args.priority != parser.get_default("priority"):
                    updates["priority"] = args.priority
                assignments = ", ".join(f"{key} = ?" for key in updates)
                conn.execute(f"UPDATE versions SET {assignments} WHERE id = ?", [*updates.values(), existing["id"]])
                add_event(conn, "update_existing_version", "version", existing["id"], {"title": args.title, "version": version_number})
                conn.commit()
                print(existing["id"])
                return 0

        item_id = record_id(args.type, args.title)
        customer_id = upsert_customer(conn, args.customer_name, args.sales_owner)
        if args.type == "todo":
            conn.execute(
                """
                INSERT INTO todos(id, title, status, priority, todo_type, planned_date, due_at, reminder_at,
                  version, customer_id, sales_owner, next_step, body, source_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                """,
                (
                    item_id,
                    args.title,
                    args.status,
                    args.priority,
                    args.todo_type,
                    args.planned_date,
                    args.due_at,
                    args.reminder_at,
                    args.version,
                    customer_id,
                    args.sales_owner,
                    args.next_step,
                    args.body,
                    now,
                    now,
                ),
            )
        elif args.type == "version":
            conn.execute(
                """
                INSERT INTO versions(id, title, status, priority, progress, planned_month, target_release_date,
                  next_step, body, source_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                """,
                (item_id, args.title, args.status, args.priority, args.progress, args.planned_month, args.target_release_date, args.next_step, args.body, now, now),
            )
        elif args.type == "issue":
            conn.execute(
                """
                INSERT INTO issues(id, title, status, priority, customer_id, sales_owner, planned_version,
                  next_step, body, source_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                """,
                (item_id, args.title, args.status, args.priority, customer_id, args.sales_owner, args.planned_version, args.next_step, args.body, now, now),
            )
        elif args.type == "request":
            conn.execute(
                """
                INSERT INTO requests(id, title, status, priority, planned_month, planned_version,
                  next_step, body, source_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                """,
                (item_id, args.title, args.status, args.priority, args.planned_month, args.planned_version, args.next_step, args.body, now, now),
            )
        elif args.type == "customization":
            conn.execute(
                """
                INSERT INTO customizations(id, title, status, priority, customer_id, sales_owner, version,
                  due_at, next_step, body, source_path, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                """,
                (item_id, args.title, args.status, args.priority, customer_id, args.sales_owner, args.version, args.due_at, args.next_step, args.body, now, now),
            )
        if customer_id:
            add_relation(conn, args.type, item_id, "belongs_to_customer", "customer", customer_id)
        for relation in args.related:
            if ":" in relation:
                target_type, target_id = relation.split(":", 1)
                add_relation(conn, args.type, item_id, "related_to", target_type, target_id)
        add_event(conn, "add_record", args.type, item_id, {"title": args.title})
        conn.commit()
    print(item_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
