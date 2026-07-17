# Update History

This file migrates historical ProductAI skill update notes into the standalone `kv-productai-skills` repository.

It is intentionally scoped to skill changes, skill installation, mirror sync, and reusable workflow improvements. Product status updates, customer issue records, and ordinary Product Work records stay in ProductAI and are not copied here.

## 2026-07-17

Standalone repository bootstrap:

- Prepared local repository `kv-productai-skills`.
- Imported 9 `kv-*` skills from ProductAI `skills/`.
- Added repository-level docs and maintenance scripts.
- Ran validation and safety checks:
  - `python3 scripts/validate_all_skills.py`: passed, 9 skills.
  - `python3 scripts/audit_public_safety.py`: no obvious publication safety findings.
  - manual credential keyword pass: no real credentials found.
- Confirmed ProductAI `skills/` is aligned with this repository.
- Found WorkBuddy and Codex mirrors still need explicit sync after user confirmation.

## 2026-07-14

Repository split planning:

- Agreed repository name: `kv-productai-skills`.
- Agreed scope: all ProductAI `kv-*` skills, with sensitive-data review before team sharing.
- Agreed first phase: preserve ProductAI runtime paths and treat ProductAI `skills/` as a mirror.
- Defined mirrors:
  - ProductAI `skills/`
  - ProductAI `.workbuddy/skills/`
  - `~/.codex/skills/`
- Defined source-of-truth direction: update this repository first, then sync mirrors.
- Defined backflow rule: if ProductAI field work changes a skill first, move that change back into this repository before treating it as durable.

Product Work skill evolution around this date:

- Reinforced `workbench.html` / `workbench_server.py` as the canonical Product Work editable UI.
- Kept static Product Work pages as generated or compatibility views.
- Added planned-version filtering patterns for issue and request records.

## 2026-07-13

WorkBuddy mirror sync batch:

- `kv-pm-work`:
  - synced `SKILL.md`, `agents/openai.yaml`, and `scripts/generate_dashboard.py`.
  - added `scripts/find_similar_records.py`.
  - schema migration was not required for this batch.
- `kv-write-prd`:
  - synced `SKILL.md`.
  - added / updated `references/delta-prd.md` and `references/tapd-publish.md`.
- `kv-daily-wiki-archive`:
  - installed into the WorkBuddy project mirror.
  - included `SKILL.md`, `agents/openai.yaml`, and reference files.
- Remaining skills had no material WorkBuddy sync differences at that time.

Operational lesson from `kv-llm-wiki` work:

- Long TAPD/Wiki sync jobs should run in visible foreground slices rather than unobserved background jobs.
- Rebuild index and validate after each large Wiki backfill batch.

## 2026-07-10

`kv-pm-work` workbench and refresh-boundary update:

- Added the local editable workbench service:
  - `scripts/workbench_server.py`
  - default local service port documented as 8765 in ProductAI usage.
- Updated Product Work schema guidance:
  - customer type
  - customer attention status
  - APP release status
  - manual device/user metrics
  - `versions.prd_path`
  - `daily_reports`
  - `daily_report_actions`
- Updated dashboard generation to include the workbench and tool entries.
- Added incremental schema migration helpers in `product_work_common.py`.
- Clarified refresh rules:
  - record writes persist to SQLite only.
  - report/review generation does not refresh the dashboard by implication.
  - dashboard refresh happens only when explicitly requested.
- Verified source and WorkBuddy mirror alignment after the update.

## 2026-07-09

Initial WorkBuddy project installation:

- Installed 8 ProductAI skills into ProductAI `.workbuddy/skills/`:
  - `kv-app-design`
  - `kv-device-analysis`
  - `kv-llm-wiki`
  - `kv-pm-work`
  - `kv-release-notes`
  - `kv-translate-doc`
  - `kv-web-design`
  - `kv-write-prd`
- Completed safety review and script execution validation for the installed project-level skills.
- Removed older duplicate user-level WorkBuddy skills from active use.

Related PRD workflow note:

- Product Work records already showed an active need to optimize the PRD skill around V2.13.0 platform revenue-sharing PRD simplification.

## 2026-06-24

`kv-release-notes` foundation:

- Created the JimiLife release notes workflow.
- Established Wiki-first drafting:
  - search local Wiki by version.
  - check TAPD completeness before drafting.
  - backfill stale or missing Wiki pages before generating final notes.
- Added release-note format assets and data-source workflow references.
- Added the rule that APP version information must match the current release, not stale sample text.

## 2026-06-22

`kv-llm-wiki` foundation:

- Created the local Markdown Wiki workflow for durable ProductAI/JimiLife knowledge.
- Added TAPD-backed import and backfill support.
- Added search/read/index/validate scripts.
- Established the local Wiki as a reusable knowledge layer for future agents and PRD work.
- Added activity-tier ideas such as hot/warm/cold knowledge management.

`kv-write-prd` foundation:

- Added one-function-per-PRD workflow constraints.
- Added confirmation-gated PRD generation.
- Added required `所属功能` metadata and validator checks.
- Added color-coded Mermaid flowchart requirements for existing, modified, and added logic.
- Kept competitor analysis as a standalone artifact rather than embedding competitor matrices in PRD bodies.
- Verified workspace and installed skill parity during the original maintenance run.

## Migration Notes

- This history is a curated migration, not a complete ProductAI work log.
- Product records, customer records, issue status updates, and TAPD story IDs are intentionally omitted unless they directly explain skill behavior.
- Future changes should update `CHANGELOG.md`; add detail here only when the context helps teammates understand why a skill workflow exists.
