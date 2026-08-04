# 更新历史

本文件将历史 ProductAI 技能更新记录迁移至独立 `kv-productai-skills` 仓库。

内容有意限定为技能变更、技能安装、镜像同步和可复用流程改进。产品状态更新、客户问题记录和日常 Product Work 记录保留在 ProductAI，不复制到此处。

## 2026-07-17

独立仓库初始化：

- 准备本地 `kv-productai-skills` 仓库。
- 从 ProductAI `skills/` 导入 9 个 `kv-*` 技能。
- 新增仓库级文档和维护脚本。
- 运行校验和安全检查：
  - `python3 scripts/validate_all_skills.py`：通过，共 9 个技能。
  - `python3 scripts/audit_public_safety.py`：未发现明显的发布安全问题。
  - 手动检查凭据关键词：未发现真实凭据。
- 确认 ProductAI `skills/` 与本仓库一致。
- 发现 WorkBuddy 和 Codex 镜像仍需在用户确认后显式同步。

## 2026-07-14

仓库拆分规划：

- 确认仓库名称：`kv-productai-skills`。
- 确认范围：全部 ProductAI `kv-*` 技能，团队共享前进行敏感数据审查。
- 确认第一阶段：保留 ProductAI 运行路径，并将 ProductAI `skills/` 视为镜像。
- 定义镜像：
  - ProductAI `skills/`
  - ProductAI `.workbuddy/skills/`
  - `~/.codex/skills/`
- 定义唯一可信来源方向：先更新本仓库，再同步镜像。
- 定义回流规则：若 ProductAI 现场工作先修改了技能，在将其视为长期有效变更前，应回流至本仓库。

该日期前后的 Product Work 技能演进：

- 强化 `workbench.html` / `workbench_server.py` 作为规范的 Product Work 可编辑界面。
- 保留静态 Product Work 页面，作为生成页面或兼容视图。
- 新增问题与需求记录的计划版本筛选模式。

## 2026-07-13

WorkBuddy 镜像批量同步：

- `kv-pm-work`:
  - 同步 `SKILL.md`、`agents/openai.yaml` 和 `scripts/generate_dashboard.py`。
  - 新增 `scripts/find_similar_records.py`。
  - 此批次不需要字段结构迁移。
- `kv-write-prd`:
  - 同步 `SKILL.md`。
  - 新增／更新 `references/delta-prd.md` 和 `references/tapd-publish.md`。
- `kv-daily-wiki-archive`:
  - 安装至 WorkBuddy 项目镜像。
  - 包含 `SKILL.md`、`agents/openai.yaml` 和参考文件。
- 当时其余技能与 WorkBuddy 同步不存在实质差异。

来自 `kv-llm-wiki` 工作的执行经验：

- 耗时较长的 TAPD/Wiki 同步任务应以可见的前台分段运行，不能以无人观察的后台任务运行。
- 每完成一批大规模 Wiki 回填后，都要重建索引并校验。

## 2026-07-10

`kv-pm-work` 工作台和刷新边界更新：

- 新增本地可编辑工作台服务：
  - `scripts/workbench_server.py`
  - 在 ProductAI 使用说明中记录默认本地服务端口为 8765。
- 更新 Product Work 字段结构指引：
  - 客户类型
  - 客户关注状态
  - APP 发布状态
  - 手动设备／用户指标
  - `versions.prd_path`
  - `daily_reports`
  - `daily_report_actions`
- 更新看板生成逻辑，使其包含工作台和工具入口。
- 在 `product_work_common.py` 中新增增量字段结构迁移辅助方法。
- 明确刷新规则：
  - 写入记录只会保存到 SQLite。
  - 生成报告／复盘不会隐式刷新看板。
  - 仅在明确请求时刷新看板。
- 已确认更新后来源与 WorkBuddy 镜像一致。

## 2026-07-09

初次 WorkBuddy 项目安装：

- 将 8 个 ProductAI 技能安装至 ProductAI `.workbuddy/skills/`：
  - `kv-app-design`
  - `kv-device-analysis`
  - `kv-llm-wiki`
  - `kv-pm-work`
  - `kv-release-notes`
  - `kv-translate-doc`
  - `kv-web-design`
  - `kv-write-prd`
- 完成已安装项目级技能的安全审查和脚本执行校验。
- 将旧版重复的用户级 WorkBuddy 技能从使用中移除。

相关 PRD 流程说明：

- Product Work 记录已显示，V2.13.0 平台分成 PRD 简化方面存在优化 PRD 技能的实际需求。

## 2026-06-24

`kv-release-notes` 基础：

- 创建 JimiLife 版本说明流程。
- 建立 Wiki 优先的起草方式：
  - 按版本检索本地 Wiki。
  - 起草前检查 TAPD 完整性。
  - 生成最终说明前回填过时或缺失的 Wiki 页面。
- 新增版本说明格式资源和数据来源流程参考。
- 新增规则：APP 版本信息必须与当前发布版本一致，不得使用过期示例文本。

## 2026-06-22

`kv-llm-wiki` 基础：

- 创建用于沉淀 ProductAI/JimiLife 长期知识的本地 Markdown Wiki 流程。
- 新增由 TAPD 支持的导入和回填能力。
- 新增检索／读取／索引／校验脚本。
- 将本地 Wiki 建立为供未来智能体和 PRD 工作复用的知识层。
- 新增热／温／冷等活跃度分层知识管理思路。

`kv-write-prd` 基础：

- 新增每份 PRD 只对应一个功能的流程约束。
- 新增需确认后才能生成 PRD 的规则。
- 新增必填的 `所属功能` 元数据和校验器检查。
- 新增现有、修改和新增逻辑的 Mermaid 流程图颜色要求。
- 保持竞品分析为独立产物，不将竞品矩阵嵌入 PRD 正文。
- 在原始维护过程中确认工作区与已安装技能一致。

## 迁移说明

- 本历史为经过筛选的迁移记录，并非完整的 ProductAI 工作日志。
- 产品记录、客户记录、问题状态更新和 TAPD 故事 ID 会有意省略，除非它们直接解释技能行为。
- 后续变更应更新 `CHANGELOG.md`；仅当背景有助于团队成员理解技能流程存在的原因时，才在此补充详情。
