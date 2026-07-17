#!/usr/bin/env python3
"""Atomically allocate the next P0001-style ID and create a local Markdown PRD."""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import os
import re
import unicodedata
from pathlib import Path


PRD_PATTERN = re.compile(r"^P(\d{4,})")
TEMPLATE_BY_PROFILE = {
    "lite": "prd-template-lite.md",
    "standard": "prd-template.md",
    "full": "prd-template.md",
}

CLIENT_REQUIREMENT_SECTIONS = {
    "web": """\
### 4.1 功能路径与权限

|变更类型|菜单路径|功能页面/操作|权限类型|规则说明|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|菜单权限/功能权限/无权限|[待补充]|

### 4.2 筛选条件

|变更类型|筛选条件|组件类型|长度|默认值|限制与查询规则|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.3 列表字段

|变更类型|字段|展示规则|排序/固定|空值与异常显示|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.4 新增/编辑/配置表单字段

|变更类型|字段|组件类型|长度|必填|默认值|限制、校验与保存规则|
|---|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|是/否|[待补充]|[待补充]|

### 4.5 详情字段

|变更类型|字段|展示类型|展示规则|空值与异常显示|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.6 状态枚举

|变更类型|状态值|展示文案|适用位置|触发/转换规则|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.7 操作与交互规则

|变更类型|页面/场景|操作|触发条件|系统处理|反馈、异常与恢复|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|[待补充]|
""",
    "app": """\
### 4.1 功能入口与适用范围

|变更类型|入口路径|目标页面/操作|可见/可用条件|适用账号、产品或设备|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.2 页面流程与导航关系

|变更类型|来源页面|触发操作|目标页面/结果|返回、关闭与中断恢复|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.3 页面展示内容

|变更类型|页面/区域|字段或元素|展示规则|状态与异常表现|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.4 输入/编辑/配置字段

|变更类型|页面/场景|字段|组件类型|长度|必填|默认值|格式、校验与错误提示|
|---|---|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|是/否|[待补充]|[待补充]|

### 4.5 列表与详情字段（按需）

|变更类型|页面类型|字段|展示规则|空值与异常显示|
|---|---|---|---|---|
|新增/修改/删除|列表/详情|[待补充]|[待补充]|[待补充]|

### 4.6 状态与枚举

|变更类型|状态类型|状态值|展示文案/样式|触发与转换规则|
|---|---|---|---|---|
|新增/修改/删除|业务/设备/连接/任务/页面|[待补充]|[待补充]|[待补充]|

### 4.7 操作与交互规则

|变更类型|页面/场景|手势或操作|触发条件|反馈|取消、返回与恢复|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|点击/长按/滑动/刷新等|[待补充]|[待补充]|[待补充]|

### 4.8 校验与异常处理

|变更类型|场景|校验/异常|系统处理|用户提示|恢复方式|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.9 系统权限与设备能力依赖

|变更类型|权限/能力|触发时机|前置条件|拒绝、不支持或不可用处理|
|---|---|---|---|---|
|新增/修改/删除|定位/蓝牙/通知/相机/设备能力等|[待补充]|[待补充]|[待补充]|

### 4.10 消息、通知与跳转规则（按需）

|变更类型|触发场景|载体|标题/正文规则|接收对象|点击跳转与失效处理|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|Push/消息列表/系统通知|[待补充]|[待补充]|[待补充]|
""",
    "mixed": """\
### 4.1 Web 端需求

[按 Web 的功能路径与权限、筛选条件、列表字段、表单字段、详情字段、状态枚举、操作与交互规则分别建表。]

### 4.2 APP 端需求

[按 APP 的功能入口、页面流程、展示内容、输入配置、状态、交互、异常、系统权限与设备依赖分别建表。]
""",
    "generic": """\
### 4.1 功能规则

|变更类型|场景|需求内容|系统处理|用户表现|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### 4.2 状态与交互

|变更类型|场景|状态/操作|触发条件|处理与恢复|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|
""",
}

OPTIONAL_SECTION_TEMPLATES = {
    "data": """\
### 8.1 数据、埋点与实验

|事件/指标|触发时机|属性|用途|数据负责人|
|---|---|---|---|---|
|[待补充]|[待补充]|[待补充]|[待补充]|[待补充]|
""",
    "nonfunctional": """\
### 8.2 非功能需求

|类别|要求/阈值|验证方式|
|---|---|---|
|性能|[待补充]|[待补充]|
|可用性与可靠性|[待补充]|[待补充]|
|安全与隐私|[待补充]|[待补充]|
|兼容性|[待补充]|[待补充]|
""",
    "risks": """\
### 8.3 依赖、风险与决策

### 依赖

|依赖|负责人|影响|状态|
|---|---|---|---|
|[待补充]|[待补充]|高/中/低|[待补充]|

### 承重假设

|假设|如果错了会怎样|最低成本验证|暂停/转向标准|
|---|---|---|---|
|[ASSUMPTION] [待补充]|[待补充]|[待补充]|[待补充]|
""",
    "release": """\
### 8.4 发布、监控与回滚

- **发布策略**：[待补充]
- **灰度范围**：[待补充]
- **监控与告警**：[待补充]
- **回滚条件**：[待补充]
""",
    "open-questions": """\
### 8.5 补充开放问题跟踪

|问题|影响|负责人|状态|
|---|---|---|---|
|[待补充]|高/中/低|[待补充]|开放|
""",
}


