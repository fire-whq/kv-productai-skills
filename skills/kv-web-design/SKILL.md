---
name: kv-web-design
description: Generate, revise, screenshot, or review high-fidelity KV/ProductAI enterprise admin Web prototypes using Web design rules, component contracts, page recipes, annotation rules, screenshot handoff, and quality gates. Use when Codex needs to create HTML/React/Vue-style SaaS back-office pages, convert requirements into Web page structures, build or migrate Web admin prototypes, review list/form/detail/dashboard/dialog/map-console UI, capture prototype screenshots, or prepare page/field changes for PRD backfill. Do not use for mobile APP prototypes.
---

# KV Web Design

Use this skill for Web admin prototype generation and review. Keep mobile APP prototypes out of this workflow; they belong to a separate skill.

## Workflow

1. Classify the requested page type: `list`, `form`, `detail`, `dashboard`, `dialogFlow`, `mapConsole`, `auth`, or `prototypeReview`.
2. Read `references/design-rules.md` before making layout, visual, spacing, token, or state decisions.
3. Read `references/component-contracts.md` before choosing controls, table behavior, form validation, dialogs, feedback, or fallback components.
4. Read `references/page-recipes.md` for the matching page type and prompt template.
5. For PRD-linked prototype work, screenshots, page annotations, or PRD handoff field lists, read `references/prototype-screenshot-handoff.md` and `references/prototype-screenshot-quality.md`.
6. For review tasks or before delivery, read `references/review-checklist.md`.
7. Use `../../docs/prototypes/web-design/` only as the canonical implementation example. Do not copy business data, customer names, URLs, node IDs, or one-off labels unless the user explicitly asks to preserve them.
8. For existing-page adjustments, locate the existing prototype, screenshot, route, and source page first; extend that page incrementally and preserve the confirmed requirement object.
9. Before sharing a local preview URL, verify the target route returns HTTP 200 and that SPA deep links do not return 404.

## Default Output Contract

For generation tasks, produce a runnable prototype or project-native UI code and include:

- Page structure and region map.
- Component contract mapping.
- Main, secondary, destructive, and recovery interactions.
- Relevant states: loading, empty, error, disabled, validation, success or failure, and permission limits.
- Acceptance notes or verification steps.
- When PRD handoff is in scope: a patch-style list containing only added, modified, or deleted page paths, permissions, filters, list/detail/form fields, state enums, interactions, screenshots, and unresolved source-page gaps. Merge it into the PRD's existing tables instead of creating a separate field-description section.

For design review tasks, lead with concrete issues. Tie each issue to the affected UI area and to the relevant design rule or component contract.

## Hard Rules

- Build the real admin screen first: filters, toolbar, table, pagination, form, dialog, details, feedback, and state branches.
- Default to dense, light-theme enterprise admin UI. Do not create a marketing landing page or decorative hero unless explicitly requested.
- Use the token source in `references/design-rules.md` for colors, spacing, radius, typography, page shell, sidebar, and topbar.
- Prefer the contracts in `references/component-contracts.md`; if unavailable, translate the behavior to the target stack and annotate fallback semantics such as Element Plus or Ant Design.
- Treat screenshots and historical prototypes as layout, field, style, and interaction references only. Do not let screenshot text change the confirmed requirement object, feature name, or business scope. Token rules remain the visual source of truth.
- Before implementation, turn each supplied reference screenshot into a page-baseline checklist covering layout regions, fields, actions, material states, and visual hierarchy; verify the implemented page against it before delivery.
- Keep interfaces scannable: explicit filters, clear toolbar actions, readable tables, pagination, dialogs, fixed actions, and status feedback.
- Use only Web/admin prototype assets in this skill. Exclude mobile APP phone mockups and mobile registration flows.
- Keep requirement notes hidden behind blue `?` annotation markers by default; do not place long requirement text outside the prototype frame.
- Include add, edit, configure, delete, import, export, audit, confirm, revoke, and detail states when the requirement touches those operations.
- Use the existing platform export control style. Unless the requirement explicitly needs export configuration, clicking export creates the asynchronous task immediately and shows the existing task-center prompt without an extra confirmation dialog.
- For prototype-only work explicitly requested as fast delivery, implement the confirmed pages and interactions directly; retain build and visual checks, but do not add development-process overhead that does not improve prototype review.
- Do not claim screenshot delivery until every planned capture passes the shared screenshot-quality gate. Preserve user-supplied or user-replaced screenshot assets unless the user asks to replace them.

## Resource Guide

- `references/design-rules.md`: canonical visual rules, tokens, shell layout, list-card requirements, state rules, and original prompt templates.
- `references/component-contracts.md`: component contracts for table, search, form, descriptions, fixed action, dialog, dashboard helpers, and fallbacks.
- `references/page-recipes.md`: concise routing guide for page types and reusable prompt templates.
- `references/prototype-screenshot-handoff.md`: PRD-linked prototype annotation, screenshot, field inventory, permission-path, and handoff rules.
- `references/prototype-screenshot-quality.md`: desktop capture gate, dialog inspection checklist, and PRD placement rules.
- `references/review-checklist.md`: delivery and review gate.
- `assets/prompts/`: copy-ready prompt templates for common Web admin prototypes.
- `assets/source-web-design/`: migrated source pack from the original project.
- `../../docs/prototypes/web-design/`: canonical Web admin prototype source directory.
- `scripts/validate_admin_html.py`: lightweight validation for single-file HTML prototypes.

## Validation

When delivering a single-file HTML prototype, run:

```bash
python3 scripts/validate_admin_html.py path/to/prototype.html
```

For React/Vue/project-native output, run the project's existing build or tests when available, then use `references/review-checklist.md` for manual UI gate checks.
