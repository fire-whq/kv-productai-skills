#!/usr/bin/env python3
"""Check a weekly report for omitted completed work and date/version conflicts."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from product_work_common import compact, connect, parse_date, root_path
from weekly_report_common import VERSION_RE, build_context


def valid_date(value: str) -> str:
    if not parse_date(value):
        raise argparse.ArgumentTypeError("日期须为 YYYY-MM-DD")
    return value[:10]


def normalized_tokens(value: str) -> list[str]:
    return [token.lower() for token in re.findall(r"[A-Za-z0-9]{3,}|[\u4e00-\u9fff]{2,}", value)]


def normalized_chinese(value: str) -> str:
    value = re.sub(r"[\s\W_]+", "", value.lower())
    return re.sub(r"已完成|完成|已|进行中|待", "", value)


def appears_in_report(candidate: dict, content: str) -> bool:
    title = candidate.get("title", "")
    versions = VERSION_RE.findall(title)
    if any(version.lower() in content.lower() for version in versions):
        return True
    title_cn = normalized_chinese(title)
    content_cn = normalized_chinese(content)
    if len(title_cn) >= 4 and (title_cn in content_cn or any(title_cn[:length] in content_cn for length in range(len(title_cn) - 1, 3, -1))):
        return True
    tokens = [token for token in normalized_tokens(title) if len(token) >= 3]
    return bool(tokens) and sum(token in content.lower() for token in tokens) >= min(2, len(tokens))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--start", required=True, type=valid_date)
    parser.add_argument("--end", required=True, type=valid_date)
    parser.add_argument("--content-file", required=True)
    parser.add_argument("--format", choices=("json", "text"), default="text")
    parser.add_argument("--strict", action="store_true", help="仅在 error 级问题时返回非零")
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--start 不能晚于 --end")
    content = Path(args.content_file).read_text(encoding="utf-8")
    with connect(root_path(args.root)) as conn:
        context = build_context(conn, args.start, args.end)
        version_rows = context["records"]["version"]
    missing = [
        {key: item[key] for key in ("type", "id", "title", "status", "recommended_section")}
        for item in context["completed_candidates"]
        if not appears_in_report(item, content)
    ]
    conflicts: list[dict[str, str]] = []
    for row in version_rows:
        version = (VERSION_RE.search(row.get("title", "")) or [None])[0]
        target = row.get("target_release_date", "")[:10]
        if not version or not target:
            continue
        if version.lower() not in content.lower():
            continue
        dates = re.findall(r"20\d{2}[年\-/]\s*\d{1,2}[月\-/]?\s*\d{1,2}日?", content)
        normalized_dates = {re.sub(r"[年月/]", "-", date).replace("日", "").replace(" ", "") for date in dates}
        if normalized_dates and target not in normalized_dates:
            conflicts.append({"level": "warning", "version": version, "database_target": target, "message": "周报提及该版本但未找到与数据库一致的上线日期；请人工确认是否为独立/合并上线或日期调整。"})
    next_omissions = [
        {key: item[key] for key in ("type", "id", "title", "status")}
        for item in context["next_week_candidates"]
        if not appears_in_report(item, content)
    ]
    result = {
        "period": context["period"],
        "missing_completed": missing,
        "date_warnings": context["date_warnings"],
        "version_conflicts": conflicts,
        "next_plan_omissions": next_omissions,
        "note": "校验只提示候选项；用户确认稿可归档，事实表仅在明确确认后回写。",
    }
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"周报校验：{args.start} 至 {args.end}")
        for key, label in (("missing_completed", "可能遗漏的完成事项"), ("date_warnings", "日期预警"), ("version_conflicts", "版本一致性预警"), ("next_plan_omissions", "可能遗漏的下周计划")):
            values = result[key]
            print(f"{label}：{len(values)}")
            for item in values:
                print(f"  - {compact(item.get('title') or item.get('version') or item.get('message'), 140)}")
    return 1 if args.strict and False else 0


if __name__ == "__main__":
    raise SystemExit(main())
