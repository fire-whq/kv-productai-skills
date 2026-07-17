#!/usr/bin/env python3
"""Serve the local Product Work management workbench and its SQLite API."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from generate_dashboard import load_data
from product_work_common import (
    RECORD_TABLES, SCHEMA_SQL, add_event, add_relation, connect, ensure_columns,
    is_done, now_iso, record_id, root_path, rows,
)


ENTITY_TABLES = {**RECORD_TABLES, "customer": "customers"}
EDITABLE = {
    "todo": {"title", "status", "priority", "todo_type", "planned_date", "due_at", "reminder_at", "completed_at", "version", "customer_id", "sales_owner", "next_step", "body"},
    "issue": {"title", "status", "priority", "customer_id", "sales_owner", "planned_version", "next_step", "body"},
    "request": {"title", "status", "priority", "planned_month", "planned_version", "next_step", "body"},
    "version": {"title", "status", "priority", "progress", "planned_month", "target_release_date", "risk", "prd_path", "next_step", "body"},
    "customer": {"name", "sales_owner", "notes", "customer_type", "attention_status", "app_release_status", "device_count", "user_count", "metrics_updated_at"},
}
TERMINAL_VERSION = {"已上线"}


def priority_score(value: str) -> int:
    text = str(value or "").lower()
    if any(token in text for token in ("p0", "紧急", "urgent")):
        return 400
    if any(token in text for token in ("p1", "高", "high")):
        return 300
    if "p2" in text or "中" in text:
        return 200
    return 100


def days_since(value: str) -> int:
    try:
        return max(0, (dt.datetime.now().astimezone().date() - dt.date.fromisoformat(str(value)[:10])).days)
    except ValueError:
        return 0


def dashboard_summary(root: Path) -> dict:
    data = load_data(root)
    today = data["today"]
    todos = [item for item in data["todo_list"] if not is_done(item.get("status", ""))]
    issues = [item for item in data["issue_list"] if not is_done(item.get("status", ""))]
    versions = [item for item in data["version_list"] if item.get("status") not in {"已上架", "已上线"} and not is_done(item.get("status", ""))]
    customers = [item for item in data["customer_list"] if item.get("attention_status", "重点关注") != "不关注" and item.get("app_release_status", "") != "已上架"]

    def todo_key(item: dict) -> tuple:
        due = str(item.get("due_at") or item.get("planned_date") or "9999-12-31")[:10]
        return (-priority_score(item.get("priority", "")), 0 if due <= today else 1, due, -days_since(item.get("updated_at", "")))

    def version_key(item: dict) -> tuple:
        stage = {"待上架": 0, "审核中": 1, "测试中": 2, "开发中": 3, "设计中": 4}.get(str(item.get("status") or ""), 5)
        return (stage, -priority_score(item.get("priority", "")), str(item.get("target_release_date") or "9999-12-31"), -days_since(item.get("updated_at", "")))

    def issue_key(item: dict) -> tuple:
        blocking = 0 if any(word in f"{item.get('status','')} {item.get('next_step','')} {item.get('body','')}" for word in ("阻塞", "逾期", "紧急")) else 1
        return (-priority_score(item.get("priority", "")), blocking, -days_since(item.get("updated_at", "")))

    def customer_key(item: dict) -> tuple:
        custom = data["customer_relations"].get(item["id"], {}).get("customizations", [])
        issues_for_customer = data["customer_relations"].get(item["id"], {}).get("issues", [])
        release_rank = {"审核中": 0, "开发中": 1, "设计中": 2, "未开始": 3, "暂停/取消": 9}.get(item.get("app_release_status", ""), 4)
        oldest_issue = max((days_since(entry.get("updated_at", "")) for entry in issues_for_customer if not is_done(entry.get("status", ""))), default=0)
        custom_priority = max((priority_score(entry.get("priority", "")) for entry in custom if not is_done(entry.get("status", ""))), default=0)
        return (release_rank, -custom_priority, -oldest_issue, -int(item.get("device_count") or 0), -int(item.get("user_count") or 0))

    completed = data["completed_today"]
    return {
        "today": today,
        "stats": {
            "today_plan": len(data["today_todos"]),
            "today_completed": len(completed),
            "completion_rate": round(len(completed) / len(data["today_todos"]) * 100) if data["today_todos"] else 0,
            "overdue": len(data["overdue"]),
        },
        "today_summary": "；".join(item.get("title", "") for item in completed[:3]) or "今日暂无已完成事项，可在日报中补充工作总结。",
        "focus": {
            "todos": sorted(todos, key=todo_key)[:5],
            "versions": sorted(versions, key=version_key)[:5],
            "customers": sorted(customers, key=customer_key)[:5],
            "issues": sorted(issues, key=issue_key)[:5],
        },
        "report": {"completed_text": data["brief_report_text"], "tomorrow_text": "\n".join(item.get("title", "") for item in data["tomorrow_todos"])},
    }


class WorkbenchHandler(SimpleHTTPRequestHandler):
    root: Path
    dashboard: Path

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(self.dashboard), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        print("[workbench] " + fmt % args)

    def send_json(self, data: object, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def read_json(self) -> dict:
        size = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(size).decode("utf-8") or "{}")

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.path = "/workbench.html"
            return super().do_GET()
        if parsed.path == "/api/summary":
            return self.send_json(dashboard_summary(self.root))
        if parsed.path == "/api/options":
            with connect(self.root) as conn:
                return self.send_json({"versions": rows(conn, "SELECT id, title FROM versions ORDER BY updated_at DESC"), "customers": rows(conn, "SELECT id, name FROM customers ORDER BY name")})
        if parsed.path == "/api/reports":
            with connect(self.root) as conn:
                report_rows = rows(conn, "SELECT * FROM daily_reports ORDER BY report_date DESC")
                for report in report_rows:
                    report["actions"] = rows(conn, "SELECT * FROM daily_report_actions WHERE report_id = ? ORDER BY id", (report["id"],))
                return self.send_json(report_rows)
        if parsed.path == "/api/reports/context":
            data = load_data(self.root)
            today = data["today"]
            return self.send_json({
                "today": today,
                "dashboard": dashboard_summary(self.root),
                "today_events": [item for item in data["events"] if str(item.get("created_at", "")).startswith(today)],
                "relations": data["relations"],
                "todos": data["todo_list"],
                "versions": data["version_list"],
                "issues": data["issue_list"],
                "requests": data["request_pool"],
                "customers": data["customer_list"],
            })
        if parsed.path.startswith("/api/records/"):
            record_path = parsed.path.removeprefix("/api/records/")
            parts = record_path.split("/", 1)
            kind = parts[0]
            if kind not in ENTITY_TABLES:
                return self.send_json({"error": "unknown record type"}, 404)
            if len(parts) == 2:
                with connect(self.root) as conn:
                    row = conn.execute(f"SELECT * FROM {ENTITY_TABLES[kind]} WHERE id = ?", (unquote(parts[1]),)).fetchone()
                    return self.send_json(dict(row) if row else {"error": "记录不存在"}, 200 if row else 404)
            query = parse_qs(parsed.query)
            table = ENTITY_TABLES[kind]
            sql = f"SELECT * FROM {table}"
            params: list[str] = []
            where: list[str] = []
            if query.get("active") == ["1"] and kind != "customer":
                where.append("status NOT LIKE '%已完成%' AND status NOT LIKE '%已解决%' AND status NOT LIKE '%已关闭%' AND status NOT LIKE '%已上线%'")
            if query.get("q"):
                column = "name" if kind == "customer" else "title"
                where.append(f"({column} LIKE ? OR notes LIKE ?)" if kind == "customer" else f"({column} LIKE ? OR body LIKE ?)")
                params.extend([f"%{query['q'][0]}%", f"%{query['q'][0]}%"])
            for field in ("status", "priority", "planned_month", "planned_version", "customer_type", "attention_status"):
                if query.get(field) and field in EDITABLE[kind]:
                    where.append(f"{field} = ?")
                    params.append(query[field][0])
            if where:
                sql += " WHERE " + " AND ".join(where)
            sql += " ORDER BY updated_at DESC"
            with connect(self.root) as conn:
                return self.send_json(rows(conn, sql, params))
        return super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            payload = self.read_json()
            if parsed.path == "/api/reports/confirm":
                return self.confirm_report(payload)
            if parsed.path.startswith("/api/records/"):
                return self.create_record(parsed.path.rsplit("/", 1)[-1], payload)
            return self.send_json({"error": "not found"}, 404)
        except (ValueError, KeyError) as exc:
            return self.send_json({"error": str(exc)}, 400)
        except Exception as exc:  # pragma: no cover - surfaced to local operator
            return self.send_json({"error": f"write failed: {exc}"}, 500)

    def do_PUT(self) -> None:
        record_path = urlparse(self.path).path.removeprefix("/api/records/")
        parts = record_path.split("/", 1)
        try:
            if len(parts) != 2 or parts[0] not in ENTITY_TABLES:
                return self.send_json({"error": "not found"}, 404)
            return self.update_record(parts[0], unquote(parts[1]), self.read_json(), "workbench_edit")
        except (ValueError, KeyError) as exc:
            return self.send_json({"error": str(exc)}, 400)
        except Exception as exc:
            return self.send_json({"error": f"write failed: {exc}"}, 500)

    def create_record(self, kind: str, payload: dict) -> None:
        if kind not in ENTITY_TABLES:
            raise ValueError("unknown record type")
        title_field = "name" if kind == "customer" else "title"
        title = str(payload.get(title_field, "")).strip()
        if not title:
            raise ValueError("名称不能为空")
        values = {key: payload[key] for key in EDITABLE[kind] if key in payload}
        version_id = payload.get("version_id")
        item_id = ("cust-" + title.lower().replace(" ", "-")) if kind == "customer" else record_id(kind, title)
        now = now_iso()
        with connect(self.root) as conn:
            if conn.execute(f"SELECT 1 FROM {ENTITY_TABLES[kind]} WHERE id = ? OR {title_field} = ?", (item_id, title)).fetchone():
                raise ValueError("已存在同名记录")
            values[title_field] = title
            values["id"] = item_id
            values["created_at"] = now
            values["updated_at"] = now
            columns = list(values)
            conn.execute(f"INSERT INTO {ENTITY_TABLES[kind]} ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})", [values[column] for column in columns])
            if version_id and kind in {"todo", "issue", "request"}:
                version = conn.execute("SELECT title FROM versions WHERE id = ?", (version_id,)).fetchone()
                if not version:
                    raise ValueError("关联版本不存在")
                values.update({"todo": {"version": version["title"]}, "issue": {"planned_version": version["title"]}, "request": {"planned_version": version["title"]}}[kind])
                # The insert happened above; keep the user-visible version field in sync too.
                conn.execute(f"UPDATE {ENTITY_TABLES[kind]} SET " + ", ".join(f"{key} = ?" for key in values if key in {"version", "planned_version"}) + " WHERE id = ?", [values[key] for key in values if key in {"version", "planned_version"}] + [item_id])
                add_relation(conn, kind, item_id, "related_to", "version", version_id)
            add_event(conn, "create_record", kind, item_id, {"after": values, "source": "workbench"})
            conn.commit()
        self.send_json({"id": item_id}, HTTPStatus.CREATED)

    def update_record(self, kind: str, item_id: str, payload: dict, source: str) -> None:
        if kind not in ENTITY_TABLES:
            raise ValueError("unknown record type")
        updates = {key: payload[key] for key in EDITABLE[kind] if key in payload}
        version_id = payload.get("version_id")
        if not updates and not (version_id and kind in {"todo", "issue", "request"}):
            raise ValueError("没有可更新字段")
        with connect(self.root) as conn:
            before_row = conn.execute(f"SELECT * FROM {ENTITY_TABLES[kind]} WHERE id = ?", (item_id,)).fetchone()
            if not before_row:
                raise ValueError("记录不存在")
            before = dict(before_row)
            if version_id and kind in {"todo", "issue", "request"}:
                version = conn.execute("SELECT title FROM versions WHERE id = ?", (version_id,)).fetchone()
                if not version:
                    raise ValueError("关联版本不存在")
                updates.update({"todo": {"version": version["title"]}, "issue": {"planned_version": version["title"]}, "request": {"planned_version": version["title"]}}[kind])
            changes = {key: value for key, value in updates.items() if str(before.get(key, "")) != str(value)}
            if not changes:
                return self.send_json({"id": item_id, "changed": False})
            changes["updated_at"] = now_iso()
            conn.execute(f"UPDATE {ENTITY_TABLES[kind]} SET " + ", ".join(f"{key} = ?" for key in changes) + " WHERE id = ?", [*changes.values(), item_id])
            if version_id and kind in {"todo", "issue", "request"}:
                add_relation(conn, kind, item_id, "related_to", "version", version_id)
            after = {**before, **changes}
            add_event(conn, "update_record", kind, item_id, {"before": {key: before[key] for key in changes if key in before}, "after": changes, "source": source})
            conn.commit()
        self.send_json({"id": item_id, "changed": True, "after": after})

    def confirm_report(self, payload: dict) -> None:
        report_date = str(payload.get("report_date") or dt.date.today().isoformat())
        actions = payload.get("actions") or []
        with connect(self.root) as conn:
            now = now_iso()
            conn.execute("""INSERT INTO daily_reports(report_date, summary, completed_text, tomorrow_text, suggestion_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(report_date) DO UPDATE SET summary=excluded.summary, completed_text=excluded.completed_text, tomorrow_text=excluded.tomorrow_text, suggestion_json=excluded.suggestion_json, updated_at=excluded.updated_at""",
                (report_date, payload.get("summary", ""), payload.get("completed_text", ""), payload.get("tomorrow_text", ""), json.dumps(actions, ensure_ascii=False), now, now))
            report_id = conn.execute("SELECT id FROM daily_reports WHERE report_date = ?", (report_date,)).fetchone()[0]
            for action in actions:
                kind, item_id, changes = action.get("entity_type"), action.get("entity_id"), action.get("changes", {})
                if kind not in ENTITY_TABLES or not item_id or not isinstance(changes, dict):
                    raise ValueError("日报建议包含无效关联记录")
                allowed = {key: value for key, value in changes.items() if key in EDITABLE[kind]}
                if not allowed:
                    continue
                before = dict(conn.execute(f"SELECT * FROM {ENTITY_TABLES[kind]} WHERE id = ?", (item_id,)).fetchone() or {})
                if not before:
                    raise ValueError(f"关联记录不存在: {item_id}")
                allowed["updated_at"] = now
                conn.execute(f"UPDATE {ENTITY_TABLES[kind]} SET " + ", ".join(f"{key} = ?" for key in allowed) + " WHERE id = ?", [*allowed.values(), item_id])
                conn.execute("INSERT INTO daily_report_actions(report_id, entity_type, entity_id, changes_json, created_at) VALUES (?, ?, ?, ?, ?)", (report_id, kind, item_id, json.dumps(allowed, ensure_ascii=False), now))
                add_event(conn, "report_sync", kind, item_id, {"report_id": report_id, "before": {key: before.get(key) for key in allowed}, "after": allowed, "source": "report_confirm"})
            conn.commit()
        self.send_json({"report_id": report_id, "synced": len(actions)})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    root = root_path(args.root)
    with connect(root) as conn:
        conn.executescript(SCHEMA_SQL)
        ensure_columns(conn)
        conn.commit()
    WorkbenchHandler.root = root
    WorkbenchHandler.dashboard = root / "dashboard"
    server = ThreadingHTTPServer(("127.0.0.1", args.port), WorkbenchHandler)
    print(f"Product Work workbench: http://127.0.0.1:{args.port}")
    server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
