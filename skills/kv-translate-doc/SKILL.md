---
name: kv-translate-doc
description: ProductAI 多语言翻译工作流。用于翻译或修订 APP、SaaS 平台、定位器、宠物定位器、智能戒指、行车记录仪、IPC/视频监控相关的 Excel 翻译表、短文案、功能说明、错误提示、系统通知和商品套餐文案；触发于“翻译文档”“翻译表格”“多语言”“ds_languages”“language_translation”“本地化”“优化并翻译文案”等请求。执行前先做中文/英文语法、可读性和产品语义校验，结合 JimiLife LLM Wiki 中的产品功能需求提出可选择的替换建议，再仅输出中文简体、英文、法语、西班牙语、意大利语、土耳其语、葡萄牙语（巴西）、俄语，并把表格语言标题规范为简称。
---

# Translate Doc

把产品文案先校验、再可选优化、最后翻译成固定 8 种语言。默认面向 ProductAI/JimiLife 的 APP、平台和设备能力文案。

## 固定语言

只保留这些语言列，表头必须使用简称：

| 简称 | 语言 |
|---|---|
| zh | 中文简体 |
| en | English |
| fr | Français |
| es | Español |
| it | Italiano |
| tr | Türkçe |
| pt | Português (Brasil) |
| ru | Русский |

删除或不生成其他语言列。若源表有编号、文案代码、渠道、备注等非语言列，保留在语言列之前。

## 工作流

### 1. 解析源表

优先使用已有表格工具读取 workbook，不直接覆盖源文件。

- 识别表头、sheet 名、已有语言列和数据行。
- 从 `zh`、`中文（zh）`、`中文（简体）`、`en`、`English（en）` 中提取原文。
- 保留 `文案代码`、`渠道`、`编号`、`备注` 等上下文字段。
- 输出文件保存到仓库内 `outputs/translates/`，文件名保留源文件语义并加 `_translated` 或 `_optimized_translated`。

### 2. 翻译前校验和优化建议

翻译前必须先检查源文案：

- 语法、错别字、标点、空格、大小写和表达自然度。
- UI 可读性：是否过长、是否机器腔、是否能在按钮/标题/提示中直接显示。
- 产品语义：文案是否和 `文案代码`、功能场景、历史需求一致。
- 占位符：保留 `%s`、`%d`、`{0}`、`{{name}}` 等变量，不改顺序、不丢失。

结合 JimiLife LLM Wiki 优化产品文案：

```bash
python3 skills/kv-llm-wiki/scripts/search_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --query "<文案代码或中文关键词>" \
  --limit 8
```

读取命中的需求或版本页面，确认术语和功能边界。不要只凭标题判断。若没有相关命中，说明“未找到可用 Wiki 证据”，不要硬编产品规则。

对每个可优化项生成“可选替换建议”，让用户可以选择替换或不替换；在用户未确认前，不把建议强行写回源文案。建议格式：

| 行号/文案代码 | 原文 | 问题 | 建议替换 | 依据 | 默认建议 |
|---|---|---|---|---|---|
| 5 / xxx | 原文 | 语法或可读性问题 | 新文案 | Wiki/术语/可读性 | 替换/不替换 |

若用户明确要求“直接翻译”且没有停下来确认，也要在最终回复中列出已自动采用的低风险修正；高风险语义调整必须先询问。

### 3. 翻译规则

读取 [references/translation-prompt.md](references/translation-prompt.md)，按其中的风格、行业和输出要求翻译。

翻译时：

- 用简短、自然、适合 UI 的表达。
- 不添加解释性长句，不扩大原文含义。
- 品牌名、设备型号、SKU、固件版本、变量和单位按原样保留。
- 同一术语在整份表内保持一致。
- 对套餐类文案优先使用 `plan` / 各语言订阅语境表达。
- 对灯、指示灯、设备状态类文案优先使用设备 UI 常用表达。
- 如果中文原文与英文原文冲突，以用户指定语言或更明确的 `备注/文案代码/Wiki` 证据为准，并在回复中说明。

### 4. 写回 Excel

- 保留源表中非语言列。
- 语言列只写 `zh,en,fr,es,it,tr,pt,ru`，表头不要写 `English（en）`、`中文（zh）` 等长标题。
- 不新增空白尾列；最终使用范围不得多出 AH 等无效列。
- 保持源表基础样式；避免把表头渲染成黑色大块。
- 新增一个可选 `优化建议` sheet，仅在存在未确认优化项或用户要求审阅时生成。

### 5. 质量检查

交付前至少检查：

```bash
python3 skills/kv-translate-doc/scripts/check_translation_xlsx.py <output.xlsx>
```

并人工抽查预览：

- 表头只含指定 8 个语言简称。
- 没有漏翻空格。
- 占位符完整保留。
- 没有多余语言列或空白尾列。
- 表格可读，没有黑色表头、大面积遮挡或错列。

若脚本和视觉检查冲突，以实际 workbook 内容为准，修复后重新导出。

## 资源

- 翻译 Prompt：[references/translation-prompt.md](references/translation-prompt.md)
- 表格校验脚本：[scripts/check_translation_xlsx.py](scripts/check_translation_xlsx.py)
