#!/usr/bin/env python3
"""Serve the local Product Work management workbench and its SQLite API."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import io
import json
import os
import re
import ssl
from threading import Lock, Thread
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlencode, urlparse
from urllib.request import Request, urlopen
from uuid import uuid4

from generate_dashboard import load_data
from product_work_common import (
    RECORD_TABLES, SCHEMA_SQL, add_event, add_relation, connect, ensure_columns,
    is_done, now_iso, record_id, root_path, rows,
)


ENTITY_TABLES = {**RECORD_TABLES, "customer": "customers"}
EDITABLE = {
    "todo": {"title", "status", "priority", "todo_type", "planned_date", "due_at", "reminder_at", "completed_at", "version", "customer_id", "sales_owner", "next_step", "body"},
    "issue": {"title", "status", "priority", "customer_id", "sales_owner", "planned_version", "next_step", "body"},
    "request": {"title", "status", "priority", "customer_id", "planned_month", "planned_version", "next_step", "body"},
    "version": {"title", "status", "priority", "progress", "planned_month", "target_release_date", "risk", "prd_path", "next_step", "body"},
    "customer": {"name", "sales_owner", "notes", "customer_type", "attention_status", "app_release_status", "device_count", "user_count", "metrics_updated_at"},
}
TERMINAL_VERSION = {"已上线"}
IMEI_PATTERN = re.compile(r"^\d{15}$")
TRANSLATION_META_COLUMNS = {"编号", "文案代码", "渠道"}
TRANSLATION_REQUIRED_COLUMNS = {"文案代码", "渠道"}
PLACEHOLDER_PATTERN = re.compile(r"%s")


class ToolJobStore:
    """Small in-memory job registry for local workbench progress updates."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._jobs: dict[str, dict] = {}

    def start(self, kind: str, task) -> str:
        job_id = uuid4().hex
        with self._lock:
            self._jobs[job_id] = {"id": job_id, "kind": kind, "status": "queued", "events": [], "result": None, "error": ""}

        def emit(message: str, *, current: int | None = None, total: int | None = None, level: str = "info") -> None:
            with self._lock:
                job = self._jobs[job_id]
                job["events"].append({"at": now_iso(), "message": message, "level": level, "current": current, "total": total})
                job["events"] = job["events"][-120:]

        def run() -> None:
            with self._lock:
                self._jobs[job_id]["status"] = "running"
            emit("任务已启动")
            try:
                result = task(emit)
                with self._lock:
                    self._jobs[job_id].update({"status": "completed", "result": result})
                emit("任务执行完成", level="success")
            except Exception as exc:
                with self._lock:
                    self._jobs[job_id].update({"status": "failed", "error": str(exc)})
                emit(str(exc), level="error")

        Thread(target=run, daemon=True).start()
        return job_id

    def get(self, job_id: str) -> dict | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return json.loads(json.dumps(job, ensure_ascii=False)) if job else None


TOOL_JOBS = ToolJobStore()


