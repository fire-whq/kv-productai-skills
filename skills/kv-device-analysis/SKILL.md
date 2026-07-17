---
name: kv-device-analysis
description: Analyze Jimi IoT hardware product documents, command lists, user manuals, leaflets, slides, and protocol PDFs into JimiLife APP product requirements. Use when Codex needs to learn device documents, summarize device capabilities, map them to C-end APP features, identify alarms, classify device commands/settings, decide which controls should be exposed to consumers versus service/admin users, and write a durable Markdown or Wiki artifact for product review.
---

# Device Capability Analysis

## Overview

Use this skill to turn hardware device documents into a product-facing JimiLife APP capability analysis. The output should help product, design, frontend, backend, QA, and support teams understand what the device can do, what the C-end APP should implement, which alarms exist, and which protocol commands should be exposed or hidden.

When the user asks to "学习几份设备文档", "总结设备功能特性", "结合 JimiLife APP / C 端使用属性", "整理功能、告警、设备指令设置", or similar, execute the workflow below and create a durable repo artifact unless the user explicitly asks for chat-only output.

## Repository Copy Policy

In the ProductAI repo, treat `skills/kv-device-analysis/` as the canonical project copy. Keep `/Users/jim-kevin/.codex/skills/kv-device-analysis/` as the global discovery mirror so Codex can invoke the skill from any workspace.

When updating this skill:

1. Update the ProductAI copy first.
2. Validate the ProductAI copy.
3. Mirror the same files to the global copy.
4. Validate the global copy if the validator is available.

## Required Companion Skills

- Use the PDF skill when source materials are PDFs, image-heavy PDFs, protocol files, command lists, user manuals, leaflets, or slides.
- Use the local `skills/kv-llm-wiki/` workflow when working inside the ProductAI repo and the user wants the result stored in the LLM Wiki.
- Use spreadsheet skills only when the user specifically asks for Excel/CSV output.

## Workflow

1. Resolve source files.
   - Confirm every mentioned device document exists.
   - Separate command/protocol PDFs, user manuals, leaflets, slides, and existing translated outputs.
   - Prefer local source files over memory or prior summaries.

2. Extract source evidence.
   - Extract text from PDFs first.
   - Render or inspect pages when extraction is empty, garbled, or image-heavy.
   - For command lists, capture command names, parameters, default values, replies, constraints, and notes.
   - For manuals and leaflets, capture device positioning, hardware specs, installation, indicators, app/config instructions, selling points, and scenarios.

3. Search existing JimiLife APP/Wiki context.
   - Search for device information, product function configuration, map location mode display, geofence display, device info pages, alarm settings, command sending, sharing permissions, and feature/version constraints.
   - Reuse existing JimiLife rules instead of inventing new APP behavior.
   - Record which existing Wiki pages or requirements influenced the analysis.

4. Build the product interpretation.
   - Classify the device by real capability, not by category assumptions. For example, an asset tracker mounted on vehicles is not automatically a vehicle-control device.
   - Decide whether controls are consumer-safe, service-only, platform-only, or not applicable.
   - Translate protocol terms into user-facing C-end language.
   - Avoid exposing raw command syntax to consumers unless the task is specifically about protocol documentation.

5. Produce the artifact.
   - Prefer a Markdown Wiki page in `docs/llm-wiki/operations/` for ProductAI knowledge work.
   - Include frontmatter compatible with the JimiLife Wiki.
   - Keep tables review-friendly and implementation-oriented.
   - Rebuild the Wiki catalog and validate the Wiki when a page is added or modified.

## Output Structure

Use the structure in `references/output-template.md` unless the user requests a different format.

Minimum sections:

1. 资料范围
2. 设备定位结论
3. 设备功能特性
4. C 端 APP 需要实现的功能
5. 告警类型整理
6. 设备指令设置整理
7. APP 信息架构和文案建议
8. 产品落地建议
9. 待确认问题

## C-End Product Rules

- Prefer user language: "实时位置", "历史轨迹", "安全区域", "低电提醒", "设备被移除", "外壳被打开", "工作模式", "续航优先".
- Avoid protocol language in C-end UI: "GPRS", "M=0", "MODE,1,T1,T2", "防御", "阻塞告警" unless shown in advanced diagnostics.
- Do not infer vehicle-control features from vehicle usage scenarios. Only use "点火", "熄火", "断油电", or "恢复油电" when the device documents clearly show ACC, relay, fuel/power cut, or equivalent vehicle-control hardware and commands.
- Hide or restrict high-risk controls such as server, APN, network bands, factory reset, command password, SMS whitelist, and remote shutdown unless the target is admin/service tooling.
- Present working-mode settings as product choices first: "实时优先", "续航优先", "定时定位", "自定义". Put raw reporting intervals behind advanced settings when needed.

## Command Classification

Group commands by product responsibility:

- General query: firmware, parameters, battery, network, status, position, URL.
- Basic setting: APN, server, time zone, Wi-Fi/LBS data reporting, heartbeat, sensor sensitivity, restart/factory reset, network mode.
- Reporting and power saving: work mode, moving/static power strategy, sensor detection, corner/static reports, batch upload, identifier/battery upload.
- Security and permission: command password, power-off limitation, remote shutdown, SMS whitelist.
- Alarm setting: geofence, vibration, low battery, charging, power on/off, tamper/removal, cover removal, GPS blind, network blocking/jamming, overspeed.

For each command or command group, decide:

- APP visible and editable
- APP visible but read-only
- Admin/service only
- Platform/internal only
- Not applicable or unsafe for this product

## Validation

Before finishing:

- Verify the artifact exists and is searchable if written to Wiki.
- Run `rebuild_index.py` and `validate_wiki.py` for ProductAI Wiki pages.
- State whether validation passed.
- If validation fails because of pre-existing repository issues, distinguish those from the new artifact.
- Mention unrelated dirty worktree changes only when they affect the user.
