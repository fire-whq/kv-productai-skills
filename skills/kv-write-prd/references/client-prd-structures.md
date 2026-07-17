# Web and APP PRD Structures

Use this reference when creating or restructuring a PRD that contains page, field, prototype, or interaction requirements.

## Shared top-level structure

Use this order for Web, APP, and mixed-client PRDs:

1. 基本信息
2. 背景与目标
3. 范围说明
4. 需求说明
5. 原型截图
6. 验收标准
7. 影响范围
8. 开放问题
9. 变更记录

Place prototype screenshots before acceptance criteria. Keep source references and internal maintenance notes outside the TAPD publish payload.

## Shared table rules

- Create the applicable requirement tables when the PRD is first written; prototype backfill updates those same tables.
- Never add a second "prototype field description", "prototype handoff", or equivalent duplicate section.
- Use only `新增`, `修改`, or `删除` in change-type columns. Omit unchanged fields, controls, paths, and interactions from the PRD body.
- Split categories into separate tables. Do not combine filters, list columns, form fields, detail fields, states, and interactions into one catch-all table.
- Remove an inapplicable subsection instead of leaving an empty table.

## Web requirement structure

Use these subsections under `4. 需求说明`:

1. 功能路径与权限
2. 筛选条件
3. 列表字段
4. 新增/编辑/配置表单字段
5. 详情字段
6. 状态枚举
7. 操作与交互规则

Function paths use `菜单 -> 功能/页面`. Permission types use only `菜单权限`, `功能权限`, or `无权限`.

## APP requirement structure

Use these subsections under `4. 需求说明`:

1. 功能入口与适用范围
2. 页面流程与导航关系
3. 页面展示内容
4. 输入/编辑/配置字段
5. 列表与详情字段（按需）
6. 状态与枚举
7. 操作与交互规则
8. 校验与异常处理
9. 系统权限与设备能力依赖
10. 消息、通知与跳转规则（按需）

APP paths use `APP tab/page -> entry control -> target page or action`. Record login state, account scope, supported product/device, device state, and other preconditions when they affect availability.

## Mixed Web and APP PRDs

Use one mixed PRD only when Web and APP changes are one strongly cohesive capability with one release and acceptance loop. Separate the Web and APP tables inside `4. 需求说明`; do not merge unlike field categories.
