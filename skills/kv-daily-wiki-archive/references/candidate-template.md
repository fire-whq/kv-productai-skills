# 候选清单模板

```markdown
## 候选 N：标题

- 候选 ID：
- 建议分类：
- Wiki 类型：
- 建议归档位置：
- 置信度：
- 来源：
- 归档价值：
- 建议内容：
  - 结论或知识点 1
  - 结论或知识点 2
- 待确认点：
- 建议操作：归档 / 新建 / 合并到已有 Wiki / 修改分类 / 暂不归档
```

候选 JSON 字段：

```json
{
  "id": "archive-YYYYMMDD-001",
  "title": "标题",
  "category": "产品规则",
  "wiki_type": "business-rule",
  "target_dir": "docs/llm-wiki/business-rules",
  "confidence": 0.7,
  "source_refs": [],
  "reasons": [],
  "suggested_content": "Markdown 内容",
  "questions": [],
  "decision": "pending"
}
```
