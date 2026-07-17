# Admin Component Contract

Use this reference when a task asks for an admin prototype that should align with an existing Vue 3 + Element Plus component library. This file captures the reusable component contract only; it intentionally omits local file paths, project names, and business-specific labels so the skill can be exported.

## Principles

- Prefer existing component contracts before inventing new component behavior.
- Use Element Plus semantics for controls, validation, loading, table, pagination, dialog, message, and form behavior.
- Keep prototypes implementation-aware: show props, slots, state branches, and fallback choices when they affect design or engineering review.
- Use semantic tokens from `design.md` for color, spacing, radius, and typography. Component code may contain legacy hard-coded values; treat those as implementation evidence, not the final visual source when they conflict with tokens.

## Component Inventory

| Component | Purpose | Use For | Fallback |
| --- | --- | --- | --- |
| `Table` | Search + toolbar + data table + pagination container | Standard list pages, permission-gated data grids, batch operations | `ElTable` + `ElPagination` |
| `Search` / `SearchItem` | Inline search/filter controls | List filter bars and advanced search rows | `ElForm` inline controls |
| `Form` | Config-driven form item rendering | Create/edit pages and dialog forms | `ElForm` |
| `Descriptions` / `Descriptions.Item` | Structured read-only detail display | Detail pages, summary blocks, audit information | `ElDescriptions` |
| `FixedAction` | Sticky bottom action area | Long forms and review/approval pages | Fixed footer with primary/secondary buttons |
| `MessageConfirm` | Confirmation surface | Destructive or irreversible actions | `ElMessageBox.confirm` |
| `DatePicker` | Date/time selection wrapper | Date, range, datetime filters and forms | `ElDatePicker` |
| `DataCard` | Metric or summary card | Dashboard KPI tiles | Card + numeric display |
| `CountTo` | Animated numeric display | KPI values where motion is useful | Static text number |
| `Breadcrumb` | Location indicator | Topbar navigation path | `ElBreadcrumb` |
| `Icon`, `Svg`, `IconSelect`, `Fullscreen`, `SmsCode` | Utility and interaction helpers | Icons, fullscreen, code entry, icon picking | Element Plus icons or native controls |

## Table Contract

Use `Table` as the default list-page container when the page has query conditions, toolbar actions, tabular data, and pagination.

Key props:

- `columns`: table column config array.
- `data`: optional local data source; when omitted, query mode can load data.
- `searchConfig`: filter item config array.
- `searchForm`: object storing filter values.
- `query`: request config with `url`, `method`, `op`, `beforeQuery`, `afterQuery`, `immediate`, `listKey`, and `totalKey`.
- `actions`: row action list.
- `actionNumber`: number of visible row actions before overflow behavior.
- `showIndex`, `showMulti`, `reserveSelection`, `selectable`: index and selection controls.
- `pagination`, `pageSizeList`, `total`: pagination behavior.
- `loading`, `emptyText`, `size`, `rowKey`: state and table behavior.
- `showToolbar`, `showToolbarRight`, `filterColumns`, `showRefresh`: toolbar behavior.
- `showSearchNumber`: number of filters shown before expand/collapse.

Slots:

- `search`: custom search region.
- `searchBtn`: custom query/reset/expand controls.
- `toolbarCotent`, `toolbarLeft`, `toolbarRight`: list actions and utility tools.
- Column slots via `slotName` or `prop` for custom cell rendering.

States to design:

- Loading overlay disables toolbar and pagination.
- Empty data uses a clear empty message.
- Permission failure from `query.op` blocks list loading and shows an error message.
- Reset returns search values and page to the initial state.
- Column visibility can be adjusted when column filtering is enabled.

List-page structure:

1. Optional search container.
2. Toolbar with left primary actions and right table utilities.
3. Table with header styling, optional selection/index columns, custom renderers, and action column.
4. Pagination aligned according to page requirements.

## Search Contract

Use `SearchItem` inside list search regions. Supported field types map to Element Plus controls:

- `input`, `textarea`
- `select`
- `radio`, `checkbox`
- `switch`, `slider`
- `upload`
- `number`, `rate`, `color`
- `cascader`
- `time`, `timerange`
- `date`, `daterange`, `datetime`, `datetimerange`, `week`, `year`

