# Changelog

## Unreleased

- Updated `kv-write-prd`, `kv-app-design`, and `kv-web-design` with grouped confirmation, readable functional-point structure, evidence-conflict handling, screenshot placement, preview-route verification, and fast-prototype boundaries.
- Added APP and Web screenshot-quality references covering capture matrices, viewport/canvas gates, full-page handling, dialog inspection, visual verification, and PRD handoff completion rules.
- Updated Delta PRD guidance and standard/lite templates so verified screenshots sit with their matching functional point instead of a mandatory standalone screenshot chapter.
- Updated `kv-write-prd` with reusable PRD writing rules: functional-point structure, scoped functional paths, selective Mermaid usage with legends, rule deduplication, synchronization specifications, minimal analytics, and acceptance coverage.
- Updated `kv-write-prd` standard and lite templates, Delta PRD guidance, and quality gates; synchronized the confirmed changes to ProductAI, WorkBuddy, and Codex mirrors.
- Migrated prior ProductAI skill update history into `docs/update-history.md`.
- Initial split of ProductAI `kv-*` skills into the standalone `kv-productai-skills` repository.
- Added repository-level safety audit, validation, mirror comparison, and sync workflow scripts.

## 2026-07-17 - Standalone Repository Bootstrap

- Created the local `kv-productai-skills` repository as the upstream source for ProductAI `kv-*` skills.
- Imported 9 skills: `kv-app-design`, `kv-daily-wiki-archive`, `kv-device-analysis`, `kv-llm-wiki`, `kv-pm-work`, `kv-release-notes`, `kv-translate-doc`, `kv-web-design`, and `kv-write-prd`.
- Added repository-level docs for Codex installation, WorkBuddy installation, contribution flow, update flow, and publication checks.
- Added maintenance scripts:
  - `audit_public_safety.py`
  - `validate_all_skills.py`
  - `compare_mirrors.py`
  - `sync_to_productai.py`
  - `sync_to_workbuddy.py`
  - `sync_to_codex.py`
- Verified ProductAI `skills/` is aligned with this repository.
- Detected WorkBuddy and Codex mirrors still need explicit sync after confirmation.

## 2026-07-14 - Split Planning

- Confirmed the split direction: `kv-productai-skills` becomes the upstream source, while ProductAI `skills/`, ProductAI `.workbuddy/skills/`, and `~/.codex/skills/` remain mirrors.
- Confirmed all `kv-*` skills should be included in the internal-open-source scope after safety review.
- Confirmed ProductAI runtime paths should remain unchanged in the first phase.
- Added the rule that ProductAI field optimizations must backflow into the standalone skills repository.

## 2026-07-13 - WorkBuddy Skill Sync Batch

- Updated `kv-pm-work` in the WorkBuddy project mirror:
  - `SKILL.md`
  - `agents/openai.yaml`
  - `scripts/generate_dashboard.py`
  - `scripts/find_similar_records.py`
- Updated `kv-write-prd` in the WorkBuddy project mirror:
  - `SKILL.md`
  - `references/delta-prd.md`
  - `references/tapd-publish.md`
- Added `kv-daily-wiki-archive` to the WorkBuddy project mirror with `SKILL.md`, `agents/openai.yaml`, and references.
- Confirmed the remaining skills had no material WorkBuddy mirror differences at that time.

## 2026-07-10 - Product Work Skill Workbench Update

- Updated `kv-pm-work` with the local editable workbench workflow.
- Added the explicit refresh boundary: record writes do not automatically refresh the dashboard; dashboard refresh is a separate user action.
- Added / updated:
  - `scripts/workbench_server.py`
  - `scripts/product_work_common.py`
  - `scripts/generate_dashboard.py`
  - `references/schema.md`
  - `agents/openai.yaml`
  - `SKILL.md`
- Added schema support for customer attention fields, manual metrics fields, `versions.prd_path`, `daily_reports`, and `daily_report_actions`.
- Verified ProductAI source and WorkBuddy mirror were aligned after the update.

## 2026-07-09 - WorkBuddy Project Skill Installation

- Installed 8 ProductAI `kv-*` skills into the project-level WorkBuddy mirror:
  - `kv-app-design`
  - `kv-device-analysis`
  - `kv-llm-wiki`
  - `kv-pm-work`
  - `kv-release-notes`
  - `kv-translate-doc`
  - `kv-web-design`
  - `kv-write-prd`
- Completed initial WorkBuddy safety review and script validation.
- Removed duplicate older user-level WorkBuddy skills from active use, keeping backups outside the repository.

## 2026-06-24 - Release Notes Skill

- Created the JimiLife release notes workflow that drafts version notes from Wiki/TAPD evidence.
- Established the Wiki-first, TAPD-completeness-check, and Wiki-backfill pattern before drafting release notes.
- Added release note formatting assets and data-source workflow references.

## 2026-06-22 - Wiki And PRD Skill Foundations

- Created the JimiLife LLM Wiki workflow for local Markdown knowledge storage, TAPD import, search, readback, indexing, and validation.
- Integrated Wiki retrieval into the PRD-writing workflow so historical requirements are checked before external research.
- Updated `kv-write-prd` foundations:
  - one function or one tightly cohesive capability per PRD
  - confirmation-gated PRD creation
  - color-coded Mermaid flowchart rules
  - standalone competitor analysis artifacts
  - validator checks for required PRD structure
