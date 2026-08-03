#!/usr/bin/env python3
"""Shared helpers for ProductAI product work management."""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import unicodedata
from pathlib import Path
from typing import Any, Iterable


DEFAULT_ROOT = Path("./docs/product-work")
DB_RELATIVE = Path("data/product-work.db")
WORK_ENTITY_TYPES = {
    "work-todo": "todo",
    "version-tracking": "version",
    "issues-and-requests": "issue",
    "request-pool": "request",
    "customer-customization": "customization",
}
RECORD_TABLES = {
    "todo": "todos",
    "version": "versions",
    "issue": "issues",
    "request": "requests",
    "customization": "customizations",
}
DONE_WORDS = ("已完成", "完成", "已关闭", "已发布", "已交付", "已归档", "done", "closed", "released", "delivered")
RISK_WORDS = ("风险", "阻塞", "延期", "逾期", "紧急", "待回复", "待发布", "测试中", "需求输出中", "异常", "失败")


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().replace(microsecond=0).isoformat()


def today() -> dt.date:
    return dt.datetime.now().astimezone().date()


def safe_slug(value: str, fallback: str = "item") -> str:
    value = unicodedata.normalize("NFKC", value or "").strip().lower()
    value = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", value, flags=re.UNICODE)
    value = re.sub(r"-{2,}", "-", value).strip("-_.")
    return (value[:120] or fallback).lower()


def parse_scalar(value: str) -> Any:
    value = value.strip()
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value.strip("\"'")


