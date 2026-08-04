---
name: kv-release-notes
description: 在检查本地 LLM Wiki／知识库和 TAPD 后，根据版本号生成产品版本更新说明。适用于用户要求版本更新说明、上线说明，或基于 V2.8.3 等 TAPD 迭代生成产品 APP/SaaS 版本摘要时。该技能先查询 Wiki，再依据 TAPD 校验完整性，通过可用 Wiki 流程导入缺失版本需求，并将 TAPD 生产阶段缺陷和缺陷转需求条目补充至 BUG&问题修复，最后输出包含简要说明、通俗语言、较少术语和客户价值的销售／客户友好 Markdown 更新文档。支持 JimiLife 和其他产品。
---

# 版本说明

为产品发布生成 Markdown 版本更新文档。将 TAPD 作为流程事实来源，并在可用时将 `docs/llm-wiki` 作为本地产品知识层。

## 核心工作流

1. 规范化用户请求的版本号，例如将 `2.8.3` 转为 `V2.8.3`。
2. 从用户请求、版本页面、TAPD 迭代标题或 Wiki 证据中识别产品名称。若未提供产品名称，则根据证据推断，并将不确定的值标记为 `TBD`。
3. 起草 JimiLife 版本更新说明前，完成 APP 发布信息门禁。要求用户提供：
   - JimiLife Android 和 iOS 的最新版本号；
   - LocPulse Android 和 iOS 的最新版本号；
   - 分别列出 JimiLife 和 LocPulse 的应用商店上架状态，包括审核中或有意未上架的商店。
   不要从发布迭代中推断这些值、复用旧值或用 `TBD` 填充。若缺少任一必需项，应在生成最终说明前要求用户提供。若用户明确确认该版本没有 APP 发布，则在内部记录 `APP 信息门禁：跳过（本版本无 APP 发布）`，并在最终说明中省略 `APP 版本信息` 和应用商店上架状态区块。
4. 使用可用的产品 Wiki 流程。在此 ProductAI 仓库中，默认使用 `skills/kv-llm-wiki/` 作为本地 Wiki 实现；若不熟悉本地 Wiki 约定，先阅读该技能。
5. 在查询 TAPD 前，先在 Wiki 中搜索版本页面和关联需求：

```bash
python3 skills/kv-llm-wiki/scripts/search_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --query "V2.8.3" \
  --type version \
  --limit 8
```

6. 阅读版本页面及其 `related_ids`，然后阅读每个关联需求页面。
7. 生成前，依据 TAPD 校验 Wiki 完整性。若 Wiki 中已有该版本，则对版本页面中的 TAPD 迭代 ID 执行试运行：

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

8. 若试运行报告页面缺失或变更，使用相同命令但不带 `--dry-run` 重新运行以刷新 Wiki，然后运行 `validate_wiki.py`。
9. 若 Wiki 中不存在该版本，则在 TAPD 中查找，导入该迭代及其 stories 到 Wiki，校验 Wiki，然后基于 Wiki 页面生成，而非仅依据 TAPD 输出生成。参见 [references/data-source-workflow.md](references/data-source-workflow.md)。
10. 查询同一版本的 TAPD 缺陷，并收集发现阶段为 `生产` 的缺陷；同时从关联需求中识别缺陷转需求条目。两者均放入 `BUG&问题修复`。参见 [references/data-source-workflow.md](references/data-source-workflow.md)。
11. 从用户输入、Wiki、TAPD 标题／标签、产品线、地区、设备类型和客户专属备注中，在内部识别客户或读者背景。用它调整措辞，但不要在最终文档中添加 `目标客户/读者` 字段。
12. 使用 [assets/version-update-template.md](assets/version-update-template.md) 及 [references/release-note-format.md](references/release-note-format.md) 中的格式规则起草版本更新说明。包含 `简要说明`，不要包含 `证据与校验记录` 章节。对于含 APP 信息的 JimiLife 发布，按格式指南纳入已确认的 JimiLife 和 LocPulse 版本／下载区块及应用商店上架状态详情。
13. 将生成的 Markdown 保存到用户请求的路径。若未提供路径，则使用 `docs/release-notes/<product> <version> 版本更新说明.md`。

## 质量门槛

- 不要基于过时或不完整的 Wiki 快照生成最终说明。
- 除非证据表明发布对象是 JimiLife，否则不要硬编码 JimiLife 专属标题或 APP 名称。
- 当条目直接对应 TAPD 时，在内部保留需求／story ID，但不要在生成的功能标题中展示 ID。保留固件／版本限制、隐藏入口条件、灰度发布注意事项和已知不可用功能。
- 保留 TAPD 缺陷 ID、源缺陷转需求 ID，以及用于缺陷修复行的生产发现阶段证据。
- 按产品界面归类条目，例如 APP 功能需求、SaaS 功能需求、Web／平台功能、BUG&问题修复。仅在证据支持时增加、重命名或删除分组。
- 不要生成 `内部功能` 章节，包括空的“未找到”文本。省略没有面向客户发布内容的章节，并对剩余章节连续编号。
- 面向销售、客户成功团队和客户编写，而非面向研发。使用简单易懂的中文，避免专业术语和内部实现术语。
- 将技术需求转换为客户可见的变化、客户价值、适用设备／客户／地区以及重要使用限制。对不可避免的术语使用通俗语言解释，例如 `设备无线升级（OTA）`。
- 对 JimiLife 发布，在最终生成前执行 APP 发布信息门禁。仅使用用户确认的值包含 `APP 版本信息` 和 `应用商店上架状态` 区块。按 APP 说明上架状态；不要将 JimiLife 和 LocPulse 渠道合并为一个列表。用户确认没有 APP 发布时，省略两个区块。
- 不要在生成文档中嵌入流程图、原型图片或 Wiki 内嵌图片。只有当功能需要 UI 证据时，保留一个简短的 `UI 截图：待补充` 占位标题，供人工插入截图。
- 对 `BUG&问题修复`，仅使用 `序号 | 问题 | 状态`；将 TAPD `closed`／`已关闭` 映射为 `已修复`，并省略已拒绝／已驳回的缺陷或需求。
- 保留校验和来源证据以供代理自身判断，但不要在 Markdown 文档中输出 `证据与校验记录` 章节或证据清单。
- 不要打印或提交 `TAPD_TOKEN`。除非用户明确要求，否则不要更新 TAPD 状态、负责人、优先级或评论。

## 资源导航

- 在处理 Wiki／TAPD 查询、完整性检查或缺失版本导入时，阅读 [references/data-source-workflow.md](references/data-source-workflow.md)。
- 起草或修订 Markdown 输出时，阅读 [references/release-note-format.md](references/release-note-format.md)。
- 使用 [assets/version-update-template.md](assets/version-update-template.md) 作为生成文档的初始结构。
