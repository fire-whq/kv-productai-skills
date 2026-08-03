#!/usr/bin/env python3
"""Build deterministic source context for a weekly report without generating prose."""

from __future__ import annotations

import argparse
import json

from product_work_common import connect, parse_date, root_path
from weekly_report_common import build_context


def valid_date(value: str) -> str:
    if not parse_date(value):
        raise argparse.ArgumentTypeError("日期须为 YYYY-MM-DD")
    return value[:10]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--start", required=True, type=valid_date)
    parser.add_argument("--end", required=True, type=valid_date)
    parser.add_argument("--format", choices=("json", "text"), default="json")
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--start 不能晚于 --end")
    with connect(root_path(args.root)) as conn:
        context = build_context(conn, args.start, args.end)
    if args.format == "json":
        print(json.dumps(context, ensure_ascii=False, indent=2))
    else:
        print(f"周期：{args.start} 至 {args.end}")
        for key, values in context["records"].items():
            print(f"{key}: {len(values)}")
        print(f"完成候选：{len(context['completed_candidates'])}")
        print(f"下周候选：{len(context['next_week_candidates'])}")
        for warning in context["date_warnings"]:
            print(f"警告：{warning['version']} - {warning['warning']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
