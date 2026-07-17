#!/usr/bin/env python3
"""Shared helpers for the JimiLife Markdown LLM Wiki."""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import os
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable


TIERED_TYPES = {
    "requirement": "requirements",
    "requirement-pool": "requirement-pool",
}
STATE_TYPES = {}
PLAIN_TYPES = {
    "version": "versions",
    "business-rule": "business-rules",
    "operation": "operations",
    "retrospective": "retrospectives",
}
TIERS = ("hot", "warm", "cold")
STATE_DIRS = ("active", "done", "archived")
REQUIRED_META = ("wiki_id", "title", "entity_type", "source_system", "source_id", "updated_at")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().replace(microsecond=0).isoformat()


def safe_slug(value: str, fallback: str = "untitled") -> str:
    value = unicodedata.normalize("NFKC", value).strip().lower()
    value = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", value, flags=re.UNICODE)
    value = re.sub(r"-{2,}", "-", value).strip("-_.")
    return (value[:120] or fallback).lower()


def safe_title_stem(value: str, fallback: str = "未命名文档") -> str:
    """Create a readable Markdown filename from a page title."""
    value = unicodedata.normalize("NFKC", value).strip()
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value)
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"-{2,}", "-", value).strip(" .-")
    return value[:120].rstrip(" .-") or fallback