def product_funs_config(config_path: Path | None = None) -> dict:
    """Read only server-side configuration for the device feature tool."""
    file_values: dict[str, str] = {}
    if config_path and config_path.exists():
        for raw_line in config_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                file_values[key.strip()] = value.strip()

    def setting(name: str, default: str = "") -> str:
        return os.getenv(name, file_values.get(name, default)).strip()

    environments = {
        "overseas": setting("PRODUCT_FUNS_OVERSEAS_BASE_URL"),
        "domestic": setting("PRODUCT_FUNS_DOMESTIC_BASE_URL"),
        "test": setting("PRODUCT_FUNS_TEST_BASE_URL"),
    }
    platform_environments = {
        "overseas": setting("PRODUCT_FUNS_PLATFORM_OVERSEAS_BASE_URL", "https://mx2-store-new.jimicloud.com/store-web"),
        "domestic": setting("PRODUCT_FUNS_PLATFORM_DOMESTIC_BASE_URL", "https://life.jimicloud.com/store-web"),
        "test": setting("PRODUCT_FUNS_PLATFORM_TEST_BASE_URL", "https://locater-test-cn.jimicloud.com/store-web"),
    }
    # Reuse the Jimilife connection convention from the device-query project.
    if not environments["overseas"]:
        environments["overseas"] = setting("JIMILIFE_BASE_URL")
    platform_token = setting("PRODUCT_FUNS_PLATFORM_TOKEN") or setting("PRODUCT_FUNS_TOKEN") or setting("JIMILIFE_TOKEN")
    platform_account = setting("PRODUCT_FUNS_PLATFORM_ACCOUNT") or setting("PRODUCT_FUNS_ACCOUNT") or setting("JIMILIFE_ACCOUNT")
    platform_password = setting("PRODUCT_FUNS_PLATFORM_PASSWORD") or setting("PRODUCT_FUNS_PASSWORD") or setting("JIMILIFE_PASSWORD")
    app_token = setting("PRODUCT_FUNS_APP_TOKEN")
    app_email = setting("PRODUCT_FUNS_APP_EMAIL")
    app_mobile = setting("PRODUCT_FUNS_APP_MOBILE")
    return {
        "environments": {key: value.rstrip("/") for key, value in environments.items()},
        "platform_environments": {key: value.rstrip("/") for key, value in platform_environments.items()},
        "platform_token": platform_token,
        "platform_account": platform_account,
        "platform_password": platform_password,
        "platform_password_is_md5": (setting("PRODUCT_FUNS_PLATFORM_PASSWORD_IS_MD5") or setting("PRODUCT_FUNS_PASSWORD_IS_MD5") or setting("JIMILIFE_PASSWORD_IS_MD5", "false")).lower() == "true",
        "app_token": app_token,
        "app_email": app_email,
        "app_mobile": app_mobile,
        "app_itc": setting("PRODUCT_FUNS_APP_ITC", "86"),
        "app_password": setting("PRODUCT_FUNS_APP_PASSWORD"),
        "app_password_is_md5": setting("PRODUCT_FUNS_APP_PASSWORD_IS_MD5", "false").lower() == "true",
        "app_code": setting("PRODUCT_FUNS_APP_CODE", "jimilifeapp20240701ds"),
        "tenant_id": setting("PRODUCT_FUNS_TENANT_ID", "0"),
        "secret": setting("PRODUCT_FUNS_SECRET"),
        "service_type": setting("PRODUCT_FUNS_SERVICE_TYPE", "1"),
    }


def parse_imeis(value: object) -> tuple[list[str], list[str], int]:
    raw = str(value or "")
    entries = [item.strip().replace(" ", "") for item in re.split(r"[\n\r,]+", raw) if item.strip()]
    valid, invalid, seen = [], [], set()
    duplicates = 0
    for imei in entries:
        if not IMEI_PATTERN.fullmatch(imei):
            invalid.append(imei)
        elif imei in seen:
            duplicates += 1
        else:
            seen.add(imei)
            valid.append(imei)
    return valid, invalid, duplicates


def product_funs_verification(operation: str, matched: dict | None, device_detail: dict) -> tuple[str, bool, str]:
    """Return the status, expiry flag, and reason from a post-update lookup."""
    if operation == "delete":
        if matched:
            return "failed", False, "回查仍存在目标功能编码"
        return "success", False, "删除接口成功，已回查确认目标功能不存在"
    if not matched:
        return "failed", False, "回查未找到目标功能编码"
    if is_expired(matched, device_detail):
        return "expired", True, "功能已过期"
    return "success", False, "更新接口成功，已回查到目标功能且未过期"


def norm_cell(value: object) -> str:
    if value is None:
        return ""
    return str(value).replace("\r\n", "\n").replace("\r", "\n").strip()


def read_xlsx_payload(file_payload: dict) -> tuple[str, dict]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:  # pragma: no cover - local dependency issue
        raise ValueError("当前 Python 环境缺少 openpyxl，无法解析 Excel") from exc
    name = norm_cell(file_payload.get("name")) or "未命名.xlsx"
    content = norm_cell(file_payload.get("content"))
    if not content:
        raise ValueError(f"{name} 缺少文件内容")
    if "," in content and content.startswith("data:"):
        content = content.split(",", 1)[1]
    try:
        raw = base64.b64decode(content, validate=True)
    except ValueError as exc:
        raise ValueError(f"{name} 文件内容不是有效 base64") from exc
    try:
        workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError(f"{name} 不是可读取的 xlsx 文件") from exc
    try:
        sheet_name = "ds_languages" if "ds_languages" in workbook.sheetnames else workbook.sheetnames[0]
        sheet = workbook[sheet_name]
        header = [norm_cell(value) for value in next(sheet.iter_rows(min_row=1, max_row=1, values_only=True))]
        while header and not header[-1]:
            header.pop()
        missing = sorted(TRANSLATION_REQUIRED_COLUMNS - set(header))
        if missing:
            raise ValueError(f"{name} 缺少必需表头：{'、'.join(missing)}")
        languages = [item for item in header if item and item not in TRANSLATION_META_COLUMNS]
        index = {column: offset for offset, column in enumerate(header)}
        records = []
        for row_no, values in enumerate(sheet.iter_rows(min_row=2, values_only=True), 2):
            row = {column: norm_cell(values[index[column]] if index[column] < len(values) else "") for column in header}
            if not any(row.values()):
                continue
            row["_row"] = row_no
            records.append(row)
        return name, {"name": name, "sheet": sheet_name, "header": header, "languages": languages, "rows": records}
    finally:
        workbook.close()


