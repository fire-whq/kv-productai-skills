# 管理后台组件契约

当任务要求管理后台原型与现有 Vue 3 + Element Plus 组件库保持一致时，使用本参考。此文件仅记录可复用组件契约；为便于导出技能，特意省略本地文件路径、项目名称和业务专属标签。

## 原则

- 在创造新组件行为前，优先复用已有组件契约。
- 控件、校验、加载、表格、分页、弹窗、消息和表单行为遵循 Element Plus 语义。
- 原型应能支持实现评审：当影响设计或研发评审时，展示 props、slots、状态分支和兜底选择。
- 颜色、间距、圆角和排版使用 `design.md` 中的语义 Token。组件代码可能含有历史硬编码值；若其与 Token 冲突，只能作为实现依据，不是最终视觉真源。

## 组件清单

| 组件 | 用途 | 使用场景 | 兜底方案 |
| --- | --- | --- | --- |
| `Table` | 搜索、工具栏、数据表格和分页容器 | 标准列表页、权限控制数据表、批量操作 | `ElTable` + `ElPagination` |
| `Search` / `SearchItem` | 行内搜索/筛选控件 | 列表筛选栏和高级搜索行 | `ElForm` 行内控件 |
| `Form` | 配置驱动的表单项渲染 | 新建/编辑页面和弹窗表单 | `ElForm` |
| `Descriptions` / `Descriptions.Item` | 结构化只读详情展示 | 详情页、摘要区、审计信息 | `ElDescriptions` |
| `FixedAction` | 固定底部操作区 | 长表单和审核/审批页面 | 带主次按钮的固定页脚 |
| `MessageConfirm` | 确认界面 | 破坏性或不可逆操作 | `ElMessageBox.confirm` |
| `DatePicker` | 日期/时间选择封装 | 日期、范围、日期时间筛选和表单 | `ElDatePicker` |
| `DataCard` | 指标或摘要卡片 | 仪表盘 KPI 卡片 | 卡片 + 数值展示 |
| `CountTo` | 动画数值展示 | 适合动态效果的 KPI 数值 | 静态文本数值 |
| `Breadcrumb` | 位置指示器 | 顶栏导航路径 | `ElBreadcrumb` |
| `Icon`、`Svg`、`IconSelect`、`Fullscreen`、`SmsCode` | 工具和交互辅助 | 图标、全屏、验证码输入、图标选择 | Element Plus 图标或原生控件 |

## 表格契约

当页面包含查询条件、工具栏操作、表格数据和分页时，默认使用 `Table` 作为列表页容器。

关键 props：

- `columns`：表格列配置数组。
- `data`：可选本地数据源；省略时可由查询模式加载数据。
- `searchConfig`：筛选项配置数组。
- `searchForm`：存储筛选值的对象。
- `query`：包含 `url`、`method`、`op`、`beforeQuery`、`afterQuery`、`immediate`、`listKey` 和 `totalKey` 的请求配置。
- `actions`：行操作列表。
- `actionNumber`：发生溢出前可见的行操作数量。
- `showIndex`、`showMulti`、`reserveSelection`、`selectable`：序号和选择控制。
- `pagination`、`pageSizeList`、`total`：分页行为。
- `loading`、`emptyText`、`size`、`rowKey`：状态和表格行为。
- `showToolbar`、`showToolbarRight`、`filterColumns`、`showRefresh`：工具栏行为。
- `showSearchNumber`：展开/收起前展示的筛选项数量。

插槽：

- `search`：自定义搜索区域。
- `searchBtn`：自定义查询/重置/展开控件。
- `toolbarCotent`、`toolbarLeft`、`toolbarRight`：列表操作和工具。
- 通过 `slotName` 或 `prop` 定义列插槽，以实现自定义单元格渲染。

需要设计的状态：

- 加载遮罩禁用工具栏和分页。
- 空数据使用清晰的空状态说明。
- `query.op` 返回权限失败时，阻止列表加载并展示错误消息。
- 重置将搜索值和页码恢复为初始状态。
- 启用列筛选时，可调整列可见性。

列表页结构：

1. 可选的搜索容器。
2. 包含左侧主要操作和右侧表格工具的工具栏。
3. 包含表头样式、可选的选择列/序号列、自定义渲染器和操作列的表格。
4. 按页面需求对齐的分页组件。

## 搜索契约

在列表搜索区域中使用 `SearchItem`。支持的字段类型映射到 Element Plus 控件：

- `input`, `textarea`
- `select`
- `radio`, `checkbox`
- `switch`, `slider`
- `upload`
- `number`, `rate`, `color`
- `cascader`
- `time`, `timerange`
- `date`, `daterange`, `datetime`, `datetimerange`, `week`, `year`

默认交互模式：

