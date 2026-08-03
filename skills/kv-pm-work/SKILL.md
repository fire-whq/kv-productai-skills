---
name: kv-pm-work
description: 管理 ProductAI 日常产品工作台账，使用 SQLite 替代 Markdown 单文件，覆盖待办、版本迭代、客户、问题、需求池、附件、关联关系、本机可编辑管理工作台、工作大屏、日报、周报/周检视、截图识别、重复记录检查、记录合并/更新建议和 TAPD 缺陷同步。用户说“待办”“记录问题”“转入需求池”“更新版本”“客户定制”“打开工作台”“刷新工作大屏”“生成日报”“生成周报”“生成周检视”“周报存档”“查看问题清单”“查询需求”“查询版本”“查看客户管理”“同步 TAPD 缺陷”“添加图片”或要求迁移、查看、更新产品工作记录时使用。
---

# 产品工作管理器

用于管理高频变化的产品工作记录。SQLite 是事实源，`http://127.0.0.1:8765/` 的本机工作台是后续产品管理工作大屏和管理界面的唯一主入口。旧静态 HTML 大屏/查询页已经停用，只作为历史兼容产物，不再作为新功能、新筛选、新交互的修改目标。不要再在 `docs/llm-wiki/work-todos`、`version-tracking`、`issues-and-requests`、`request-pool`、`customer-customizations` 或 `work-dashboard` 中创建新的 Markdown 工作记录。

## 路径

- 数据根目录：`docs/product-work/`
- 数据库：`docs/product-work/data/product-work.db`
- 附件目录：`docs/product-work/attachments/YYYY/MM/`
- 本机工作台主入口：`docs/product-work/dashboard/workbench.html`（通过 `workbench_server.py` 访问 `http://127.0.0.1:8765/`）
- 旧静态 HTML 视图：`docs/product-work/dashboard/index.html`、`requests.html`、`versions.html` 等，仅保留兼容；不要作为后续大屏改动目标。
- 旧 Markdown 归档：`docs/product-work/archive/`

## 核心命令

初始化存储：

```bash
python3 skills/kv-pm-work/scripts/init_product_work.py --root ./docs/product-work
```

迁移旧 Wiki 工作记录：

```bash
python3 skills/kv-pm-work/scripts/migrate_from_wiki.py --wiki-root ./docs/llm-wiki --root ./docs/product-work --archive
```

旧静态 HTML 生成（已停用，仅在明确要求导出/兼容旧页面时使用）：

```bash
python3 skills/kv-pm-work/scripts/generate_dashboard.py --root ./docs/product-work
```

启动产品管理工作大屏/本机可编辑管理工作台：

```bash
python3 skills/kv-pm-work/scripts/workbench_server.py --root ./docs/product-work
```

校验数据和输出：

```bash
python3 skills/kv-pm-work/scripts/validate_product_work.py --root ./docs/product-work
```

查找相似记录：

```bash
python3 skills/kv-pm-work/scripts/find_similar_records.py --root ./docs/product-work --query "关键词"
```

## 日常操作

处理自然语言请求时，把用户意图映射到脚本：

- `待办 ...` -> `add_record.py --type todo`
- `记录问题 ...` -> `add_record.py --type issue`
- `把问题 ... 转入需求池` -> 创建或更新 `request`，再关联来源 `issue`。
- `更新版本 ...` -> 优先查询现有版本号；版本号已存在时使用 `update_record.py --type version` 追加/更新到原版本，不新增重复版本；确认为新版本时再使用 `add_record.py --type version`。
- `给问题/需求/待办 ... 添加图片` -> `attach_file.py`
- `刷新工作大屏` / `打开工作大屏` / `打开工作台` -> 启动或继续使用 `workbench_server.py`，访问 `http://127.0.0.1:8765/`。工作台支持筛选、分组、新增、详情内直接编辑和版本/客户关联；重点事项可从大屏卡片进入对应详情。
- `管理待办、问题、需求、客户或版本` / `查看问题清单` / `查询需求` / `查询版本` / `查看客户管理` -> 全部在 `workbench.html` 对应标签页处理；后续新增筛选、字段、交互和展示逻辑都改这套工作台，不再改旧静态 `issues.html`、`requests.html`、`versions.html`、`customers.html`。
- `生成日报` -> 优先使用工作台 `report` 页和 `/api/summary`、`/api/reports/context` 数据；不要为了日报默认刷新旧静态 HTML 大屏。
- `生成周报` / `生成周检视` -> 先运行 `build_weekly_context.py` 汇总周期内实体、完成时间和事件，再生成周报；不要默认刷新旧静态 HTML 大屏。

## 输入识别与截图处理

用户提供文字、截图或图文混合内容时，先识别内容类型，再决定记录入口：

