# TAPD Story Publish

Use this reference when publishing a local Markdown PRD to TAPD story or updating an existing TAPD story.

## Publish workflow

1. Confirm the user explicitly authorizes external writes to TAPD.
2. Confirm workspace ID and whether to create a new story or update an existing story.
3. Run the pre-publish completeness gate below. If it fails, stop before any TAPD write.
4. Build a TAPD publish payload from the local PRD; do not modify the local PRD source.
5. Validate story title format.
6. Filter internal PRD management sections from the publish payload.
7. Upload local images and Mermaid-rendered diagrams; replace only the publish payload with TAPD image HTML.
8. Create or update the TAPD story.
9. Read the story back and verify title, filtered sections, images, and diagrams.

## Pre-publish completeness gate

Before `story add` or `story update`, verify all related prototype and PRD work is complete:

- Required screenshots have been captured or supplied by the user.
- Screenshots are stored under the PRD asset folder, for example `docs/prd/<version-folder>/assets/<PRD-ID>/`.
- The PRD `原型截图` section references every required screenshot with local relative links.
- The PRD's original requirement tables already contain the confirmed prototype changes; no separate prototype-field or handoff section exists.
- Web PRDs contain the applicable function path/permission, filter, list, form, detail, status, and interaction changes. APP PRDs contain the applicable entry/scope, navigation, page content, input/config, list/detail, state, interaction, validation, system-permission/device-dependency, and notification changes.
- Requirement tables contain only added, modified, or deleted items; unchanged fields are omitted.
- The `原型截图` section appears before `验收标准`.
- Every local Markdown image link in the publish payload resolves to an existing file.
- `validate_prd.py` has passed after the screenshot and field/rule backfill.

If any item is incomplete, do not sync to TAPD. Stop and report:

1. what is missing or failed;
2. the safest handling plan, such as asking the user to provide the screenshot, re-running screenshot capture, saving the supplied image into assets, or updating the PRD first;
3. the exact condition that must be satisfied before TAPD sync can continue.

Only continue with TAPD sync after the missing screenshot/backfill issue is fixed and validation passes. A local dry-run/preview is allowed for diagnosis, but external TAPD writes are not allowed until this gate passes.

## Story title format

TAPD story title must start with one of:

- `【APP】`
- `【SaaS】`
- `【SaaS+APP】`

Do not include version number or version-info fields in the title.

Correct examples:

```text
【APP】P0001 APP 设备分享方式优化
【SaaS】P0003 客户分润提现与付款流程优化
【SaaS+APP】P0002 宠物定位器二维码铭牌功能
```

Wrong examples:

```text
V2.13.0 分润优化-P0003 客户分润提现与付款流程优化
【SaaS】V2.13.0 P0003 客户分润提现与付款流程优化
```

Put version ownership in TAPD iteration, label, linked version field, or publish note, not in the title.

## Publish payload filtering

Remove these local PRD management parts from the TAPD payload:

- `0. 基本信息`
- `1. 基本信息`
- `变更记录`
- `9. 变更记录`
- `【本次修改｜...】`
- `建议补充模块`
- `下一步建议`
- `本次变更清单`
- `Addendum / 来源与关联文档`

Filtering only affects the TAPD payload. Never remove these sections from the local PRD unless the user explicitly requests that edit.

## Image handling

- Keep local PRD image links as local relative paths.
- Upload images only while building the TAPD payload.
- Replace Markdown image references in the payload with TAPD returned `html_code`.
- Do not write TAPD image links back to the local PRD.
- Upload both prototype screenshots and Mermaid-rendered diagrams.

## Mermaid diagrams

- Keep Mermaid source in the local PRD for maintainability.
- Render Mermaid code blocks to PNG before publishing to TAPD.
- Prefer official `mermaid-cli` / `mmdc` when available.
- TAPD story body must not contain Mermaid code blocks.
- Read back the story and verify diagrams are `<img>` elements.

## Recommended verification

Before writing:

- Generate a dry-run HTML preview when a publish script is available.
- Check filtered terms are absent.
- Check Mermaid source is absent.
- Count expected `<img>` tags.

After writing:

|PRD|Story ID|Title|Image count|Filtered terms|Mermaid|
|---|---|---|---:|---|---|
|P0003|xxx|【SaaS】P0003 xxx|9|none|rendered as image|

## Version update note

When updating an existing story and the user requests a change summary, add a TAPD-only `版本更新说明` block at the top of the publish payload. Do not write that block back to the local PRD.
