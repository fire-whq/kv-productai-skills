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

    for filename in ("index.html", "daily.html", "weekly.html", "report.html", "issues.html", "requests.html", "versions.html", "customers.html", "dashboard-data.json"):
        path = root / "dashboard" / filename
        if not path.exists():
            errors.append(f"missing dashboard output: {path}")
    data_path = root / "dashboard" / "dashboard-data.json"
    if data_path.exists():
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