Default interaction pattern:

- Query button is primary and uses search icon.
- Reset button is secondary and uses refresh icon.
- Show expand/collapse when filters exceed `showSearchNumber`.
- Keep search items inline, compact, and aligned with table density.

Prototype rules:

- Show labels when field meaning is not obvious.
- Use `clearable` where the data type supports it.
- Set select/date/cascader width to fill the allocated field area.
- Put the query button immediately after the main filters; advanced filters live behind expand/collapse.

## Form Contract

Use config-driven form items for create/edit flows.

Base form item shape:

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

Design required states:

- Default.
- Required validation failure.
- Format/length validation failure when relevant.
- Submit loading.
- Submit success or failure recovery.

Use `FixedAction` for long forms that need persistent submit/cancel actions.

## Descriptions Contract

Use `Descriptions` for read-only details.

Key props:

- `title`: section title.
- `options`: field config with `label`, `prop`, optional `type: slot`, and optional `format`.
- `data`: source object.
- `showToggle`: collapsible section behavior.
- `border`, `background`, `labelWidth`, `height`, `align`: density and structure controls.
- `type: detail | container`: field display or freeform content container.

Design rules:

- Use two-column detail grids by default.
- Keep labels fixed width for scanability.
- Truncate long values and expose tooltip behavior in dense details.
- Use collapsible sections only when the page has multiple dense groups.

## Fixed Action Contract

Use `FixedAction` for long forms, approval pages, and review workflows where submit/cancel must remain reachable.

Behavior:

- Sticky bottom bar.
- Primary confirm and secondary cancel buttons.
- Left offset tracks the side navigation width.
- Use a high enough z-index to stay above content but below modals.

Design rules:

- Do not duplicate primary submit actions in both content body and fixed footer.
- Keep button order consistent with the product's confirm/cancel convention.
- Include disabled and loading states for submit.

## Dialog And Confirmation Contract

Use `MessageConfirm` or Element Plus confirmation when an action is destructive, irreversible, or costly.

Required content:

- Clear title.
- Specific consequence in the content body.
- Secondary cancel action.
- Primary confirm action.
- Success and cancellation feedback where relevant.

## Dashboard Helpers

Use `DataCard` and `CountTo` for KPI dashboards.

Design rules:

- Pair the number with unit, trend, and time range when needed.
- Do not animate numbers when the user needs exact comparison during repeated scanning.
- Keep card density consistent with list and table pages.

## Page Assembly Patterns

### Standard List Page

Use:

- `Breadcrumb`
- Optional tab navigation
- `Table`
- `SearchItem`
- Toolbar left actions
- Toolbar right utilities
- Pagination

Quality checks:

- Filter row, toolbar, table, and pagination are visually distinct but compact.
- Query/reset/expand controls are adjacent to filters.
- Empty, loading, permission failure, and at least one row-action confirmation are represented.

### Long Form Page

Use:

- Sectioned `Form`
- `Descriptions` for read-only related information when needed
- `FixedAction`

Quality checks:

- Required fields and validation messages are visible.
- Submit and cancel remain reachable.
- Attachments/uploads include progress, success, and failure states if present.

### Detail Page

Use:

- `Breadcrumb`
- `Descriptions`
- Table or timeline submodules as needed
- Context actions in header or fixed footer depending on workflow cost

Quality checks:

- Read-only facts, operational actions, and history/comments are separated.
- Long text and overflow values have a tooltip or expansion behavior.

### Dashboard Page

Use:

- `DataCard`
- `CountTo`
- Charts or tables as separate sections

Quality checks:

- KPI cards identify metric, unit, period, and trend.
- Clickable metrics disclose their drill-down target.

## Fallback Rules

- If a component contract exists, preserve its interaction model even when producing plain HTML.
- If the task uses React, Svelte, static HTML, or another stack, translate the contract into equivalent markup and behavior.
- If a component is missing, use Element Plus naming and state semantics as the fallback.
- If a visual reference conflicts with these component contracts, explain whether the difference is intentional for the task or should be corrected.
