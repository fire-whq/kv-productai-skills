#!/usr/bin/env python3
"""Find similar Product Work records before creating or updating a record."""

from __future__ import annotations

import argparse
import json
import re
from difflib import SequenceMatcher
from typing import Any

from product_work_common import RECORD_TABLES, connect, root_path


SEARCH_FIELDS = {
    "todo": ("title", "todo_type", "version", "body", "next_step", "status", "priority", "sales_owner"),
    "version": ("title", "body", "next_step", "status", "priority", "planned_month", "target_release_date", "tapd_version_id"),
    "issue": ("title", "body", "next_step", "status", "priority", "source_system", "source_id", "planned_version", "sales_owner"),
    "request": ("title", "body", "next_step", "status", "priority", "planned_month", "planned_version", "source_issue_ids"),
    "customization": ("title", "body", "next_step", "status", "priority", "version", "sales_owner"),
}

TOKEN_RE = re.compile(r"[A-Za-z0-9._-]+|[\u4e00-\u9fff]{2,}")
ID_RE = re.compile(r"\b(?:V\d+(?:\.\d+){1,4}|ICCID[:：]?\d+|\d{14,22}|tapd-(?:bug|story)-\d+|\d{15,})\b", re.I)


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).casefold()


def tokenize(value: str) -> set[str]:
    return {item.casefold() for item in TOKEN_RE.findall(value or "") if len(item.strip()) >= 2}


def compact(value: str, limit: int = 160) -> str:
    text = " ".join(str(value or "").split())
    return text[:limit] + ("..." if len(text) > limit else "")


def row_text(row: dict[str, Any], record_type: str) -> str:
    parts = [str(row.get(field) or "") for field in SEARCH_FIELDS[record_type]]
    if row.get("customer_name"):
        parts.append(str(row["customer_name"]))
    if row.get("customer_id"):
        parts.append(str(row["customer_id"]))
    return " ".join(parts)


def score_record(query: str, row: dict[str, Any], record_type: str, customer: str = "", version: str = "") -> tuple[int, list[str]]:
    text = row_text(row, record_type)
    query_norm = normalize_text(query)
    title_norm = normalize_text(row.get("title", ""))
    text_norm = normalize_text(text)
    query_tokens = tokenize(query)
    text_tokens = tokenize(text)
    query_ids = {item.casefold() for item in ID_RE.findall(query or "")}
    text_ids = {item.casefold() for item in ID_RE.findall(text or "")}
    reasons: list[str] = []
    score = 0

    if query_ids and query_ids & text_ids:
        score += 70
        reasons.append("命中显式标识")
    if customer:
        customer_norm = normalize_text(customer)
        if customer_norm and customer_norm in text_norm:
            score += 25
            reasons.append("命中客户")
    if version:
        version_norm = normalize_text(version)
        if version_norm and version_norm in text_norm:
            score += 25
            reasons.append("命中版本")
    if query_norm and (query_norm in title_norm or title_norm in query_norm):
        score += 45
        reasons.append("标题包含")

    if query_tokens and text_tokens:
        overlap = len(query_tokens & text_tokens)
        ratio = overlap / max(len(query_tokens), 1)
        if overlap:
            score += min(35, int(ratio * 45))
            reasons.append(f"关键词重合 {overlap}")

    similarity = SequenceMatcher(None, query_norm[:240], title_norm[:240]).ratio()
    if similarity >= 0.55:
        score += int(similarity * 35)
        reasons.append(f"标题相似 {similarity:.2f}")
    elif query_norm and query_norm in text_norm:
        score += 20
        reasons.append("正文包含")

    return score, reasons


def fetch_records(conn, record_type: str) -> list[dict[str, Any]]:
    table = RECORD_TABLES[record_type]
    customer_join = ""
    fields = f"{table}.*"
    if record_type in {"todo", "issue", "customization"}:
        customer_join = f" LEFT JOIN customers ON {table}.customer_id = customers.id"
        fields += ", customers.name AS customer_name"
    return [dict(row) for row in conn.execute(f"SELECT {fields} FROM {table}{customer_join}")]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--type", choices=sorted(RECORD_TABLES), help="Limit to one record type")
    parser.add_argument("--query", required=True, help="Text, title, screenshot summary, TAPD ID, ICCID, IMEI, or other clues")
    parser.add_argument("--customer", default="")
    parser.add_argument("--version", default="")
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--min-score", type=int, default=25)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()

    root = root_path(args.root)
    record_types = [args.type] if args.type else sorted(RECORD_TABLES)
    candidates: list[dict[str, Any]] = []
    with connect(root) as conn:
        for record_type in record_types:
            for row in fetch_records(conn, record_type):
                score, reasons = score_record(args.query, row, record_type, args.customer, args.version)
                if score >= args.min_score:
                    candidates.append(
                        {
                            "type": record_type,
                            "id": row.get("id"),
                            "title": row.get("title"),
                            "status": row.get("status"),
                            "priority": row.get("priority"),
                            "updated_at": row.get("updated_at"),
                            "customer": row.get("customer_name") or row.get("customer_id") or "",
                            "score": score,
                            "reasons": reasons,
                            "summary": compact(row.get("next_step") or row.get("body") or ""),
                        }
                    )

    candidates.sort(key=lambda item: (-int(item["score"]), str(item.get("updated_at") or ""), str(item.get("title") or "")))
    candidates = candidates[: args.limit]
    if args.format == "json":
        print(json.dumps(candidates, ensure_ascii=False, indent=2))
        return 0

    if not candidates:
        print("未找到明显相似记录")
        return 0
    for item in candidates:
        reason_text = "；".join(item["reasons"]) or "相似"
        customer_text = f" | 客户:{item['customer']}" if item.get("customer") else ""
        print(f"[{item['score']:>3}] {item['type']} {item['id']} | {item['title']} | {item.get('status') or ''}{customer_text} | {reason_text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
