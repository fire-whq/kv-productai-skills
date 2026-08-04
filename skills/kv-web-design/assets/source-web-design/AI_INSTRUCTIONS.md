# 管理后台 HTML 原型 AI 说明

生成、修改或审查企业中后台 Web 原型时，使用此文件包。

## 必需上下文

作出 UI 决策前，请阅读以下文件：

1. `DESIGN.md`：视觉 Token、布局规则、页面配方、交互状态和质量门禁。
2. `COMPONENTS.md`：可复用管理后台组件契约、props、slots、页面组装模式和兜底规则。

## 工作规则

- 先构建真实管理后台页面。除非明确要求，否则不要创建营销落地页或装饰性主视觉。
- 默认使用高保真、信息密集的浅色企业管理后台 UI。
- 优先使用 `COMPONENTS.md` 中的组件契约；组件缺失时，使用兼容 Element Plus 的行为和状态名称。
- 使用 `DESIGN.md` Token 作为颜色、间距、圆角、排版和布局的视觉真源。
- 截图、Figma/MasterGo 链接和已有页面只作为当前任务的布局和交互参考。不要将项目专有名称、URL、节点 ID 或一次性业务标签复制到可复用规则中。
- 适用时包含相关状态：加载中、空状态、错误、禁用、校验、成功/失败恢复和权限限制。
- 保持界面信息密集且易于扫读：筛选、工具栏操作、表格、分页、弹窗、固定操作和状态反馈都应明确。

## 输出要求

生成原型时：

- 提供可运行的 HTML/CSS/JS 或项目原生 UI 代码。
- 说明每个页面区域映射至哪些组件契约。
- 解释关键交互和状态分支。

设计审查时：

- 以具体问题开头。
- 可用时引用受影响的 UI 区域或文件/行。
- 将每个问题关联至 `DESIGN.md` 或 `COMPONENTS.md`。

需求转页面工作时：

- 返回页面结构、组件映射、状态分支、交互规则、验收标准和兜底组件。

## 起始提示词

```text
使用管理后台 HTML 原型文件包。
阅读 AI_INSTRUCTIONS.md、DESIGN.md 和 COMPONENTS.md。

任务：
{描述页面或审查请求}

页面类型：
{list | form | detail | dashboard | dialogFlow}

业务目标：
{一句可衡量的描述}

主实体和字段：
{实体、字段、状态、操作}

组件范围：
{Table/Search/Form/Descriptions/Dialog/FixedAction/etc.}

输出：
{HTML prototype | Vue/Element Plus component plan | design review | acceptance criteria}
```
