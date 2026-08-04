# 数据来源流程

## 输入项

必填：

- 版本号，规范为 `V<major>.<minor>.<patch>`。
- 产品名称，或足以从 Wiki/TAPD 推断产品的证据。

可选：

- 输出路径。
- 发布日期。
- SaaS、APP、Web、设备固件、平台或其他产品面的状态。
- APP 构建版本号和下载链接。
- `TAPD_WORKSPACE_IDS` 不可用时的 TAPD 工作区 ID。
- 目标客户、客户类型、销售场景、地区、设备类别或渠道受众。

## 产品背景

起草前识别产品。优先使用用户明确提供的信息，例如“JimiLife V2.9.6”或“Beloved V1.2.0”。如未提供，则从以下内容推断：

- TAPD 迭代标题／名称；
- 版本页面标题和别名；
- 需求标签、产品字段或关联的 Wiki 页面；
- APP／下载链接、设备类别、客户／项目标记或来源文档。

在文档标题和状态标签中使用推断的产品名称。若产品仍不明确，使用 `<product>` 或 `TBD`，不要硬编码为 JimiLife。

在本 ProductAI 仓库中，当前本地 Wiki 工具位于 `skills/kv-llm-wiki/`。当其包含目标产品的 Wiki/TAPD 数据时，将其作为默认实现。其他产品如有不同的 Wiki 流程，应使用该产品对应的 Wiki 技能或脚本，并保持 Wiki 优先、TAPD 完整性检查的流程。

## 目标客户背景

起草前识别预期读者和客户背景。优先使用用户明确提供的信息。若用户未提供，仅可根据 Wiki/TAPD 中的证据推断：

- 产品或 APP 线，例如 JimiLife、LocPulse、Beloved、SaaS/PaaS，或用户指定的其他产品；
- 地区或节点：国内、海外、中国节点、海外节点；
- 设备类别：宠物定位器、资产定位器、标签、IPC、戒指、手环、车载设备、仅平台功能；
- 需求标题、标签、文档、评论或原始 TAPD 字段中的客户或项目标记；
- 变更是否用于销售赋能、客户交付、内部运营或隐藏测试。

不要虚构客户名称、地区、设备兼容性或商业承诺。目标不明确时，使用宽泛表述，并在条目文字中说明适用的产品面。不要在版本说明中新增独立的 `目标客户/读者` 字段。

## Wiki 优先

先检索版本页面：

```bash
python3 skills/kv-llm-wiki/scripts/search_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --query "V2.8.3" \
  --type version \
  --limit 8 \
  --json
```

读取最匹配的候选项：

```bash
python3 skills/kv-llm-wiki/scripts/read_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --id tapd-iteration-<id>
```

然后读取所有关联的 `related_ids` 和内嵌 `[[wiki-id]]` 需求引用。使用 Wiki 导入器保留的完整需求／PRD 正文、评论、文档、截图和原始 TAPD 字段。

## TAPD 完整性检查

当版本页面包含 TAPD 迭代 ID 时，运行：

```bash
python3 skills/kv-llm-wiki/scripts/import_tapd.py \
  --workspace-id "$TAPD_WORKSPACE_IDS" \
  --wiki-root ./docs/llm-wiki \
  --entity all \
  --iteration-id "<tapd_iteration_id>" \
  --include-comments \
  --include-documents \
  --download-inline-images \
  --dry-run
```

解释输出：

- 版本及所有关联故事均为 `noop`：Wiki 已足以用于起草。
- `create` 或 `update`：使用相同命令但不带 `--dry-run` 刷新 Wiki，然后校验。
- `stories=0` 异常偏低：迭代 ID 错误、版本是没有关联故事的容器，或 TAPD 访问／筛选失败。起草前停止并解决问题。

实际导入后：

```bash
python3 skills/kv-llm-wiki/scripts/validate_wiki.py --wiki-root ./docs/llm-wiki
```

若此环境中 Python 缓存写入失败，使用以下命令重试：

```bash
PYTHONPYCACHEPREFIX=/tmp/productai-pycache python3 skills/kv-llm-wiki/scripts/validate_wiki.py --wiki-root ./docs/llm-wiki
```

## 生产缺陷和缺陷转需求条目

确认版本需求后，始终用缺陷修复证据补充版本说明。

### 查询 TAPD 生产阶段缺陷

