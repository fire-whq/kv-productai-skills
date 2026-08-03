#!/usr/bin/env python3
"""Backfill customer profiles and high-confidence customer relations.

The command is intentionally conservative: a record is linked only by an
existing customer id/relation, a source issue, or one unambiguous exact customer
name.  Ambiguous candidates are written to the audit report instead of being
guessed.  Re-running it is safe because relations are unique and only empty
customer ids are filled.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from collections import Counter
from pathlib import Path

from product_work_common import add_event, add_relation, connect, ensure_columns, now_iso, root_path


COMPOSITE_CUSTOMERS = {
    "Beloved / Orbit / AQUITOYDOG",
    "SIG / AQUITOYDOG",
}
ALIAS_PAIRS = (
    ("Beloved / Orbit / AQUITOYDOG", "Beloved"),
    ("Beloved / Orbit / AQUITOYDOG", "Orbit"),
    ("Beloved / Orbit / AQUITOYDOG", "AQUITOYDOG"),
    ("SIG / AQUITOYDOG", "SIG"),
    ("SIG / AQUITOYDOG", "AQUITOYDOG"),
    ("Shelly（涂佳炫）", "涂佳炫（Shelly）"),
)


def is_done(status: str) -> bool:
    return any(value in str(status) for value in ("已完成", "已解决", "已关闭", "已上线", "已发布", "已交付"))


def customer_candidates(text: str, customers: list[dict]) -> list[str]:
    """Return exact-name matches, excluding aggregate/alias customer entries."""
    value = str(text or "").casefold()
    found = [item["id"] for item in customers if item["name"] not in COMPOSITE_CUSTOMERS and item["name"].casefold() in value]
    return sorted(set(found))


def related_customer_ids(conn, record_type: str, record_id: str) -> set[str]:
    result = set()
    for row in conn.execute(
        """SELECT source_type, source_id, target_type, target_id FROM relations
           WHERE (source_type = ? AND source_id = ?) OR (target_type = ? AND target_id = ?)""",
        (record_type, record_id, record_type, record_id),
    ):
        if row["source_type"] == "customer":
            result.add(row["source_id"])
        if row["target_type"] == "customer":
            result.add(row["target_id"])
    return result


def find_customer_id(conn, record: dict, record_type: str, customers: list[dict], issue_customer_by_token: dict[str, str]) -> tuple[str, str, list[str]]:
    direct = str(record.get("customer_id") or "").strip()
    if direct:
        return direct, "existing_customer_id", []
    relation_ids = related_customer_ids(conn, record_type, record["id"])
    if len(relation_ids) == 1:
        return next(iter(relation_ids)), "existing_relation", []
    if len(relation_ids) > 1:
        return "", "ambiguous_relation", sorted(relation_ids)
    if record_type == "request":
        source_ids = [item.strip() for item in str(record.get("source_issue_ids") or "").replace("，", ",").replace(";", ",").split(",") if item.strip()]
        source_matches = {issue_customer_by_token[item] for item in source_ids if item in issue_customer_by_token}
        if len(source_matches) == 1:
            return next(iter(source_matches)), "source_issue", []
        if len(source_matches) > 1:
            return "", "ambiguous_source_issue", sorted(source_matches)
    text = " ".join(str(record.get(key) or "") for key in ("title", "body", "next_step", "source_path"))
    candidates = customer_candidates(text, customers)
    if len(candidates) == 1:
        return candidates[0], "exact_customer_name", []
    return "", "ambiguous_text" if candidates else "no_customer_signal", candidates


def release_status(notes: str) -> str:
    value = str(notes or "")
    if "审核" in value:
        return "审核中"
    if any(word in value for word in ("已发布", "已上架", "已上线")):
        return "已上架"
    if "开发" in value:
        return "开发中"
    if "设计" in value:
        return "设计中"
    return "待补充"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--apply", action="store_true", help="write database changes; otherwise only create an audit report")
    args = parser.parse_args()
    root = root_path(args.root)
    report_dir = root / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = now_iso().replace(":", "").replace("+", "_").replace("T", "-")
    db_file = root / "data" / "product-work.db"
    backup_path = root / "data" / "backups" / f"product-work-before-customer-backfill-{stamp}.db"
    if args.apply:
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(db_file, backup_path)

    audit: list[dict] = []
    changed = {"customization": 0, "issue": 0, "request": 0, "relations": 0, "profiles": 0}
    with connect(root) as conn:
        ensure_columns(conn)
        customers = [dict(row) for row in conn.execute("SELECT * FROM customers ORDER BY name")]
        customer_by_id = {item["id"]: item for item in customers}
        issues = [dict(row) for row in conn.execute("SELECT * FROM issues")]
        issue_customer_by_token: dict[str, str] = {}
        for issue in issues:
            if issue.get("customer_id"):
                for key in ("id", "source_wiki_id", "source_id"):
                    if issue.get(key):
                        issue_customer_by_token[str(issue[key])] = issue["customer_id"]

        for record_type, table in (("customization", "customizations"), ("issue", "issues"), ("request", "requests")):
            for record in (dict(row) for row in conn.execute(f"SELECT * FROM {table}")):
                customer_id, method, candidates = find_customer_id(conn, record, record_type, customers, issue_customer_by_token)
                audit.append({"record_type": record_type, "record_id": record["id"], "title": record["title"], "customer_id": customer_id, "method": method, "candidates": candidates, "action": "linked" if customer_id else "unresolved"})
                if not args.apply or not customer_id:
                    continue
                if not record.get("customer_id"):
                    conn.execute(f"UPDATE {table} SET customer_id = ?, updated_at = ? WHERE id = ?", (customer_id, now_iso(), record["id"]))
                    add_event(conn, "customer_backfill", record_type, record["id"], {"customer_id": customer_id, "method": method})
                    changed[record_type] += 1
                before = conn.total_changes
                add_relation(conn, record_type, record["id"], "belongs_to_customer", "customer", customer_id)
                changed["relations"] += int(conn.total_changes > before)

        if args.apply:
            for left_name, right_name in ALIAS_PAIRS:
                left = next((item["id"] for item in customers if item["name"] == left_name), "")
                right = next((item["id"] for item in customers if item["name"] == right_name), "")
                if left and right:
                    before = conn.total_changes
                    add_relation(conn, left_name and "customer", left, "related_customer", "customer", right)
                    changed["relations"] += int(conn.total_changes > before)

            # Re-read after relation updates and create compact, sourced profile summaries.
            for customer in customers:
                cid = customer["id"]
                customizations = [dict(row) for row in conn.execute("SELECT * FROM customizations WHERE customer_id = ?", (cid,))]
                linked_issues = [dict(row) for row in conn.execute("SELECT * FROM issues WHERE customer_id = ?", (cid,))]
                linked_requests = [dict(row) for row in conn.execute("SELECT * FROM requests WHERE customer_id = ?", (cid,))]
                owners = [item.get("sales_owner", "").strip() for item in customizations + linked_issues if item.get("sales_owner", "").strip()]
                owner = Counter(owners).most_common(1)[0][0] if owners else customer.get("sales_owner", "")
                customer_type = "定制客户" if customizations else (customer.get("customer_type") or "JimiLife 客户")
                status = release_status(customer.get("notes", ""))
                active = [item for item in customizations + linked_issues + linked_requests if not is_done(item.get("status", ""))]
                current = "；".join(item["title"] for item in sorted(active, key=lambda item: item.get("updated_at", ""), reverse=True)[:3]) or "暂无进行中事项"
                summary = f"\n\n## 自动汇总（{now_iso()[:10]}）\n- 关联事项：定制 {len(customizations)} 条，问题 {len(linked_issues)} 条，需求 {len(linked_requests)} 条。\n- 当前重点：{current}\n- 设备数、用户数：待补充。"
                notes = str(customer.get("notes") or "")
                notes = notes.split("\n\n## 自动汇总（", 1)[0].rstrip() + summary
                conn.execute("UPDATE customers SET sales_owner = ?, customer_type = ?, app_release_status = ?, notes = ?, metrics_updated_at = ?, updated_at = ? WHERE id = ?", (owner, customer_type, status, notes, now_iso()[:10], now_iso(), cid))
                changed["profiles"] += 1
            add_event(conn, "customer_backfill", "customer", "bulk", {"changed": changed, "backup": str(backup_path.relative_to(root))})
            conn.commit()

    audit_path = report_dir / f"customer-relation-audit-{stamp}.json"
    audit_path.write_text(json.dumps({"generated_at": now_iso(), "apply": args.apply, "backup": str(backup_path.relative_to(root)) if args.apply else "", "changed": changed, "records": audit}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    csv_path = audit_path.with_suffix(".csv")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=("record_type", "record_id", "title", "customer_id", "method", "candidates", "action"))
        writer.writeheader()
        for row in audit:
            writer.writerow({**row, "candidates": " | ".join(row["candidates"])})
    print(json.dumps({"audit": str(audit_path), "csv": str(csv_path), "backup": str(backup_path) if args.apply else "", "changed": changed}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
