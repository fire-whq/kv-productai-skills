#!/usr/bin/env python3
"""Update a product work record."""

from __future__ import annotations

import argparse

from product_work_common import RECORD_TABLES, add_event, connect, find_record, now_iso, root_path


ALLOWED_FIELDS = {
    "todo": {"status", "priority", "planned_date", "due_at", "reminder_at", "completed_at", "next_step", "body"},
    "version": {"status", "priority", "progress", "planned_month", "target_release_date", "risk", "next_step", "body"},
    "issue": {"status", "priority", "planned_version", "next_step", "body"},
    "request": {"status", "priority", "planned_month", "planned_version", "customer_id", "next_step", "body"},
    "customization": {"status", "priority", "version", "due_at", "next_step", "body"},
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--type", required=True, choices=sorted(RECORD_TABLES))
    parser.add_argument("--id-or-title", required=True)
    parser.add_argument("--set", action="append", default=[], help="field=value")
    args = parser.parse_args()

    if not args.set:
        parser.error("Provide at least one --set field=value")
    root = root_path(args.root)
    table = RECORD_TABLES[args.type]
    updates: dict[str, str] = {}
    for item in args.set:
        if "=" not in item:
            parser.error(f"Invalid --set {item!r}")
        key, value = item.split("=", 1)
        key = key.strip().replace("-", "_")
        if key not in ALLOWED_FIELDS[args.type]:
            parser.error(f"Field {key!r} is not updateable for {args.type}")
        updates[key] = value.strip()

    with connect(root) as conn:
        record = find_record(conn, args.type, args.id_or_title)
        if not record:
            raise SystemExit(f"Record not found: {args.type} {args.id_or_title}")
        assignments = ", ".join(f"{key} = ?" for key in updates) + ", updated_at = ?"
        params = [*updates.values(), now_iso(), record["id"]]
        conn.execute(f"UPDATE {table} SET {assignments} WHERE id = ?", params)
        add_event(conn, "update_record", args.type, record["id"], updates)
        conn.commit()
        print(record["id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