def inspect_translation_file(file_payload: dict) -> dict:
    name, parsed = read_xlsx_payload(file_payload)
    return {"name": name, "sheet": parsed["sheet"], "header": parsed["header"], "languages": parsed["languages"], "row_count": len(parsed["rows"])}


def translation_key(row: dict) -> tuple[str, str]:
    return norm_cell(row.get("文案代码")), norm_cell(row.get("渠道"))


def placeholder_sequence(value: str) -> list[str]:
    return PLACEHOLDER_PATTERN.findall(norm_cell(value))


def chinese_language(languages: list[str]) -> str:
    for language in languages:
        text = language.lower()
        if "中文" in language or "（zh）" in language or "(zh)" in text or text == "zh":
            return language
    return ""


def translation_result(file_name: str, row: object, code: str, channel: str, language: str, before_value: str, after_value: str, *, changed: bool, placeholder_diff: bool, special_issue: bool, issue: str, before_row: dict | None = None, after_row: dict | None = None, zh_lang: str = "") -> dict:
    return {
        "file": file_name,
        "row": row,
        "code": code,
        "channel": channel,
        "language": language,
        "before": norm_cell(before_value),
        "after": norm_cell(after_value),
        "zh_language": zh_lang,
        "zh_before": norm_cell(before_row.get(zh_lang) if before_row and zh_lang else ""),
        "zh_after": norm_cell(after_row.get(zh_lang) if after_row and zh_lang else ""),
        "before_placeholders": "、".join(placeholder_sequence(before_value)),
        "after_placeholders": "、".join(placeholder_sequence(after_value)),
        "changed": changed,
        "placeholder_diff": placeholder_diff,
        "special_issue": special_issue,
        "issue": issue,
    }


def contains_text(container: str, part: str, language: str) -> bool:
    haystack = norm_cell(container)
    needle = norm_cell(part)
    if not needle:
        return True
    if "en" in language.lower() or "english" in language.lower():
        return needle.casefold() in haystack.casefold()
    return needle in haystack


