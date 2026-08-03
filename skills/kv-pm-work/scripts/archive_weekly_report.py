#!/usr/bin/env python3
"""Archive a weekly report as an immutable revision; never update work facts by default."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from product_work_common import add_event, connect, now_iso, parse_date, root_path


def valid_date(value: str) -> str:
    if not parse_date(value):
        raise argparse.ArgumentTypeError("日期须为 YYYY-MM-DD")
    return value[:10]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--start", required=True, type=valid_date)
    parser.add_argument("--end", required=True, type=valid_date)
    parser.add_argument("--content-file", required=True)
    parser.add_argument("--title", default="JimiLife 项目周报")
    parser.add_argument("--status", choices=("草稿", "已确认", "已归档"), default="已确认")
    parser.add_argument("--source-context-file")
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--start 不能晚于 --end")
    content = Path(args.content_file).read_text(encoding="utf-8").strip()
    if not content:
        parser.error("周报正文不能为空")
    source_context = {}
    if args.source_context_file:
        source_context = json.loads(Path(args.source_context_file).read_text(encoding="utf-8"))
    with connect(root_path(args.root)) as conn:
        revision = conn.execute(
            "SELECT COALESCE(MAX(revision), 0) + 1 FROM weekly_reports WHERE period_start = ? AND period_end = ?",
            (args.start, args.end),
        ).fetchone()[0]
        stamp = now_iso()
        cursor = conn.execute(
            """INSERT INTO weekly_reports(period_start, period_end, title, content, status, revision, source_context_json, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (args.start, args.end, args.title, content, args.status, revision, json.dumps(source_context, ensure_ascii=False), stamp, stamp),
        )
        report_id = cursor.lastrowid
        add_event(conn, "archive_weekly_report", "weekly_report", str(report_id), {"period_start": args.start, "period_end": args.end, "revision": revision, "status": args.status})
    print(json.dumps({"id": report_id, "revision": revision, "status": args.status}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
