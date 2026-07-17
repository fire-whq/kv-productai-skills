#!/usr/bin/env python3
"""Generate reviewable Wiki archive candidates from Product Work daily context."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

from collect_daily_context import collect_context, today_iso


CATEGORY_RULES = [
    {
        "category": "产品规则",
        "wiki_type": "business-rule",
        "target_dir": "business-rules",
        "keywords": ("规则", "权限", "限制", "口径", "策略", "审核", "计费", "分润", "隐私", "可见", "展示条件"),
    },
    {
        "category": "问题复盘",
        "wiki_type": "retrospective",
        "target_dir": "retrospectives",
        "keywords": ("根因", "原因", "复盘", "预防", "排查", "定位", "修复", "影响范围"),
    },
    {
        "category": "版本依据",
        "wiki_type": "operation",
        "target_dir": "operations",
        "keywords": ("版本", "上线", "提测", "验收", "测试报告", "发布", "范围调整"),
    },
    {
        "category": "客户洞察",
        "wiki_type": "operation",
        "target_dir": "operations",
        "keywords": ("客户", "行业", "场景", "上架", "销售", "反馈", "客诉"),
    },
    {
        "category": "方案沉淀",
        "wiki_type": "operation",
        "target_dir": "operations",
        "keywords": ("方案", "流程", "配置", "处理方式", "协作", "评审", "设计", "交互"),
    },
    {
        "category": "PRD 素材",
        "wiki_type": "operation",
        "target_dir": "operations",
        "keywords": ("需求", "背景", "约束", "验收标准", "竞品", "用户场景"),
    },
]

LOW_VALUE_KEYWORDS = ("待处理", "跟进", "提醒", "安排", "确认结果", "待确认", "明日计划")
CONFIRMED_KEYWORDS = ("已确认", "确定", "结论", "规则", "方案", "复盘", "根因", "验收重点")
OPEN_STATUSES = ("待处理", "处理中", "进行中", "待确认")


def compact_text(value: Any, limit: int = 900) -> str:
    text = str(value or "").strip()
    text = re.sub(r"\s+", " ", text)
    return text[:limit]


def record_text(record: dict[str, Any]) -> str:
    fields = [
        record.get("title"),
        record.get("status"),
        record.get("priority"),
        record.get("todo_type"),
        record.get("planned_version"),
        record.get("version"),
        record.get("progress"),
        record.get("risk"),
        record.get("next_step"),
        record.get("body"),
    ]
    return "\n".join(str(field or "") for field in fields)


def classify(text: str, entity_type: str) -> tuple[dict[str, Any] | None, list[str], float]:
    matches: list[tuple[dict[str, Any], list[str]]] = []
    for rule in CATEGORY_RULES:
        hit = [keyword for keyword in rule["keywords"] if keyword in text]
        if rule["category"] == "版本依据" and re.search(r"\bV\d+(?:\.\d+){1,3}\b", text, flags=re.IGNORECASE):
            hit.append("版本号")
        if hit:
            matches.append((rule, hit))
    if not matches:
        return None, [], 0.0

    rule, keywords = max(matches, key=lambda item: len(item[1]))
    confidence = min(0.95, 0.45 + len(keywords) * 0.08)
    if any(keyword in text for keyword in CONFIRMED_KEYWORDS):
        confidence += 0.1
    if entity_type in {"issue", "todo"} and any(keyword in text for keyword in LOW_VALUE_KEYWORDS):
        confidence -= 0.08
    return rule, keywords, round(max(0.25, min(confidence, 0.95)), 2)


def should_skip(record: dict[str, Any], text: str, confidence: float, min_confidence: float) -> bool:
    title = str(record.get("title") or "")
    body = str(record.get("body") or "")
    next_step = str(record.get("next_step") or "")
    status = str(record.get("status") or "")
    entity_type = str(record.get("_entity_type") or "")
    if confidence < min_confidence:
        return True
    if len(title + body + next_step) < 12:
        return True
    if any(keyword in title for keyword in ("打开", "刷新", "生成日报")):
        return True
    if entity_type == "todo" and status in OPEN_STATUSES:
        has_durable_signal = confidence >= 0.75 or any(keyword in text for keyword in CONFIRMED_KEYWORDS)
        if not has_durable_signal:
            return True
    return False


def build_content(date_value: str, record: dict[str, Any], category: str, reasons: list[str]) -> str:
    lines = [
        f"## 归档摘要",
        "",
        f"- 日期：{date_value}",
        f"- 来源类型：{record.get('_entity_type', '[未知]')}",
        f"- 来源 ID：`{record.get('id', '[未知]')}`",
        f"- 建议分类：{category}",
        f"- 状态：{record.get('status') or '[未填写]'}",
        f"- 优先级：{record.get('priority') or '[未填写]'}",
        "",
        "## 可复用信息",
        "",
        f"- 标题：{record.get('title') or '[未命名]'}",
    ]
    if record.get("next_step"):
        lines.append(f"- 当前进展/下一步：{record.get('next_step')}")
    if record.get("version") or record.get("planned_version"):
        lines.append(f"- 关联版本：{record.get('version') or record.get('planned_version')}")
    if record.get("customer_id"):
        lines.append(f"- 关联客户：{record.get('customer_id')}")
    lines.extend(
        [
            "",
            "## 来源摘录",
            "",
            compact_text(record.get("body") or record.get("progress") or record.get("risk") or record.get("next_step") or ""),
            "",
            "## 归档理由",
            "",
        ]
    )
    lines.extend(f"- {reason}" for reason in reasons)
    lines.extend(
        [
            "",
            "## 待确认点",
            "",
            "- 是否需要合并到已有 Wiki 页面",
            "- 是否需要补充关联需求、版本或客户场景",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def iter_source_records(context: dict[str, Any]) -> list[dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}

    for entity_type, items in context.get("records_updated_or_created_today", {}).items():
        for item in items or []:
            if not item or not item.get("id"):
                continue
            item = dict(item)
            item["_entity_type"] = entity_type
            records[f"{entity_type}:{item['id']}"] = item

    for event in context.get("events", []):
        record = event.get("record")
        entity_type = event.get("entity_type")
        if record and entity_type and record.get("id"):
            record = dict(record)
            record["_entity_type"] = entity_type
            record["_event_id"] = event.get("id")
            records.setdefault(f"{entity_type}:{record['id']}", record)

    return list(records.values())


def generate_candidates(root: Path, wiki_root: Path, date_value: str, min_confidence: float, max_candidates: int) -> dict[str, Any]:
    context = collect_context(root, date_value)
    candidates = []
    seen_titles: set[str] = set()
    for record in iter_source_records(context):
        text = record_text(record)
        rule, keywords, confidence = classify(text, record.get("_entity_type", ""))
        if not rule or should_skip(record, text, confidence, min_confidence):
            continue
        title = str(record.get("title") or "未命名归档候选").strip()
        title_key = re.sub(r"\s+", "", title.lower())
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        index = len(candidates) + 1
        candidate_id = f"archive-{date_value.replace('-', '')}-{index:03d}"
        reasons = [
            f"命中关键词：{', '.join(keywords)}",
            "内容可能对后续 PRD、版本说明、问题复盘或产品规则判断有复用价值",
        ]
        candidate = {
            "id": candidate_id,
            "title": title,
            "category": rule["category"],
            "wiki_type": rule["wiki_type"],
            "target_dir": str((wiki_root / rule["target_dir"]).as_posix()),
            "confidence": confidence,
            "source_refs": [
                {
                    "source": "product-work",
                    "entity_type": record.get("_entity_type"),
                    "entity_id": record.get("id"),
                    "event_id": record.get("_event_id", ""),
                    "date": date_value,
                }
            ],
            "reasons": reasons,
            "suggested_content": build_content(date_value, record, rule["category"], reasons),
            "questions": ["是否归档", "是否合并到已有 Wiki 页面", "分类是否准确"],
            "search_terms": [title, *keywords],
            "decision": "pending",
        }
        candidates.append(candidate)
        if max_candidates and len(candidates) >= max_candidates:
            break

    return {
        "date": date_value,
        "generated_at": dt.datetime.now().astimezone().replace(microsecond=0).isoformat(),
        "product_work_root": str(root.resolve()),
        "wiki_root": str(wiki_root.resolve()),
        "candidates": candidates,
    }


def render_markdown(data: dict[str, Any]) -> str:
    lines = [
        f"# Wiki 归档候选清单（{data['date']}）",
        "",
        f"- 生成时间：{data['generated_at']}",
        f"- 候选数量：{len(data.get('candidates', []))}",
        "- 默认动作：待确认，不自动写入 Wiki",
        "",
    ]
    if not data.get("candidates"):
        lines.append("今日暂无高置信度 Wiki 归档候选。")
        return "\n".join(lines) + "\n"

    for item in data["candidates"]:
        lines.extend(
            [
                f"## {item['id']}：{item['title']}",
                "",
                f"- 建议分类：{item['category']}",
                f"- Wiki 类型：`{item['wiki_type']}`",
                f"- 建议归档位置：`{item['target_dir']}`",
                f"- 置信度：{item['confidence']}",
                f"- 建议操作：归档 / 合并到已有 Wiki / 修改分类 / 暂不归档",
                "- 来源："
            ]
        )
        for ref in item["source_refs"]:
            lines.append(f"  - {ref['entity_type']} `{ref['entity_id']}`，日期 {ref['date']}")
        lines.extend(["- 归档理由："])
        for reason in item["reasons"]:
            lines.append(f"  - {reason}")
        lines.extend(
            [
                "- 待确认点：",
                "  - 是否需要合并到已有 Wiki 页面",
                "  - 是否需要补充关联需求、版本或客户场景",
                "",
                "### 建议写入内容",
                "",
                item["suggested_content"].strip(),
                "",
            ]
        )
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--date", default=today_iso())
    parser.add_argument("--output-dir", default="./docs/product-work/reports/wiki-archive-suggestions")
    parser.add_argument("--min-confidence", type=float, default=0.6)
    parser.add_argument("--max-candidates", type=int, default=20)
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    data = generate_candidates(Path(args.root), Path(args.wiki_root), args.date, args.min_confidence, args.max_candidates)

    json_path = output_dir / f"wiki-archive-candidates-{args.date}.json"
    md_path = output_dir / f"wiki-archive-candidates-{args.date}.md"
    context_path = output_dir / f"daily-context-{args.date}.json"

    context = collect_context(Path(args.root), args.date)
    context_path.write_text(json.dumps(context, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(data), encoding="utf-8")

    print(json_path)
    print(md_path)
    print(context_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