def parse_page(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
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


def parse_date(value: Any) -> dt.datetime | None:
    if not value:
        return None
    raw = str(value).strip().replace("/", "-")
    for candidate in (raw, raw.replace(" ", "T")):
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


def date_only(value: Any) -> str:
    parsed = parse_date(value)
    return parsed.date().isoformat() if parsed else ""


def normalize(value: Any) -> str:
    return str(value or "").strip()


def compact(value: str, limit: int = 220) -> str:
    text = " ".join(str(value or "").split())
    return text[:limit] + ("..." if len(text) > limit else "")


def meaningful_body(body: str) -> str:
    if "## 完整内容" in body:
        content = body.split("## 完整内容", 1)[1]
        if "## 关系与检索线索" in content:
            content = content.split("## 关系与检索线索", 1)[0]
        return content.strip()
    return body.strip()


def infer_next_step(body: str) -> str:
    for pattern in (r"下一步[：:]\s*([^\n|]+)", r"建议动作[：:]\s*([^\n|]+)", r"待确认问题[：:]\s*([^\n|]+)"):
        match = re.search(pattern, body)
        if match:
            return compact(match.group(1).strip().lstrip("-* "), 120)
    return ""


def risk_summary(status: str, priority: str, body: str, due_at: str = "", target_release_date: str = "") -> str:
    reasons: list[str] = []
    text = f"{status} {priority} {body}"
    if any(word in priority.lower() for word in ("p1", "high", "urgent", "紧急", "高")):
        reasons.append("高优先级")
    due = parse_date(due_at or target_release_date)
    if due and due.date() < today() and not is_done(status):
        reasons.append("已延期/逾期")
    if any(word in text for word in RISK_WORDS):
        reasons.append("存在风险/阻塞/异常线索")
    return "；".join(dict.fromkeys(reasons))


def is_done(status: str) -> bool:
    text = normalize(status).lower()
    return any(word.lower() in text for word in DONE_WORDS)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checksum_text(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()


def root_path(value: str | Path | None = None) -> Path:
    return Path(value or DEFAULT_ROOT).resolve()


def db_path(root: Path) -> Path:
    return root / DB_RELATIVE


def connect(root: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(root))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  sales_owner TEXT DEFAULT '',
  notes TEXT DEFAULT '',
  customer_type TEXT DEFAULT 'JimiLife 客户',
  attention_status TEXT DEFAULT '重点关注',
  app_release_status TEXT DEFAULT '未开始',
  device_count INTEGER DEFAULT 0,
  user_count INTEGER DEFAULT 0,
  metrics_updated_at TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS versions (
  id TEXT PRIMARY KEY,
  source_wiki_id TEXT UNIQUE,
  title TEXT NOT NULL,
  status TEXT DEFAULT '',
  priority TEXT DEFAULT '',
  progress TEXT DEFAULT '',
  planned_month TEXT DEFAULT '',
  target_release_date TEXT DEFAULT '',
  tapd_version_id TEXT DEFAULT '',
  risk TEXT DEFAULT '',
  prd_path TEXT DEFAULT '',
  next_step TEXT DEFAULT '',
  body TEXT DEFAULT '',
  source_path TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS issues (
  id TEXT PRIMARY KEY,
  source_wiki_id TEXT UNIQUE,
  title TEXT NOT NULL,
  status TEXT DEFAULT '',
  priority TEXT DEFAULT '',
  source_system TEXT DEFAULT '',
  source_id TEXT DEFAULT '',
  customer_id TEXT DEFAULT '',
  sales_owner TEXT DEFAULT '',
  planned_version TEXT DEFAULT '',
  next_step TEXT DEFAULT '',
  body TEXT DEFAULT '',
  source_path TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS requests (
  id TEXT PRIMARY KEY,
  source_wiki_id TEXT UNIQUE,
  title TEXT NOT NULL,
  status TEXT DEFAULT '',
  priority TEXT DEFAULT '',
  planned_month TEXT DEFAULT '',
  planned_version TEXT DEFAULT '',
  source_issue_ids TEXT DEFAULT '',
  customer_id TEXT DEFAULT '',
  next_step TEXT DEFAULT '',
  body TEXT DEFAULT '',
  source_path TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS todos (
  id TEXT PRIMARY KEY,
  source_wiki_id TEXT UNIQUE,
  title TEXT NOT NULL,
  status TEXT DEFAULT '',
  priority TEXT DEFAULT '',
  todo_type TEXT DEFAULT '',
  planned_date TEXT DEFAULT '',
  due_at TEXT DEFAULT '',
  reminder_at TEXT DEFAULT '',
  completed_at TEXT DEFAULT '',
  version TEXT DEFAULT '',
  customer_id TEXT DEFAULT '',
  sales_owner TEXT DEFAULT '',
  next_step TEXT DEFAULT '',
  body TEXT DEFAULT '',
  source_path TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS customizations (
  id TEXT PRIMARY KEY,
  source_wiki_id TEXT UNIQUE,
  title TEXT NOT NULL,
  status TEXT DEFAULT '',
  priority TEXT DEFAULT '',
  customer_id TEXT DEFAULT '',
  sales_owner TEXT DEFAULT '',
  version TEXT DEFAULT '',
  due_at TEXT DEFAULT '',
  next_step TEXT DEFAULT '',
  body TEXT DEFAULT '',
  source_path TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS attachments (
  id TEXT PRIMARY KEY,
  target_type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  file_path TEXT NOT NULL,
  original_name TEXT DEFAULT '',
  mime_type TEXT DEFAULT '',
  sha256 TEXT DEFAULT '',
  description TEXT DEFAULT '',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS relations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_type TEXT NOT NULL,
  source_id TEXT NOT NULL,
  relation_type TEXT NOT NULL,
  target_type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(source_type, source_id, relation_type, target_type, target_id)
);

CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_type TEXT NOT NULL,
  entity_type TEXT DEFAULT '',
  entity_id TEXT DEFAULT '',
  payload_json TEXT DEFAULT '{}',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS legacy_id_map (
  old_wiki_id TEXT PRIMARY KEY,
  entity_type TEXT NOT NULL,
  table_name TEXT NOT NULL,
  new_id TEXT NOT NULL,
  source_path TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS daily_reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_date TEXT NOT NULL UNIQUE,
  summary TEXT DEFAULT '',
  completed_text TEXT DEFAULT '',
  tomorrow_text TEXT DEFAULT '',
  suggestion_json TEXT DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_report_actions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_id INTEGER NOT NULL,
  entity_type TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  changes_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(report_id) REFERENCES daily_reports(id)
);

CREATE TABLE IF NOT EXISTS weekly_reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  period_start TEXT NOT NULL,
  period_end TEXT NOT NULL,
  title TEXT DEFAULT '',
  content TEXT DEFAULT '',
  status TEXT DEFAULT '草稿',
  revision INTEGER DEFAULT 1,
  source_context_json TEXT DEFAULT '{}',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE(period_start, period_end, revision)
);

CREATE TABLE IF NOT EXISTS weekly_report_actions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  report_id INTEGER NOT NULL,
  entity_type TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  changes_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(report_id) REFERENCES weekly_reports(id)
);

CREATE INDEX IF NOT EXISTS idx_todos_status_due ON todos(status, due_at);
CREATE INDEX IF NOT EXISTS idx_versions_status ON versions(status);
CREATE INDEX IF NOT EXISTS idx_issues_customer ON issues(customer_id, status);
CREATE INDEX IF NOT EXISTS idx_requests_plan ON requests(planned_month, planned_version, status);
CREATE INDEX IF NOT EXISTS idx_relations_source ON relations(source_type, source_id);
CREATE INDEX IF NOT EXISTS idx_relations_target ON relations(target_type, target_id);
CREATE INDEX IF NOT EXISTS idx_daily_report_actions_report ON daily_report_actions(report_id);
CREATE INDEX IF NOT EXISTS idx_weekly_reports_period ON weekly_reports(period_start, period_end, revision);
CREATE INDEX IF NOT EXISTS idx_weekly_report_actions_report ON weekly_report_actions(report_id);
"""


def init_storage(root: Path) -> None:
    for directory in (
        root / "data",
        root / "data" / "backups",
        root / "attachments",
        root / "dashboard",
        root / "dashboard" / "assets",
        root / "archive",
        root / "archive" / "migrated-markdown",
        root / "archive" / "old-work-dashboard",
    ):
        directory.mkdir(parents=True, exist_ok=True)
    with connect(root) as conn:
        conn.executescript(SCHEMA_SQL)
        ensure_columns(conn)
        add_event(conn, "init_storage", "", "", {"root": str(root)})


def ensure_columns(conn: sqlite3.Connection) -> None:
    """Apply additive migrations for databases created by earlier skill versions."""
    required = {
        "customers": {
            "customer_type": "TEXT DEFAULT 'JimiLife 客户'",
            "attention_status": "TEXT DEFAULT '重点关注'",
            "app_release_status": "TEXT DEFAULT '未开始'",
            "device_count": "INTEGER DEFAULT 0",
            "user_count": "INTEGER DEFAULT 0",
            "metrics_updated_at": "TEXT DEFAULT ''",
        },
        "versions": {"prd_path": "TEXT DEFAULT ''"},
        "requests": {"customer_id": "TEXT DEFAULT ''"},
    }
    for table, columns in required.items():
        existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        for name, definition in columns.items():
            if name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")


def add_event(conn: sqlite3.Connection, event_type: str, entity_type: str, entity_id: str, payload: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO events(event_type, entity_type, entity_id, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (event_type, entity_type, entity_id, json.dumps(payload, ensure_ascii=False, sort_keys=True), now_iso()),
    )


def upsert_customer(conn: sqlite3.Connection, name: str, sales_owner: str = "", notes: str = "") -> str:
    name = normalize(name)
    if not name or name in {"不适用", "信息待补充", "[不适用/未填写]"}:
        return ""
    customer_id = "cust-" + safe_slug(name, "customer")
    current = conn.execute(
        "SELECT id, sales_owner FROM customers WHERE id = ? OR name = ?", (customer_id, name)
    ).fetchone()
    if current:
        customer_id = current["id"]
        owner = sales_owner or current["sales_owner"] or ""
        conn.execute(
            "UPDATE customers SET sales_owner = ?, notes = COALESCE(NULLIF(?, ''), notes), updated_at = ? WHERE id = ?",
            (owner, notes, now_iso(), customer_id),
        )
    else:
        conn.execute(
            "INSERT INTO customers(id, name, sales_owner, notes, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (customer_id, name, sales_owner, notes, now_iso(), now_iso()),
        )
    return customer_id


def add_relation(
    conn: sqlite3.Connection,
    source_type: str,
    source_id: str,
    relation_type: str,
    target_type: str,
    target_id: str,
) -> None:
    if not source_id or not target_id or source_id == target_id:
        return
    conn.execute(
        """
        INSERT OR IGNORE INTO relations(source_type, source_id, relation_type, target_type, target_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (source_type, source_id, relation_type, target_type, target_id, now_iso()),
    )


def record_id(record_type: str, title: str, source_wiki_id: str = "") -> str:
    prefix = {"todo": "todo", "version": "ver", "issue": "issue", "request": "req", "customization": "custm"}[record_type]
    source = source_wiki_id or title
    return f"{prefix}-{safe_slug(source, safe_slug(title, 'item'))}"


def find_record(conn: sqlite3.Connection, record_type: str, identifier: str) -> sqlite3.Row | None:
    table = RECORD_TABLES[record_type]
    row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (identifier,)).fetchone()
    if row:
        return row
    return conn.execute(f"SELECT * FROM {table} WHERE title = ? ORDER BY updated_at DESC LIMIT 1", (identifier,)).fetchone()


def copy_attachment(root: Path, source: Path) -> tuple[str, str, str, str]:
    if not source.exists():
        raise FileNotFoundError(source)
    stamp = dt.datetime.now().astimezone()
    target_dir = root / "attachments" / f"{stamp.year:04d}" / f"{stamp.month:02d}"
    target_dir.mkdir(parents=True, exist_ok=True)
    digest = file_sha256(source)
    suffix = source.suffix.lower()
    target_name = f"{stamp.strftime('%Y%m%d%H%M%S')}-{digest[:12]}{suffix}"
    target = target_dir / target_name
    if not target.exists():
        shutil.copy2(source, target)
    mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    rel_path = target.relative_to(root).as_posix()
    attachment_id = "att-" + digest[:16]
    return attachment_id, rel_path, mime, digest


def rows(conn: sqlite3.Connection, query: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
    return [dict(row) for row in conn.execute(query, tuple(params)).fetchall()]


def html_escape(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