def compare_translation_files(before_file: dict, after_files: list[dict], language: str) -> dict:
    before_name, before = read_xlsx_payload(before_file)
    before_map = {translation_key(row): row for row in before["rows"]}
    before_keys = set(before_map)
    all_results = []
    file_summaries = []
    overall = {"total": 0, "matched": 0, "missing": 0, "changed": 0, "placeholder_diff": 0, "special_issues": 0}
    requested_all = language in {"", "__all__", "全部语言"}

    for after_file in after_files:
        after_name, after = read_xlsx_payload(after_file)
        common_languages = [item for item in after["languages"] if item in before["languages"]]
        zh_lang = chinese_language(common_languages)
        languages = common_languages if requested_all else [language]
        languages = [item for item in languages if item in common_languages]
        if not languages:
            raise ValueError(f"{after_name} 与调整前文件没有可对比的语言列")

        stats = {"file": after_name, "total": len(after["rows"]), "matched": 0, "missing": 0, "changed": 0, "placeholder_diff": 0, "special_issues": 0}
        changed_keys: set[tuple[str, str]] = set()
        placeholder_keys: set[tuple[str, str, str]] = set()
        after_map = {translation_key(row): row for row in after["rows"]}

        for after_row in after["rows"]:
            key = translation_key(after_row)
            before_row = before_map.get(key)
            overall["total"] += 1
            if not before_row:
                stats["missing"] += 1
                overall["missing"] += 1
                all_results.append(translation_result(after_name, after_row["_row"], key[0], key[1], "", "", "", changed=False, placeholder_diff=False, special_issue=False, issue="未匹配", after_row=after_row, zh_lang=zh_lang))
                continue
            stats["matched"] += 1
            overall["matched"] += 1
            for lang in languages:
                before_value = norm_cell(before_row.get(lang))
                after_value = norm_cell(after_row.get(lang))
                if before_value == after_value:
                    continue
                placeholder_diff = "%s" in before_value + after_value and placeholder_sequence(before_value) != placeholder_sequence(after_value)
                changed_keys.add(key)
                if placeholder_diff:
                    placeholder_keys.add((key[0], key[1], lang))
                all_results.append(translation_result(after_name, after_row["_row"], key[0], key[1], lang, before_value, after_value, changed=True, placeholder_diff=placeholder_diff, special_issue=False, issue="占位符差异" if placeholder_diff else "已调整", before_row=before_row, after_row=after_row, zh_lang=zh_lang))

        for lang in languages:
            for source_code, target_code in (("privacy_policy", "locater_terms_of_use_and_privacy_policy"), ("go_register", "no_account_go_register")):
                source = after_map.get((source_code, "")) or next((row for key, row in after_map.items() if key[0] == source_code), None)
                target = after_map.get((target_code, "")) or next((row for key, row in after_map.items() if key[0] == target_code), None)
                if not source or not target:
                    stats["special_issues"] += 1
                    all_results.append(translation_result(after_name, source.get("_row", "") if source else "", source_code, source.get("渠道", "") if source else "", lang, "", "", changed=False, placeholder_diff=False, special_issue=True, issue=f"规则目标缺失：{source_code} 或 {target_code}", after_row=source, zh_lang=zh_lang))
                elif not contains_text(target.get(lang), source.get(lang), lang):
                    stats["special_issues"] += 1
                    all_results.append(translation_result(after_name, target["_row"], target_code, target.get("渠道", ""), lang, source.get(lang), target.get(lang), changed=False, placeholder_diff=False, special_issue=True, issue=f"特殊规则异常：未包含 {source_code}", before_row=source, after_row=target, zh_lang=zh_lang))
            term_sources = [code for code in ("terms_of_use", "erms_of_use") if any(key[0] == code for key in after_map)]
            if not term_sources:
                stats["special_issues"] += 1
                all_results.append(translation_result(after_name, "", "terms_of_use", "", lang, "", "", changed=False, placeholder_diff=False, special_issue=True, issue="规则目标缺失：terms_of_use/erms_of_use", zh_lang=zh_lang))
            for source_code in term_sources:
                source = next((row for key, row in after_map.items() if key[0] == source_code), None)
                target = next((row for key, row in after_map.items() if key[0] == "locater_terms_of_use_and_privacy_policy"), None)
                if not source or not target:
                    stats["special_issues"] += 1
                    all_results.append(translation_result(after_name, source.get("_row", "") if source else "", source_code, source.get("渠道", "") if source else "", lang, "", "", changed=False, placeholder_diff=False, special_issue=True, issue=f"规则目标缺失：{source_code} 或 locater_terms_of_use_and_privacy_policy", after_row=source, zh_lang=zh_lang))
                elif not contains_text(target.get(lang), source.get(lang), lang):
                    stats["special_issues"] += 1
                    all_results.append(translation_result(after_name, target["_row"], "locater_terms_of_use_and_privacy_policy", target.get("渠道", ""), lang, source.get(lang), target.get(lang), changed=False, placeholder_diff=False, special_issue=True, issue=f"特殊规则异常：未包含 {source_code}", before_row=source, after_row=target, zh_lang=zh_lang))

        stats["changed"] = len(changed_keys)
        stats["placeholder_diff"] = len(placeholder_keys)
        overall["changed"] += stats["changed"]
        overall["placeholder_diff"] += stats["placeholder_diff"]
        overall["special_issues"] += stats["special_issues"]
        file_summaries.append(stats)

    return {"before": before_name, "languages": before["languages"], "selected_language": "__all__" if requested_all else language, "summary": overall, "files": file_summaries, "items": all_results}


def is_expired(function: dict, detail: dict) -> bool:
    if function.get("indefiniteDurationFlag"):
        return False
    expires = str(function.get("expireTime") or "").strip()
    if expires:
        try:
            return dt.datetime.fromisoformat(expires.replace("Z", "+00:00")).date() < dt.date.today()
        except ValueError:
            return False
    return detail.get("subscribeStatus") == 2 or (detail.get("remainDays") is not None and int(detail["remainDays"]) < 0)


