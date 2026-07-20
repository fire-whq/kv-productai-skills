---
name: kv-release-notes
description: Generate product version update notes from a version number after checking the local LLM Wiki/knowledge base and TAPD. Use when the user asks for 版本更新说明, release notes, update notes, 上线说明, or a product APP/SaaS version summary based on a TAPD iteration such as V2.8.3. The skill queries Wiki first, validates completeness against TAPD, imports missing version requirements through the available Wiki workflow, supplements TAPD production-stage defects and defect-to-requirement items as BUG&问题修复, then writes a sales/customer-friendly Markdown update document with a brief summary, simple language, low jargon, and customer value. Supports JimiLife and other products.
---

# Release Notes

Generate a Markdown version update document for a product release. Treat TAPD as the process fact source and `docs/llm-wiki` as the local product knowledge layer when available.

## Core Workflow

1. Normalize the requested version number, for example `2.8.3` -> `V2.8.3`.
2. Identify the product name from the user request, version page, TAPD iteration title, or Wiki evidence. If the product is omitted, infer it from evidence and mark uncertain values as `TBD`.
3. Complete the APP release-information gate before drafting a JimiLife release note. Require the user to provide:
   - JimiLife Android and iOS latest version numbers;
   - LocPulse Android and iOS latest version numbers;
   - App-store availability, listed separately for JimiLife and LocPulse, including any stores under review or intentionally not listed.
   Do not infer these values from the release iteration, reuse old values, or fill them with `TBD`. If any required item is missing, ask the user to provide it before generating the final note. If the user explicitly confirms that this version has no APP release, record `APP 信息门禁：跳过（本版本无 APP 发布）` internally and omit the `APP 版本信息` and app-store availability blocks from the final note.
4. Use the available product Wiki workflow. In this ProductAI repo, use `skills/kv-llm-wiki/` as the default local Wiki implementation; read that skill if the local Wiki contract is unfamiliar.
5. Search Wiki for the version page and related requirements before touching TAPD:

```bash
python3 skills/kv-llm-wiki/scripts/search_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --query "V2.8.3" \
  --type version \
  --limit 8
```

6. Read the version page and its `related_ids`; then read each related requirement page.
7. Validate Wiki completeness against TAPD before generating. If the version exists in Wiki, run a TAPD dry run for the TAPD iteration id found in the version page:

```bash
python3 skills/kv-llm-wiki/scripts/import_tapd.py \
  --workspace-id "$TAPD_WORKSPACE_IDS" \
  --wiki-root ./docs/llm-wiki \
  --entity all \
  --iteration-id "<tapd_iteration_id>" \
  --include-comments \
  --include-documents \
  --download-inline-images \
  --dry-run
```

8. If the dry run reports missing or changed pages, rerun the same command without `--dry-run` to refresh Wiki, then run `validate_wiki.py`.
9. If the version does not exist in Wiki, find it in TAPD, import that iteration and its stories into Wiki, validate Wiki, then generate from the Wiki pages rather than from TAPD output alone. See [references/data-source-workflow.md](references/data-source-workflow.md).
10. Query TAPD defects for the same version and collect defects whose discovery phase is `生产`; also detect defect-to-requirement items from linked requirements. Put both in `BUG&问题修复`. See [references/data-source-workflow.md](references/data-source-workflow.md).
11. Identify any customer or reader context internally from user input, Wiki, TAPD titles/tags, product line, region, device type, and customer-specific notes. Use it to tune wording, but do not add a `目标客户/读者` field to the final document.
12. Draft the release note using [assets/version-update-template.md](assets/version-update-template.md) and the formatting rules in [references/release-note-format.md](references/release-note-format.md). Include `简要说明`; do not include a `证据与校验记录` section. For JimiLife releases with APP information, include the confirmed JimiLife and LocPulse version/download block and app-store availability details from the format guide.
13. Save the generated Markdown into the path the user requested. If no path is given, use `docs/release-notes/<product> <version> 版本更新说明.md`.

## Quality Gates

- Do not generate final notes from a stale or partial Wiki snapshot.
- Do not hardcode JimiLife-specific headings or APP names unless the evidence says the release is for JimiLife.
- Preserve requirement/story IDs internally when the item maps directly to TAPD, but do not display IDs in generated feature headings. Preserve firmware/version limits, hidden-entry conditions, rollout caveats, and known unavailable features.
- Preserve TAPD defect IDs, source defect-to-requirement IDs, and the production discovery-phase evidence used for bug-fix rows.
- Group items by product surface, for example APP 功能需求, SaaS 功能需求, Web/平台功能, BUG&问题修复. Add, rename, or remove groups only when the evidence supports it.
- Do not generate an `内部功能` section, including empty "not found" text. Omit sections that have no customer-facing release content and number the remaining sections consecutively.
- Write for sales, customer success, and customers rather than R&D. Use simple, easy-to-understand Chinese; avoid professional jargon and internal implementation terms.
- Translate technical requirements into customer-visible change, customer value, applicable device/customer/region, and important usage limits. Explain unavoidable terms in plain language, for example `设备无线升级（OTA）`.
- For JimiLife releases, enforce the APP release-information gate before final generation. Include the `APP 版本信息` and `应用商店上架状态` blocks only with user-confirmed values. State availability by APP; do not combine JimiLife and LocPulse channels into one list. When the user confirms there is no APP release, omit both blocks.
- Do not embed flowcharts, prototype images, or Wiki inline images in the generated document. Keep only a short `UI 截图：待补充` placeholder title for manual screenshot insertion when a feature needs UI evidence.
- For `BUG&问题修复`, use only `序号 | 问题 | 状态`; map TAPD `closed` / `已关闭` to `已修复`, and omit rejected/已驳回 defects or requirements.
- Keep validation and source evidence for the agent's own confidence, but do not output a `证据与校验记录` section or evidence checklist in the Markdown document.
- Do not print or commit `TAPD_TOKEN`. Do not update TAPD status, owners, priorities, or comments unless the user explicitly asks.

## Resource Guide

- Read [references/data-source-workflow.md](references/data-source-workflow.md) when resolving Wiki/TAPD lookup, completeness checks, or missing-version imports.
- Read [references/release-note-format.md](references/release-note-format.md) when drafting or revising the Markdown output.
- Use [assets/version-update-template.md](assets/version-update-template.md) as the starting structure for the generated document.