使用与版本相同的 TAPD 工作区和迭代 ID：

```bash
tapd-cli bug list \
  workspaceid=<workspace_id> \
  iteration_id=<tapd_iteration_id> \
  limit=200 \
  page=1 \
  order=modified desc
```

持续翻页，直到单页返回记录少于 200 条。首次查询不要限制 `fields`；自定义字段可能包含面向用户的“缺陷发现阶段”值。

当缺陷的发现阶段／发现环节为 `生产` 时保留该缺陷。字段名可能因 TAPD 工作区或 CLI 输出而不同。检查原始记录，并接受键或标签明确表示以下含义之一的字段值：

- `缺陷发现阶段`
- `发现阶段`
- `discovery_phase`
- `found_phase`
- `detect_phase`
- `discovered_phase`
- 显示值为 `生产` 的 `custom_field_*` 值

若所有返回记录均缺少阶段字段，将缺陷查询结果保留在内部校验记录中，并将缺陷行标记为“阶段待校验”，而非猜测。

从版本说明中排除已驳回的缺陷或缺陷转需求故事。除非用户明确要求纳入，否则将 `rejected`、`已驳回`、`duplicated` 或 `intentional design` 等 TAPD 状态视为非面向客户的修复。

对每个保留的缺陷，记录：

- TAPD 缺陷 ID；
- 标题；
- 状态或 `v_status`；
- 可用时的严重程度和优先级；
- 可用时的解决方案；
- 负责人／当前负责人；
- 可用时的来源 URL；
- 证明 `缺陷发现阶段=生产` 的准确字段／值。

需求 ID、故事 ID、缺陷 ID 和 Wiki ID 仅用于内部可追溯性。不要在生成的 Markdown 中将其展示在功能需求标题或缺陷修复表格行内。

### 识别缺陷转需求条目

符合以下任一条件时，将版本需求归为 `BUG&问题修复`：

- TAPD 故事原始字段 `bug_id` 非空且不为 `0` 或 `null`；
- 标题包含 `Bug转需求` 或 `缺陷转需求`。

对缺陷转需求行，在可用时同时保留需求故事 ID 和来源 `bug_id`。若关联的来源缺陷也由生产缺陷查询返回，将其合并为一条缺陷修复行，不要重复。

### 输出位置

生产阶段缺陷和缺陷转需求条目应归入 `BUG&问题修复` 章节，即使其 TAPD 工作项在 Wiki 中被保存为需求页面。除非同一工作项还包含明确独立的功能发布，否则不要将它们置于 APP/SaaS 功能需求下。

生成的缺陷修复表格只能使用 `序号 | 问题 | 状态`。不要在表格中包含来源 ID。TAPD 缺陷 ID 和故事 ID 仅在内部用于追溯；如有必要，只在智能体最终聊天摘要中提及。

## Wiki 中缺少版本

若 Wiki 检索未找到版本：

1. 按创建日期和标题／名称查询 TAPD 迭代，直到找到所需版本。检索近期版本时优先使用 `created desc`。
2. 仅将匹配的迭代及其故事导入 Wiki：

```bash
python3 skills/kv-llm-wiki/scripts/import_tapd.py \
  --workspace-id "$TAPD_WORKSPACE_IDS" \
  --wiki-root ./docs/llm-wiki \
  --entity all \
  --iteration-id "<tapd_iteration_id>" \
  --include-comments \
  --include-documents \
  --download-inline-images
```

3. 校验 Wiki。
4. 根据新写入的 Wiki 页面生成版本说明。

除非 Wiki 导入或校验受阻，否则不要直接根据临时 TAPD JSON 生成最终版本说明。若受阻，生成明确标记的草稿并列出阻塞原因。

## 内部校验检查

定稿前，内部校验：

- 版本号和规范化版本；
- 产品名称及其使用的证据；
- 目标客户／读者背景及其使用的证据；
- TAPD 工作区 ID 和迭代 ID；
- 版本 `wiki_id`；
- 每个版本说明条目的需求 `wiki_id` 和 TAPD 故事 ID；
- 生产阶段 TAPD 缺陷 ID、准确的发现阶段字段／值，以及缺陷转需求的 `bug_id` 值；
- 试运行或导入结果，包括故事和迭代数量；
- `validate_wiki.py` 结果。

不要将此检查清单附加到生成的 Markdown 文档中。