class ProductFunsClient:
    def __init__(self, config: dict, environment: str) -> None:
        if environment not in config["environments"] or not config["environments"][environment]:
            raise ValueError("当前环境未配置或不允许执行")
        self.config = config
        self.base_url = config["environments"][environment]
        self.platform_base_url = config["platform_environments"][environment]
        self.environment = environment

    def _request(self, path: str, *, method: str = "POST", data: dict | None = None, headers: dict | None = None, platform: bool = False) -> dict:
        request_headers = {"Content-Type": "application/json", "Language": "zh", **(headers or {})}
        body = json.dumps(data or {}, ensure_ascii=False).encode("utf-8") if method != "GET" else None
        url = f"{self.platform_base_url if platform else self.base_url}{path}"
        try:
            with urlopen(Request(url, data=body, method=method, headers=request_headers), timeout=20, context=ssl.create_default_context()) as response:
                return json.loads(response.read().decode("utf-8") or "{}")
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise ValueError(f"平台请求失败 ({exc.code}): {detail[:300]}") from exc
        except URLError as exc:
            raise ValueError(f"平台连接失败: {exc.reason}") from exc

    def platform_token(self) -> str:
        if self.config["platform_token"]:
            return self.config["platform_token"]
        if not self.config["platform_account"] or not self.config["platform_password"]:
            raise ValueError("未配置平台登录 token 或账号密码")
        password = self.config["platform_password"]
        if not self.config["platform_password_is_md5"] and not re.fullmatch(r"[0-9a-fA-F]{32}", password):
            password = hashlib.md5(password.encode()).hexdigest()
        payload = self._request("/v1/auth/login", data={"account": self.config["platform_account"], "password": password.lower(), "reqId": uuid4().hex}, platform=True)
        token = (payload.get("data") or {}).get("accessToken")
        if not token:
            raise ValueError(f"平台登录失败: {payload.get('msg') or '未返回 accessToken'}")
        return token

    def app_token(self) -> str:
        if self.config["app_token"]:
            return self.config["app_token"]
        if not self.config["app_password"] or not (self.config["app_email"] or self.config["app_mobile"]):
            raise ValueError("未配置 APP 登录 token 或账号密码")
        password = self.config["app_password"]
        if not self.config["app_password_is_md5"] and not re.fullmatch(r"[0-9a-fA-F]{32}", password):
            password = hashlib.md5(password.encode()).hexdigest()
        payload = {"reqId": uuid4().hex, "password": password.lower(), "source": 2, "email": None, "telephone": None}
        if self.config["app_email"]:
            payload["email"] = self.config["app_email"]
        else:
            payload["telephone"] = {"itc": self.config["app_itc"], "mobile": self.config["app_mobile"]}
        response = self._request("/v1/account/login", data=payload, headers={"AppCode": self.config["app_code"]})
        token = (response.get("data") or {}).get("accessToken")
        if not token:
            raise ValueError(f"APP 登录失败: {response.get('msg') or '未返回 accessToken'}")
        return token

    def detail(self, imei: str, token: str) -> dict:
        last_error = ""
        for datacenter in ("US", "CN"):
            payload = self._request("/v1/device/getDeviceDetailInfo", data={"imei": imei, "reqId": uuid4().hex}, headers={"Authorization": token, "datacenter": datacenter}, platform=True)
            if payload.get("code") in (None, 0) and isinstance(payload.get("data"), dict) and payload["data"].get("imei"):
                return {"datacenter": datacenter, "detail": payload["data"]}
            last_error = str(payload.get("msg") or "设备不存在")
        raise ValueError(last_error)

    def update(self, imei: str, funs_code: str, operation: str, token: str) -> dict:
        if not self.config["secret"]:
            raise ValueError("未配置 PRODUCT_FUNS_SECRET")
        query = urlencode({"imeis": imei, "funsCode": funs_code, "serviceType": self.config["service_type"], "operateType": operation, "secret": self.config["secret"]})
        return self._request(f"/v1/common/internal/updateDeviceFunsByFunsCode?{query}", method="GET", headers={"Authorization": token, "tenantId": self.config["tenant_id"], "AppCode": self.config["app_code"]})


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


