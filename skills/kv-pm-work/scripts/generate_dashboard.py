#!/usr/bin/env python3
"""Generate static HTML product work dashboards from SQLite."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

from product_work_common import connect, html_escape, is_done, root_path, rows, write_json

REPORT_PROGRESS_EVENTS = {"add_record", "update_record", "attach_file"}


def load_data(root: Path) -> dict[str, Any]:
    with connect(root) as conn:
        customers = rows(conn, "SELECT * FROM customers ORDER BY updated_at DESC")
        versions = rows(conn, "SELECT * FROM versions ORDER BY updated_at DESC")
        issues = rows(conn, "SELECT issues.*, customers.name AS customer_name FROM issues LEFT JOIN customers ON issues.customer_id = customers.id ORDER BY issues.updated_at DESC")
        requests = rows(conn, "SELECT * FROM requests ORDER BY updated_at DESC")
        todos = rows(conn, "SELECT todos.*, customers.name AS customer_name FROM todos LEFT JOIN customers ON todos.customer_id = customers.id ORDER BY todos.updated_at DESC")
        customizations = rows(conn, "SELECT customizations.*, customers.name AS customer_name FROM customizations LEFT JOIN customers ON customizations.customer_id = customers.id ORDER BY customizations.updated_at DESC")
        attachments = rows(conn, "SELECT * FROM attachments ORDER BY created_at DESC")
        relations = rows(conn, "SELECT * FROM relations ORDER BY id DESC")
        events = rows(conn, "SELECT * FROM events ORDER BY id DESC LIMIT 100")

    for item in issues:
        item["customer_label"] = item.get("customer_name") or item.get("customer_id") or ""
    for item in requests:
        item["version_plan_filter"] = str(item.get("planned_version") or "").strip() or "未规划"

    today_date = dt.datetime.now().astimezone().date()
    version_relations = build_version_relations(versions, requests, todos, issues, relations)
    customer_list, customer_relations = build_customer_records(customers, requests, todos, issues, customizations, relations, today_date)
    today = today_date.isoformat()
    tomorrow = (today_date + dt.timedelta(days=1)).isoformat()
    active_todos = [item for item in todos if not is_done(item.get("status", ""))]
    today_todos = [
        item
        for item in active_todos
        if item.get("planned_date") == today or str(item.get("due_at") or "").startswith(today) or str(item.get("reminder_at") or "").startswith(today)
    ]
    overdue = [
        item
        for item in active_todos
        if item.get("due_at") and str(item["due_at"])[:10] < today and not is_done(item.get("status", ""))
    ]
    active_versions = [item for item in versions if not is_done(item.get("status", ""))]
    active_issues = [item for item in issues if not is_done(item.get("status", ""))]
    active_requests = [item for item in requests if not is_done(item.get("status", ""))]
    completed_today = [
        item
        for item in todos
        if is_done(item.get("status", "")) and (str(item.get("completed_at") or "").startswith(today) or str(item.get("updated_at") or "").startswith(today))
    ]
    tomorrow_todos = [
        item
        for item in active_todos
        if item.get("planned_date") == tomorrow or str(item.get("due_at") or "").startswith(tomorrow) or str(item.get("reminder_at") or "").startswith(tomorrow)
    ]
    if not tomorrow_todos:
        today_ids = {item["id"] for item in today_todos}
        tomorrow_todos = [
            item
            for item in active_todos
            if item.get("id") not in today_ids and (is_high_priority(item) or is_overdue_item(item, today_date) or is_due_soon_item(item, today_date))
        ]
    version_updates_today = [item for item in versions if str(item.get("updated_at") or "").startswith(today)]
    issue_updates_today = [item for item in issues if str(item.get("updated_at") or "").startswith(today)]
    request_updates_today = [item for item in requests if str(item.get("updated_at") or "").startswith(today)]
    customization_updates_today = [item for item in customizations if str(item.get("updated_at") or "").startswith(today)]
    customer_updates_today = [item for item in customers if str(item.get("updated_at") or "").startswith(today)]
    customer_attention = customer_summary(customers, issues, todos, customizations)
    focus = sorted(
        active_todos + active_issues + active_requests + active_versions + [item for item in customizations if not is_done(item.get("status", ""))],
        key=focus_score,
        reverse=True,
    )[:3]
    data = {
        "generated_at": dt.datetime.now().astimezone().replace(microsecond=0).isoformat(),
        "today": today,
        "stats": {
            "active_todos": len(active_todos),
            "today_todos": len(today_todos),
            "overdue": len(overdue),
            "active_versions": len(active_versions),
            "active_issues": len(active_issues),
            "active_requests": len(active_requests),
            "customers": len(customers),
        },
        "focus": focus,
        "today_todos": today_todos[:12],
        "completed_today": completed_today[:20],
        "tomorrow_todos": tomorrow_todos[:12],
        "version_updates_today": version_updates_today[:10],
        "issue_updates_today": issue_updates_today[:10],
        "request_updates_today": request_updates_today[:10],
        "customization_updates_today": customization_updates_today[:10],
        "customer_updates_today": customer_updates_today[:10],
        "overdue": overdue[:12],
        "versions": active_versions[:14],
        "customers": customer_attention[:12],
        "issues": active_issues[:20],
        "requests": active_requests[:20],
        "issue_list": issues,
        "request_pool": requests,
        "version_list": versions,
        "todo_list": todos,
        "version_relations": version_relations,
        "customer_list": customer_list,
        "customer_relations": customer_relations,
        "customizations": customizations[:20],
        "customization_list": customizations,
        "attachments": attachments,
        "relations": relations[:80],
        "relation_list": relations,
        "events": events,
    }
    data["daily_topics"] = build_daily_topics(data)
    data.pop("relation_list", None)
    data.pop("customization_list", None)
    data["brief_report_markdown"] = brief_report_markdown(data)
    data["brief_report_text"] = brief_report_text(data)
    return data


def focus_score(item: dict[str, Any]) -> int:
    status = str(item.get("status") or "")
    priority = str(item.get("priority") or "").lower()
    score = 0
    if any(word in priority for word in ("p1", "high", "urgent", "紧急", "高")):
        score += 30
    if "待回复" in status or "待发布" in status or "测试中" in status:
        score += 18
    if item.get("due_at") and str(item["due_at"])[:10] <= dt.datetime.now().astimezone().date().isoformat():
        score += 25
    if item.get("customer_name") or item.get("customer_id"):
        score += 8
    return score


def customer_summary(customers: list[dict[str, Any]], issues: list[dict[str, Any]], todos: list[dict[str, Any]], customizations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    names = {item["id"]: item for item in customers}
    grouped: dict[str, dict[str, Any]] = {}
    for item in issues + todos + customizations:
        customer_id = item.get("customer_id") or ""
        if not customer_id:
            continue
        customer = names.get(customer_id, {"name": customer_id, "sales_owner": ""})
        bucket = grouped.setdefault(
            customer_id,
            {"customer_id": customer_id, "name": customer.get("name") or customer_id, "sales_owner": customer.get("sales_owner") or "", "items": [], "active": 0},
        )
        if not is_done(item.get("status", "")):
            bucket["active"] += 1
            bucket["items"].append({"title": item.get("title"), "status": item.get("status"), "type": infer_type(item)})
    return sorted(grouped.values(), key=lambda item: item["active"], reverse=True)


def infer_type(item: dict[str, Any]) -> str:
    if "todo_type" in item:
        return "待办"
    if "source_system" in item:
        return "问题"
    return "客户定制"


def version_tokens(value: str) -> set[str]:
    return {token.upper() for token in re.findall(r"\bV\d+(?:\.\d+)*\b", str(value or ""), flags=re.IGNORECASE)}


def build_version_relations(
    versions: list[dict[str, Any]],
    requests: list[dict[str, Any]],
    todos: list[dict[str, Any]],
    issues: list[dict[str, Any]],
    relations: list[dict[str, Any]],
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    records = {
        "request": {item["id"]: item for item in requests},
        "todo": {item["id"]: item for item in todos},
        "issue": {item["id"]: item for item in issues},
    }
    buckets = {"request": "requests", "todo": "todos", "issue": "issues"}
    result = {item["id"]: {"requests": [], "todos": [], "issues": []} for item in versions}
    seen = {item["id"]: {"request": set(), "todo": set(), "issue": set()} for item in versions}

    def add(version_id: str, record_type: str, record: dict[str, Any] | None) -> None:
        if version_id not in result or record_type not in buckets or not record:
            return
        record_id = str(record.get("id") or "")
        if not record_id or record_id in seen[version_id][record_type]:
            return
        result[version_id][buckets[record_type]].append(record)
        seen[version_id][record_type].add(record_id)

    for relation in relations:
        source_type = relation.get("source_type")
        target_type = relation.get("target_type")
        source_id = relation.get("source_id")
        target_id = relation.get("target_id")
        if source_type == "version" and target_type in records:
            add(str(source_id), str(target_type), records[str(target_type)].get(target_id))
        if target_type == "version" and source_type in records:
            add(str(target_id), str(source_type), records[str(source_type)].get(source_id))

    for version in versions:
        version_id = version["id"]
        tokens = version_tokens(" ".join(str(version.get(key) or "") for key in ("title", "body", "tapd_version_id")))
        if not tokens:
            continue
        for item in todos:
            text = " ".join(str(item.get(key) or "") for key in ("version", "title"))
            if tokens & version_tokens(text):
                add(version_id, "todo", item)
        for item in requests:
            text = " ".join(str(item.get(key) or "") for key in ("planned_version", "title"))
            if tokens & version_tokens(text):
                add(version_id, "request", item)
        for item in issues:
            text = " ".join(str(item.get(key) or "") for key in ("planned_version", "title"))
            if tokens & version_tokens(text):
                add(version_id, "issue", item)
    return result


def is_high_priority(item: dict[str, Any]) -> bool:
    priority = str(item.get("priority") or "").lower()
    return any(word in priority for word in ("p0", "p1", "high", "urgent", "紧急", "高"))


def is_overdue_item(item: dict[str, Any], today_date: dt.date) -> bool:
    due_value = str(item.get("due_at") or "")
    return bool(due_value and due_value[:10] < today_date.isoformat() and not is_done(item.get("status", "")))


def is_due_soon_item(item: dict[str, Any], today_date: dt.date) -> bool:
    due_value = str(item.get("due_at") or "")
    if not due_value or is_done(item.get("status", "")):
        return False
    try:
        due_date = dt.date.fromisoformat(due_value[:10])
    except ValueError:
        return False
    return today_date <= due_date <= today_date + dt.timedelta(days=3)


def customer_focus_score(item: dict[str, Any], today_date: dt.date) -> int:
    status = str(item.get("status") or "")
    score = focus_score(item)
    if is_high_priority(item):
        score += 40
    if is_overdue_item(item, today_date):
        score += 35
    if "待回复" in status:
        score += 30
    if any(word in status for word in ("进行中", "处理中")):
        score += 20
    if "customer_id" in item and "source_system" in item:
        score += 8
    if is_due_soon_item(item, today_date) and ("交付" in str(item.get("title") or "") or "定制" in str(item.get("title") or "")):
        score += 18
    return score


def customer_record_missing_info(item: dict[str, Any]) -> bool:
    return not str(item.get("next_step") or "").strip() and not is_done(item.get("status", ""))


def build_customer_records(
    customers: list[dict[str, Any]],
    requests: list[dict[str, Any]],
    todos: list[dict[str, Any]],
    issues: list[dict[str, Any]],
    customizations: list[dict[str, Any]],
    relations: list[dict[str, Any]],
    today_date: dt.date,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, list[dict[str, Any]]]]]:
    customer_by_id = {item["id"]: item for item in customers}
    records = {
        "request": {item["id"]: item for item in requests},
        "todo": {item["id"]: item for item in todos},
        "issue": {item["id"]: item for item in issues},
        "customization": {item["id"]: item for item in customizations},
    }
    bucket_names = {"request": "requests", "todo": "todos", "issue": "issues", "customization": "customizations"}
    grouped = {item["id"]: {"issues": [], "todos": [], "customizations": [], "requests": []} for item in customers}
    seen = {item["id"]: {"issue": set(), "todo": set(), "customization": set(), "request": set()} for item in customers}

    def add(customer_id: str, record_type: str, record: dict[str, Any] | None) -> None:
        if customer_id not in grouped or record_type not in bucket_names or not record:
            return
        record_id = str(record.get("id") or "")
        if not record_id or record_id in seen[customer_id][record_type]:
            return
        grouped[customer_id][bucket_names[record_type]].append(record)
        seen[customer_id][record_type].add(record_id)

    for item in issues:
        add(str(item.get("customer_id") or ""), "issue", item)
    for item in todos:
        add(str(item.get("customer_id") or ""), "todo", item)
    for item in customizations:
        add(str(item.get("customer_id") or ""), "customization", item)
    for item in requests:
        add(str(item.get("customer_id") or ""), "request", item)

    for relation in relations:
        source_type = relation.get("source_type")
        target_type = relation.get("target_type")
        source_id = str(relation.get("source_id") or "")
        target_id = str(relation.get("target_id") or "")
        if source_type == "customer" and target_type in records:
            add(source_id, str(target_type), records[str(target_type)].get(target_id))
        if target_type == "customer" and source_type in records:
            add(target_id, str(source_type), records[str(source_type)].get(source_id))

    issue_customer_by_token: dict[str, str] = {}
    for item in issues:
        customer_id = str(item.get("customer_id") or "")
        if not customer_id:
            continue
        for key in ("id", "source_wiki_id", "source_id"):
            token = str(item.get(key) or "").strip()
            if token:
                issue_customer_by_token[token] = customer_id

    for item in requests:
        source_tokens = re.split(r"[,，\s;；]+", str(item.get("source_issue_ids") or ""))
        for token in source_tokens:
            customer_id = issue_customer_by_token.get(token.strip())
            if customer_id:
                add(customer_id, "request", item)
        request_text = " ".join(str(item.get(key) or "") for key in ("title", "body", "source_issue_ids"))
        for customer in customers:
            name = str(customer.get("name") or "").strip()
            if name and name in request_text:
                add(customer["id"], "request", item)

    customer_list: list[dict[str, Any]] = []
    for customer in customers:
        customer_id = customer["id"]
        groups = grouped[customer_id]
        all_items = groups["issues"] + groups["todos"] + groups["customizations"] + groups["requests"]
        active_items = [item for item in all_items if not is_done(item.get("status", ""))]
        scored_focus = sorted(
            [item for item in active_items if customer_focus_score(item, today_date) >= 20],
            key=lambda item: customer_focus_score(item, today_date),
            reverse=True,
        )
        focus_items = scored_focus[:5]
        needs_info = not str(customer.get("sales_owner") or "").strip() or any(customer_record_missing_info(item) for item in active_items)
        if focus_items:
            status = "重点关注"
        elif active_items:
            status = "跟进中"
        elif needs_info:
            status = "信息待补充"
        else:
            status = "已沉淀"
        latest_update = max([str(item.get("updated_at") or "") for item in all_items] + [str(customer.get("updated_at") or "")])
        focus_summary = "；".join(short_title(item) for item in focus_items) or "暂无重点事项"
        search_blob = " ".join(
            [str(customer.get(key) or "") for key in ("name", "sales_owner", "notes")]
            + [str(item.get(key) or "") for item in all_items for key in ("title", "body", "next_step", "status", "source_path")]
        )
        customer_list.append(
            {
                **customer,
                "title": customer.get("name") or customer_id,
                "customer_status": status,
                "active_count": len(active_items),
                "focus_count": len(focus_items),
                "total_count": len(all_items),
                "focus_summary": focus_summary,
                "has_focus": "是" if focus_items else "否",
                "needs_info": "是" if needs_info else "否",
                "search_blob": search_blob,
                "body": focus_summary,
                "updated_at": latest_update,
            }
        )
        grouped[customer_id]["focus"] = focus_items

    status_order = {"重点关注": 0, "跟进中": 1, "信息待补充": 2, "已沉淀": 3}
    customer_list.sort(key=lambda item: (status_order.get(item["customer_status"], 9), -item["focus_count"], -item["active_count"], item["title"]))
    return customer_list, grouped


def cn_date(value: str) -> str:
    parsed = dt.date.fromisoformat(value)
    weekdays = "一二三四五六日"
    return f"{parsed.year}年{parsed.month:02d}月{parsed.day:02d}日 周{weekdays[parsed.weekday()]}"


def report_category(item: dict[str, Any]) -> str:
    text = " ".join(
        str(item.get(key) or "")
        for key in ("title", "todo_type", "version", "body", "status", "next_step")
    )
    if "版本" in text or re.search(r"\bV\d", text, flags=re.IGNORECASE):
        return "version"
    if "JimiLife" in text or "产品线" in text or "APP" in text:
        return "jimilife"
    return "other"


def short_title(item: dict[str, Any]) -> str:
    title = " ".join(str(item.get("title") or item.get("name") or item.get("id") or "").split())
    return title[:80] + ("..." if len(title) > 80 else "")


def dedupe_key(item: dict[str, Any]) -> str:
    item_id = str(item.get("id") or "").strip()
    if item_id:
        return f"id:{item_id}"
    title = short_title(item)
    return "title:" + re.sub(r"\s+", "", title).casefold()


def report_title_fingerprint(title: str) -> str:
    value = re.sub(r"\s+", "", title).casefold()
    for word in (
        "已完成",
        "完成",
        "参与",
        "跟进",
        "确认",
        "输出",
        "评审",
        "处理",
        "提交",
        "同步",
        "安排",
        "进行",
        "需求",
        "版本",
        "问题",
        "并",
        "和",
        "及",
    ):
        value = value.replace(word, "")
    return value


def is_similar_report_title(title: str, seen_titles: list[str]) -> bool:
    fingerprint = report_title_fingerprint(title)
    if len(fingerprint) < 4:
        return False
    title_chars = set(fingerprint)
    for seen_title in seen_titles:
        seen_fingerprint = report_title_fingerprint(seen_title)
        if len(seen_fingerprint) < 4:
            continue
        if fingerprint in seen_fingerprint or seen_fingerprint in fingerprint:
            return True
        seen_chars = set(seen_fingerprint)
        overlap = len(title_chars & seen_chars) / max(len(title_chars | seen_chars), 1)
        if overlap >= 0.72:
            return True
    return False


def unique_titles(items: list[dict[str, Any]], limit: int = 6, seen: set[str] | None = None) -> list[str]:
    titles: list[str] = []
    seen_keys = seen if seen is not None else set()
    seen_title_values = [key[6:] for key in seen_keys if key.startswith("shown:")]
    for item in items:
        title = short_title(item)
        key = dedupe_key(item)
        title_key = "title:" + re.sub(r"\s+", "", title).casefold()
        if not title or key in seen_keys or title_key in seen_keys or is_similar_report_title(title, seen_title_values):
            continue
        titles.append(title)
        seen_keys.add(key)
        seen_keys.add(title_key)
        seen_keys.add("shown:" + title)
        seen_title_values.append(title)
        if len(titles) >= limit:
            break
    return titles


def bullet_lines(titles: list[str], prefix: str, empty: str) -> list[str]:
    if not titles:
        return [f"- {prefix}{empty}".rstrip()]
    return [f"- {prefix}{title}".rstrip() for title in titles]


def text_lines(titles: list[str], prefix: str, empty: str) -> list[str]:
    if not titles:
        return [f"{prefix}{empty}".rstrip()]
    return [f"{prefix}{title}".rstrip() for title in titles]


def progressed_ids(data: dict[str, Any], entity_types: set[str]) -> set[str]:
    today = data["today"]
    return {
        str(item.get("entity_id") or "")
        for item in data["events"]
        if item.get("event_type") in REPORT_PROGRESS_EVENTS
        and item.get("entity_type") in entity_types
        and str(item.get("created_at") or "").startswith(today)
        and item.get("entity_id")
    }


def has_customer_signal(item: dict[str, Any]) -> bool:
    text = " ".join(
        str(item.get(key) or "")
        for key in ("title", "todo_type", "body", "source_system", "customer_name", "customer_id", "sales_owner")
    )
    return bool(item.get("customer_id") or item.get("customer_name") or any(word in text for word in ("客户", "定制", "销售", "反馈")))


def has_issue_signal(item: dict[str, Any]) -> bool:
    text = " ".join(str(item.get(key) or "") for key in ("title", "todo_type", "source_system", "next_step"))
    return any(word in text for word in ("问题", "故障", "异常", "BUG", "bug", "反馈", "不能使用", "无法"))


def record_blob(item: dict[str, Any]) -> str:
    return " ".join(
        str(item.get(key) or "")
        for key in (
            "title",
            "body",
            "status",
            "priority",
            "next_step",
            "version",
            "planned_version",
            "tapd_version_id",
            "source_id",
            "source_wiki_id",
            "customer_name",
            "customer_id",
            "todo_type",
        )
    )


def explicit_tokens(value: str) -> set[str]:
    text = str(value or "")
    tokens = set(version_tokens(text))
    tokens.update(token.upper() for token in re.findall(r"\b(?:tapd[-_ ]?)?(?:bug|story|iteration)?\d{12,}\b", text, flags=re.IGNORECASE))
    tokens.update(token for token in re.findall(r"\b\d{15,22}\b", text))
    return tokens


def core_title_words(title: str) -> list[str]:
    value = report_title_fingerprint(title)
    words = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]{2,}", value, flags=re.IGNORECASE)
    return [word.casefold() for word in words if len(word) >= 2][:6]


def topic_key(item: dict[str, Any], entity_type: str) -> str:
    source_id = str(item.get("source_id") or item.get("tapd_version_id") or "").strip()
    if source_id:
        return f"source:{source_id.casefold()}"
    tokens = explicit_tokens(record_blob(item))
    version_items = [token for token in tokens if token.startswith("V")]
    if version_items:
        return "version:" + "|".join(sorted(version_items))
    identifiers = [token for token in tokens if token and not token.startswith("V")]
    if identifiers:
        return "identifier:" + "|".join(sorted(identifiers)[:3])
    customer = str(item.get("customer_id") or item.get("customer_name") or "").strip()
    title_words = core_title_words(str(item.get("title") or ""))
    if customer and title_words:
        return f"customer:{customer.casefold()}:" + "|".join(title_words[:4])
    if entity_type == "customer":
        return f"customer:{str(item.get('id') or item.get('name') or '').casefold()}"
    return f"title:{report_title_fingerprint(short_title(item))[:40]}"


def topic_category_from_records(records: list[dict[str, Any]]) -> str:
    text = " ".join(record_blob(item) for item in records)
    if any(item.get("_entity_type") == "version" for item in records) or re.search(r"\bV\d", text, flags=re.IGNORECASE):
        return "version"
    if any(word in text for word in ("问题", "故障", "异常", "BUG", "bug", "不能使用", "无法", "客诉")):
        return "issue"
    if any(word in text for word in ("客户", "定制", "需求", "分润", "培训", "Orbit", "AQUITOYDOG", "Beloved", "凌霧")):
        return "customer"
    if any(word in text for word in ("JimiLife", "APP", "SaaS", "平台", "戒指", "宠物定位器", "IPC")):
        return "jimilife"
    return "other"


def record_summary(item: dict[str, Any], include_next_step: bool = True) -> str:
    title = short_title(item)
    status = str(item.get("status") or "").strip()
    progress = str(item.get("progress") or "").strip()
    next_step = str(item.get("next_step") or "").strip()
    risk = str(item.get("risk") or "").strip()
    bits = [value for value in (status, f"进度 {progress}" if progress else "", f"风险：{risk}" if risk else "") if value]
    if include_next_step and next_step and not is_done(status):
        bits.append(f"下一步：{next_step}")
    return title + (f"（{'；'.join(bits)}）" if bits else "")


def topic_line(topic: dict[str, Any], planned: bool = False) -> str:
    records = topic.get("records") or []
    if not records:
        return ""
    sorted_records = sorted(records, key=lambda item: str(item.get("updated_at") or ""), reverse=True)
    primary = sorted_records[0]
    if primary.get("_entity_type") == "customer":
        primary = next((item for item in sorted_records if item.get("_entity_type") != "customer"), primary)
    line = record_summary(primary, include_next_step=True)
    related = [
        item
        for item in records
        if item.get("id") != primary.get("id") and (str(item.get("next_step") or "").strip() or not is_done(item.get("status", "")))
    ]
    if related and not planned:
        related_titles = "；".join(short_title(item) for item in related[:2])
        line += f"；同步关联：{related_titles}"
    return line


def entity_maps(data: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
    return {
        "version": {item["id"]: item for item in data.get("version_list", [])},
        "todo": {item["id"]: item for item in data.get("todo_list", [])},
        "issue": {item["id"]: item for item in data.get("issue_list", [])},
        "request": {item["id"]: item for item in data.get("request_pool", [])},
        "customization": {item["id"]: item for item in data.get("customization_list", data.get("customizations", []))},
        "customer": {item["id"]: item for item in data.get("customer_list", [])},
    }


def related_records_for(item: dict[str, Any], entity_type: str, data: dict[str, Any], maps: dict[str, dict[str, dict[str, Any]]]) -> list[tuple[str, dict[str, Any]]]:
    related: list[tuple[str, dict[str, Any]]] = []
    item_id = str(item.get("id") or "")
    for relation in data.get("relation_list", data.get("relations", [])):
        source_type = str(relation.get("source_type") or "")
        target_type = str(relation.get("target_type") or "")
        source_id = str(relation.get("source_id") or "")
        target_id = str(relation.get("target_id") or "")
        if source_type == entity_type and source_id == item_id and target_type in maps:
            target = maps[target_type].get(target_id)
            if target:
                related.append((target_type, target))
        if target_type == entity_type and target_id == item_id and source_type in maps:
            source = maps[source_type].get(source_id)
            if source:
                related.append((source_type, source))

    if entity_type == "version":
        groups = data.get("version_relations", {}).get(item_id, {})
        for target_type, bucket in (("request", "requests"), ("todo", "todos"), ("issue", "issues")):
            for record in groups.get(bucket, []):
                related.append((target_type, record))

    customer_id = str(item.get("customer_id") or "")
    if entity_type == "customer":
        customer_id = item_id
    if customer_id:
        groups = data.get("customer_relations", {}).get(customer_id, {})
        for target_type, bucket in (("request", "requests"), ("todo", "todos"), ("issue", "issues"), ("customization", "customizations")):
            for record in groups.get(bucket, []):
                related.append((target_type, record))

    tokens = explicit_tokens(record_blob(item))
    if tokens:
        for target_type, records in maps.items():
            if target_type == "customer":
                continue
            for record in records.values():
                if record.get("id") == item.get("id"):
                    continue
                if tokens & explicit_tokens(record_blob(record)):
                    related.append((target_type, record))
    return related


def build_daily_topics(data: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    today = data["today"]
    maps = entity_maps(data)
    topics: dict[str, dict[str, Any]] = {}

    def add_record(entity_type: str, item: dict[str, Any], bucket: str, reason: str, force_key: str = "") -> None:
        if not item:
            return
        key = force_key or topic_key(item, entity_type)
        topic = topics.setdefault(key, {"key": key, "records": [], "record_keys": set(), "buckets": set(), "reasons": set(), "latest": ""})
        record_key = f"{entity_type}:{item.get('id') or short_title(item)}"
        if record_key not in topic["record_keys"]:
            topic["records"].append({"_entity_type": entity_type, **item})
            topic["record_keys"].add(record_key)
        topic["buckets"].add(bucket)
        topic["reasons"].add(reason)
        topic["latest"] = max(str(topic.get("latest") or ""), str(item.get("updated_at") or item.get("created_at") or ""))

    def add_with_related(entity_type: str, item: dict[str, Any], bucket: str, reason: str) -> None:
        add_record(entity_type, item, bucket, reason)
        key = topic_key(item, entity_type)
        for related_type, related in related_records_for(item, entity_type, data, maps):
            related_key = topic_key(related, related_type)
            if related_key == key or item.get("customer_id") or related.get("customer_id") or explicit_tokens(record_blob(item)) & explicit_tokens(record_blob(related)):
                add_record(related_type, related, bucket, "同步关联状态", force_key=key)

    changed = {
        entity_type: progressed_ids(data, {entity_type})
        for entity_type in ("todo", "version", "issue", "request", "customization", "customer")
    }
    for item in data.get("completed_today", []):
        add_with_related("todo", item, "today", "今日完成")
    for item in data.get("today_todos", []):
        if str(item.get("id") or "") in changed["todo"] or str(item.get("updated_at") or "").startswith(today):
            add_with_related("todo", item, "today", "今日推进")
    for entity_type, data_key in (
        ("version", "version_updates_today"),
        ("issue", "issue_updates_today"),
        ("request", "request_updates_today"),
        ("customization", "customization_updates_today"),
        ("customer", "customer_updates_today"),
    ):
        for item in data.get(data_key, []):
            if str(item.get("id") or "") in changed.get(entity_type, set()) or str(item.get("updated_at") or "").startswith(today):
                add_with_related(entity_type, item, "today", "今日更新")

    for item in data.get("tomorrow_todos", []):
        add_with_related("todo", item, "tomorrow", "明日计划")

    for topic in topics.values():
        category = topic_category_from_records(topic["records"])
        topic["category"] = category
        topic["title"] = short_title(sorted(topic["records"], key=lambda record: str(record.get("updated_at") or ""), reverse=True)[0])
        topic["line"] = topic_line(topic)
        topic["plan_line"] = topic_line(topic, planned=True)
        topic["buckets"] = sorted(topic["buckets"])
        topic["reasons"] = sorted(topic["reasons"])
        topic.pop("record_keys", None)

    today_topics = [topic for topic in topics.values() if "today" in topic["buckets"] and topic.get("line")]
    tomorrow_topics = [
        topic
        for topic in topics.values()
        if "tomorrow" in topic["buckets"] and topic.get("plan_line") and not all(is_done(record.get("status", "")) for record in topic.get("records", []))
    ]
    today_topics.sort(key=lambda topic: (0 if topic["category"] == "version" else 1, str(topic.get("latest") or "")), reverse=True)
    tomorrow_topics.sort(key=lambda topic: (0 if topic["category"] in {"version", "jimilife"} else 1, str(topic.get("latest") or "")), reverse=True)
    return {"today": today_topics[:18], "tomorrow": tomorrow_topics[:10]}


def topic_lines(data: dict[str, Any], *, bucket: str, categories: set[str], limit: int, empty: str) -> list[str]:
    topics = data.get("daily_topics", {}).get(bucket, [])
    lines: list[str] = []
    seen: set[str] = set()
    seen_token_groups: list[set[str]] = []
    for topic in topics:
        if topic.get("category") not in categories:
            continue
        value = topic.get("plan_line" if bucket == "tomorrow" else "line") or ""
        key = report_title_fingerprint(value)
        tokens = explicit_tokens(str(topic.get("title") or value))
        if (
            not value
            or key in seen
            or is_similar_report_title(value, lines)
            or (tokens and any(tokens & seen_tokens for seen_tokens in seen_token_groups))
        ):
            continue
        lines.append(value)
        seen.add(key)
        if tokens:
            seen_token_groups.append(tokens)
        if len(lines) >= limit:
            break
    return lines or [empty]


def version_progress_lines(data: dict[str, Any]) -> list[str]:
    completed_version_todos = [item for item in data["completed_today"] if report_category(item) == "version"]
    version_update_items = []
    for item in data["version_updates_today"]:
        title = short_title(item)
        status = str(item.get("status") or "").strip()
        progress = str(item.get("progress") or "").strip()
        summary = title
        if status or progress:
            summary += f"：{status or '状态未填'}"
            if progress:
                summary += f"，进度 {progress}"
        version_update_items.append({"title": summary})
    return bullet_lines(unique_titles(completed_version_todos + version_update_items, 6), "✅ ", "暂无版本进度更新")


def version_progress_titles(data: dict[str, Any]) -> list[str]:
    completed_version_todos = [item for item in data["completed_today"] if report_category(item) == "version"]
    version_update_items = []
    for item in data["version_updates_today"]:
        title = short_title(item)
        status = str(item.get("status") or "").strip()
        progress = str(item.get("progress") or "").strip()
        summary = title
        if status or progress:
            summary += f"：{status or '状态未填'}"
            if progress:
                summary += f"，进度 {progress}"
        version_update_items.append({"title": summary})
    return unique_titles(completed_version_todos + version_update_items, 6)


def issue_followup_titles(data: dict[str, Any]) -> list[str]:
    changed_issue_ids = progressed_ids(data, {"issue"})
    changed_todo_ids = progressed_ids(data, {"todo"})
    issue_todos = [
        item
        for item in data["completed_today"] + data["today_todos"]
        if item.get("id") in changed_todo_ids and has_issue_signal(item)
    ]
    issues = [item for item in data["issue_updates_today"] if item.get("id") in changed_issue_ids]
    return unique_titles(issue_todos + issues, 6)


def customer_need_titles(data: dict[str, Any]) -> list[str]:
    changed_todo_ids = progressed_ids(data, {"todo"})
    changed_request_ids = progressed_ids(data, {"request"})
    changed_customization_ids = progressed_ids(data, {"customization"})
    customer_todos = [
        item
        for item in data["completed_today"] + data["today_todos"]
        if item.get("id") in changed_todo_ids and has_customer_signal(item)
    ]
    customizations = [item for item in data["customization_updates_today"] if item.get("id") in changed_customization_ids]
    requests = [
        item
        for item in data["request_updates_today"]
        if item.get("id") in changed_request_ids and has_customer_signal(item)
    ]
    return unique_titles(customer_todos + customizations + requests, 6)


def brief_report_markdown(data: dict[str, Any]) -> str:
    lines: list[str] = [
        f"## 📋 简要日报 | {cn_date(data['today'])}",
        "",
        "**今日完成工作:**",
        "",
        "**JimiLife 产品线：**",
        *bullet_lines(topic_lines(data, bucket="today", categories={"jimilife"}, limit=6, empty="暂无已标记完成事项"), "✅ ", ""),
        "",
        "**版本进度：**",
        *bullet_lines(topic_lines(data, bucket="today", categories={"version"}, limit=6, empty="暂无版本进度更新"), "✅ ", ""),
        "",
        "**问题处理：**",
        *bullet_lines(topic_lines(data, bucket="today", categories={"issue"}, limit=6, empty="暂无问题处理记录"), "✅ ", ""),
        "",
        "**客户需求跟进：**",
        *bullet_lines(topic_lines(data, bucket="today", categories={"customer"}, limit=6, empty="暂无客户需求跟进记录"), "✅ ", ""),
        "",
        "**其他：**",
        *bullet_lines(topic_lines(data, bucket="today", categories={"other"}, limit=6, empty="暂无已标记完成事项"), "✅ ", ""),
        "",
        "**明日计划工作:**",
        "",
        "**JimiLife 产品线：**",
        *bullet_lines(topic_lines(data, bucket="tomorrow", categories={"jimilife", "version"}, limit=8, empty="暂无待办事项"), "", ""),
        "",
        "**其他：**",
        *bullet_lines(topic_lines(data, bucket="tomorrow", categories={"issue", "customer", "other"}, limit=8, empty="暂无待办事项"), "", ""),
    ]
    return "\n".join(lines)


def brief_report_text(data: dict[str, Any]) -> str:
    lines: list[str] = [
        f"📋 简要日报 | {cn_date(data['today'])}",
        "",
        "今日完成工作:",
        "",
        "JimiLife 产品线：",
        *text_lines(topic_lines(data, bucket="today", categories={"jimilife"}, limit=6, empty="暂无已标记完成事项"), "✅ ", ""),
        "",
        "版本进度：",
        *text_lines(topic_lines(data, bucket="today", categories={"version"}, limit=6, empty="暂无版本进度更新"), "✅ ", ""),
        "",
        "问题处理：",
        *text_lines(topic_lines(data, bucket="today", categories={"issue"}, limit=6, empty="暂无问题处理记录"), "✅ ", ""),
        "",
        "客户需求跟进：",
        *text_lines(topic_lines(data, bucket="today", categories={"customer"}, limit=6, empty="暂无客户需求跟进记录"), "✅ ", ""),
        "",
        "其他：",
        *text_lines(topic_lines(data, bucket="today", categories={"other"}, limit=6, empty="暂无已标记完成事项"), "✅ ", ""),
        "",
        "明日计划工作:",
        "",
        "JimiLife 产品线：",
        *text_lines(topic_lines(data, bucket="tomorrow", categories={"jimilife", "version"}, limit=8, empty="暂无待办事项"), "", ""),
        "",
        "其他：",
        *text_lines(topic_lines(data, bucket="tomorrow", categories={"issue", "customer", "other"}, limit=8, empty="暂无待办事项"), "", ""),
    ]
    return "\n".join(lines)


def rendered_list(titles: list[str], empty: str, checked: bool = True) -> str:
    items = titles or [empty]
    icon = "✅ " if checked else ""
    return "<ul>" + "".join(f"<li>{html_escape(icon + item)}</li>" for item in items) + "</ul>"


def brief_report_html(data: dict[str, Any]) -> str:
    sections = [
        ("JimiLife 产品线", topic_lines(data, bucket="today", categories={"jimilife"}, limit=6, empty="暂无已标记完成事项"), "暂无已标记完成事项", True),
        ("版本进度", topic_lines(data, bucket="today", categories={"version"}, limit=6, empty="暂无版本进度更新"), "暂无版本进度更新", True),
        ("问题处理", topic_lines(data, bucket="today", categories={"issue"}, limit=6, empty="暂无问题处理记录"), "暂无问题处理记录", True),
        ("客户需求跟进", topic_lines(data, bucket="today", categories={"customer"}, limit=6, empty="暂无客户需求跟进记录"), "暂无客户需求跟进记录", True),
        ("其他", topic_lines(data, bucket="today", categories={"other"}, limit=6, empty="暂无已标记完成事项"), "暂无已标记完成事项", True),
    ]
    tomorrow_sections = [
        ("JimiLife 产品线", topic_lines(data, bucket="tomorrow", categories={"jimilife", "version"}, limit=8, empty="暂无待办事项"), "暂无待办事项", False),
        ("其他", topic_lines(data, bucket="tomorrow", categories={"issue", "customer", "other"}, limit=8, empty="暂无待办事项"), "暂无待办事项", False),
    ]
    completed_html = "".join(f"<section><h4>{html_escape(title)}</h4>{rendered_list(items, empty, checked)}</section>" for title, items, empty, checked in sections)
    tomorrow_html = "".join(f"<section><h4>{html_escape(title)}</h4>{rendered_list(items, empty, checked)}</section>" for title, items, empty, checked in tomorrow_sections)
    return f'<div class="brief-card"><h3>📋 简要日报 | {html_escape(cn_date(data["today"]))}</h3><h4>今日完成工作:</h4>{completed_html}<h4>明日计划工作:</h4>{tomorrow_html}</div>'


BASE_CSS = """
:root{color-scheme:dark;--bg:#06080d;--panel:#0d1520;--line:#1ee4e844;--cyan:#16d9e3;--lime:#a7f15a;--amber:#ffbd4a;--text:#edf7ff;--muted:#8ca3b5;--danger:#ff5d73}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 50% -20%,#12324a 0,#06080d 48%);color:var(--text);font-family:Inter,Arial,"PingFang SC","Microsoft YaHei",sans-serif;letter-spacing:0}
a{color:inherit;text-decoration:none}.shell{min-height:100vh;padding:20px}.top{display:flex;align-items:end;justify-content:space-between;margin-bottom:16px}.title{font-size:28px;font-weight:800}.sub{color:var(--muted);font-size:13px;margin-top:6px}.grid{display:grid;grid-template-columns:1.05fr 1.5fr 1.05fr;gap:14px}.panel{border:1px solid var(--line);background:linear-gradient(180deg,#0d1520dd,#081018dd);box-shadow:0 0 28px #16d9e314;border-radius:8px;padding:14px;min-width:0}.panel h2{font-size:15px;margin:0 0 12px;color:#dffbff}.stats{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin-bottom:14px}.stat{border:1px solid #ffffff16;background:#0b111a;padding:12px;border-radius:6px}.stat b{display:block;font-size:24px;color:var(--cyan)}.stat span{font-size:12px;color:var(--muted)}.list{display:grid;gap:8px}.item{border-left:3px solid var(--cyan);background:#ffffff08;padding:9px;border-radius:5px;min-width:0}.item strong{display:block;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.meta{margin-top:5px;color:var(--muted);font-size:12px}.tag{display:inline-block;border:1px solid #ffffff22;border-radius:999px;padding:2px 7px;margin-right:5px;color:#c7d7e5}.danger{color:var(--danger)}.amber{color:var(--amber)}.lime{color:var(--lime)}table{width:100%;border-collapse:collapse;font-size:12px}th,td{padding:8px;border-bottom:1px solid #ffffff12;text-align:left;vertical-align:top}th{color:var(--muted);font-weight:600}.network{display:flex;flex-wrap:wrap;gap:8px}.node{border:1px solid #ffffff1f;background:#081622;border-radius:999px;padding:6px 10px;font-size:12px;color:#cdeeff}.wide{grid-column:1 / -1}.tabs{display:flex;gap:8px}.tab{border:1px solid var(--line);border-radius:999px;padding:7px 12px;color:var(--muted)}.tab.active{color:var(--text);background:#16d9e31c}.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media(max-width:1000px){.grid,.two{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}.top{display:block}.tabs{margin-top:12px;flex-wrap:wrap}}
.report-actions{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:10px}.copybtn{border:1px solid var(--line);border-radius:6px;background:#16d9e31c;color:var(--text);padding:8px 12px;cursor:pointer}.copybtn:hover{background:#16d9e333}.copyplain{position:absolute;left:-9999px;top:auto;width:1px;height:1px;opacity:0}.brief-card{border:1px solid #ffffff1f;border-radius:6px;background:#050b12;padding:14px;color:#eaf8ff}.brief-card h3{font-size:18px;margin:0 0 16px;color:#fff}.brief-card h4{font-size:14px;margin:14px 0 8px;color:#dffbff}.brief-card section{border-top:1px solid #ffffff12;padding-top:8px}.brief-card ul{margin:0 0 6px;padding:0;list-style:none}.brief-card li{font-size:13px;line-height:1.65;color:#eaf8ff;overflow-wrap:anywhere}
.querybar{display:grid;grid-template-columns:2fr repeat(4,1fr);gap:10px;margin-bottom:14px}.querybar input,.querybar select{width:100%;border:1px solid #ffffff1f;border-radius:6px;background:#06111b;color:var(--text);padding:9px 10px;outline:none}.querybar input:focus,.querybar select:focus{border-color:var(--cyan);box-shadow:0 0 0 2px #16d9e31a}.query-layout{display:grid;grid-template-columns:1.35fr .9fr;gap:14px}.query-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:10px}.query-count{color:var(--muted);font-size:12px}.query-list{display:grid;gap:8px;max-height:68vh;overflow:auto;padding-right:4px}.query-row{width:100%;border:1px solid #ffffff12;border-left:3px solid var(--cyan);border-radius:5px;background:#ffffff08;color:var(--text);padding:10px;text-align:left;cursor:pointer}.query-row:hover,.query-row.active{background:#16d9e318;border-color:#16d9e366}.query-row-title{font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.query-row-grid{display:grid;grid-template-columns:1.1fr .8fr .8fr .9fr;gap:8px;margin-top:7px;color:var(--muted);font-size:12px}.detail{min-height:420px}.detail h3{margin:0 0 10px;font-size:17px}.detail-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-bottom:12px}.detail-field{border:1px solid #ffffff12;background:#ffffff07;border-radius:5px;padding:8px}.detail-field span{display:block;color:var(--muted);font-size:11px;margin-bottom:4px}.detail-body{white-space:pre-wrap;max-height:48vh;overflow:auto;border:1px solid #ffffff12;background:#050b12;border-radius:6px;padding:10px;color:#d8e8f4;font-size:12px;line-height:1.65}.related-section{margin-top:12px}.related-section h4{margin:0 0 8px;font-size:13px;color:#dffbff}.related-list{display:grid;gap:8px}.related-item{border:1px solid #ffffff12;background:#ffffff07;border-left:3px solid var(--lime);border-radius:5px;padding:8px}.related-item strong{display:block;font-size:12px;line-height:1.45}.empty{color:var(--muted);font-size:13px;padding:12px;border:1px dashed #ffffff22;border-radius:6px}@media(max-width:1000px){.querybar{grid-template-columns:1fr}.query-layout{grid-template-columns:1fr}.query-row-grid,.detail-grid{grid-template-columns:1fr}}
"""


def page_shell(title: str, data: dict[str, Any], body: str, active: str) -> str:
    tabs = [("index.html", "工作大屏"), ("workbench.html", "管理工作台"), ("daily.html", "今日"), ("weekly.html", "周检视"), ("report.html", "日报"), ("issues.html", "问题清单"), ("requests.html", "需求池"), ("versions.html", "版本管理"), ("customers.html", "客户管理"), ("tools.html", "工具")]
    tab_html = "".join(f'<a class="tab {"active" if key == active else ""}" href="{key}">{label}</a>' for key, label in tabs)
    inline = json.dumps(data, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html_escape(title)}</title>
<style>{BASE_CSS}</style>
</head>
<body>
<script>window.DASHBOARD_DATA={inline};</script>
<main class="shell">
  <header class="top">
    <div><div class="title">{html_escape(title)}</div><div class="sub">生成时间：{html_escape(data["generated_at"])} · 数据源：docs/product-work/data/product-work.db</div></div>
    <nav class="tabs">{tab_html}</nav>
  </header>
  {body}
</main>
</body>
</html>
"""


def item_card(item: dict[str, Any]) -> str:
    title = html_escape(item.get("title"))
    status = html_escape(item.get("status"))
    priority = html_escape(item.get("priority"))
    next_step = html_escape(item.get("next_step") or item.get("risk") or "")
    return f'<div class="item"><strong>{title}</strong><div class="meta"><span class="tag">{status or "未填状态"}</span><span class="tag">{priority or "未填优先级"}</span>{next_step}</div></div>'


def stats_html(data: dict[str, Any]) -> str:
    labels = [
        ("今日待办", "today_todos"),
        ("延期", "overdue"),
        ("活跃版本", "active_versions"),
        ("问题", "active_issues"),
        ("需求池", "active_requests"),
        ("客户", "customers"),
    ]
    return '<section class="stats">' + "".join(f'<div class="stat"><b>{data["stats"][key]}</b><span>{label}</span></div>' for label, key in labels) + "</section>"


def unique_values(items: list[dict[str, Any]], key: str) -> list[str]:
    values = {str(item.get(key) or "").strip() for item in items}
    return sorted(value for value in values if value)


def select_html(kind: str, key: str, label: str, values: list[str]) -> str:
    options = "".join(f'<option value="{html_escape(value)}">{html_escape(value)}</option>' for value in values)
    return f'<select id="{kind}-{key}"><option value="">{html_escape(label)}：全部</option>{options}</select>'


def query_stats_html(metrics: list[tuple[str, int]]) -> str:
    return '<section class="stats">' + "".join(f'<div class="stat"><b>{value}</b><span>{html_escape(label)}</span></div>' for label, value in metrics) + "</section>"


def query_script(config: dict[str, Any]) -> str:
    config_json = json.dumps(config, ensure_ascii=False)
    return f"""<script>
(function() {{
  const config = {config_json};
  const data = window.DASHBOARD_DATA[config.dataKey] || [];
  const rows = document.getElementById(config.kind + "-rows");
  const detail = document.getElementById(config.kind + "-detail");
  const count = document.getElementById(config.kind + "-count");
  const search = document.getElementById(config.kind + "-search");
  const filters = config.filters.map((filter) => [filter, document.getElementById(config.kind + "-" + filter.id)]);
  const related = config.relatedKey ? (window.DASHBOARD_DATA[config.relatedKey] || {{}}) : {{}};
  let selectedId = "";

  function esc(value) {{
    return String(value || "").replace(/[&<>"']/g, (ch) => ({{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;","'":"&#39;"}}[ch]));
  }}

  function field(item, key) {{
    return item[key] || "";
  }}

  function matches(item) {{
    const query = (search.value || "").trim().toLowerCase();
    const haystack = config.searchFields.map((key) => field(item, key)).join(" ").toLowerCase();
    if (query && !haystack.includes(query)) return false;
    return filters.every(([filter, el]) => !el.value || field(item, filter.key) === el.value);
  }}

  function rowMeta(item) {{
    return config.columns.map((column) => `<span>${{esc(column.label)}}：${{esc(field(item, column.key) || "未填")}}</span>`).join("");
  }}

  function relatedHtml(item) {{
    if (!config.relatedGroups || !config.relatedGroups.length) return "";
    const groups = related[item.id] || {{}};
    return config.relatedGroups.map((group) => {{
      const records = groups[group.key] || [];
      if (!records.length) {{
        return `<section class="related-section"><h4>${{esc(group.label)}}</h4><div class="empty">暂无关联记录</div></section>`;
      }}
      const items = records.map((record) => {{
        const meta = [
          record.status ? `状态：${{record.status}}` : "",
          record.priority ? `优先级：${{record.priority}}` : "",
          record.next_step ? `下一步：${{record.next_step}}` : "",
          record.planned_version ? `规划版本：${{record.planned_version}}` : "",
          record.version ? `版本：${{record.version}}` : "",
          record.updated_at ? `更新：${{record.updated_at}}` : "",
          record.source_path ? `来源：${{record.source_path}}` : ""
        ].filter(Boolean).join(" · ");
        return `<div class="related-item"><strong>${{esc(record.title || record.id)}}</strong><div class="meta">${{esc(meta || "暂无摘要")}}</div></div>`;
      }}).join("");
      return `<section class="related-section"><h4>${{esc(group.label)}}（${{records.length}}）</h4><div class="related-list">${{items}}</div></section>`;
    }}).join("");
  }}

  function showDetail(id) {{
    selectedId = id;
    const item = data.find((candidate) => candidate.id === id);
    rows.querySelectorAll(".query-row").forEach((row) => row.classList.toggle("active", row.dataset.id === id));
    if (!item) {{
      detail.innerHTML = '<div class="empty">请选择一条记录</div>';
      return;
    }}
    const fields = config.detailFields.map((fieldConfig) => `<div class="detail-field"><span>${{esc(fieldConfig.label)}}</span>${{esc(field(item, fieldConfig.key) || "未填")}}</div>`).join("");
    detail.innerHTML = `<h3>${{esc(item.title)}}</h3><div class="detail-grid">${{fields}}</div><div class="detail-body">${{esc(item.body || "暂无正文")}}</div>${{relatedHtml(item)}}`;
  }}

  function render() {{
    const filtered = data.filter(matches);
    count.textContent = `显示 ${{filtered.length}} / ${{data.length}} 条`;
    rows.innerHTML = "";
    if (!filtered.length) {{
      rows.innerHTML = '<div class="empty">没有符合条件的记录</div>';
      detail.innerHTML = '<div class="empty">没有可展示的详情</div>';
      return;
    }}
    for (const item of filtered) {{
      const button = document.createElement("button");
      button.type = "button";
      button.className = "query-row";
      button.dataset.id = item.id;
      button.innerHTML = `<div class="query-row-title">${{esc(item.title)}}</div><div class="query-row-grid">${{rowMeta(item)}}</div>`;
      button.addEventListener("click", () => showDetail(item.id));
      rows.appendChild(button);
    }}
    if (!filtered.some((item) => item.id === selectedId)) selectedId = filtered[0].id;
    showDetail(selectedId);
  }}

  search.addEventListener("input", render);
  filters.forEach(([, el]) => el.addEventListener("change", render));
  render();
}})();
</script>"""


def query_body(
    *,
    kind: str,
    title: str,
    data_key: str,
    items: list[dict[str, Any]],
    metrics: list[tuple[str, int]],
    search_placeholder: str,
    filters: list[tuple[str, str, str]],
    columns: list[tuple[str, str]],
    detail_fields: list[tuple[str, str]],
    search_fields: list[str],
    related_key: str = "",
    related_groups: list[tuple[str, str]] | None = None,
) -> str:
    controls = [f'<input id="{kind}-search" type="search" placeholder="{html_escape(search_placeholder)}">']
    controls.extend(select_html(kind, field_id, label, unique_values(items, key)) for field_id, key, label in filters)
    config = {
        "kind": kind,
        "dataKey": data_key,
        "filters": [{"id": field_id, "key": key} for field_id, key, _ in filters],
        "columns": [{"label": label, "key": key} for label, key in columns],
        "detailFields": [{"label": label, "key": key} for label, key in detail_fields],
        "searchFields": search_fields,
        "relatedKey": related_key,
        "relatedGroups": [{"label": label, "key": key} for label, key in (related_groups or [])],
    }
    return (
        query_stats_html(metrics)
        + f'<section class="panel wide"><h2>{html_escape(title)}</h2><div class="querybar">{"".join(controls)}</div></section>'
        + '<section class="query-layout">'
        + f'<div class="panel"><div class="query-head"><h2>查询结果</h2><span id="{kind}-count" class="query-count"></span></div><div id="{kind}-rows" class="query-list"></div></div>'
        + f'<aside class="panel detail" id="{kind}-detail"><div class="empty">请选择一条记录</div></aside>'
        + "</section>"
        + query_script(config)
    )


def index_body(data: dict[str, Any]) -> str:
    focus = "".join(item_card(item) for item in data["focus"]) or '<div class="meta">暂无重点事项</div>'
    today_items = "".join(item_card(item) for item in data["today_todos"]) or '<div class="meta">暂无今日待办</div>'
    version_rows = "".join(
        f"<tr><td>{html_escape(item['title'])}</td><td>{html_escape(item.get('status'))}</td><td>{html_escape(item.get('progress'))}</td><td>{html_escape(item.get('risk'))}</td><td>{html_escape(item.get('next_step'))}</td></tr>"
        for item in data["versions"]
    )
    customer_rows = "".join(
        f"<tr><td>{html_escape(item['name'])}</td><td>{html_escape(item.get('sales_owner'))}</td><td>{item['active']}</td><td>{html_escape('；'.join(child['title'] for child in item['items'][:3]))}</td></tr>"
        for item in data["customers"]
    )
    nodes = "".join(f'<span class="node">{html_escape(rel["source_type"])} → {html_escape(rel["target_type"])}</span>' for rel in data["relations"][:36])
    return (
        stats_html(data)
        + '<section class="grid">'
        + f'<div class="panel"><h2>当前重点 Top 3</h2><div class="list">{focus}</div></div>'
        + f'<div class="panel"><h2>项目版本汇总</h2><table><thead><tr><th>版本</th><th>状态</th><th>进度</th><th>风险项</th><th>下一步</th></tr></thead><tbody>{version_rows}</tbody></table></div>'
        + f'<div class="panel"><h2>今日待办</h2><div class="list">{today_items}</div></div>'
        + f'<div class="panel wide"><h2>客户待关注</h2><table><thead><tr><th>客户</th><th>销售</th><th>活跃事项</th><th>关注内容</th></tr></thead><tbody>{customer_rows}</tbody></table></div>'
        + f'<div class="panel wide"><h2>版本-客户-问题-待办-需求关联</h2><div class="network">{nodes}</div></div>'
        + "</section>"
    )


def daily_body(data: dict[str, Any]) -> str:
    today_items = "".join(item_card(item) for item in data["today_todos"]) or '<div class="meta">暂无今日待办</div>'
    overdue = "".join(item_card(item) for item in data["overdue"]) or '<div class="meta">暂无延期待办</div>'
    return stats_html(data) + f'<section class="two"><div class="panel"><h2>今天要处理什么</h2><div class="list">{today_items}</div></div><div class="panel"><h2>延期待处理</h2><div class="list">{overdue}</div></div></section>'


def weekly_body(data: dict[str, Any]) -> str:
    issues = "".join(item_card(item) for item in data["issues"][:10]) or '<div class="meta">暂无活跃问题</div>'
    requests = "".join(item_card(item) for item in data["requests"][:10]) or '<div class="meta">暂无活跃需求</div>'
    return stats_html(data) + f'<section class="two"><div class="panel"><h2>本周问题关注</h2><div class="list">{issues}</div></div><div class="panel"><h2>需求池检视</h2><div class="list">{requests}</div></div></section>'


def issues_body(data: dict[str, Any]) -> str:
    items = data["issue_list"]
    pending = sum(1 for item in items if any(word in str(item.get("status") or "") for word in ("待处理", "处理中")))
    waiting_reply = sum(1 for item in items if "待回复" in str(item.get("status") or ""))
    high_priority = sum(1 for item in items if any(word in str(item.get("priority") or "").lower() for word in ("p0", "p1", "high", "urgent", "紧急")))
    return query_body(
        kind="issues",
        title="问题清单查询",
        data_key="issue_list",
        items=items,
        metrics=[("全部问题", len(items)), ("待处理/处理中", pending), ("待回复", waiting_reply), ("高优先级", high_priority)],
        search_placeholder="搜索标题、正文、客户、销售、来源、计划版本",
        filters=[
            ("status", "status", "状态"),
            ("priority", "priority", "优先级"),
            ("source", "source_system", "来源"),
            ("customer", "customer_label", "客户"),
        ],
        columns=[
            ("状态", "status"),
            ("优先级", "priority"),
            ("客户", "customer_label"),
            ("更新时间", "updated_at"),
        ],
        detail_fields=[
            ("状态", "status"),
            ("优先级", "priority"),
            ("客户", "customer_label"),
            ("销售负责人", "sales_owner"),
            ("来源", "source_system"),
            ("Source ID", "source_id"),
            ("计划版本", "planned_version"),
            ("下一步", "next_step"),
            ("来源路径", "source_path"),
            ("更新时间", "updated_at"),
        ],
        search_fields=["title", "body", "customer_label", "sales_owner", "source_system", "source_id", "planned_version", "next_step"],
    )


def requests_body(data: dict[str, Any]) -> str:
    items = data["request_pool"]
    p0_p1 = sum(1 for item in items if any(word in str(item.get("priority") or "").lower() for word in ("p0", "p1", "high", "urgent", "紧急")))
    candidate = sum(1 for item in items if any(word in str(item.get("status") or "") for word in ("待分析", "待评审", "候选")))
    planned_versions = {str(item.get("planned_version") or "").strip() for item in items if item.get("planned_version")}
    return query_body(
        kind="requests",
        title="需求池查询",
        data_key="request_pool",
        items=items,
        metrics=[("全部需求", len(items)), ("P0/P1", p0_p1), ("待分析/待评审/候选", candidate), ("已规划版本", len(planned_versions))],
        search_placeholder="搜索标题、正文、规划月份、版本规划、来源问题",
        filters=[
            ("status", "status", "状态"),
            ("priority", "priority", "优先级"),
            ("month", "planned_month", "规划月份"),
            ("version-plan", "version_plan_filter", "版本规划"),
        ],
        columns=[
            ("状态", "status"),
            ("优先级", "priority"),
            ("规划月份", "planned_month"),
            ("版本规划", "version_plan_filter"),
        ],
        detail_fields=[
            ("状态", "status"),
            ("优先级", "priority"),
            ("规划月份", "planned_month"),
            ("版本规划", "version_plan_filter"),
            ("来源问题", "source_issue_ids"),
            ("下一步", "next_step"),
            ("来源路径", "source_path"),
            ("更新时间", "updated_at"),
        ],
        search_fields=["title", "body", "planned_month", "planned_version", "version_plan_filter", "source_issue_ids", "next_step"],
    )


def versions_body(data: dict[str, Any]) -> str:
    items = data["version_list"]
    active = sum(1 for item in items if not is_done(item.get("status", "")))
    pending_release_or_testing = sum(1 for item in items if any(word in str(item.get("status") or "") for word in ("待发布", "测试中")))
    high_priority = sum(1 for item in items if any(word in str(item.get("priority") or "").lower() for word in ("p0", "p1", "high", "urgent", "紧急")))
    return query_body(
        kind="versions",
        title="版本管理查询",
        data_key="version_list",
        items=items,
        metrics=[("全部版本", len(items)), ("活跃版本", active), ("待发布/测试中", pending_release_or_testing), ("高优先级", high_priority)],
        search_placeholder="搜索版本标题、正文、状态、规划月份、目标发布日期、风险项、下一步",
        filters=[
            ("status", "status", "状态"),
            ("priority", "priority", "优先级"),
            ("month", "planned_month", "规划月份"),
            ("release", "target_release_date", "目标发布日期"),
        ],
        columns=[
            ("状态", "status"),
            ("优先级", "priority"),
            ("进度", "progress"),
            ("目标发布日期", "target_release_date"),
        ],
        detail_fields=[
            ("状态", "status"),
            ("优先级", "priority"),
            ("进度", "progress"),
            ("规划月份", "planned_month"),
            ("目标发布日期", "target_release_date"),
            ("TAPD 版本", "tapd_version_id"),
            ("风险项", "risk"),
            ("下一步", "next_step"),
            ("来源路径", "source_path"),
            ("更新时间", "updated_at"),
        ],
        search_fields=["title", "body", "status", "planned_month", "target_release_date", "risk", "next_step", "progress"],
        related_key="version_relations",
        related_groups=[("包含需求", "requests"), ("包含待办", "todos"), ("包含问题", "issues")],
    )


def customers_body(data: dict[str, Any]) -> str:
    items = data["customer_list"]
    focus_count = sum(1 for item in items if item.get("customer_status") == "重点关注")
    following_count = sum(1 for item in items if item.get("customer_status") == "跟进中")
    info_count = sum(1 for item in items if item.get("needs_info") == "是")
    return query_body(
        kind="customers",
        title="客户管理查询",
        data_key="customer_list",
        items=items,
        metrics=[("全部客户", len(items)), ("重点关注客户", focus_count), ("跟进中客户", following_count), ("信息待补充客户", info_count)],
        search_placeholder="搜索客户名称、销售负责人、备注、关联事项",
        filters=[
            ("status", "customer_status", "客户状态"),
            ("sales", "sales_owner", "销售负责人"),
            ("focus", "has_focus", "是否重点关注"),
            ("info", "needs_info", "是否信息待补充"),
        ],
        columns=[
            ("当前状态", "customer_status"),
            ("销售负责人", "sales_owner"),
            ("活跃事项", "active_count"),
            ("重点事项", "focus_count"),
            ("最近更新", "updated_at"),
        ],
        detail_fields=[
            ("客户名称", "name"),
            ("当前状态", "customer_status"),
            ("销售负责人", "sales_owner"),
            ("活跃事项数", "active_count"),
            ("重点事项数", "focus_count"),
            ("关联记录数", "total_count"),
            ("信息待补充", "needs_info"),
            ("备注", "notes"),
            ("最近更新时间", "updated_at"),
        ],
        search_fields=["title", "name", "sales_owner", "notes", "customer_status", "focus_summary", "search_blob"],
        related_key="customer_relations",
        related_groups=[("重点关注事项", "focus"), ("问题记录", "issues"), ("待办记录", "todos"), ("客户定制", "customizations"), ("相关需求", "requests")],
    )


def report_body(data: dict[str, Any]) -> str:
    completed = [item for item in data["events"] if item["event_type"] in {"update_record", "add_record", "attach_file"}][:12]
    rows_html = "".join(f"<tr><td>{html_escape(item['created_at'])}</td><td>{html_escape(item['event_type'])}</td><td>{html_escape(item['entity_type'])}</td><td>{html_escape(item['entity_id'])}</td></tr>" for item in completed)
    tomorrow = "".join(item_card(item) for item in data["tomorrow_todos"][:8]) or '<div class="meta">暂无明日计划候选</div>'
    brief_text = html_escape(data.get("brief_report_text", ""))
    brief_html = brief_report_html(data)
    copy_script = "navigator.clipboard&&navigator.clipboard.writeText(document.getElementById('brief-report-text').value)"
    return (
        stats_html(data)
        + '<section class="two">'
        + f'<div class="panel"><div class="report-actions"><h2>可复制简要日报</h2><button class="copybtn" type="button" onclick="{copy_script}">复制纯文本</button></div>{brief_html}<textarea id="brief-report-text" class="copyplain" readonly>{brief_text}</textarea></div>'
        + f'<div class="panel"><h2>明日计划候选</h2><div class="list">{tomorrow}</div></div>'
        + f'<div class="panel wide"><h2>今日操作流水</h2><table><thead><tr><th>时间</th><th>动作</th><th>类型</th><th>ID</th></tr></thead><tbody>{rows_html}</tbody></table></div>'
        + "</section>"
    )


def write_pages(root: Path, data: dict[str, Any]) -> None:
    dashboard = root / "dashboard"
    dashboard.mkdir(parents=True, exist_ok=True)
    write_json(dashboard / "dashboard-data.json", data)
    pages = {
        "index.html": ("Product Work 工作统筹大屏", index_body(data), "index.html"),
        "daily.html": ("Product Work 今日工作", daily_body(data), "daily.html"),
        "weekly.html": ("Product Work 周检视", weekly_body(data), "weekly.html"),
        "report.html": ("Product Work 日报", report_body(data), "report.html"),
        "issues.html": ("Product Work 问题清单", issues_body(data), "issues.html"),
        "requests.html": ("Product Work 需求池", requests_body(data), "requests.html"),
        "versions.html": ("Product Work 版本管理", versions_body(data), "versions.html"),
        "customers.html": ("Product Work 客户管理", customers_body(data), "customers.html"),
    }
    for filename, (title, body, active) in pages.items():
        (dashboard / filename).write_text(page_shell(title, data, body, active), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    args = parser.parse_args()
    root = root_path(args.root)
    data = load_data(root)
    write_pages(root, data)
    print(root / "dashboard" / "index.html")
    print(root / "dashboard" / "daily.html")
    print(root / "dashboard" / "weekly.html")
    print(root / "dashboard" / "report.html")
    print(root / "dashboard" / "issues.html")
    print(root / "dashboard" / "requests.html")
    print(root / "dashboard" / "versions.html")
    print(root / "dashboard" / "customers.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
