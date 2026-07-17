---
name: kv-daily-wiki-archive
description: 从 ProductAI Product Work 日报、当天事件和工作记录中提炼可长期复用的产品知识，生成 Wiki 归档候选清单，并在人工确认后批量写入 JimiLife LLM Wiki。用于“日报后整理可归档信息”“把今天有用的信息归档到 Wiki”“从日报提炼知识”“生成 Wiki 归档建议”“把日报中的规则/方案/复盘写入知识库”等请求。
---

# 日报知识归档

把高频 Product Work 台账和长期 LLM Wiki 连接起来：先从日报与当天记录中提炼候选，再由用户确认，最后写入 Wiki。默认只读，不静默写 Wiki。

## 边界

- Product Work SQLite 仍是工作记录事实源：`docs/product-work/data/product-work.db`。
- 日报视图来自 `docs/product-work/dashboard/report.html` 和 `dashboard-data.json`。
- Wiki 只保存长期产品知识：业务规则、方案沉淀、客户洞察、版本依据、问题复盘和 PRD 素材。
- 不把待办、客户问题、需求池、客户定制或版本日常进度重新写成 Wiki 台账。
- 不自动修改 Product Work 记录状态，不自动同步 TAPD。

## 默认流程

1. 若用户还没有生成日报，先使用 `kv-pm-work` 生成日报。
2. 收集当天日报、事件和相关记录：

```bash
python3 skills/kv-daily-wiki-archive/scripts/collect_daily_context.py \
  --root ./docs/product-work \
  --date YYYY-MM-DD \
  --output ./docs/product-work/reports/wiki-archive-suggestions/daily-context-YYYY-MM-DD.json
```

3. 生成可审核候选清单：

```bash
python3 skills/kv-daily-wiki-archive/scripts/generate_archive_candidates.py \
  --root ./docs/product-work \
  --wiki-root ./docs/llm-wiki \
  --date YYYY-MM-DD
```

输出目录默认是 `docs/product-work/reports/wiki-archive-suggestions/`，包含 JSON 和 Markdown 两份候选清单。
默认只输出置信度不低于 `0.6` 的前 20 条候选；如果用户要做宽松整理，可显式传入 `--min-confidence 0.45` 或提高 `--max-candidates`。

4. 将候选清单发给用户确认。允许的确认动作只有：归档、新建、合并到已有 Wiki、修改分类、暂不归档。
5. 用户确认后，把候选 JSON 中对应项的 `decision` 改成 `approved`，或执行时显式传入 `--ids`，再写入 Wiki：

```bash
python3 skills/kv-daily-wiki-archive/scripts/apply_archive_candidates.py \
  --candidate-file ./docs/product-work/reports/wiki-archive-suggestions/wiki-archive-candidates-YYYY-MM-DD.json \
  --wiki-root ./docs/llm-wiki \
  --apply
```

6. 写入后运行校验：

```bash
python3 skills/kv-daily-wiki-archive/scripts/validate_archive_run.py \
  --candidate-file ./docs/product-work/reports/wiki-archive-suggestions/wiki-archive-candidates-YYYY-MM-DD.json \
  --wiki-root ./docs/llm-wiki
```

## 分类规则

读取 [references/classification-rules.md](references/classification-rules.md) 判断候选分类。读取 [references/wiki-target-map.md](references/wiki-target-map.md) 确认 Wiki 写入类型和目录。

默认分类：

- 产品规则 -> `business-rule`
- 方案沉淀 -> `operation`
- 客户洞察 -> `operation`
- 版本依据 -> `version` 或 `operation`
- 问题复盘 -> `retrospective`
- PRD 素材 -> `operation`

如果一条信息只是“今天要做什么”“某问题仍在跟进”“客户反馈待确认”，不要归档到 Wiki；保留在 Product Work。

## 候选清单要求

每条候选必须包含：

- 候选 ID
- 标题
- 建议分类和 Wiki 类型
- 来源记录或事件
- 归档理由
- 建议写入内容
- 待确认点
- 建议操作

候选模板见 [references/candidate-template.md](references/candidate-template.md)。

## 写入规则

- 写入前先检索相似 Wiki 页面；相似度不明确时提示用户决定新建还是合并。
- 使用 `skills/kv-llm-wiki/scripts/add_entry.py` 写入长期知识，不手写 Wiki frontmatter。
- `source_system` 使用 `product-work-daily-archive`。
- `source_id` 使用候选 ID，保持可追溯。
- 写入后运行 `rebuild_index.py` 和 `validate_wiki.py`。
- 如果校验失败，保留已生成候选和错误信息，不继续扩大写入范围。
