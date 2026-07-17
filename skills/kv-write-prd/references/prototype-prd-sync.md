# Prototype Review to PRD Sync

Use this reference when confirmed Web/APP prototype changes, screenshots, or page reviews must be written back to PRD.

## Sync workflow

1. Locate the affected PRD by feature ownership and identify its client type.
2. Split cross-feature changes into the matching PRDs.
3. Read the existing PRD and locate its current requirement tables.
4. Compare the confirmed requirement, PRD, prototype, and review comments.
5. Patch the existing tables with only added, modified, or deleted items.
6. Update the existing `原型截图` section before `验收标准`.
7. Update the change record when revision tracking is used.
8. Run `validate_prd.py` after editing.

## One-document rule

- PRD content and prototype handoff are one specification. Never append a separate `原型字段说明`, `原型回写字段`, `页面字段交接`, or equivalent duplicate section.
- If the original PRD lacks the required table, create it in the correct subsection of `4. 需求说明`, then merge the confirmed prototype changes into it.
- Use only `新增`, `修改`, or `删除` as change types. Omit unchanged paths, fields, components, and interactions.
- Convert prototype feedback into implementable rules, not screenshot commentary.
- Treat user screenshots as references for page structure, fields, styles, and interactions only. Screenshot text does not rename the requirement object or broaden the confirmed scope.

## Web PRD tables

Use the following separate subsections and remove those that do not apply.

### Function path and permission

Path format: `菜单 -> 功能/页面`.

Permission type must be one of:

- `菜单权限`: menu entry or list page.
- `功能权限`: add, edit, delete, import, export, audit, confirm, revoke, or another controlled operation.
- `无权限`: passive detail, preview, or display-only content following a parent permission.

|变更类型|菜单路径|功能页面/操作|权限类型|规则说明|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|菜单权限/功能权限/无权限|[待补充]|

### Filters

|变更类型|筛选条件|组件类型|长度|默认值|限制与查询规则|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|[待补充]|

### List fields

|变更类型|字段|展示规则|排序/固定|空值与异常显示|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### Add/edit/config form fields

|变更类型|字段|组件类型|长度|必填|默认值|限制、校验与保存规则|
|---|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|是/否|[待补充]|[待补充]|

### Detail fields

|变更类型|字段|展示类型|展示规则|空值与异常显示|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### Status enums

|变更类型|状态值|展示文案|适用位置|触发/转换规则|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### Operations and interactions

|变更类型|页面/场景|操作|触发条件|系统处理|反馈、异常与恢复|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|[待补充]|

Record page/drawer/dialog behavior, pagination, wrapping, status labels, attachment preview, import/export, task-center download, cancel, retry, and recovery when applicable.

## APP PRD tables

Use the following separate subsections and remove those that do not apply.

### Function entry and applicable scope

Path format: `APP tab/page -> entry control -> target page or action`.

|变更类型|入口路径|目标页面/操作|可见/可用条件|适用账号、产品或设备|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### Screen flow and navigation

|变更类型|来源页面|触发操作|目标页面/结果|返回、关闭与中断恢复|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### Page display content

|变更类型|页面/区域|字段或元素|展示规则|状态与异常表现|
|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|

### Input/edit/config fields

|变更类型|页面/场景|字段|组件类型|长度|必填|默认值|格式、校验与错误提示|
|---|---|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|是/否|[待补充]|[待补充]|

### List and detail fields

|变更类型|页面类型|字段|展示规则|空值与异常显示|
|---|---|---|---|---|
|新增/修改/删除|列表/详情|[待补充]|[待补充]|[待补充]|

### States and enums

|变更类型|状态类型|状态值|展示文案/样式|触发与转换规则|
|---|---|---|---|---|
|新增/修改/删除|业务/设备/连接/任务/页面|[待补充]|[待补充]|[待补充]|

### Operations and interactions

|变更类型|页面/场景|手势或操作|触发条件|反馈|取消、返回与恢复|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|点击/长按/滑动/刷新等|[待补充]|[待补充]|[待补充]|

### Validation and abnormal handling

|变更类型|场景|校验/异常|系统处理|用户提示|恢复方式|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|[待补充]|[待补充]|[待补充]|[待补充]|

### OS permissions and device dependencies

|变更类型|权限/能力|触发时机|前置条件|拒绝、不支持或不可用处理|
|---|---|---|---|---|
|新增/修改/删除|定位/蓝牙/通知/相机/设备能力等|[待补充]|[待补充]|[待补充]|

### Messages, notifications, and jumps

|变更类型|触发场景|载体|标题/正文规则|接收对象|点击跳转与失效处理|
|---|---|---|---|---|---|
|新增/修改/删除|[待补充]|Push/消息列表/系统通知|[待补充]|[待补充]|[待补充]|

## Prototype screenshots

- Maintain one `5. 原型截图` section before `6. 验收标准`.
- Use local relative paths only; never replace them with TAPD image links.
- Give each screenshot a page/state title and sort by the user flow.
- Store screenshots under `assets/<PRD-ID>/`.
- Use user-provided screenshots when they are the confirmed complete evidence; do not recapture an incomplete prototype state over them.

Example:

```markdown
## 5. 原型截图

### 设备绑定输入页

![设备绑定输入页](assets/P0013/device-bind-input.png)
```

## Consistency checks

When a prototype changes a field or state label, update every applicable occurrence in the requirement tables, flowchart, validation rules, abnormal rules, and acceptance criteria. Keep one name and one enum set throughout the PRD.
