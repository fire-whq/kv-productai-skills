#!/usr/bin/env python3
"""Run structural checks on a generated local Markdown PRD."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


FULL_REQUIRED_HEADINGS = [
    "## 0. 基本信息",
    "## 1. 摘要",
    "## 2. 背景与目标",
    "## 3. 需求方案",
    "## 4. 规则与流程",
    "## 5. 验收标准",
    "## 6. 影响范围",
    "## 7. 建议补充模块（待确认）",
    "## 8. 下一步建议",
    "## 9. Addendum / 来源与关联文档",
]

LITE_REQUIRED_HEADINGS = [
    "## 0. 基本信息",
    "## 1. 摘要",
    "## 2. 背景与目标",
    "## 3. 改动范围",
    "## 4. 规则与流程",
    "## 5. 验收标准",
    "## 6. 影响范围",
    "## 7. 建议补充模块（待确认）",
    "## 8. 下一步建议",
    "## 9. Addendum / 来源与关联文档",
]

CLIENT_REQUIRED_HEADINGS = [
    "## 1. 基本信息",
    "## 2. 背景与目标",
    "## 3. 范围说明",
    "## 4. 需求说明",
    "## 5. 原型截图",
    "## 6. 验收标准",
    "## 7. 影响范围",
    "## 8. 开放问题",
    "## 9. 变更记录",
]

CLIENT_FIRST_REQUIREMENT_HEADING = {
    "web": "### 4.1 功能路径与权限",
    "app": "### 4.1 功能入口与适用范围",
    "mixed": "### 4.1 Web 端需求",
    "generic": "### 4.1 功能规则",
}

DUPLICATE_HANDOFF_HEADINGS = [
    "原型字段说明",
    "原型回写字段",
    "页面字段交接",
    "原型字段交接",
]

BUZZWORDS = ["赋能", "闭环", "抓手", "智能化", "体验升级", "降本增效"]
FORBIDDEN_PRD_HEADINGS = [
    "## 竞品分析",
    "## 市场与竞品",
    "## 市场和竞品",
    "## 竞品与替代方案",
    "### 竞品分析",
    "### 竞品与替代方案",
]


def detect_profile(text: str) -> str:
    if "PRD 类型|lite" in text or "PRD 类型|{{PROFILE}}" in text:
        return "lite"
    return "standard"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prd")
    parser.add_argument(
        "--allow-placeholders",
        action="store_true",
        help="Do not fail when template placeholders remain.",
    )
    parser.add_argument(
        "--profile",
        choices=["auto", "lite", "standard", "full"],
        default="auto",
        help="Validation profile. auto detects lite documents from the basic-info table.",
    )
    args = parser.parse_args()

    path = Path(args.prd).resolve()
    if not path.is_file():
        raise SystemExit(f"PRD does not exist: {path}")
    text = path.read_text(encoding="utf-8")
    profile = detect_profile(text) if args.profile == "auto" else args.profile
    errors: list[str] = []
    warnings: list[str] = []

    if not re.match(r"^# P\d{4,}\s+.+\s+PRD$", text.splitlines()[0]):
        errors.append("Title must start with a P0001-style ID and end with PRD.")

    is_client_structure = "端类型|" in text
    required_headings = (
        CLIENT_REQUIRED_HEADINGS
        if is_client_structure
        else (LITE_REQUIRED_HEADINGS if profile == "lite" else FULL_REQUIRED_HEADINGS)
    )
    for heading in required_headings:
        if heading not in text:
            errors.append(f"Missing required heading: {heading}")

    if "方案确认|已确认" not in text:
        errors.append("PRD must indicate the solution brief was confirmed before generation.")
    if "所属功能|" not in text:
        errors.append("PRD must identify the single feature it covers.")

    if is_client_structure:
        match = re.search(r"\|端类型\|([^|\n]+)\|", text)
        client = match.group(1).strip() if match else ""
        if client not in CLIENT_FIRST_REQUIREMENT_HEADING:
            errors.append("Client type must be one of: web, app, mixed, generic.")
        elif CLIENT_FIRST_REQUIREMENT_HEADING[client] not in text:
            errors.append(
                f"Missing first requirement subsection for client type {client}: "
                f"{CLIENT_FIRST_REQUIREMENT_HEADING[client]}"
            )

        screenshot_pos = text.find("## 5. 原型截图")
        acceptance_pos = text.find("## 6. 验收标准")
        if screenshot_pos < 0 or acceptance_pos < 0 or screenshot_pos > acceptance_pos:
            errors.append("Prototype screenshots must appear before acceptance criteria.")

        duplicate_hits = [heading for heading in DUPLICATE_HANDOFF_HEADINGS if heading in text]
        if duplicate_hits:
            errors.append(
                "Prototype backfill must update existing requirement tables, not add duplicate sections: "
                + ", ".join(duplicate_hits)
            )

        unchanged_rows = [
            line
            for line in text.splitlines()
            if line.startswith("|")
            and any(marker in line for marker in ("|保持现有|", "|保持现状|", "|不变|"))
        ]
        if unchanged_rows:
            warnings.append(
                f"{len(unchanged_rows)} unchanged field row(s) found; omit unchanged items from client PRDs."
            )

    for heading in FORBIDDEN_PRD_HEADINGS:
        if heading in text:
            errors.append(
                f"Competitor analysis must be stored as a separate document, not in the PRD: {heading}"
            )

    placeholders = text.count("[待补充]") + text.count("[待确认]")
    if placeholders and not args.allow_placeholders:
        errors.append(f"{placeholders} unresolved placeholders remain.")
    elif placeholders:
        warnings.append(f"{placeholders} unresolved placeholders remain.")

    if "```gherkin" not in text:
        errors.append("No Gherkin acceptance criteria block found.")
    if "```mermaid" not in text and "无复杂流程变化" not in text:
        warnings.append("No Mermaid diagram or explicit '无复杂流程变化' note found.")
    if "```mermaid" in text:
        missing_classes = [
            name
            for name in ("classDef existing", "classDef modified", "classDef added")
            if name not in text
        ]
        if missing_classes:
            warnings.append(
                "Mermaid diagram should color-code existing/modified/added logic: "
                + ", ".join(missing_classes)
            )

    long_paragraphs = [
        line
        for line in text.splitlines()
        if len(line) > 220
        and not line.startswith("|")
        and not line.startswith("#")
        and not line.startswith("```")
    ]
    if long_paragraphs:
        warnings.append(f"{len(long_paragraphs)} long paragraph line(s) may be hard to read.")

    buzzword_hits = sorted({word for word in BUZZWORDS if word in text})
    if buzzword_hits:
        warnings.append(f"Potentially vague buzzwords found: {', '.join(buzzword_hits)}.")

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print(f"FAIL: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"PASS: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
