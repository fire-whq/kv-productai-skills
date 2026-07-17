#!/usr/bin/env python3
"""Import the JimiLife product panorama document as linked Wiki pages."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rebuild_index import build_catalog
from wiki_common import (
    activity_score,
    checksum,
    ensure_structure,
    format_related_links,
    now_iso,
    page_path,
    redact_sensitive,
    render_page,
    tier_for_score,
)


SOURCE_ID = "jimilife-product-panorama-2026-06-22"
SOURCE_DATE = "2026-06-22T00:00:00+08:00"
MASTER_ID = "operation-jimilife-product-panorama-20260622"


def section(text: str, start: str, end: str | None = None) -> str:
    start_at = text.index(start)
    if end is None:
        return text[start_at:].strip()
    end_at = text.index(end, start_at)
    return text[start_at:end_at].strip()


def combine(text: str, ranges: list[tuple[str, str | None]]) -> str:
    return "\n\n---\n\n".join(section(text, start, end) for start, end in ranges)


def write_page(
    root: Path,
    *,
    wiki_id: str,
    title: str,
    entity_type: str,
    content: str,
    tags: list[str],
    aliases: list[str] | None = None,
    related_ids: list[str] | None = None,
    status: str = "",
    priority: str = "",
) -> Path:
    synced_at = now_iso()
    meta: dict[str, object] = {
        "wiki_id": wiki_id,
        "title": title,
        "entity_type": entity_type,
        "source_system": "manual-document",
        "source_id": SOURCE_ID,
        "source_url": "docs/原始资料/JimiLife 产品全景介绍 (1).md",
        "status": status,
        "priority": priority,
        "created_at": SOURCE_DATE,
        "updated_at": SOURCE_DATE,
        "synced_at": synced_at,
        "tags": tags,
        "aliases": aliases or [],
        "related_ids": related_ids or [],
        "content_checksum": checksum(content),
    }
    if entity_type in {"requirement", "requirement-pool"}:
        score = activity_score(SOURCE_DATE, status, priority)
        meta["activity_score"] = score
        meta["activity_tier"] = tier_for_score(score)

    target = page_path(root, meta)
    links = format_related_links(root, meta["related_ids"], target)
    body = (
        f"# {title}\n\n"
        "## 来源\n\n"
        "- 来源系统：人工产品资料\n"
        f"- 来源 ID：{SOURCE_ID}\n"
        "- 原始文件：`docs/原始资料/JimiLife 产品全景介绍 (1).md`\n"
        f"- 资料日期：2026-06-22\n\n"
        "## 完整内容\n\n"
        f"{content.strip()}\n\n"
        "## 关系与检索线索\n\n"
        f"{links}\n"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_page(meta, body), encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        default="./docs/原始资料/JimiLife 产品全景介绍 (1).md",
    )
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    args = parser.parse_args()

    source_path = Path(args.source).resolve()
    root = Path(args.wiki_root).resolve()
    ensure_structure(root)

    original = source_path.read_text(encoding="utf-8")
    # Normalize escaped periods before redaction so Markdown-formatted emails
    # such as ``name@gmail\.com`` cannot bypass the sensitive-data filter.
    normalized = original.replace("\\.", ".")
    redacted = str(redact_sensitive(normalized))

    snapshot = root / "sources" / "manual" / f"{SOURCE_ID}.md"
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(redacted.rstrip() + "\n", encoding="utf-8")

    pages = [
        {
            "wiki_id": MASTER_ID,
            "title": "JimiLife 产品全景（2026-06-22）",
            "entity_type": "operation",
            "content": redacted,
            "tags": [
                "JimiLife",
                "产品全景",
                "APP",
                "IoT",
                "SaaS",
                "PaaS",
                "宠物定位器",
                "智能戒指",
                "IPC",
            ],
            "aliases": ["JimiLife 产品全景介绍", "JimiLife 平台产品资料"],
            "related_ids": [
                "operation-jimilife-product-lines-20260622",
                "version-jimilife-app-release-matrix-20260622",
                "version-jimilife-paas-release-matrix-20260622",
                "operation-jimilife-customer-customization-20260622",
                "operation-jimilife-market-user-scenarios-20260622",
                "business-rule-jimilife-commercial-pricing-20260622",
                "business-rule-jimilife-platform-rules-20260622",
                "requirement-pool-jimilife-ai-roadmap-20260622",
            ],
        },
        {
            "wiki_id": "operation-jimilife-product-lines-20260622",
            "title": "JimiLife 产品生态与核心产品线",
            "entity_type": "operation",
            "content": combine(
                redacted,
                [
                    ("## 一、产品概述", "## 二、核心产品线"),
                    ("## 二、核心产品线", "## 三、版本信息"),
                ],
            ),
            "tags": ["产品生态", "APP", "IoT", "SaaS", "PaaS", "设备型号"],
            "aliases": ["JimiLife 产品线", "JimiLife 产品矩阵"],
            "related_ids": [MASTER_ID, "business-rule-jimilife-platform-rules-20260622"],
        },
        {
            "wiki_id": "version-jimilife-app-release-matrix-20260622",
            "title": "JimiLife APP 版本进度（截至 2026-06-22）",
            "entity_type": "version",
            "content": section(redacted, "## 三、版本信息", "### PaaS 版本进度"),
            "tags": ["APP版本", "版本进度", "V2.10.5", "V2.10.6", "V2.11.0"],
            "aliases": ["JimiLife APP 版本矩阵"],
            "related_ids": [MASTER_ID, "version-jimilife-paas-release-matrix-20260622"],
        },
        {
            "wiki_id": "version-jimilife-paas-release-matrix-20260622",
            "title": "JimiLife PaaS 版本进度（截至 2026-06-22）",
            "entity_type": "version",
            "content": section(redacted, "### PaaS 版本进度", "## 四、技术架构"),
            "tags": ["PaaS版本", "版本进度", "漫游切换", "WiFi缓存", "轨迹过滤"],
            "aliases": ["JimiLife PaaS 版本矩阵"],
            "related_ids": [MASTER_ID, "version-jimilife-app-release-matrix-20260622"],
        },
        {
            "wiki_id": "operation-jimilife-customer-customization-20260622",
            "title": "JimiLife 客户定制项目与接入路径",
            "entity_type": "operation",
            "content": combine(
                redacted,
                [
                    ("## 五、客户与定制项目", "## 六、产品团队"),
                    ("### 8.5 客户接入路径", "### 8.6 定价策略对比"),
                ],
            ),
            "tags": ["客户定制", "Orbit", "Beloved", "AQUITOYDOG", "SIG", "接入路径"],
            "aliases": ["JimiLife 定制项目", "客户接入路径"],
            "related_ids": [MASTER_ID, "business-rule-jimilife-commercial-pricing-20260622"],
        },
        {
            "wiki_id": "operation-jimilife-market-user-scenarios-20260622",
            "title": "JimiLife 市场、用户画像与溜宠场景",
            "entity_type": "operation",
            "content": section(redacted, "### 8.1 市场概况与用户画像", "### 8.4 商业模式对比"),
            "tags": ["市场规模", "用户画像", "溜宠场景", "定位精度", "刷新频率"],
            "aliases": ["宠物可穿戴市场", "溜宠场景分析"],
            "related_ids": [MASTER_ID, "requirement-pool-jimilife-ai-roadmap-20260622"],
        },
        {
            "wiki_id": "business-rule-jimilife-commercial-pricing-20260622",
            "title": "JimiLife 商业模式、分润与定价规则",
            "entity_type": "business-rule",
            "content": section(redacted, "### 8.4 商业模式对比", "### 8.8 多语言支持完整列表"),
            "tags": ["商业模式", "订阅分润", "平台导入费", "定价", "提现费率", "型号规则"],
            "aliases": ["JimiLife 分润规则", "JimiLife 定价策略"],
            "related_ids": [MASTER_ID, "operation-jimilife-customer-customization-20260622"],
        },
        {
            "wiki_id": "business-rule-jimilife-platform-rules-20260622",
            "title": "JimiLife 平台架构、区域差异与命名规则",
            "entity_type": "business-rule",
            "content": combine(
                redacted,
                [
                    ("## 四、技术架构", "## 五、客户与定制项目"),
                    ("## 七、命名规范", "## 八、LLM Wiki 补充内容"),
                    ("### 8.8 多语言支持完整列表", "### 8.10 AI 规划路线"),
                ],
            ),
            "tags": ["多节点", "设备通信", "国内版", "海外版", "多语言", "命名规范", "项目别名"],
            "aliases": ["JimiLife 技术架构", "JimiLife 项目名称历史"],
            "related_ids": [MASTER_ID, "operation-jimilife-product-lines-20260622"],
        },
        {
            "wiki_id": "requirement-pool-jimilife-ai-roadmap-20260622",
            "title": "JimiLife AI 产品规划路线",
            "entity_type": "requirement-pool",
            "content": section(redacted, "### 8.10 AI 规划路线"),
            "tags": ["AI规划", "智能戒指AI", "宠物定位器AI", "虚拟宠物", "行为识别", "健康趋势"],
            "aliases": ["JimiLife AI Roadmap"],
            "related_ids": [MASTER_ID, "operation-jimilife-market-user-scenarios-20260622"],
            "status": "规划中",
            "priority": "",
        },
    ]

    written = [write_page(root, **page) for page in pages]
    catalog = build_catalog(root)
    (root / "indexes" / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"snapshot={snapshot}")
    for path in written:
        print(f"page={path}")
    print(f"catalog_pages={len(catalog)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
