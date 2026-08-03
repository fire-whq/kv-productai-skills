---
name: kv-app-design
description: Generate, revise, screenshot, or review high-fidelity mobile APP prototypes for KV/ProductAI consumer apps using mobile screen flows, phone-frame HTML prototypes, device-state interactions, APP design quality gates, and PRD handoff rules. Use when Codex needs to create or incrementally revise APP registration/onboarding, device home, map/live tracking, health dashboard, firmware upgrade, two-way call, bottom-tab, modal, permission, or mobile flows; capture APP prototype screenshots; or prepare APP page and interaction changes for PRD backfill. Do not use for Web admin or SaaS back-office prototypes.
---

# KV App Design

Use this skill for mobile APP prototype generation and review. Keep Web admin prototypes in `kv-web-design`; do not mix the two design systems.

## Workflow

1. Classify the requested APP flow: `onboarding`, `auth`, `deviceHome`, `liveMap`, `healthDashboard`, `firmwareUpgrade`, `twoWayCall`, `settings`, `permissionFlow`, `bottomTabs`, or `prototypeReview`.
2. Read `references/mobile-design-rules.md` before making layout, device-frame, spacing, typography, state, or interaction decisions.
3. Read `references/app-component-contracts.md` before choosing navigation, bottom tabs, cards, map controls, forms, sheets, modals, toasts, or status chips.
4. Read `references/app-flow-recipes.md` for the matching flow type and prompt template.
5. For PRD-linked prototype work, screenshots, requirement annotations, or PRD handoff, read `references/app-prototype-screenshot-handoff.md` and `references/prototype-screenshot-quality.md`.
6. For review tasks or before delivery, read `references/review-checklist.md`.
7. Use `../../docs/prototypes/app-design/` only as the canonical implementation example. Do not copy business data, device names, user names, URLs, or one-off labels unless the user asks to preserve them.
8. For existing-page adjustments, first locate the existing prototype, screenshot, route, or source flow, then make incremental additions on that page instead of rebuilding a separate replacement flow.
9. Before sharing a local preview URL, verify the target route returns HTTP 200 and that SPA deep links do not return 404.

## Default Output Contract

For generation tasks, produce a runnable APP prototype or project-native mobile UI code and include:

- Screen list and navigation graph.
- Component mapping.
- Main interaction flow and fallback paths.
- Relevant states: loading, empty, error, disabled, validation, permission, offline, timeout, success, failure, and device-specific states.
- Acceptance notes or verification steps.
- When PRD handoff is in scope: APP entry path, applicable scope and preconditions, navigation changes, added/changed/deleted page content, input/config fields, list/detail fields when relevant, states, interactions, validation and abnormal rules, system permissions, device-capability dependencies, notification rules, screenshots, and unresolved source-page gaps.

For design review tasks, lead with concrete issues. Tie each issue to the affected screen, interaction, or component contract.

## Hard Rules

- Build the actual APP experience first: screen stack, navigation, device frame, bottom tabs, forms, map, cards, modals, sheets, feedback, and state branches.
- When changing an existing APP page, preserve the current route, page structure, and core interaction model; add or modify only the requirement-related content unless the user explicitly asks for a redesign.
- Treat user-provided screenshots as references for page structure, fields, interaction entry points, and visual consistency only. Do not change the requirement object, feature name, or business scope based on screenshot text alone.
- Before implementation, turn each supplied reference screenshot into a page-baseline checklist covering structure, entry points, fields, material states, and visual hierarchy; verify the implemented page against it before delivery.
- Keep requirement, permission, and implementation notes hidden behind blue `?` prototype annotations; do not present them as product-page copy.
- Default to mobile-first consumer APP UI. Use a phone canvas such as 375x812 or a responsive mobile max width unless the target device is specified.
- Respect safe areas, status bar/top navigation, bottom tab/action areas, keyboard overlap, and scrollable content.
- Prefer system font stacks and touch-friendly controls. Primary tap targets should be at least 44x44px.
- Use clear status feedback for device-dependent features: online/offline, battery, signal, GPS/LBS/Wi-Fi, firmware version, call status, timeout, and retry.
- Avoid Web admin layouts, desktop sidebars, dense data tables, and back-office filter/table shells.
- Avoid decorative mockups that hide the actual screen. The first viewport should show the working APP screen or flow entry.
- Use visual assets or realistic placeholders when the user needs to inspect the screen, but keep them replaceable.
- For prototype-only work explicitly requested as fast delivery, implement the confirmed screens and interactions directly; retain build and visual checks, but do not add development-process overhead that does not improve prototype review.
- Do not claim screenshot delivery until every planned capture passes the shared screenshot-quality gate. Preserve user-supplied or user-replaced screenshot assets unless the user asks to replace them.

## Resource Guide

- `references/mobile-design-rules.md`: visual, layout, touch, safe-area, copy, and state rules for APP prototypes.
- `references/app-component-contracts.md`: mobile component contracts for navigation, bottom tabs, cards, maps, forms, sheets, modals, status chips, and feedback.
- `references/app-flow-recipes.md`: concise routing guide for common APP flows and reusable prompt templates.
- `references/app-prototype-screenshot-handoff.md`: APP screenshot scope, annotation, page inventory, and unified PRD backfill contract.
- `references/prototype-screenshot-quality.md`: APP capture gate, full-page handling, inspection checklist, and PRD placement rules.
- `references/review-checklist.md`: delivery and review gate.
- `assets/prompts/`: copy-ready prompt templates for common APP prototypes.
- `../../docs/prototypes/app-design/`: canonical APP/H5 prototype source directory.
- `scripts/validate_app_html.py`: lightweight validation for single-file HTML APP prototypes.

## Validation

When delivering a single-file HTML APP prototype, run:

```bash
python3 scripts/validate_app_html.py path/to/prototype.html
```

For React/Vite or project-native output, run the project's existing build or tests when available, then use `references/review-checklist.md` for manual UI gate checks.