- 查询按钮为主要按钮，并使用搜索图标。
- 重置按钮为次要按钮，并使用刷新图标。
- 筛选项超过 `showSearchNumber` 时，显示展开/收起控件。
- 搜索项保持行内、紧凑，并与表格密度对齐。

原型规则：

- 字段含义不明显时显示标签。
- 数据类型支持时使用 `clearable`。
- 将选择器/日期选择器/级联选择器宽度设为填满分配的字段区域。
- 将查询按钮紧跟在主要筛选项之后；高级筛选项置于展开/收起控件之后。

## 表单契约

在新建/编辑流程中使用配置驱动的表单项。

基础表单项结构：

```ts
interface FormItemConfig {
  label: string
  prop: string
  type: string
  required?: boolean
  options?: Array<object>
  placeholder?: string
  rules?: Array<object>
  slotName?: string
  [key: string]: any
}
```

需要设计的状态：

- 默认状态。
- 必填校验失败。
- 适用时的格式/长度校验失败。
- 提交加载中。
- 提交成功或失败后的恢复状态。

需要持续可见的提交/取消操作时，在长表单中使用 `FixedAction`。

## 描述列表契约

使用 `Descriptions` 展示只读详情。

关键 props：

- `title`：区块标题。
- `options`：字段配置，包含 `label`、`prop`、可选的 `type: slot` 和可选的 `format`。
- `data`：源对象。
- `showToggle`：区块折叠行为。
- `border`、`background`、`labelWidth`、`height`、`align`：密度和结构控制。
- `type: detail | container`：字段展示或自由内容容器。

设计规则：

- 默认使用两列详情网格。
- 标签保持固定宽度，以便快速浏览。
- 在密集详情中截断长值，并提供工具提示行为。
- 仅当页面有多个密集分组时使用可折叠区块。

## 固定操作契约

在提交/取消操作必须始终可达的长表单、审批页面和审核流程中使用 `FixedAction`。

行为：

- 吸底固定栏。
- 主要确认按钮和次要取消按钮。
- 左侧偏移量随侧边导航宽度变化。
- 使用足够高的 z-index，使其位于内容之上、弹窗之下。

设计规则：

- 不要在内容区和固定页脚重复放置主要提交操作。
- 按钮顺序应与产品的确认/取消约定一致。
- 为提交操作提供禁用和加载状态。

## 弹窗与确认契约

当操作具有破坏性、不可逆或成本较高时，使用 `MessageConfirm` 或 Element Plus 确认框。

必需内容：

- 清晰的标题。
- 正文中明确说明后果。
- 次要取消操作。
- 主要确认操作。
- 适用时提供成功和取消反馈。

## 仪表盘辅助组件

在 KPI 仪表盘中使用 `DataCard` 和 `CountTo`。

设计规则：

- 需要时为数值配套单位、趋势和时间范围。
- 当用户需要在反复浏览中进行精确比较时，不要对数值使用动画。
- 卡片密度应与列表和表格页面保持一致。

## 页面组装模式

### 标准列表页面

使用：

- `Breadcrumb`
- 可选的页签导航
- `Table`
- `SearchItem`
- 工具栏左侧操作
- 工具栏右侧工具
- Pagination

质量检查：

- 筛选行、工具栏、表格和分页在视觉上区分明确，同时保持紧凑。
- 查询/重置/展开控件应紧邻筛选项。
- 应体现空状态、加载中、权限失败和至少一种行操作确认状态。

### 长表单页面

使用：

- 分区的 `Form`
- 需要时使用 `Descriptions` 展示只读关联信息
- `FixedAction`

质量检查：

- 必填字段和校验消息清晰可见。
- 提交和取消操作始终可达。
- 若存在附件/上传，应包含进度、成功和失败状态。

### 详情页面

使用：

- `Breadcrumb`
- `Descriptions`
- 按需使用表格或时间线子模块
- 根据流程成本，在页头或固定页脚放置上下文操作

质量检查：

- 只读事实、操作行为以及历史/评论应彼此分隔。
- 长文本和溢出值应提供工具提示或展开行为。

### 仪表盘页面

使用：

- `DataCard`
- `CountTo`
- 图表或表格作为独立分区

质量检查：

- KPI 卡片应标明指标、单位、周期和趋势。
- 可点击指标应明确其下钻目标。

## 兜底规则

- 若存在组件契约，即使产出的是纯 HTML，也应保留其交互模型。
- 若任务使用 React、Svelte、静态 HTML 或其他技术栈，应将该契约转换为等效的标记和行为。
- 若缺少组件，则以 Element Plus 的命名和状态语义作为兜底。
- 若视觉参考与这些组件契约冲突，应说明该差异是否为任务的有意设计，或是否应予以修正。
