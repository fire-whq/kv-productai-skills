# Delta PRD

Use Delta PRD for optimization requirements on existing products: field additions, rule changes, permission changes, workflow changes, status changes, settlement changes, or prototype-review backfills.

## Principle

Write the change first. Existing behavior is only included when it explains why the change is needed, contrasts with the new behavior, or affects compatibility and migration.

Do not write an existing-system manual in the main PRD body.

## Required structure

Use the shared Web/APP top-level structure:

```markdown
## 1. 基本信息
## 2. 背景与目标
## 3. 范围与优先级
## 4. 需求说明
## 6. 验收标准
## 7. 影响范围
## 8. 开放问题
## 9. 变更记录
```

Under `4. 需求说明`, split content by functional point. Each functional point uses: `核心需求`、`功能路径`、`流程图（仅复杂场景）`、`补充规则与异常`、`原型参考（按需）`。Use client-specific field tables only when fields or mappings must be specified. Put verified screenshots at the end of their matching functional point; add a standalone index only when the user explicitly requests it.

## Change summary

Start with a concise release delta that states:

- What is added.
- What is changed.
- What is removed or no longer supported.
- Only include an out-of-scope item when it is needed to prevent a material scope misunderstanding.

Avoid background paragraphs before the change summary.

## Change overview table

Every Delta PRD should include a table like this:

|变更点|现状|本期调整|变更类型|影响对象|优先级|
|---|---|---|---|---|---|
|提现金额生成|客户手动输入提现金额|系统按可提现收益明细自动汇总|修改|客户、上级服务商、财务|P0|

Use only these change types:

- `新增`
- `修改`
- `删除`

## Detail requirement format

Use short headings and lists for functional behavior, rules, and exceptions. Start each functional point with 1–3 added, modified, or deleted conclusions; bold mandatory scope, permission, data, or failure constraints. Reserve tables for the change overview, field mappings, and analytics. Do not duplicate a rule that is already stated in the core requirement, path, or diagram.

## Existing logic

Move existing logic to `Addendum / 现有逻辑与来源` unless it is required to understand the change.

Keep only these in the main body:

- One-line current behavior in the change overview table.
- One-line compatibility note.
- Existing status or permission when directly changed.

## Page and field changes

Only list added, modified, or removed fields. Omit unchanged fields and do not add a blanket unchanged-fields note to the PRD body.

For filters and form fields, include type, length, and constraints. For list/detail fields, include display rules.

## Flowcharts

Draw the changed path, not the full historical system. Use existing gray nodes only as context.

Use diagrams only for branching, state changes, exception recovery, or multi-role coordination. Do not draw a diagram for a linear page-operation path. Under every retained diagram, add a text legend: `灰色：已有功能；橙色：修改功能；绿色：新增功能。`

Required color classes:

- `existing`: gray, existing context.
- `modified`: orange, changed logic.
- `added`: green, new logic.

## Acceptance criteria

Group acceptance criteria by change point. Each AC must map to a row in the change overview table.

Use Gherkin blocks for core behavior:

```gherkin
Given ...
When ...
Then ...
And ...
```

For every functional point, include at least one matching acceptance criterion. Data synchronization, defaults, historical compatibility, and failure paths each require testable acceptance criteria when applicable.

## Synchronization and analytics

For synchronization changes, specify the direction, participating and excluded business fields, defaults, historical compatibility, failure handling, and acceptance. Use business names in the PRD body rather than storage or API field names.

Keep analytics to the smallest useful set: core funnel and key failure counts. Prefer count-only events and include a `端` column (APP/H5/Web/服务端) in the analytics table.

## Review checklist

Before delivery, check:

- The first screen of the PRD tells the reader what changed.
- Existing behavior is not repeated as a system manual.
- Every change row has a matching detailed rule and acceptance criterion.
- Page fields only list deltas unless full-field inventory is explicitly requested.
- Addendum contains historical logic, evidence, and source links.
- Every embedded screenshot has passed its applicable APP or Web screenshot-quality gate.
