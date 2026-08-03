# Prototype Screenshot and PRD Handoff

Use this reference when Web prototype work is tied to PRD review, screenshot delivery, or PRD field backfill.

## Incremental page construction

- Locate the existing prototype, screenshot, route, and source page before changing an existing page; preserve its structure and interaction model unless the user asks for a redesign.
- Add requirements incrementally: filters, columns, buttons, status labels, blocks, dialogs, and detail sections should extend the existing screen.
- If a modified page has no screenshot or source page, pause and ask the user to provide it; if the user cannot provide one, create a new page using the existing design system and mark the source gap.
- Treat user screenshots as references for page structure, fields, styles, and interactions only. Screenshot content must not rename the requirement object or broaden its scope.
- Cover affected operations: add, edit, configure, delete, import, export, audit, confirm, revoke, payment confirmation, reconciliation confirmation, detail, and abnormal prompts.
- Treat import and export as function-permission actions.

## Requirement annotations

- Keep requirement notes hidden by default behind a blue `?` annotation marker.
- Show the annotation in a popover on click or hover.
- Include the requirement version in the annotation, such as `V2.13.0`.
- Keep each annotation page-specific; do not paste a full PRD into the popover.
- Screenshot the default collapsed state unless the user requests expanded annotation screenshots.

## Unified PRD handoff

Prepare a patch for the PRD's existing tables. Do not generate a separate "prototype field description" section and do not repeat fields already documented in the PRD.

Use only `新增`, `修改`, or `删除` as change types. Omit unchanged paths, fields, controls, and interactions.

## Function path and permission changes

Prepare changed items for the PRD's existing function-path table with:

|Menu path|Page / function|Permission type|Notes|
|---|---|---|---|

Permission type must be one of:

- `菜单权限`: menu entry or list page.
- `功能权限`: add, edit, delete, import, export, audit, confirm, revoke, payment confirmation, reconciliation confirmation, or other controlled operation.
- `无权限`: passive detail, preview, or display-only content that follows a parent permission.

## Field changes for PRD handoff

For filters and form fields, capture:

- Field name.
- Control type.
- Length.
- Required or optional.
- Limits and validation.
- Default value.
- Options.
- Display or save rule.

Use consistent control names: input, textarea, single-select dropdown, multi-select dropdown, radio, checkbox, date picker, datetime picker, datetime range picker, file upload, image upload, text display, table, button, and switch.

For list and detail pages, capture only changed items:

- Added, modified, or deleted fields.
- Operation-column buttons.
- Status enum labels.
- Pagination.
- Wrapping behavior.
- Attachment preview.
- Thumbnail and large-image preview.
- Export button placement.
- Task-center download behavior.

Group the handoff by the PRD's existing sections: filters, list, add/edit/config form, detail, state enums, and interaction rules. Patch those tables in place during backfill.

## Export behavior

- Match the existing platform export button or dropdown style.
- Unless export parameters are required by the feature, clicking export immediately creates an asynchronous task.
- Show the existing task-center success prompt after task creation; do not add a pre-export confirmation dialog.
- Keep import behavior separate and follow the existing import component and task-center flow.

## Screenshot scope

Read `prototype-screenshot-quality.md` before capture. Maintain a capture matrix of functional point, page/state, PRD location, and verification status; do not declare handoff complete until every planned row is visually verified.

Capture every page or state needed for review:

- List page.
- Add page.
- Edit page.
- Configure page.
- Detail page.
- Audit page.
- Confirm page.
- Delete confirmation dialog.
- Abnormal prompt.
- Key expanded interaction state when material.

Name screenshots in stable kebab-case, for example:

```text
withdraw-management-list.png
withdraw-reconciliation-page.png
service-provider-add.png
app-management-edit.png
withdraw-fee-template-delete-confirm.png
```

Store screenshots under the PRD asset folder:

```text
docs/prd/<version-folder>/assets/<PRD-ID>/
```

Example:

```text
docs/prd/V2.13.0 -分润优化需求/assets/P0003/
```

Place each verified screenshot at the end of its matching PRD functional point in user-path order. Do not create a standalone screenshot chapter unless the user explicitly asks for an index.

## Delivery checklist

Return these items after prototype work:

- Completed page list.
- Screenshot file paths.
- Missing source screenshots or unresolved page gaps.
- Function path and permission inventory.
- Patch-style changes grouped by filters, list, add/edit/config form, detail, status enums, and interactions.
- Confirmation that unchanged fields were omitted.
