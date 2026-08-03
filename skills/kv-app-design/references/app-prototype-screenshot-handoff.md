# APP Prototype Screenshot and PRD Handoff

Use this reference when APP prototype work is tied to PRD review, screenshot delivery, requirement annotations, or PRD backfill.

## Incremental page construction

- Locate the existing prototype, source route, user screenshot, and current entry flow before editing an existing page.
- Preserve the confirmed requirement object, page purpose, route, navigation model, and existing visual language.
- Use user screenshots only as evidence for structure, fields, entry points, interaction patterns, and visual consistency. Screenshot text does not rename the feature or broaden the requirement.
- If no source page or screenshot can be located, report the gap and ask for a screenshot. Continue with the established APP design system only when the user accepts that limitation.
- Add only requirement-related elements and states. Do not rebuild unrelated screens or copy unchanged fields into the handoff.

## Requirement annotations

- Put requirement explanations, permission notes, and implementation notes behind a blue `?` marker.
- Open the note in a small popover on tap; keep it outside the production interaction contract.
- Keep each note page-specific and concise. Do not paste the PRD into the popover.
- Capture default screenshots with annotations collapsed unless the user requests an expanded-note screenshot.

## APP PRD handoff contract

Return a patch-style inventory that updates the PRD's existing APP requirement tables. Do not create an independent "prototype field description" section.

Use only `新增`, `修改`, or `删除` in the change-type column. Omit unchanged fields and interactions.

### Function entry and applicable scope

Record paths as:

```text
APP tab/page -> entry control -> target page or action
```

Include login state, account scope, supported device/product, device state, and other preconditions when they affect visibility or availability.

### Page and interaction inventory

Prepare only the applicable categories:

- Screen flow and navigation changes.
- Added, modified, or deleted page content.
- Input, edit, and configuration fields.
- List and detail fields when the APP feature contains those views.
- Business, device, connection, loading, empty, disabled, success, and failure states.
- Tap, long-press, swipe, refresh, submit, cancel, back, close, retry, dialog, sheet, toast, and recovery behavior.
- Input validation and abnormal handling.
- OS permissions such as location, Bluetooth, notification, camera, photos, and microphone.
- Device and environment dependencies such as model, firmware, online state, battery, network, GPS, and Bluetooth.
- Push notification, message-list content, deep link, and expired-message behavior when applicable.

For fields, include component type, required state, default value, format, length, options, validation, error copy, display/save rule, and applicable conditions.

## Screenshot scope

Read `prototype-screenshot-quality.md` before capture. Maintain a capture matrix of functional point, page/state, PRD location, and verification status; do not declare handoff complete until every planned row is visually verified.

Capture every screen or material state required to understand and verify the change:

- Flow entry screen.
- Main changed screen.
- Add, edit, bind, configure, or detail screen when applicable.
- Permission prompt or permission-denied state.
- Loading, empty, offline, timeout, validation error, success, and failure states when they materially affect the requirement.
- Key dialog, bottom sheet, expanded selector, or confirmation state.

Use stable kebab-case names, for example:

```text
device-home-bind-entry.png
device-bind-input-error.png
message-list-health-report.png
geofence-address-search.png
```

Store screenshots under:

```text
docs/prd/<version-folder>/assets/<PRD-ID>/
```

Place each verified screenshot at the end of its matching PRD functional point in user-path order. Do not create a standalone screenshot chapter unless the user explicitly asks for an index.

## Delivery checklist

- Completed screen and state list.
- Screenshot file paths.
- Missing source screenshots or unresolved source-page gaps.
- Patch-style changes grouped by the matching APP PRD tables.
- Navigation, validation, abnormal, system-permission, device-dependency, and notification rules that must be merged into the PRD.
