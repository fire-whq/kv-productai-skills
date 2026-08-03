#!/usr/bin/env python3
"""Shared, deterministic context collection for ProductAI weekly reports."""

from __future__ import annotations

import re
import sqlite3
import datetime as dt
from typing import Any

from product_work_common import RECORD_TABLES, compact, date_only, infer_next_step, is_done, rows

VERSION_RE = re.compile(r"\bV\d+(?:\.\d+){1,4}\b", re.IGNORECASE)
IMEI_RE = re.compile(r"\b\d{15}\b")
SECTION_BY_TYPE = {
    "version": "版本与专项进展",
    "todo": "产品交付与问题处理",
    "issue": "产品交付与问题处理",
    "request": "产品交付与问题处理",
    "customization": "客户与定制项目进展",
}


def _in_period(value: str, start: str, end: str) -> bool:
    value = date_only(value)
    return bool(value and start <= value <= end)


def _record_changed(row: dict[str, Any], record_type: str, start: str, end: str) -> bool:
    fields = ["created_at", "updated_at"]
    if record_type == "todo":
        fields.append("completed_at")
    return any(_in_period(str(row.get(field, "")), start, end) for field in fields)


def group_key(record_type: str, row: dict[str, Any]) -> str:
    text = " ".join(str(row.get(key, "")) for key in ("title", "body", "version", "planned_version"))
    version = VERSION_RE.search(text)
    if version:
        return f"version:{version.group(0).upper()}"
    imei = IMEI_RE.search(text)
    if imei:
        return f"imei:{imei.group(0)}"
    customer = str(row.get("customer_id", "")).strip()
    if customer:
        return f"customer:{customer}:{record_type}"
    return f"{record_type}:{row.get('id', '')}"


def build_context(conn: sqlite3.Connection, start: str, end: str) -> dict[str, Any]:
    records: dict[str, list[dict[str, Any]]] = {}
    candidates: list[dict[str, Any]] = []
    next_week: list[dict[str, Any]] = []
    next_start = (dt.date.fromisoformat(end) + dt.timedelta(days=1)).isoformat()
    next_end = (dt.date.fromisoformat(end) + dt.timedelta(days=7)).isoformat()
    for record_type, table in RECORD_TABLES.items():
        table_rows = rows(conn, f"SELECT * FROM {table} ORDER BY updated_at DESC")
        records[record_type] = [row for row in table_rows if _record_changed(row, record_type, start, end)]
        for row in records[record_type]:
            item = {
                "type": record_type,
                "id": row["id"],
                "title": row.get("title", ""),
                "status": row.get("status", ""),
                "body": compact(row.get("body", "")),
                "next_step": row.get("next_step", "") or infer_next_step(row.get("body", "")),
                "group_key": group_key(record_type, row),
                "recommended_section": SECTION_BY_TYPE[record_type],
            }
            completed_this_period = _in_period(str(row.get("completed_at", "")), start, end)
            created_this_period = _in_period(str(row.get("created_at", "")), start, end)
            if (completed_this_period or created_this_period) and (is_done(row.get("status", "")) or any(
                word in f"{row.get('title', '')} {row.get('body', '')}" for word in ("已解决", "已上线", "已交付", "已发布")
            )):
                candidates.append(item)
            planned_dates = (row.get("planned_date", ""), row.get("due_at", ""), row.get("target_release_date", ""))
            planned_next_week = any(next_start <= date_only(value) <= next_end for value in planned_dates if date_only(value))
            if planned_next_week or (row.get("priority", "").upper() in {"P0", "P1"} and _record_changed(row, record_type, start, end) and not is_done(row.get("status", ""))):
                next_week.append(item)

    event_rows = rows(
        conn,
        "SELECT * FROM events WHERE substr(created_at, 1, 10) BETWEEN ? AND ? ORDER BY created_at DESC",
        (start, end),
    )
    groups: dict[str, dict[str, Any]] = {}
    for item in candidates:
        group = groups.setdefault(
            item["group_key"],
            {"key": item["group_key"], "recommended_section": item["recommended_section"], "members": []},
        )
        group["members"].append({key: item[key] for key in ("type", "id", "title", "status")})

    date_warnings: list[dict[str, str]] = []
    for row in records["version"]:
        date = date_only(row.get("target_release_date", ""))
        if date and date < start and not is_done(row.get("status", "")):
            date_warnings.append({"version": row["title"], "target_release_date": date, "warning": "目标上线日期早于周报周期，但版本尚未完成"})
    return {
        "period": {"start": start, "end": end},
        "records": records,
        "events": event_rows,
        "completed_candidates": candidates,
        "next_week_candidates": next_week,
        "coverage_groups": list(groups.values()),
        "date_warnings": date_warnings,
    }
