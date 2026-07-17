---
name: kv-llm-wiki
description: 为 JimiLife 建设和维护本地 Markdown LLM Wiki，完整保存 TAPD 历史需求、迭代版本、TAPD 历史需求池、业务规则、PRD 依据、方案、复盘和产品知识资料，支持 TAPD CLI 同步、hot/warm/cold 活跃度分层、关键词检索、页面读取、来源追溯和结构校验。用于导入或更新 TAPD 历史需求、查询历史方案与业务规则、在撰写 PRD 前检索相似需求、维护长期知识沉淀，或检查本地 AI 产品知识库质量。
---

# JimiLife LLM Wiki

把 TAPD 作为需求与版本流程事实源，把本地 Wiki 作为可检索、可追溯的长期产品知识层。不得用摘要替代 TAPD `需求描述`中的完整 PRD；必须同时保留原始 JSON 和可读 Markdown。

高频工作台账已经迁移到 `kv-pm-work`。待办、版本跟进、客户定制、客户问题、需求池、图片附件、日报、周检视和工作大屏都使用 `docs/product-work/` 的 SQLite 与 HTML 视图，不再写入 `docs/llm-wiki/` 的旧工作目录。

## 默认位置

- Skill：`skills/kv-llm-wiki/`
- Wiki：`docs/llm-wiki/`
- TAPD 需求：`requirements/{hot,warm,cold}/`
- 版本迭代：`versions/`
- TAPD 历史需求池：`requirement-pool/{hot,warm,cold}/`
- 业务规则：`business-rules/`
- 运营资料：`operations/`
- 复盘：`retrospectives/`
- 原始数据：`sources/tapd/`
- 机器索引：`indexes/catalog.json`
- 访问状态：`.state/access.json`

若用户指定其他目录，显式传入 `--wiki-root`。

Markdown 文件名和一级标题必须使用页面 `title`，不得把 `wiki_id` 暴露为文档标题。`wiki_id` 只用于 frontmatter、索引和 `[[wiki-id]]` 稳定关系；同名页面使用 `标题-2.md`、`标题-3.md` 区分。

## 核心工作流

### 1. 初始化知识库

```bash
python3 <skill-dir>/scripts/init_wiki.py --wiki-root ./docs/llm-wiki
```

初始化后读取 [references/architecture.md](references/architecture.md)，确认数据边界、目录和活跃度规则。

### 2. 导入 TAPD

先检查 `tapd-cli --version` 和 `tapd-cli user info`。禁止输出 `TAPD_TOKEN`。

自动同步当前项目的需求和迭代：

```bash
python3 <skill-dir>/scripts/import_tapd.py \
  --workspace-id "$TAPD_WORKSPACE_IDS" \
  --wiki-root ./docs/llm-wiki \
  --entity all \
  --include-comments \
  --include-documents \
  --download-inline-images
```

首次同步先使用 `--dry-run`；只在用户明确要求真实同步时执行写入。TAPD 命令、字段和分页规则见 [references/tapd-mapping.md](references/tapd-mapping.md)。

主题分批导入使用 `--keyword`，它会扫描标题、完整需求描述和标签，并只写入命中需求及其关联版本。

同步最近创建的 10 个版本及其全部需求：

```bash
python3 <skill-dir>/scripts/import_tapd.py \
  --workspace-id "$TAPD_WORKSPACE_IDS" \
  --wiki-root ./docs/llm-wiki \
  --entity all \
  --latest-iterations 10 \
  --include-comments \
  --include-documents \
  --download-inline-images
```

“最近版本”按 TAPD 迭代 `created desc` 定义，避免长期需求池容器因结束日期较远而被误判为最新版本。

### 3. 新增长期知识页面

`add_entry.py` 只用于长期知识沉淀类型，例如业务规则、运营资料、复盘等。不要用它记录待办、客户问题、需求池或版本日常进度。

```bash
python3 <skill-dir>/scripts/add_entry.py \
  --wiki-root ./docs/llm-wiki \
  --type operation \
  --title "某功能方案沉淀" \
  --content-file ./operation.md \
  --source "ProductAI" \
  --source-id "operation-001" \
  --status "已沉淀" \
  --tags "方案,知识沉淀"
```

### 4. 检索并读取

先搜索，再读取候选页面；不要只凭标题下结论。

```bash
python3 <skill-dir>/scripts/search_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --query "设备 分享 权限" \
  --limit 8

python3 <skill-dir>/scripts/read_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --id tapd-story-123456
```

根据页面中的 `[[wiki-id]]` 继续读取相关需求或版本，直到证据足够。用于 PRD 时，至少核对相似历史需求、已上线方案和冲突规则。详细协议见 [references/retrieval-protocol.md](references/retrieval-protocol.md)。

### 5. 刷新活跃度和索引

```bash
python3 <skill-dir>/scripts/refresh_activity.py --wiki-root ./docs/llm-wiki
python3 <skill-dir>/scripts/rebuild_index.py --wiki-root ./docs/llm-wiki
```

仅移动带 `activity_tier` 的页面。Wiki 链接使用稳定 `wiki_id`，不得依赖相对文件路径。

### 6. 校验

```bash
python3 <skill-dir>/scripts/validate_wiki.py --wiki-root ./docs/llm-wiki
```

修复重复 `wiki_id`、缺少来源、层级与路径不一致、悬空 Wiki 链接和索引漂移。把无法自动修复的语义冲突记录到 `errors/error-book.md`。

## TAPD 边界

- TAPD 管理流程状态、优先级、负责人和评审协作。
- TAPD `需求描述`保存完整 PRD 主版本。
- TAPD `需求文档`只保存补充资料、附件或历史版本。
- 本地 Wiki 保存完整产品知识及 TAPD 原始快照，不成为另一套流程状态源。
- 默认只读 TAPD。除非用户明确要求，不更新需求状态、优先级、负责人或评论。

## 工作台账边界

以下请求必须使用 `kv-pm-work`，不要在 Wiki 里创建 Markdown 台账：

- `待办 ...`
- `记录问题 ...`
- `把问题 ... 转入需求池`
- `更新版本 ...`
- `客户定制 ...`
- `添加图片`
- `刷新工作大屏`
- `生成日报`
- `生成周检视`

## 资源导航

- 架构、目录与分层：[references/architecture.md](references/architecture.md)
- TAPD CLI 与字段映射：[references/tapd-mapping.md](references/tapd-mapping.md)
- AI/PRD 检索协议：[references/retrieval-protocol.md](references/retrieval-protocol.md)
- 通用条目模板：[assets/wiki-entry-template.md](assets/wiki-entry-template.md)