def parse_date(value: Any) -> dt.datetime | None:
    if not value:
        return None
    raw = str(value).strip().replace("/", "-")
    candidates = [raw, raw.replace(" ", "T")]
    for candidate in candidates:
        try:
            parsed = dt.datetime.fromisoformat(candidate.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            return parsed
        except ValueError:
            pass
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(raw, fmt).replace(tzinfo=dt.timezone.utc)
        except ValueError:
            pass
    return None


def activity_score(
    updated_at: Any,
    status: Any = "",
    priority: Any = "",
    iteration_id: Any = "",
    access_count: int = 0,
    last_accessed_at: Any = "",
) -> int:
    updated = parse_date(updated_at)
    today = dt.datetime.now(dt.timezone.utc)
    days = 99999 if not updated else max(0, (today - updated.astimezone(dt.timezone.utc)).days)
    freshness = 50 if days <= 30 else 35 if days <= 90 else 20 if days <= 180 else 10 if days <= 365 else 0

    status_text = str(status or "").lower()
    active_words = ("规划", "评审", "开发", "测试", "进行", "处理中", "待办", "open", "progress", "develop")
    done_words = ("已上线", "已完成", "已实现", "完成", "关闭", "归档", "closed", "done", "released")
    if any(word in status_text for word in done_words):
        status_score = 5
    elif any(word in status_text for word in active_words):
        status_score = 25
    else:
        status_score = 10

    priority_text = str(priority or "").lower()
    if any(word in priority_text for word in ("high", "urgent", "紧急", "高")):
        priority_score = 10
    elif any(word in priority_text for word in ("middle", "medium", "中")):
        priority_score = 5
    else:
        priority_score = 0

    relation_score = 10 if str(iteration_id or "").strip() else 0
    access_score = min(12, max(0, int(access_count)) * 3)
    accessed = parse_date(last_accessed_at)
    if accessed:
        access_days = max(0, (today - accessed.astimezone(dt.timezone.utc)).days)
        access_score += 8 if access_days <= 30 else 4 if access_days <= 90 else 0

    return min(100, freshness + status_score + priority_score + relation_score + access_score)


def tier_for_score(score: int) -> str:
    return "hot" if score >= 60 else "warm" if score >= 30 else "cold"


def json_scalar(value: Any) -> str:
    if value is None:
        return '""'
    if isinstance(value, (bool, int, float, list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return json.dumps(str(value), ensure_ascii=False)


def render_page(meta: dict[str, Any], body: str) -> str:
    lines = ["---"]
    preferred = [
        "wiki_id", "title", "entity_type", "source_system", "source_id", "source_url",
        "workspace_id", "status", "priority", "owner", "creator", "iteration_id",
        "todo_type", "planned_date", "due_at", "reminder_at", "completed_at", "version",
        "version_progress", "target_release_date", "tapd_version_id",
        "customer_name", "sales_owner", "planned_month", "planned_version",
        "created_at", "updated_at", "synced_at", "activity_score", "activity_tier",
        "tags", "aliases", "related_ids", "content_checksum",
    ]
    emitted: set[str] = set()
    for key in preferred:
        if key in meta:
            lines.append(f"{key}: {json_scalar(meta[key])}")
            emitted.add(key)
    for key in sorted(set(meta) - emitted):
        lines.append(f"{key}: {json_scalar(meta[key])}")
    lines.extend(["---", "", body.rstrip(), ""])
    return "\n".join(lines)


def markdown_link_label(value: Any) -> str:
    return str(value or "").replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def format_related_links(root: Path, related_ids: Iterable[Any], current_path: Path | None = None) -> str:
    """Render stable wiki_id relations as readable Markdown links."""
    lines: list[str] = []
    start = current_path.parent if current_path else root
    for related_id in related_ids:
        wiki_id = str(related_id or "").strip()
        if not wiki_id:
            continue
        target = find_page_by_id(root, wiki_id)
        if not target:
            lines.append(f"- `{wiki_id}`（未找到对应页面）")
            continue
        meta, _ = read_page(target)
        title = markdown_link_label(meta.get("title") or wiki_id)
        rel_path = os.path.relpath(target, start=start).replace(os.sep, "/")
        lines.append(f"- [{title}](<{rel_path}>)（`{wiki_id}`）")
    return "\n".join(lines) if lines else "- [无已知关联页面]"


def parse_scalar(value: str) -> Any:
    value = value.strip()
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value.strip("\"'")


def parse_page(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}, text
    meta: dict[str, Any] = {}
    for line in text[4:end].splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = parse_scalar(value)
    return meta, text[end + 5 :]


def read_page(path: Path) -> tuple[dict[str, Any], str]:
    return parse_page(path.read_text(encoding="utf-8"))


def page_dir(root: Path, entity_type: str, tier: str | None = None) -> Path:
    if entity_type in TIERED_TYPES:
        return root / TIERED_TYPES[entity_type] / (tier or "cold")
    if entity_type in STATE_TYPES:
        return root / STATE_TYPES[entity_type] / (tier or "active")
    if entity_type in PLAIN_TYPES:
        return root / PLAIN_TYPES[entity_type]
    raise ValueError(f"Unsupported entity type: {entity_type}")


def state_dir_for(entity_type: str, status: Any = "") -> str:
    _ = entity_type, status
    return "active"


def page_path(root: Path, meta: dict[str, Any]) -> Path:
    entity_type = str(meta["entity_type"])
    if entity_type in TIERED_TYPES:
        tier = str(meta.get("activity_tier", "cold"))
    elif entity_type in STATE_TYPES:
        tier = state_dir_for(entity_type, meta.get("status"))
    else:
        tier = None
    return page_dir(root, entity_type, tier) / f"{safe_title_stem(str(meta.get('title') or ''))}.md"


def resolve_page_path(root: Path, meta: dict[str, Any], current_path: Path | None = None) -> Path:
    """Resolve a readable title-based path without overwriting another page."""
    candidate = page_path(root, meta)
    if current_path and candidate == current_path:
        return candidate
    if not candidate.exists():
        return candidate
    existing_meta, _ = read_page(candidate)
    if str(existing_meta.get("wiki_id") or "") == str(meta.get("wiki_id") or ""):
        return candidate
    stem = candidate.stem
    for index in range(2, 1000):
        alternative = candidate.with_name(f"{stem}-{index}.md")
        if current_path and alternative == current_path:
            return alternative
        if not alternative.exists():
            return alternative
        alternative_meta, _ = read_page(alternative)
        if str(alternative_meta.get("wiki_id") or "") == str(meta.get("wiki_id") or ""):
            return alternative
    raise RuntimeError(f"Too many pages share the title: {meta.get('title')}")


def iter_pages(root: Path) -> Iterable[Path]:
    excluded = {"assets", "sources", "indexes", "errors", ".state"}
    for path in root.rglob("*.md"):
        if path.name == "_index.md" or any(part in excluded for part in path.relative_to(root).parts):
            continue
        yield path


def ensure_structure(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    labels = {
        "requirements": "历史需求",
        "requirement-pool": "TAPD 历史需求池",
        "versions": "版本与迭代",
        "business-rules": "业务规则",
        "operations": "运营资料",
        "retrospectives": "复盘",
    }
    for dirname in TIERED_TYPES.values():
        for tier in TIERS:
            directory = root / dirname / tier
            directory.mkdir(parents=True, exist_ok=True)
            index = directory / "_index.md"
            if not index.exists():
                index.write_text(
                    f"# {labels[dirname]} / {tier}\n\n"
                    f"本目录保存活跃度层级为 `{tier}` 的{labels[dirname]}页面。\n",
                    encoding="utf-8",
                )
    for dirname in STATE_TYPES.values():
        for state_dir in STATE_DIRS:
            directory = root / dirname / state_dir
            directory.mkdir(parents=True, exist_ok=True)
            index = directory / "_index.md"
            if not index.exists():
                index.write_text(
                    f"# {labels[dirname]} / {state_dir}\n\n"
                    f"本目录保存状态目录为 `{state_dir}` 的{labels[dirname]}页面。\n",
                    encoding="utf-8",
                )
    for dirname in PLAIN_TYPES.values():
        directory = root / dirname
        directory.mkdir(parents=True, exist_ok=True)
        index = directory / "_index.md"
        if not index.exists():
            index.write_text(f"# {labels[dirname]}\n\n本目录保存{labels[dirname]}页面。\n", encoding="utf-8")
    for dirname in ("sources/tapd", "indexes", "errors", ".state"):
        (root / dirname).mkdir(parents=True, exist_ok=True)

    index_path = root / "_index.md"
    if not index_path.exists():
        index_path.write_text(
            "# JimiLife LLM Wiki\n\n"
            "本目录保存完整产品知识。TAPD 是流程事实源，Wiki 是可检索、可追溯的知识层。\n\n"
            "## 导航\n\n"
            "- 历史需求：`requirements/`\n"
            "- 版本迭代：`versions/`\n"
            "- TAPD 历史需求池：`requirement-pool/`\n"
            "- 业务规则：`business-rules/`\n"
            "- 运营资料：`operations/`\n"
            "- 复盘：`retrospectives/`\n",
            encoding="utf-8",
        )
    access_path = root / ".state" / "access.json"
    if not access_path.exists():
        access_path.write_text("{}\n", encoding="utf-8")
    error_book = root / "errors" / "error-book.md"
    if not error_book.exists():
        error_book.write_text(
            "# Error Book\n\n"
            "记录无法由确定性校验器自动修复的知识错误、根因、约束和验证状态。\n\n"
            "|日期|页面|现象|根因|约束/修复|验证|状态|\n"
            "|---|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )


class MarkdownHTMLParser(HTMLParser):
    BLOCKS = {"p", "div", "section", "article", "header", "footer", "table", "tr", "ul", "ol", "pre"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag in {"br", "hr"}:
            self.parts.append("\n")
        elif tag == "img":
            src = attrs_dict.get("src") or ""
            alt = attrs_dict.get("alt") or attrs_dict.get("title") or Path(src).name or "图片"
            if src:
                self.parts.append(f"\n![{alt}]({src})\n")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.parts.append("\n" + "#" * int(tag[1]) + " ")
        elif tag in self.BLOCKS:
            self.parts.append("\n")
        elif tag == "a":
            self.href = attrs_dict.get("href")

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.parts.append(f" ({self.href})")
            self.href = None
        elif tag in self.BLOCKS or tag.startswith("h"):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def markdown(self) -> str:
        text = html.unescape("".join(self.parts)).replace("\xa0", " ")
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def html_to_markdown(value: Any) -> str:
    raw = str(value or "")
    parser = MarkdownHTMLParser()
    try:
        parser.feed(raw)
        return parser.markdown()
    except Exception:
        return re.sub(r"<[^>]+>", "", html.unescape(raw)).strip()


def extract_records(payload: Any, wrappers: tuple[str, ...]) -> list[dict[str, Any]]:
    current = payload
    if isinstance(current, dict) and "data" in current:
        current = current["data"]
    if isinstance(current, dict) and "data" in current:
        current = current["data"]
    if isinstance(current, dict):
        for key in ("items", "results", *wrappers):
            if key in current and isinstance(current[key], list):
                current = current[key]
                break
        else:
            current = [current]
    if not isinstance(current, list):
        return []

    records: list[dict[str, Any]] = []
    for item in current:
        if not isinstance(item, dict):
            continue
        record: Any = item
        for wrapper in wrappers:
            if isinstance(item.get(wrapper), dict):
                record = item[wrapper]
                break
        if isinstance(record, dict):
            records.append(record)
    return records


def checksum(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def redact_sensitive(value: Any) -> Any:
    """Mask common contact and identity patterns before knowledge persistence."""
    if isinstance(value, dict):
        return {key: redact_sensitive(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    if not isinstance(value, str):
        return value
    text = re.sub(
        r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w.-])",
        "[REDACTED_EMAIL]",
        value,
    )
    text = re.sub(r"(?<!\d)1[3-9]\d{9}(?!\d)", "[REDACTED_MOBILE]", text)
    text = re.sub(r"(?<!\d)\d{17}[\dXx](?!\d)", "[REDACTED_ID]", text)
    return text


def split_tags(value: Any) -> list[str]:
    if isinstance(value, list):
        parts = value
    else:
        parts = re.split(r"[,，;；|]", str(value or ""))
    result: list[str] = []
    for part in parts:
        tag = str(part).strip()
        if tag and tag not in result:
            result.append(tag)
    return result


def load_access(root: Path) -> dict[str, Any]:
    path = root / ".state" / "access.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_access(root: Path, data: dict[str, Any]) -> None:
    path = root / ".state" / "access.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_page_by_id(root: Path, wiki_id: str) -> Path | None:
    target = wiki_id.strip().lower()
    for path in iter_pages(root):
        meta, _ = read_page(path)
        if str(meta.get("wiki_id", "")).lower() == target:
            return path
    return None
