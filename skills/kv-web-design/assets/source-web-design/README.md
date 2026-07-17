# Admin HTML Prototype AI Pack

This folder is a platform-neutral AI context pack for enterprise admin UI prototypes.

## Files

- `AI_INSTRUCTIONS.md` - the short instruction file to give an AI assistant first.
- `DESIGN.md` - design tokens, layout rules, page recipes, states, and quality gates.
- `COMPONENTS.md` - reusable component contracts and page assembly patterns.

## How To Use

Give the whole folder to the other person. They should add all three files to their AI assistant's project knowledge, rules, memory, or custom agent context.

Recommended order:

1. Add `AI_INSTRUCTIONS.md`.
2. Add `DESIGN.md`.
3. Add `COMPONENTS.md`.

Then prompt the assistant:

```text
Use the Admin HTML Prototype AI Pack in this project.
Follow AI_INSTRUCTIONS.md, DESIGN.md, and COMPONENTS.md when generating or reviewing admin UI.
```

## Platform Notes

- Cursor: put the files in the project docs/rules area, or attach them as context when asking for UI work.
- WorkBuddy/OpenClaw/other IDE agents: add the files to project knowledge or the custom agent prompt.
- Codex: the original skill version can live under `~/.codex/skills/admin-html-prototype`, but this pack also works as normal project context.

## Export Rule

Do not split these files apart when sharing. `AI_INSTRUCTIONS.md` tells the assistant how to use the pack, while `DESIGN.md` and `COMPONENTS.md` provide the actual rules.
