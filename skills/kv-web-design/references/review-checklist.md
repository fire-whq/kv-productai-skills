# Review Checklist

Use this before delivery or when reviewing an existing Web admin prototype.

## Structural Gate

- `head`, `body`, and `main` or project-native equivalent exist.
- Shell matches admin context: sidebar/topbar/content for full pages.
- Page type is recognizable from the first viewport.
- Filters, toolbar, table/form/detail/dialog, and status areas are separate and scannable.
- Existing-page changes preserve the source route, page structure, and interaction model unless a redesign was explicitly requested.
- User screenshots are treated as structure, field, style, and interaction references only; screenshot text does not change the confirmed requirement object or scope.

## Visual Gate

- Light theme by default.
- Page background, container background, and table/form regions have visible hierarchy.
- Spacing uses the 4/8/12/16/24 scale.
- Colors map to semantic tokens instead of random one-off values.
- Sidebar is light when following the admin shell.
- Cards are purposeful containers, not decorative page sections.

## Component Gate

- List pages include filter, toolbar, table, pagination, row actions, loading, empty, and error states.
- Forms include required and invalid states, submit loading, success, failure, and cancel path.
- Dialogs include title, close icon, cancel, confirm, loading, and recovery.
- Destructive actions use a confirmation surface.
- Dashboards name metric units, period, trend, and drill-down target when clickable.

## Interaction Gate

- Exactly one primary action per operation area.
- Query/reset controls are adjacent to filters.
- Submit actions prevent duplicate clicks.
- Failure states explain the problem and the next action.
- Permission limits are visible when the workflow depends on role or authorization.

## Accessibility Gate

- Primary controls are keyboard reachable.
- Focus state is visible.
- Buttons use button semantics or project-native equivalents.
- Icon-only controls have accessible labels.
- Text contrast is readable on the chosen background.

## Delivery Gate

- Single-file HTML prototypes pass `scripts/validate_admin_html.py`.
- Project-native prototypes pass the project build or the narrowest available test.
- Delivery notes mention component mappings, state branches, and any intentional deviations from the references.
- PRD-linked delivery contains only added, modified, or deleted items grouped for direct merge into the PRD's existing tables.
- Requirement, permission, and implementation notes are collapsed behind blue `?` markers in default screenshots.
