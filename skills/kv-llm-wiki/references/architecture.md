# LLM Wiki 架构

## 目录

1. 目标与边界
2. 数据流
3. 目录结构
4. 页面模型
5. 活跃度分层
6. 更新与纠错

## 目标与边界

采用“编译后的可遍历 Wiki”而非平铺摘要库：

- 将 TAPD 与人工资料编译为结构化 Markdown 页面。
- 使用稳定 `wiki_id` 和 `[[wiki-id]]` 建立跨页面关系。
- 提供 search、read、follow-links 三类原子操作。
- 保留来源快照和校验记录，支持追溯与持续纠错。
- TAPD 是流程事实源；Wiki 是完整知识层，不维护另一套流程状态。

设计依据：

- Karpathy 提出的 LLM Wiki 持久知识编译思路；
- [Retrieval as Reasoning: Self-Evolving Agent-Native Retrieval via LLM-Wiki](https://arxiv.org/abs/2605.25480) 的结构化页面、双向链接、search/read 遍历和 Error Book；
- TAPD CLI 官方仓库：<https://cnb.cool/tapd.cn/skills/tapd-cli>。

## 数据流

```text
TAPD CLI / 手工 JSON / 人工资料
              |
              v
        sources 原始归档
              |
              v
      规范化 + 完整性保留
              |
              v
 Markdown 页面 + 稳定 Wiki 链接
              |
              v
 catalog 索引 -> search -> read -> follow links
              |
              v
 access 状态 -> 活跃度重算 -> hot/warm/cold
              |
              v
 validator -> error-book -> 修复规则
```

## 目录结构

```text
docs/llm-wiki/
├── _index.md
├── requirements/{hot,warm,cold}/
├── versions/
├── requirement-pool/{hot,warm,cold}/
├── business-rules/
├── operations/
├── retrospectives/
├── sources/tapd/
├── indexes/catalog.json
├── errors/error-book.md
└── .state/access.json
```

## 页面模型

每个知识页面至少包含：

- `wiki_id`：全库唯一、稳定、用于 Wiki 链接。
- `title`、`entity_type`、`source_system`、`source_id`。
- `source_url`、`created_at`、`updated_at`、`synced_at`。
- `activity_score`、`activity_tier`（需要分层的页面）。
- `tags`、`aliases`、`related_ids`。
- 完整正文、来源说明和原始字段。

产品侧高频工作台账已经迁移到 `kv-pm-work`：

- 待办、客户问题、需求池、客户定制、轻量版本跟进、附件、日报、周检视和工作大屏使用 `docs/product-work/` 的 SQLite 与 HTML 视图。
- `kv-llm-wiki` 不再创建或更新 `work-todos`、`issues-and-requests`、`request-pool`、`customer-customizations`、`version-tracking` 或 `work-dashboard`。
- `requirement-pool` 保留 TAPD/Wiki 历史需求池，用于历史同步、检索和追溯，不作为日常主维护入口。

可读性规则：

- Markdown 文件名使用页面 `title`，例如 `【APP】设备分享-取消分享.md`；
- Markdown 一级标题必须等于 `title`；
- `wiki_id` 不作为文件名或可见标题，只作为稳定机器标识；
- 同目录同名文档按 `标题-2.md`、`标题-3.md` 编号，内部关系仍使用 `wiki_id`。

TAPD 页面必须同时保存：

1. 适合人和 AI 阅读的 Markdown 版本；
2. TAPD 原始需求描述 HTML；
3. 完整原始字段 JSON；
4. 批次级原始 API JSON 快照。

导入默认对常见邮箱、手机号和身份证号进行遮盖，因此“原始”指字段结构和非敏感内容完整保留。其他客户敏感信息仍需人工审计。

## 活跃度分层

基础分由来源更新时间、流程状态、优先级和版本关联组成：

|因子|分值|
|---|---:|
|30 天内更新|50|
|31–90 天|35|
|91–180 天|20|
|181–365 天|10|
|活跃状态|25|
|已完成/已上线状态|5|
|其他状态|10|
|High/紧急优先级|10|
|Middle/中优先级|5|
|关联迭代/版本|10|

使用加分来自 `.state/access.json`：

- 每次通过 `read_wiki.py` 读取加 3 分，最多 12 分；
- 30 天内被读取加 8 分；
- 31–90 天内被读取加 4 分。

最终分层：

- `hot`：60–100；
- `warm`：30–59；
- `cold`：0–29。

定期运行 `refresh_activity.py`，让旧信息自然降温，让持续被使用的历史知识重新升温。

## 更新与纠错

- 同一 `wiki_id` 重复同步时原位更新，不创建副本。
- 使用正文校验和判断内容是否变化。
- 结构错误由 `validate_wiki.py` 检出。
- 语义冲突、错误归因和人工修复约束记录到 `errors/error-book.md`。
- 删除或覆盖前必须确认来源；默认不自动删除 TAPD 已消失的历史条目。
