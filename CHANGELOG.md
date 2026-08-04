# 更新日志

## 未发布

- 更新 `kv-write-prd`、`kv-app-design` 和 `kv-web-design`：支持分组确认、易读的功能点结构、证据冲突处理、截图放置、预览路径校验和快速原型边界。
- 新增 APP 和 Web 截图质量参考，涵盖采集矩阵、视口／画布门槛、整页处理、弹窗检查、视觉校验及 PRD 交接完成规则。
- 更新增量 PRD 指引及标准／轻量模板：已校验的截图与对应功能点放在一起，不再强制使用独立截图章节。
- 更新 `kv-write-prd` 的可复用 PRD 撰写规则：功能点结构、限定范围的功能路径、带图例的选择性 Mermaid 使用、规则去重、同步规范、最小化数据分析和验收覆盖。
- 更新 `kv-write-prd` 标准与轻量模板、增量 PRD 指引和质量门槛；已将确认的变更同步至 ProductAI、WorkBuddy 和 Codex 镜像。
- 将此前的 ProductAI 技能更新历史迁移至 `docs/update-history.md`。
- 首次将 ProductAI `kv-*` 技能拆分为独立的 `kv-productai-skills` 仓库。
- 新增仓库级安全检查、校验、镜像比对和同步流程脚本。

## 2026-07-17 - 独立仓库初始化

- 创建本地 `kv-productai-skills` 仓库，作为 ProductAI `kv-*` 技能的上游来源。
- 导入 9 个技能：`kv-app-design`、`kv-daily-wiki-archive`、`kv-device-analysis`、`kv-llm-wiki`、`kv-pm-work`、`kv-release-notes`、`kv-translate-doc`、`kv-web-design` 和 `kv-write-prd`。
- 新增仓库级文档，覆盖 Codex 安装、WorkBuddy 安装、贡献流程、更新流程和发布检查。
- 新增维护脚本：
  - `audit_public_safety.py`
  - `validate_all_skills.py`
  - `compare_mirrors.py`
  - `sync_to_productai.py`
  - `sync_to_workbuddy.py`
  - `sync_to_codex.py`
- 已确认 ProductAI `skills/` 与本仓库一致。
- 发现 WorkBuddy 和 Codex 镜像仍需在确认后显式同步。

## 2026-07-14 - 拆分规划

- 确认拆分方向：`kv-productai-skills` 成为上游来源，ProductAI `skills/`、ProductAI `.workbuddy/skills/` 和 `~/.codex/skills/` 保持为镜像。
- 确认全部 `kv-*` 技能应在安全审查后纳入内部开源范围。
- 确认第一阶段保持 ProductAI 运行路径不变。
- 新增规则：ProductAI 现场优化必须回流至独立技能仓库。

## 2026-07-13 - WorkBuddy 技能批量同步

- 更新 WorkBuddy 项目镜像中的 `kv-pm-work`：
  - `SKILL.md`
  - `agents/openai.yaml`
  - `scripts/generate_dashboard.py`
  - `scripts/find_similar_records.py`
- 更新 WorkBuddy 项目镜像中的 `kv-write-prd`：
  - `SKILL.md`
  - `references/delta-prd.md`
  - `references/tapd-publish.md`
- 将 `kv-daily-wiki-archive` 新增至 WorkBuddy 项目镜像，包含 `SKILL.md`、`agents/openai.yaml` 和参考资料。
- 确认当时其余技能与 WorkBuddy 镜像不存在实质差异。

## 2026-07-10 - Product Work 技能工作台更新

- 更新 `kv-pm-work` 的本地可编辑工作台流程。
- 新增明确的刷新边界：写入记录不会自动刷新看板；刷新看板需要用户单独执行。
- 新增／更新：
  - `scripts/workbench_server.py`
  - `scripts/product_work_common.py`
  - `scripts/generate_dashboard.py`
  - `references/schema.md`
  - `agents/openai.yaml`
  - `SKILL.md`
- 新增字段结构支持：客户关注字段、手动指标字段、`versions.prd_path`、`daily_reports` 和 `daily_report_actions`。
- 已确认更新后 ProductAI 来源与 WorkBuddy 镜像一致。

## 2026-07-09 - WorkBuddy 项目技能安装

- 将 8 个 ProductAI `kv-*` 技能安装至项目级 WorkBuddy 镜像：
  - `kv-app-design`
  - `kv-device-analysis`
  - `kv-llm-wiki`
  - `kv-pm-work`
  - `kv-release-notes`
  - `kv-translate-doc`
  - `kv-web-design`
  - `kv-write-prd`
- 完成初步 WorkBuddy 安全审查和脚本校验。
- 将重复的旧版用户级 WorkBuddy 技能从使用中移除，并在仓库外保留备份。

## 2026-06-24 - 版本说明技能

- 创建 JimiLife 版本说明流程，基于 Wiki/TAPD 证据起草版本说明。
- 建立起草版本说明前的 Wiki 优先、TAPD 完整性检查和 Wiki 回填模式。
- 新增版本说明格式资源和数据来源流程参考。

## 2026-06-22 - Wiki 和 PRD 技能基础

- 创建 JimiLife LLM Wiki 流程，用于本地 Markdown 知识存储、TAPD 导入、检索、回读、索引和校验。
- 将 Wiki 检索整合进 PRD 撰写流程，使外部调研前先检查历史需求。
- 更新 `kv-write-prd` 基础规则：
  - 每份 PRD 只对应一个功能或一个紧密关联的能力组合
  - 需经确认才能创建 PRD
  - Mermaid 流程图颜色规则
  - 独立的竞品分析产物
  - 校验器检查必需的 PRD 结构
