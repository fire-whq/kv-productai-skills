#!/usr/bin/env python3
"""Collect Product Work daily report context for Wiki archive review."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Any


RECORD_TABLES = {
    "todo": "todos",
    "issue": "issues",
    "request": "requests",
    "version": "versions",
    "customization": "customizations",
}


def today_iso() -> str:
    return dt.datetime.now().astimezone().date().isoformat()


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def fetch_record(conn: sqlite3.Connection, entity_type: str, entity_id: str) -> dict[str, Any] | None:
    table = RECORD_TABLES.get(entity_type)
    if not table or not entity_id:
        return None
    row = conn.execute(f"select * from {table} where id = ?", (entity_id,)).fetchone()
    return row_to_dict(row)


def fetch_records_for_date(conn: sqlite3.Connection, date_value: str) -> dict[str, list[dict[str, Any]]]:
    records: dict[str, list[dict[str, Any]]] = {}
    for entity_type, table in RECORD_TABLES.items():
        rows = conn.execute(
            f"""
            select *
            from {table}
            where substr(created_at, 1, 10) = ?
               or substr(updated_at, 1, 10) = ?
            order by updated_at desc, created_at desc
            """,
            (date_value, date_value),
        ).fetchall()
        records[entity_type] = [row_to_dict(row) for row in rows if row is not None]
    return records


def collect_context(root: Path, date_value: str) -> dict[str, Any]:
    root = root.resolve()
    db_path = root / "data" / "product-work.db"
    dashboard_path = root / "dashboard" / "dashboard-data.json"
    dashboard = read_json(dashboard_path, {})

    if not db_path.exists():
        raise SystemExit(f"Product Work database not found: {db_path}")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        event_rows = conn.execute(
            """
            select id, event_type, entity_type, entity_id, payload_json, created_at
            from events
            where substr(created_at, 1, 10) = ?
            order by id asc
            """,
            (date_value,),
        ).fetchall()
        events = []
        for row in event_rows:
            payload_raw = row["payload_json"] or "{}"
            try:
                payload = json.loads(payload_raw)
            except json.JSONDecodeError:
                payload = {"raw": payload_raw}
            event = row_to_dict(row) or {}
            event["payload"] = payload
            event.pop("payload_json", None)
            event["record"] = fetch_record(conn, row["entity_type"], row["entity_id"])
            events.append(event)

        records = fetch_records_for_date(conn, date_value)
    finally:
        conn.close()

    report_keys = (
        "brief_report_text",
        "brief_report_markdown",
        "today",
        "generated_at",
        "stats",
        "focus",
        "today_todos",
        "overdue",
        "customer_attention",
        "decision_needed",
    )
    report_snapshot = {key: dashboard.get(key) for key in report_keys if key in dashboard}

    return {
        "date": date_value,
        "product_work_root": str(root),
        "database": str(db_path),
        "dashboard_data": str(dashboard_path),
        "report_snapshot": report_snapshot,
        "events": events,
        "records_updated_or_created_today": records,
    }


def write_json(data: dict[str, Any], output: Path | None) -> None:
    rendered = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
        print(output)
    else:
        print(rendered, end="")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--date", default=today_iso())
    parser.add_argument("--output")
    args = parser.parse_args()

    context = collect_context(Path(args.root), args.date)
    write_json(context, Path(args.output) if args.output else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
