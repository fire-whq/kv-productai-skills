---
name: kv-app-design
description: 使用移动页面流程、手机框 HTML 原型、设备状态交互、APP 设计质量门禁和 PRD 交接规则，为 KV/ProductAI 消费者应用生成、修订、截图或审查高保真移动 APP 原型。适用于创建或增量修订 APP 注册/引导、设备首页、地图/实时追踪、健康仪表盘、固件升级、双向通话、底部标签、弹窗、权限或移动流程；截取 APP 原型截图；或为 PRD 回填准备 APP 页面和交互变更。不得用于 Web 管理端或 SaaS 后台原型。
---

# KV APP 设计

将此技能用于移动 APP 原型生成和审查。Web 管理端原型请使用 `kv-web-design`；不得混用两套设计系统。

## 工作流程

1. 将请求的 APP 流程归类为：`onboarding`、`auth`、`deviceHome`、`liveMap`、`healthDashboard`、`firmwareUpgrade`、`twoWayCall`、`settings`、`permissionFlow`、`bottomTabs` 或 `prototypeReview`。
2. 在作出布局、设备框、间距、排版、状态或交互决策前，阅读 `references/mobile-design-rules.md`。
3. 在选择导航、底部标签、卡片、地图控件、表单、抽屉、弹窗、提示或状态标签前，阅读 `references/app-component-contracts.md`。
4. 针对匹配的流程类型和提示词模板，阅读 `references/app-flow-recipes.md`。
5. 对关联 PRD 的原型工作、截图、需求标注或 PRD 交接，阅读 `references/app-prototype-screenshot-handoff.md` 和 `references/prototype-screenshot-quality.md`。
6. 对审查任务或交付前检查，阅读 `references/review-checklist.md`。
7. 仅将 `../../docs/prototypes/app-design/` 用作规范实现示例。除非用户要求保留，否则不要复制业务数据、设备名、用户名、URL 或一次性文案。
8. 调整既有页面时，先定位既有原型、截图、路由或源流程，再在该页面上做增量补充，不要重建一个独立的替换流程。
9. 分享本地预览 URL 前，确认目标路由返回 HTTP 200，且 SPA 深层链接不返回 404。

## 默认输出契约

对于生成任务，提供可运行的 APP 原型或项目原生移动 UI 代码，并包含：

 - 页面列表和导航图。
 - 组件映射。
 - 主要交互流程和兜底路径。
 - 相关状态：加载、空、错误、禁用、校验、权限、离线、超时、成功、失败及设备特定状态。
 - 验收说明或验证步骤。
 - 当范围包含 PRD 交接时：APP 入口路径、适用范围和前置条件、导航变更、新增/修改/删除的页面内容、输入/配置字段、适用时的列表/详情字段、状态、交互、校验和异常规则、系统权限、设备能力依赖、通知规则、截图及未解决的源页面缺口。

对于设计审查任务，先列出具体问题。将每个问题关联至受影响的页面、交互或组件契约。

## 强制规则

- 先构建真实的 APP 体验：页面栈、导航、设备框、底部标签、表单、地图、卡片、弹窗、抽屉、反馈和状态分支。
- 修改既有 APP 页面时，保留当前路由、页面结构和核心交互模型；除非用户明确要求重新设计，否则只新增或修改需求相关内容。
- 用户提供的截图仅可作为页面结构、字段、交互入口和视觉一致性的参考。不得仅因截图文本而改变需求对象、功能名称或业务范围。
- 实现前，将每张提供的参考截图转化为页面基线清单，覆盖结构、入口、字段、重要状态和视觉层级；交付前据此验证实现的页面。
- 将需求、权限和实现说明隐藏在蓝色 `?` 原型标注后；不要将其作为产品页面文案展示。
- 默认采用移动优先的消费者 APP UI。除非指定目标设备，否则使用如 375x812 的手机画布或响应式移动最大宽度。
- 遵守安全区域、状态栏/顶部导航、底部标签/操作区域、键盘遮挡和可滚动内容的约束。
- 优先使用系统字体栈和适合触控的控件。主要点击目标至少应为 44x44px。
- 对设备依赖功能提供清晰状态反馈：在线/离线、电量、信号、GPS/LBS/Wi-Fi、固件版本、通话状态、超时和重试。
- 避免 Web 管理端布局、桌面侧栏、密集数据表格和后台筛选/表格外壳。
- 避免遮蔽真实页面的装饰性样机。首屏应展示可工作的 APP 页面或流程入口。
- 当用户需要检查页面时，使用视觉资源或真实感占位内容，但须保持可替换。
- 对明确要求快速交付的仅原型工作，直接实现已确认的页面和交互；保留构建和视觉检查，但不要增加无助于原型审查的研发流程负担。
- 在每张计划截图通过共用截图质量门禁前，不得宣称已交付截图。除非用户要求替换，否则保留用户提供或用户替换的截图资源。

## 资源说明

- `references/mobile-design-rules.md`：APP 原型的视觉、布局、触控、安全区域、文案和状态规则。
- `references/app-component-contracts.md`：导航、底部标签、卡片、地图、表单、抽屉、弹窗、状态标签和反馈的移动组件契约。
- `references/app-flow-recipes.md`：常见 APP 流程的简要路由指南和可复用提示词模板。
- `references/app-prototype-screenshot-handoff.md`：APP 截图范围、标注、页面清单和统一的 PRD 回填契约。
- `references/prototype-screenshot-quality.md`：APP 截图门禁、整页处理、检查清单和 PRD 放置规则。
- `references/review-checklist.md`：交付和审查门禁。
- `assets/prompts/`：常见 APP 原型可直接复制的提示词模板。
- `../../docs/prototypes/app-design/`：规范 APP/H5 原型源目录。
- `scripts/validate_app_html.py`：单文件 HTML APP 原型的轻量校验工具。

## 校验

交付单文件 HTML APP 原型时，运行：

```bash
python3 scripts/validate_app_html.py path/to/prototype.html
```

对于 React/Vite 或项目原生输出，在可用时运行项目已有构建或测试，然后依据 `references/review-checklist.md` 进行人工 UI 门禁检查。
