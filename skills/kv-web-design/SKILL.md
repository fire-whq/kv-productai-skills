---
name: kv-web-design
description: 使用 Web 设计规则、组件契约、页面配方、标注规则、截图交付和质量门禁，生成、修改、截图或审查高保真 KV/ProductAI 企业管理后台 Web 原型。当 Codex 需要创建 HTML/React/Vue 风格 SaaS 后台页面、将需求转化为 Web 页面结构、构建或迁移 Web 管理后台原型、审查列表/表单/详情/仪表盘/弹窗/地图控制台 UI、截取原型截图，或准备 PRD 回填所需的页面/字段变更时使用。不要用于移动 APP 原型。
---

# KV Web 设计

使用此技能生成和审查 Web 管理后台原型。移动 APP 原型不属于此流程，应使用独立技能处理。

## 工作流程

1. 判断请求的页面类型：`list`、`form`、`detail`、`dashboard`、`dialogFlow`、`mapConsole`、`auth` 或 `prototypeReview`。
2. 作出布局、视觉、间距、Token 或状态决策前，先阅读 `references/design-rules.md`。
3. 选择控件、表格行为、表单校验、弹窗、反馈或兜底组件前，先阅读 `references/component-contracts.md`。
4. 根据匹配的页面类型阅读 `references/page-recipes.md` 和提示词模板。
5. 对关联 PRD 的原型工作、截图、页面标注或 PRD 交付字段清单，阅读 `references/prototype-screenshot-handoff.md` 和 `references/prototype-screenshot-quality.md`。
6. 审查任务或交付前，阅读 `references/review-checklist.md`。
7. 仅将 `../../docs/prototypes/web-design/` 用作规范实现示例。除非用户明确要求保留，否则不要复制业务数据、客户名称、URL、节点 ID 或一次性标签。
8. 调整已有页面时，先定位现有原型、截图、路由和源页面；在该页面上增量扩展，并保留已确认的需求对象。
9. 分享本地预览 URL 前，确认目标路由返回 HTTP 200，且 SPA 深层链接不返回 404。

## 默认输出契约

生成任务应提供可运行的原型或项目原生 UI 代码，并包含：

- 页面结构和区域图。
- 组件契约映射。
- 主要、次要、破坏性和恢复交互。
- 相关状态：加载中、空状态、错误、禁用、校验、成功或失败、权限限制。
- 验收说明或验证步骤。
- 若范围包含 PRD 交付：提供补丁式清单，仅包含新增、修改或删除的页面路径、权限、筛选项、列表/详情/表单字段、状态枚举、交互、截图和未解决的源页面缺口。将其合并到 PRD 现有表格，不要另建字段说明章节。

设计审查任务应以具体问题开头。将每个问题关联至受影响的 UI 区域以及对应的设计规则或组件契约。

## 强制规则

- 先构建真实管理后台页面：筛选、工具栏、表格、分页、表单、弹窗、详情、反馈和状态分支。
- 默认使用信息密集的浅色企业管理后台 UI。除非明确要求，否则不要创建营销落地页或装饰性主视觉。
- 颜色、间距、圆角、排版、页面框架、侧栏和顶栏均使用 `references/design-rules.md` 中的 Token 来源。
- 优先使用 `references/component-contracts.md` 中的契约；若不可用，则将行为转化到目标技术栈，并标注 Element Plus 或 Ant Design 等兜底语义。
- 截图和历史原型只能作为布局、字段、样式和交互参考。不要让截图文字改变已确认的需求对象、功能名称或业务范围。Token 规则仍是视觉真源。
- 实现前，将每张提供的参考截图转为页面基线检查清单，覆盖布局区域、字段、操作、重要状态和视觉层级；交付前据此验证实现页面。
- 保持界面易于扫读：筛选明确、工具栏操作清晰、表格可读、分页、弹窗、固定操作和状态反馈齐全。
- 此技能仅使用 Web/管理后台原型资产，排除移动 APP 手机模型和移动端注册流程。
- 默认将需求说明隐藏在蓝色 `?` 标注标记后；不要在原型框架外放置长篇需求文字。
- 需求涉及新增、编辑、配置、删除、导入、导出、审核、确认、撤销或详情时，应包含相应状态。
- 使用现有平台导出控件样式。除非需求明确需要导出配置，点击导出后应立即创建异步任务，并显示现有任务中心提示，不增加确认弹窗。
- 对明确要求快速交付的纯原型工作，直接实现已确认的页面和交互；保留构建和视觉检查，但不增加无助于原型评审的开发流程负担。
- 在每项计划截图均通过共享截图质量门禁前，不得声称已交付截图。除非用户要求替换，否则保留用户提供或替换的截图资产。

## 资源指引

- `references/design-rules.md`：规范视觉规则、Token、页面框架、列表卡片要求、状态规则和原始提示词模板。
- `references/component-contracts.md`：表格、搜索、表单、描述列表、固定操作、弹窗、仪表盘辅助组件和兜底方案的组件契约。
- `references/page-recipes.md`：页面类型的简明选择指南和可复用提示词模板。
- `references/prototype-screenshot-handoff.md`：关联 PRD 的原型标注、截图、字段清单、权限路径和交付规则。
- `references/prototype-screenshot-quality.md`：桌面端截图门禁、弹窗检查清单和 PRD 放置规则。
- `references/review-checklist.md`：交付和审查门禁。
- `assets/prompts/`：常见 Web 管理后台原型可直接复制的提示词模板。
- `assets/source-web-design/`：从原项目迁移的源文件包。
- `../../docs/prototypes/web-design/`：规范 Web 管理后台原型源代码目录。
- `scripts/validate_admin_html.py`：单文件 HTML 原型的轻量校验工具。

## 验证

交付单文件 HTML 原型时，运行：

```bash
python3 scripts/validate_admin_html.py path/to/prototype.html
```

对于 React/Vue/项目原生输出，在可用时运行项目已有的构建或测试，再使用 `references/review-checklist.md` 进行手动 UI 门禁检查。
