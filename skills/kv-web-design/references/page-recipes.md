# Page Recipes

Use this reference after reading `design-rules.md` and `component-contracts.md`.

## Selection Guide

| User Need | Page Type | Required Assets |
| --- | --- | --- |
| Search, table, batch actions, pagination | `list` | `assets/prompts/list-table.txt` |
| Create or edit many fields | `form` | `assets/prompts/form-long.txt` |
| Read-only object facts with related records | `detail` | Use `Descriptions`, table, timeline patterns |
| Metrics, trends, drill-down | `dashboard` | `assets/prompts/dashboard.txt` |
| Create/edit in modal, confirm destructive actions, import state machine | `dialogFlow` | `assets/prompts/dialog-flow.txt` |
| Customer/device/map three-column console | `mapConsole` | `assets/prompts/map-console.txt` |
| Login or auth screen for admin system | `auth` | Use `design-rules.md` login recipe |
| Review an existing prototype | `prototypeReview` | `references/review-checklist.md` |

## Standard List Page

Use a light admin shell with sidebar, topbar, breadcrumb, separate filter card, separate table card, toolbar, table, and pagination.

Requirements:

- Sidebar expanded width `240px`; topbar `60px`.
- Page background `#F6F8FC`.
- Filter and table are two separate white cards with a `16px` gap.
- Filter fields use embedded labels. Query and reset buttons follow the final filter item.
- Table includes loading, empty, error, normal data, row actions, and pagination.
- Only one primary action in one operation area.

## Long Form Page

Use sectioned form groups and sticky bottom actions.

Requirements:

- Group related fields into meaningful sections.
- Show required, format, length, and submit failure states when relevant.
- Keep submit/cancel reachable through a fixed action area.
- Use validation text near the failing field and provide submit-level recovery when needed.

## Dialog Flow

Use dialogs for contained forms, irreversible actions, and import workflows.

Requirements:

- Include title, content, close icon, secondary cancel, primary confirm, and loading state.
- Destructive actions use confirmation language that names the consequence.
- Import flows cover selecting file, uploading, success, failure, and retry or continue actions.

## Dashboard

Use KPI cards, filters, charts, and supporting tables as separate sections.

Requirements:

- Each metric names the unit, period, and trend or comparison when available.
- Charts include empty and failed states.
- Clickable metrics disclose their drill-down target.

## Map Console

Use the three-column console only for operational map control pages.

Requirements:

- Layout: customer list `260px`, device list `360px`, map `auto`.
- Include selected-device highlight, point bubble, loading, no-device, and query-failed states.
- Do not reuse the map-console layout for historical track pages; track pages use a filter/map/detail-table structure.

## Review Tasks

Lead with issues, not praise. Check token use, shell structure, state coverage, component semantics, accessibility, and interaction recovery.
