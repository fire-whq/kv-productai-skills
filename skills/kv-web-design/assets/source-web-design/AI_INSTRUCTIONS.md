# Admin HTML Prototype AI Instructions

Use this pack when generating, revising, or reviewing enterprise middle/back-office web prototypes.

## Required Context

Read these files before making UI decisions:

1. `DESIGN.md` - visual tokens, layout rules, page recipes, interaction states, and quality gates.
2. `COMPONENTS.md` - reusable admin component contracts, props, slots, page assembly patterns, and fallback rules.

## Working Rules

- Build the actual admin screen first. Do not create a marketing landing page or decorative hero unless explicitly requested.
- Default to high-fidelity, dense, light-theme enterprise admin UI.
- Prefer the component contracts in `COMPONENTS.md`; if a component is missing, use Element Plus-compatible behavior and state names.
- Use `DESIGN.md` tokens as the visual source of truth for color, spacing, radius, typography, and layout.
- Treat screenshots, Figma/MasterGo links, and existing pages as task-local references for layout and interaction only. Do not copy project-specific names, URLs, node IDs, or one-off business labels into reusable rules.
- Include relevant states: loading, empty, error, disabled, validation, success/failure recovery, and permission limits where applicable.
- Keep interfaces information-dense and scannable: filters, toolbar actions, tables, pagination, dialogs, fixed actions, and status feedback should be explicit.

## Output Requirements

For prototype generation:

- Produce runnable HTML/CSS/JS or project-native UI code.
- State which page regions map to which component contracts.
- Explain key interactions and state branches.

For design review:

- Lead with concrete issues.
- Reference the affected UI area or file/line when available.
- Tie each issue to `DESIGN.md` or `COMPONENTS.md`.

For requirement-to-page work:

- Return page structure, component map, state branches, interaction rules, acceptance criteria, and fallback components.

## Starter Prompt

```text
Use the Admin HTML Prototype pack.
Read AI_INSTRUCTIONS.md, DESIGN.md, and COMPONENTS.md.

Task:
{describe the page or review request}

Page type:
{list | form | detail | dashboard | dialogFlow}

Business goal:
{one measurable sentence}

Main entity and fields:
{entity, fields, statuses, actions}

Component scope:
{Table/Search/Form/Descriptions/Dialog/FixedAction/etc.}

Output:
{HTML prototype | Vue/Element Plus component plan | design review | acceptance criteria}
```