- **问题**：异常、不可用、显示不一致、接口失败、客户反馈 BUG、线上客诉、截图圈出错误现象 -> `issue`。
- **需求**：希望新增、优化、支持、调整规则、客户提出能力诉求 -> `request`。
- **待办**：今天处理、明天跟进、安排会议、输出资料、同步客户、确认结果 -> `todo`。
- **版本/项目进度**：上线、提测、审核、发布、研发中、测试中、版本号状态变化 -> `version` 或关联版本待办。
- **客户定制**：客户 APP、Logo、主题色、上架、租户配置、客户培训、客户账号资料 -> `customization` 或客户关联待办。

截图处理规则：

- 先读取截图中的文字、界面模块、标注位置、异常现象和可见时间/账号/设备线索。
- 截图只作为线索，不把推测当事实；根因、影响范围、版本和责任人不明确时写为“待确认”。
- 图文信息冲突时，以用户文字为准，并在正文记录“截图线索”和“待确认点”。
- 记录成功后用 `attach_file.py` 保存截图，并关联到对应记录。

## 新增前查重

新增 `todo`、`issue`、`request`、`customization`、`version` 前，先检查是否已有相似记录：

```bash
python3 skills/kv-pm-work/scripts/find_similar_records.py --root ./docs/product-work --type issue --query "客户名 功能 现象"
```

查重维度：

- 客户名、版本号、设备型号、功能模块、TAPD ID、ICCID、IMEI、订单号等显式标识。
- 标题、正文、下一步、规划版本、关联客户中的相似关键词。
- 同一客户 + 同一模块 + 相近现象默认视为疑似重复。

处理规则：

- 如果没有明显相似记录，可以新增。
- 如果命中 1 条高相似记录，先提醒用户建议“更新已有记录”或“合并到已有记录”，用户确认后再写入。
- 如果命中多条候选，列出候选记录标题、类型、状态和更新时间，请用户选择处理方式。
- 可选处理方案只包含：新增独立记录、更新已有记录、合并到已有记录、关闭/标记旧记录为已合并、暂不处理并补充信息。
- 不做删除操作；即使用户提到删除，也优先建议关闭或合并并保留审计记录。

## 更新与关联规则

所有内容更新时，先自动识别是否存在相关待办、版本、问题、需求池、客户定制或客户记录：

- 更新版本信息时，按版本号优先匹配 `versions`，再关联相关 `todos`、`issues`、`requests`。
- 更新客户反馈时，按客户名匹配 `customers`，再检查该客户下的活跃问题、需求、待办和定制记录。
- 问题中包含需求诉求时，拆成 `issue` + `request`，并建立来源关联；不要把问题修复和新功能诉求混成一个状态。
- 已有 TAPD 缺陷 ID、需求 ID 或迭代 ID 时，写入 `source_id`、正文同步记录或关联字段，避免重复创建。
- 只在用户确认后改变已有记录状态；不擅自关闭、合并或重分类。

## TAPD 缺陷同步

问题记录完成后，如果问题属于线上问题、客户反馈、APP/SaaS 异常、功能不可用、截图反馈或用户明确要求同步 TAPD，先提醒用户：

> 已完成本地问题记录，是否需要同步到 TAPD 缺陷？

用户确认后再执行 TAPD 同步。同步流程：

1. 检查本地问题是否已有 `source_id=tapd-bug-*` 或正文中的 TAPD 缺陷 ID；已有则提示更新已有 TAPD 缺陷，不重复创建。
2. 上传问题附件图片：
   `tapd-cli attachment upload-image workspaceid=$TAPD_WORKSPACE_IDS file=/path/to/image.png`
3. 创建 TAPD 缺陷：
   `tapd-cli bug add workspaceid=$TAPD_WORKSPACE_IDS title="【线上问题】..." priority_label=high severity=serious module="Jimi life APP" label="线上问题,客户反馈,客户名,功能" description="<HTML>..."`
4. 根据用户明确要求更新标准字段，如 `current_owner`、`originphase`、`priority_label`、`severity`、`module`、`label`。
5. 默认不填写 TAPD 的“测试轮次”字段，不自动写 `custom_field_6`。
6. 只有在已经查询 `tapd-cli bug fields workspaceid=... all_options=1` 并确认字段名和值合法后，才允许写 TAPD 自定义字段。
7. 创建或更新成功后，把 TAPD 缺陷 ID 回写到本地 `issues.source_id`，并在正文追加同步记录。
8. TAPD 网络、权限或字段失败时，保留本地记录和附件，明确告诉用户 TAPD 未同步成功及失败原因。

## 刷新边界