def customer_overview(conn, customer_id: str) -> dict | None:
    """Return one customer with direct and typed-relation work items."""
    customer_row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    if not customer_row:
        return None
    customer = dict(customer_row)
    groups: dict[str, list[dict]] = {"customizations": [], "issues": [], "requests": []}
    for kind, table, bucket in (("customization", "customizations", "customizations"), ("issue", "issues", "issues"), ("request", "requests", "requests")):
        result: dict[str, dict] = {}
        for row in conn.execute(f"SELECT * FROM {table} WHERE customer_id = ?", (customer_id,)):
            result[row["id"]] = dict(row)
        for row in conn.execute(
            """SELECT r.source_id FROM relations r WHERE r.source_type = ? AND r.target_type = 'customer'
               AND r.target_id = ? UNION SELECT r.target_id FROM relations r WHERE r.target_type = ?
               AND r.source_type = 'customer' AND r.source_id = ?""",
            (kind, customer_id, kind, customer_id),
        ):
            item = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (row[0],)).fetchone()
            if item:
                result[item["id"]] = dict(item)
        groups[bucket] = sorted(result.values(), key=lambda item: str(item.get("updated_at") or ""), reverse=True)
    aliases = rows(conn, """SELECT CASE WHEN source_id = ? THEN target_id ELSE source_id END AS id FROM relations
        WHERE relation_type = 'related_customer' AND ((source_type = 'customer' AND source_id = ?) OR (target_type = 'customer' AND target_id = ?))""", (customer_id, customer_id, customer_id))
    alias_ids = [item["id"] for item in aliases]
    alias_names = rows(conn, "SELECT id, name FROM customers WHERE id IN (%s)" % ",".join("?" for _ in alias_ids), alias_ids) if alias_ids else []
    items = [item for group in groups.values() for item in group]
    active_items = [item for item in items if not is_done(str(item.get("status") or ""))]
    missing = []
    if not str(customer.get("sales_owner") or "").strip():
        missing.append("销售负责人")
    if str(customer.get("app_release_status") or "") in {"", "未开始", "待补充"}:
        missing.append("APP 上架进展")
    if int(customer.get("device_count") or 0) <= 0:
        missing.append("设备数")
    if int(customer.get("user_count") or 0) <= 0:
        missing.append("用户数")
    customer["device_count_display"] = str(customer["device_count"]) if int(customer.get("device_count") or 0) > 0 else "待补充"
    customer["user_count_display"] = str(customer["user_count"]) if int(customer.get("user_count") or 0) > 0 else "待补充"
    return {"customer": customer, "groups": groups, "aliases": alias_names, "stats": {"total": len(items), "active": len(active_items), "customizations": len(groups["customizations"]), "issues": len(groups["issues"]), "requests": len(groups["requests"]), "missing_fields": missing}}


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
        if parsed.path == "/api/tools":
            config = product_funs_config(self.root / "product-funs.env")
            return self.send_json({
                "items": [
                    {"id": "product-funs", "name": "产品功能更新", "enabled": True, "risk": "high"},
                    {"id": "translation-compare", "name": "翻译词条对比", "enabled": True, "risk": "low"},
                ],
                "product_funs": {
                    "environments": [{"id": key, "configured": bool(value)} for key, value in config["environments"].items()],
                    "app_login_configured": bool(config["app_token"] or (config["app_password"] and (config["app_email"] or config["app_mobile"]))),
                    "platform_login_configured": bool(config["platform_token"] or (config["platform_account"] and config["platform_password"])),
                    "secret_configured": bool(config["secret"]),
                },
            })
        if parsed.path.startswith("/api/tools/jobs/"):
            job = TOOL_JOBS.get(parsed.path.rsplit("/", 1)[-1])
            return self.send_json(job if job else {"error": "任务不存在或已过期"}, 200 if job else 404)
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
        if parsed.path.startswith("/api/customers/") and parsed.path.endswith("/overview"):
            customer_id = unquote(parsed.path.removeprefix("/api/customers/").removesuffix("/overview").rstrip("/"))
            with connect(self.root) as conn:
                overview = customer_overview(conn, customer_id)
                return self.send_json(overview if overview else {"error": "客户不存在"}, 200 if overview else 404)
        if parsed.path.startswith("/api/records/"):
            record_path = parsed.path.removeprefix("/api/records/")
            parts = record_path.split("/", 1)
            kind = parts[0]
            if kind not in ENTITY_TABLES:
                return self.send_json({"error": "unknown record type"}, 404)
            if len(parts) == 2:
                with connect(self.root) as conn:
                    if kind == "customer":
                        overview = customer_overview(conn, unquote(parts[1]))
                        return self.send_json(overview["customer"] if overview else {"error": "记录不存在"}, 200 if overview else 404)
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
                result = rows(conn, sql, params)
                if kind == "customer":
                    enriched = []
                    for item in result:
                        overview = customer_overview(conn, item["id"])
                        if overview:
                            item.update({"active_count": overview["stats"]["active"], "total_count": overview["stats"]["total"], "missing_fields": overview["stats"]["missing_fields"]})
                        enriched.append(item)
                    result = enriched
                return self.send_json(result)
        return super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            payload = self.read_json()
            if parsed.path == "/api/reports/confirm":
                return self.confirm_report(payload)
            if parsed.path == "/api/tools/product-funs/preview":
                return self.preview_product_funs(payload)
            if parsed.path == "/api/tools/product-funs/execute":
                return self.execute_product_funs(payload)
            if parsed.path == "/api/tools/product-funs/execute/start":
                return self.start_product_funs_job(payload)
            if parsed.path == "/api/tools/translation-compare/inspect":
                return self.inspect_translation_compare(payload)
            if parsed.path == "/api/tools/translation-compare/preview":
                return self.preview_translation_compare(payload)
            if parsed.path == "/api/tools/translation-compare/preview/start":
                return self.start_translation_compare_job(payload)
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
            customer_id = str(values.get("customer_id") or "").strip()
            if customer_id and kind in {"todo", "issue", "request", "customization"}:
                if not conn.execute("SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone():
                    raise ValueError("关联客户不存在")
                add_relation(conn, kind, item_id, "belongs_to_customer", "customer", customer_id)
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
            customer_id = str(updates.get("customer_id") or "").strip()
            if customer_id and kind in {"todo", "issue", "request", "customization"}:
                if not conn.execute("SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone():
                    raise ValueError("关联客户不存在")
                add_relation(conn, kind, item_id, "belongs_to_customer", "customer", customer_id)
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

    def inspect_translation_compare(self, payload: dict) -> None:
        files = payload.get("files") or []
        if not isinstance(files, list) or not files:
            raise ValueError("请先选择 Excel 文件")
        self.send_json({"files": [inspect_translation_file(file_payload) for file_payload in files]})

    def translation_compare_result(self, payload: dict, progress=None) -> dict:
        before_file = payload.get("before")
        after_files = payload.get("after_files") or []
        language = norm_cell(payload.get("language")) or "__all__"
        if not isinstance(before_file, dict):
            raise ValueError("请上传调整前 Excel")
        if not isinstance(after_files, list) or not after_files:
            raise ValueError("请上传调整后 Excel")
        if progress:
            progress("读取并校验 Excel 文件")
        result = compare_translation_files(before_file, after_files, language)
        if progress:
            progress("词条比对完成，正在汇总差异")
        with connect(self.root) as conn:
            add_event(conn, "tool_preview", "tool", "translation-compare", {"before": result["before"], "after_files": [item["file"] for item in result["files"]], "language": result["selected_language"], **result["summary"]})
            conn.commit()
        return result

    def preview_translation_compare(self, payload: dict) -> None:
        self.send_json(self.translation_compare_result(payload))

    def start_translation_compare_job(self, payload: dict) -> None:
        job_id = TOOL_JOBS.start("translation-compare", lambda progress: self.translation_compare_result(payload, progress))
        self.send_json({"job_id": job_id}, HTTPStatus.ACCEPTED)

    def product_funs_input(self, payload: dict) -> tuple[list[str], list[str], int, str, str, str, str]:
        imeis, invalid, duplicates = parse_imeis(payload.get("imeis"))
        environment = str(payload.get("environment") or "").strip()
        funs_code = str(payload.get("funs_code") or "").strip()
        service_type = str(payload.get("service_type") or "").strip()
        operation = str(payload.get("operation") or "").strip().lower()
        if not environment:
            raise ValueError("请选择环境")
        if not funs_code:
            raise ValueError("请输入功能编码")
        if service_type not in {"1", "2"}:
            raise ValueError("服务类型仅支持 1（主服务）或 2（增值服务）")
        if operation not in {"add", "update", "delete"}:
            raise ValueError("更新方式仅支持 add、update 或 delete")
        return imeis, invalid, duplicates, environment, funs_code, service_type, operation

    def preview_product_funs(self, payload: dict) -> None:
        imeis, invalid, duplicates, environment, funs_code, service_type, operation = self.product_funs_input(payload)
        config = product_funs_config(self.root / "product-funs.env")
        response = {
            "valid_imeis": imeis,
            "invalid_imeis": invalid,
            "duplicates": duplicates,
            "total": len(imeis) + len(invalid) + duplicates,
            "executable": len(imeis),
            "environment": environment,
            "funs_code": funs_code,
            "service_type": service_type,
            "operation": operation,
            "configured": bool(config["environments"].get(environment)),
            "message": "预检查通过，可执行更新" if imeis and not invalid and environment in config["environments"] else "请先处理无效 IMEI 或环境配置",
        }
        with connect(self.root) as conn:
            add_event(conn, "tool_preview", "tool", "product-funs", {"environment": environment, "funs_code": funs_code, "service_type": service_type, "operation": operation, "total": response["total"], "valid": len(imeis), "invalid": len(invalid), "duplicates": duplicates})
            conn.commit()
        self.send_json(response)

    def product_funs_result(self, payload: dict, progress=None) -> dict:
        imeis, invalid, duplicates, environment, funs_code, service_type, operation = self.product_funs_input(payload)
        if invalid:
            raise ValueError("存在格式错误的 IMEI，请修正后再执行")
        if not imeis:
            raise ValueError("没有可执行的 IMEI")
        if progress:
            progress("开始登录校验")
        client = ProductFunsClient(product_funs_config(self.root / "product-funs.env"), environment)
        platform_token = client.platform_token()
        app_token = client.app_token()
        if progress:
            progress("登录校验完成")
            progress(f"开始批量更新与功能回查，共 {len(imeis)} 台设备")
        items = []
        for imei in imeis:
            item = {"imei": imei, "status": "failed", "reason": "", "expired": False, "datacenter": ""}
            try:
                before = client.detail(imei, platform_token)
                item["datacenter"] = before["datacenter"]
                detail = before["detail"]
                if detail.get("subscribeStatus") == 2 or (detail.get("remainDays") is not None and int(detail["remainDays"]) < 0):
                    item.update({"status": "expired", "expired": True, "reason": "设备服务已过期，未执行更新"})
                else:
                    client.config["service_type"] = service_type
                    updated = client.update(imei, funs_code, operation, app_token)
                    if updated.get("code") not in (None, 0):
                        item["reason"] = str(updated.get("msg") or "更新接口返回失败")
                    else:
                        checked = client.detail(imei, platform_token)
                        item["datacenter"] = checked["datacenter"]
                        functions = (checked["detail"].get("productFunctionList") or [])
                        matched = next((row for row in functions if str(row.get("funsCode") or "") == funs_code), None)
                        status, expired, reason = product_funs_verification(operation, matched, checked["detail"])
                        item.update({"status": status, "expired": expired, "reason": reason})
            except (ValueError, TypeError, OSError) as exc:
                is_read_timeout = isinstance(exc, TimeoutError) or "timed out" in str(exc).lower()
                item["reason"] = "读取平台数据超时，请稍后重试" if is_read_timeout else str(exc)
            items.append(item)

        if progress:
            progress("开始汇总执行结果")
        summary = {
            "total": len(items),
            "success": sum(item["status"] == "success" for item in items),
            "failed": sum(item["status"] == "failed" for item in items),
            "expired": sum(item["status"] == "expired" for item in items),
            "duplicates": duplicates,
        }
        with connect(self.root) as conn:
            add_event(conn, "tool_execute", "tool", "product-funs", {"environment": environment, "funs_code": funs_code, "service_type": service_type, "operation": operation, **summary})
            for item in items:
                add_event(conn, "tool_execute_result", "tool", f"product-funs:{item['imei']}", {"environment": environment, "funs_code": funs_code, "service_type": service_type, "operation": operation, **item})
            conn.commit()
        return {"summary": summary, "items": items, "environment": environment, "funs_code": funs_code, "service_type": service_type, "operation": operation}

    def execute_product_funs(self, payload: dict) -> None:
        self.send_json(self.product_funs_result(payload))

    def start_product_funs_job(self, payload: dict) -> None:
        job_id = TOOL_JOBS.start("product-funs", lambda progress: self.product_funs_result(payload, progress))
        self.send_json({"job_id": job_id}, HTTPStatus.ACCEPTED)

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
