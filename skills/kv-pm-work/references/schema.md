# kv-pm-work 数据模型

SQLite 是事实源。核心表如下：

- `customers`：客户名称、类型、销售负责人、关注状态、APP 上架状态、设备数、用户数和备注。
- `versions`：产品侧项目/版本迭代跟踪，包含 PRD 文档路径。
- `issues`：客户反馈、销售反馈、研发/测试重点问题。
- `requests`：产品侧需求池，包含可选的 `customer_id`，用于直接追踪客户需求。
- `todos`：工作待办记录。
- `customizations`：客户定制记录。
- `attachments`：本地附件元数据和关联对象。
- `relations`：版本、客户、问题、需求、待办、客户定制、附件之间的类型化关系。
- `events`：只追加的操作流水，用于追溯、日报和周检视。
- `daily_reports` / `daily_report_actions`：日报快照及经人工确认执行的关联记录同步明细。
- `weekly_reports` / `weekly_report_actions`：周报正文、周期、确认状态与不可覆盖的修订版本；行动明细只在用户明确确认回写事实记录时保存。
- `legacy_id_map`：旧 Wiki `wiki_id` 到新数据库记录的映射。

记录表会保留旧 `source_wiki_id`、`source_path`、原始正文、状态、优先级、创建/更新时间，以及适用的规划字段，方便从旧 Markdown 追溯来源。

周报归档规则：

- `weekly_reports` 以 `(period_start, period_end, revision)` 唯一标识。同一周期的修订新增 revision，不覆盖既有确认稿。
- 用户“按调整存档”时，保存用户最终文稿；它是周报口径的权威来源，但不默认改写版本、待办、客户或问题等事实表。
- 从周报识别出的日期、范围、状态差异仅作为候选回写；只有用户明确确认具体字段后，才写入 `weekly_report_actions` 并同步事实表。

产品管理工作大屏由 SQLite 和本机工作台服务驱动：

- `dashboard/workbench.html`：后续唯一主入口，通过 `workbench_server.py` 访问 `http://127.0.0.1:8765/`，承载工作大屏、待办管理、问题清单、需求池、客户管理、版本管理和日报。
- `workbench_server.py`：提供 `/api/summary`、`/api/options`、`/api/records/...`、`/api/reports/...` 等接口，工作台筛选、分组、详情编辑和日报上下文都从这些接口读取 SQLite。
- 旧静态页面 `dashboard/index.html`、`daily.html`、`weekly.html`、`report.html`、`issues.html`、`requests.html`、`versions.html`、`customers.html` 和 `dashboard-data.json` 已停用为主视图，仅保留历史兼容或明确导出旧 HTML 时使用；后续新增字段、筛选、交互和展示逻辑不要改这些静态页面作为主目标。

版本关联展示规则：

- 优先读取 `relations` 中任意一端为 `version`，另一端为 `request`、`todo`、`issue` 的关系。
- 无显式关系时，仅在 HTML 展示层按版本号兜底匹配，不写回数据库：`todos.version`、`requests.planned_version`、`issues.planned_version` 包含版本标题中的 `Vx.x` 版本号时，纳入版本详情展示。

客户管理展示规则：

- 客户页不新增客户状态字段，当前状态从客户关联的问题、待办、客户定制和需求自动派生。
- 客户关联优先读取记录自身的 `customer_id` 和 `relations` 中客户关系；历史需求可通过来源问题或客户名称线索纳入客户详情，确认后回写 `requests.customer_id`。
- `重点关注` 优先于 `跟进中`、`信息待补充`、`已沉淀` 展示；是否信息待补充同时保留为独立筛选标记。