- 新增、修改记录或添加附件后，只写入 SQLite 并保留审计事件；**不要自动生成旧静态 HTML 快照**。
- 用户说“刷新/打开/查看工作大屏”时，处理 `workbench_server.py` / `workbench.html` 这套本机工作台；不要再把需求理解为运行 `generate_dashboard.py`。
- 仅在用户明确要求“导出旧静态页面”“兼容旧 HTML 视图”或指定 `index.html`、`requests.html` 等静态文件时，才运行 `generate_dashboard.py`。
- 本机工作台的列表和详情保存后只刷新当前页面数据；它不是生成式大屏的刷新动作。
- 涉及迁移、批量日报回填或结构字段变更时，写入完成后运行 `validate_product_work.py`；普通单条记录更新不必额外校验。

## 日报输出

用户说“生成日报”时，优先使用本机工作台/API 数据，不再默认刷新旧静态 HTML 视图。需要提供两类结果：

- 完整日报入口：`http://127.0.0.1:8765/` 的 `日报` 标签页。
- 简要日报文本：通过工作台 `/api/summary` 或 `/api/reports/context` 读取和整理，格式固定为“简要日报 | YYYY年MM月DD日 周X”，复制内容为纯文本，不带 `**`、`-` 等 Markdown 源码符号。
- 日报按“主题”聚合，不直接平铺待办标题；同一主题只出现一次，每条输出尽量是“事项 + 当前进展/结果 + 下一步”。
- 主题识别优先级：TAPD/来源 ID、版本号、ICCID/IMEI/订单号等显式标识、客户 + 功能模块关键词、标题相似度。
- 生成日报时同步检查同主题下的项目、客户、待办、问题、需求池、客户定制和关联关系；如果大屏或工作台只更新了其中一类记录，日报要拉取同主题最新状态、下一步和关联事项一起生成摘要。
- 问题处理、客户需求跟进只汇总当天新增、有进展或同主题被同步更新的记录；不要把历史迁移记录、全部活跃问题或全部客户需求都展示进日报。
- 明日计划只展示明确安排到明天、逾期、高优先级，或今日已推进但仍有下一步的主题；不要在没有明日计划时兜底展示全部活跃待办。
- 如果一条记录同时命中今日完成、版本进度、问题处理、客户需求跟进或明日计划，只保留在最贴合的主题栏目，后续栏目过滤重复主题。

## 版本管理写入

记录或新增版本前必须先校验版本号：

- 从标题和正文中提取 `Vx.x.x` / `Vx.x.x.x` 这类版本号，再查询 `versions` 表现有记录。
- 如果版本号已存在，直接更新已有版本，追加新的进展、节点、风险、上线状态或 TAPD 链接，不要新增同版本号记录。
- 如果版本号不明确、缺失或一次出现多个可能版本号，先询问用户：这次信息是追加到哪个已有版本，还是新增一个新的明确版本号；用户确认前不要写入版本记录。
- 如果用户明确说明“这不是版本，是需求/问题/专项”，应写入对应 `request`、`issue` 或 `todo`，并从版本管理中移除错误归类。

## 周报生成、校验与归档

用户说“生成周报”“重新生成周报”或“周检视”时：

1. 确定周期。用户指定周期优先；否则使用最近完整自然周。运行 `build_weekly_context.py --start ... --end ...` 收集上下文。不可只扫描 `events`，还必须覆盖周期内创建、更新、完成、计划日期和版本目标日期变化。
2. 按主题聚合，同一版本号、IMEI、客户+模块、TAPD ID 优先合并；周报至少覆盖：版本/专项、产品交付与多语言、客户与定制、问题处理、下周计划。
3. 在交付前运行 `lint_weekly_report.py`。对“已完成、已解决、已上线、已交付”但正文未体现的候选项、下周计划遗漏、日期和独立/合并上线口径冲突进行提示。遇到冲突必须标注“待确认”，不得静默修改日期或上线方式。
4. 用户确认或说“按调整存档”后，使用 `archive_weekly_report.py` 保存正文和上下文。每次修改新增 revision，保留历史确认稿。
5. 用户调整的周报是该周报的权威口径，但默认只归档。只有用户明确确认某个版本、待办、客户、问题或需求字段需要同步时，才回写事实表并记录 `weekly_report_actions`；无法确认的差异保留为候选，不自行判断。

常用命令：

```bash
python3 skills/kv-pm-work/scripts/build_weekly_context.py --root ./docs/product-work --start 2026-07-27 --end 2026-08-02 --format json
python3 skills/kv-pm-work/scripts/lint_weekly_report.py --root ./docs/product-work --start 2026-07-27 --end 2026-08-02 --content-file /tmp/weekly-report.txt
python3 skills/kv-pm-work/scripts/archive_weekly_report.py --root ./docs/product-work --start 2026-07-27 --end 2026-08-02 --content-file /tmp/weekly-report.txt --status 已确认
```

## 附件

图片和文件内容保存在 `docs/product-work/attachments/YYYY/MM/`。数据库只保存本地路径、原始文件名、mime 类型、SHA-256 hash、说明和关联记录。不要把附件二进制内容存进 SQLite。

## 参考资料

- 数据模型和数据流：`references/schema.md`
