# Output Template

Use this template for JimiLife device capability analysis pages. Adapt titles and columns when the device or user request requires it.

## Frontmatter

```yaml
---
wiki_id: "operation-<device>-jimilife-app-capability-<yyyymmdd>"
title: "<设备型号> 设备接入 JimiLife APP 功能梳理"
entity_type: "operation"
source_system: "manual-document"
source_id: "<device>-device-docs-<yyyy-mm-dd>"
source_url: "<source-folder-or-document-list>"
status: ""
priority: ""
created_at: "<yyyy-mm-dd>T00:00:00+08:00"
updated_at: "<yyyy-mm-dd>T00:00:00+08:00"
synced_at: "<yyyy-mm-dd>T00:00:00+08:00"
tags: ["<设备型号>", "JimiLife APP", "设备接入", "告警", "设备指令"]
aliases: ["<设备型号> 接入分析", "<设备型号> 功能特性"]
related_ids: []
content_checksum: ""
---
```

## Sections

### 1. 资料范围

| 资料 | 用途 |
| --- | --- |
| `<file>` | `<command/protocol/manual/leaflet/slides/app-context>` |

### 2. 设备定位结论

Write a short product conclusion:

- What the device is.
- Which scenarios it serves.
- What it is not.
- Which APP terms should or should not be used.

### 3. 设备功能特性

| 分类 | 功能特性 | 中文说明 | C 端价值 | APP 表达建议 |
| --- | --- | --- | --- | --- |
| 定位能力 |  |  |  |  |
| 网络能力 |  |  |  |  |
| 电池能力 |  |  |  |  |
| 安装方式 |  |  |  |  |
| 防护/防拆 |  |  |  |  |
| 工作模式 |  |  |  |  |

### 4. C 端 APP 需要实现的功能

| 优先级 | 功能模块 | 需要实现的功能 | 对应设备能力/指令 | C 端说明 |
| --- | --- | --- | --- | --- |
| P0 |  |  |  |  |
| P1 |  |  |  |  |
| P2 |  |  |  |  |

Priority guidance:

- P0: core user value and minimum launch capability.
- P1: important optimization or configurable behavior.
- P2: admin, service, advanced, or later-phase capability.

### 5. 告警类型整理

| 告警类型 | 指令/来源 | 默认状态 | 推荐 C 端名称 | 触发说明 | APP 处理建议 |
| --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |

### 6. 设备指令设置整理

Break long command lists into groups:

- 通用查询指令
- 基础设置指令
- 上报与省电设置指令
- 安全与权限指令
- 告警设置指令

Use this table for each group:

| 设置项 | 指令 | 中文说明 | 推荐开放范围 / C 端建议 |
| --- | --- | --- | --- |
|  |  |  |  |

### 7. APP 信息架构和文案建议

| 页面/入口 | 建议功能 | 文案建议 | 不建议文案 |
| --- | --- | --- | --- |
| 设备首页 |  |  |  |
| 地图页 |  |  |  |
| 告警页 |  |  |  |
| 工作模式 |  |  |  |
| 设备信息 |  |  |  |
| 高级设置 |  |  |  |

### 8. 产品落地建议

Use numbered short recommendations. Cover:

- First-launch scope.
- C-end versus admin/service split.
- Naming and icon/button language.
- Risky commands and second-confirmation behavior.
- Product function configuration or sharing-permission implications.

### 9. 待确认问题

| 问题 | 影响 |
| --- | --- |
|  |  |