def safe_slug(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).strip()
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value)
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip(".-")
    return value[:80] or "untitled"


def highest_existing_id(output_dir: Path) -> int:
    highest = 0
    for path in output_dir.rglob("P*.md"):
        match = PRD_PATTERN.match(path.name)
        if match:
            highest = max(highest, int(match.group(1)))
    return highest


def discovery_link(discovery: str | None, output_path: Path) -> str:
    if not discovery:
        return "[待补充]"
    source = Path(discovery).resolve()
    if not source.is_file():
        raise SystemExit(f"Discovery brief does not exist: {source}")
    return os.path.relpath(source, output_path.parent)


def render_optional_sections(value: str) -> str:
    if not value:
        return ""
    requested = [item.strip() for item in value.split(",") if item.strip()]
    unknown = [item for item in requested if item not in OPTIONAL_SECTION_TEMPLATES]
    if unknown:
        allowed = ", ".join(sorted(OPTIONAL_SECTION_TEMPLATES))
        raise SystemExit(f"Unknown optional section(s): {', '.join(unknown)}. Allowed: {allowed}")
    if not requested:
        return ""
    return "\n" + "\n".join(OPTIONAL_SECTION_TEMPLATES[item].strip() for item in requested) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument(
        "--feature",
        default="",
        help="Feature covered by this PRD. One PRD should cover one feature or one tightly cohesive capability.",
    )
    parser.add_argument("--owner", default="[待确认]")
    parser.add_argument(
        "--confirmed",
        action="store_true",
        help="Required. Use only after the user has confirmed the solution brief and optional sections.",
    )
    parser.add_argument(
        "--mode",
        choices=["Create", "Update"],
        default="Create",
        help="Document work mode metadata. Use Update only when creating a revised successor document.",
    )
    parser.add_argument(
        "--profile",
        choices=sorted(TEMPLATE_BY_PROFILE),
        default="standard",
        help="PRD detail level: lite for small optimizations, standard for normal features, full for major/high-risk work.",
    )
    parser.add_argument(
        "--client",
        choices=sorted(CLIENT_REQUIREMENT_SECTIONS),
        default="generic",
        help="Requirement client structure: web, app, mixed, or generic for non-page requirements.",
    )
    parser.add_argument("--output-dir", default="./docs/prd")
    parser.add_argument("--discovery")
    parser.add_argument(
        "--include-optional",
        default="",
        help="Comma-separated optional sections confirmed by the user: data,nonfunctional,risks,release,open-questions.",
    )
    args = parser.parse_args()

    if not args.confirmed:
        raise SystemExit(
            "Refusing to create PRD: solution brief must be shown to the user and explicitly confirmed first. "
            "Rerun with --confirmed only after confirmation."
        )

    template_path = Path(__file__).resolve().parent.parent / "assets" / TEMPLATE_BY_PROFILE[args.profile]
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    slug = safe_slug(args.title)
    lock_path = output_dir / ".prd-number.lock"

    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        candidate = highest_existing_id(output_dir) + 1

        while True:
            prd_id = f"P{candidate:04d}"
            output_path = output_dir / f"{prd_id}-{slug}.md"
            try:
                handle = output_path.open("x", encoding="utf-8")
                break
            except FileExistsError:
                candidate += 1

        try:
            today = dt.date.today().isoformat()
            content = template_path.read_text(encoding="utf-8")
            content = (
                content.replace("{{PRD_ID}}", prd_id)
                .replace("{{TITLE}}", args.title.strip())
                .replace("{{FEATURE}}", (args.feature or args.title).strip())
                .replace("{{OWNER}}", args.owner.strip())
                .replace("{{MODE}}", args.mode)
                .replace("{{PROFILE}}", args.profile)
                .replace("{{CLIENT_TYPE}}", args.client)
                .replace("{{DATE}}", today)
                .replace("{{DISCOVERY_LINK}}", discovery_link(args.discovery, output_path))
                .replace("{{REQUIREMENT_SECTIONS}}", CLIENT_REQUIREMENT_SECTIONS[args.client].strip())
                .replace("{{OPTIONAL_SECTIONS}}", render_optional_sections(args.include_optional))
            )
            handle.write(content)
        except Exception:
            handle.close()
            output_path.unlink(missing_ok=True)
            raise
        else:
            handle.close()
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
