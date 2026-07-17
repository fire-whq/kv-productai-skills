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
## 3. 范围说明
## 4. 需求说明
## 5. 原型截图
## 6. 验收标准
## 7. 影响范围
## 8. 开放问题
## 9. 变更记录
```

Under `4. 需求说明`, use the client-specific tables from `client-prd-structures.md`.

## Change summary

Start with 5-8 bullets that state the release delta:

- What is added.
- What is changed.
- What is removed or no longer supported.
- What stays explicitly out of scope.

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

Prefer compact delta tables:

|项目|说明|
|---|---|
|改前|...|
|改后|...|
|关键规则|...|
|异常处理|...|
|验收点|...|

or:

|模块|改前|改后|关键规则|验收点|
|---|---|---|---|---|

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

## Review checklist

Before delivery, check:

- The first screen of the PRD tells the reader what changed.
- Existing behavior is not repeated as a system manual.
- Every change row has a matching detailed rule and acceptance criterion.
- Page fields only list deltas unless full-field inventory is explicitly requested.
- Addendum contains historical logic, evidence, and source links.
