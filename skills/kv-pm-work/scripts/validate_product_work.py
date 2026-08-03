#!/usr/bin/env python3
"""Validate ProductAI product work storage and generated HTML."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from product_work_common import RECORD_TABLES, connect, db_path, root_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--legacy-static", action="store_true", help="also validate deprecated generated HTML snapshots")
    args = parser.parse_args()
    root = root_path(args.root)
    errors: list[str] = []
    warnings: list[str] = []
    if not db_path(root).exists():
        errors.append(f"missing database: {db_path(root)}")
    for directory in ("attachments", "dashboard", "archive"):
        if not (root / directory).exists():
            errors.append(f"missing directory: {root / directory}")

    counts: dict[str, int] = {}
    if db_path(root).exists():
        with connect(root) as conn:
            for record_type, table in RECORD_TABLES.items():
                counts[record_type] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            counts["customer"] = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
            counts["weekly_report"] = conn.execute("SELECT COUNT(*) FROM weekly_reports").fetchone()[0]
            for row in conn.execute("SELECT id, file_path FROM attachments").fetchall():
                if not (root / row["file_path"]).exists():
                    errors.append(f"attachment missing: {row['id']} {row['file_path']}")
            for row in conn.execute("SELECT source_type, source_id, target_type, target_id FROM relations").fetchall():
                if row["source_type"] in RECORD_TABLES:
                    table = RECORD_TABLES[row["source_type"]]
                    if not conn.execute(f"SELECT 1 FROM {table} WHERE id = ?", (row["source_id"],)).fetchone():
                        warnings.append(f"dangling relation source: {row['source_type']} {row['source_id']}")
                if row["target_type"] in RECORD_TABLES:
                    table = RECORD_TABLES[row["target_type"]]
                    if not conn.execute(f"SELECT 1 FROM {table} WHERE id = ?", (row["target_id"],)).fetchone():
                        warnings.append(f"dangling relation target: {row['target_type']} {row['target_id']}")
                if row["source_type"] == "customer" and not conn.execute("SELECT 1 FROM customers WHERE id = ?", (row["source_id"],)).fetchone():
                    warnings.append(f"dangling customer relation source: {row['source_id']}")
                if row["target_type"] == "customer" and not conn.execute("SELECT 1 FROM customers WHERE id = ?", (row["target_id"],)).fetchone():
                    warnings.append(f"dangling customer relation target: {row['target_id']}")
            for table in ("customizations", "issues", "requests"):
                for row in conn.execute(f"SELECT id, customer_id FROM {table} WHERE trim(coalesce(customer_id, '')) <> ''"):
                    if not conn.execute("SELECT 1 FROM customers WHERE id = ?", (row["customer_id"],)).fetchone():
                        errors.append(f"invalid {table}.customer_id: {row['id']} {row['customer_id']}")
            for row in conn.execute("SELECT id, period_start, period_end, revision FROM weekly_reports"):
                if row["period_start"] > row["period_end"]:
                    errors.append(f"invalid weekly report period: {row['id']}")
                if not isinstance(row["revision"], int) or row["revision"] < 1:
                    errors.append(f"invalid weekly report revision: {row['id']}")
            for row in conn.execute("SELECT report_id, entity_type, entity_id FROM weekly_report_actions"):
                if not conn.execute("SELECT 1 FROM weekly_reports WHERE id = ?", (row["report_id"],)).fetchone():
                    errors.append(f"invalid weekly_report_actions.report_id: {row['report_id']}")
                if row["entity_type"] in RECORD_TABLES:
                    table = RECORD_TABLES[row["entity_type"]]
                    if not conn.execute(f"SELECT 1 FROM {table} WHERE id = ?", (row["entity_id"],)).fetchone():
                        warnings.append(f"dangling weekly action entity: {row['entity_type']} {row['entity_id']}")

    data_path = root / "dashboard" / "dashboard-data.json"
    if args.legacy_static:
        for filename in ("index.html", "daily.html", "weekly.html", "report.html", "issues.html", "requests.html", "versions.html", "customers.html", "dashboard-data.json"):
            path = root / "dashboard" / filename
            if not path.exists():
                errors.append(f"missing dashboard output: {path}")
    if args.legacy_static and data_path.exists():
        try:
            data = json.loads(data_path.read_text(encoding="utf-8"))
            for key in ("issue_list", "request_pool", "version_list", "todo_list", "version_relations", "customer_list", "customer_relations"):
                if key not in data:
                    errors.append(f"dashboard-data.json missing key: {key}")
            if "issue_list" in data and counts.get("issue") is not None and len(data["issue_list"]) != counts["issue"]:
                errors.append(f"issue_list count mismatch: data={len(data['issue_list'])} db={counts['issue']}")
            if "request_pool" in data and counts.get("request") is not None and len(data["request_pool"]) != counts["request"]:
                errors.append(f"request_pool count mismatch: data={len(data['request_pool'])} db={counts['request']}")
            if "version_list" in data and counts.get("version") is not None and len(data["version_list"]) != counts["version"]:
                errors.append(f"version_list count mismatch: data={len(data['version_list'])} db={counts['version']}")
            if "version_relations" in data and "version_list" in data:
                missing_versions = [item["id"] for item in data["version_list"] if item.get("id") not in data["version_relations"]]
                if missing_versions:
                    errors.append(f"version_relations missing versions: {len(missing_versions)}")
            if "customer_list" in data and counts.get("customer") is not None and len(data["customer_list"]) != counts["customer"]:
                errors.append(f"customer_list count mismatch: data={len(data['customer_list'])} db={counts['customer']}")
            if "customer_relations" in data and "customer_list" in data:
                missing_customers = [item["id"] for item in data["customer_list"] if item.get("id") not in data["customer_relations"]]
                if missing_customers:
                    errors.append(f"customer_relations missing customers: {len(missing_customers)}")
        except json.JSONDecodeError as exc:
            errors.append(f"invalid dashboard-data.json: {exc}")

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    print(f"counts={counts} warnings={len(warnings)} errors={len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
