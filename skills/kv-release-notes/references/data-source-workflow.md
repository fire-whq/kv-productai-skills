# Data Source Workflow

## Inputs

Required:

- Version number, normalized to `V<major>.<minor>.<patch>`.
- Product name or enough evidence to infer the product from Wiki/TAPD.

Optional:

- Output path.
- Release date.
- SaaS, APP, Web, device firmware, platform, or other product surface status.
- APP build numbers and download links.
- TAPD workspace id if `TAPD_WORKSPACE_IDS` is not available.
- Target customer, customer type, sales scenario, region, device category, or channel audience.

## Product Context

Identify the product before drafting. Prefer explicit user input such as "JimiLife V2.9.6" or "Beloved V1.2.0". If absent, infer from:

- TAPD iteration title/name;
- version page title and aliases;
- requirement tags, product fields, or linked Wiki pages;
- APP/download links, device category, customer/project markers, or source documents.

Use the inferred product in the document title and status labels. If the product remains unclear, use `<product>` or `TBD` rather than hardcoding JimiLife.

For this ProductAI repo, the current local Wiki tooling lives in `skills/kv-llm-wiki/`. Use it as the default implementation when it contains the target product's Wiki/TAPD data. For another product with a different Wiki workflow, use that product's equivalent Wiki skill or scripts and keep the same Wiki-first, TAPD-completeness-check process.

## Target Customer Context

Before drafting, identify the intended reader and customer context. Prefer explicit user input. If user input is absent, infer only from evidence in Wiki/TAPD:

- product or APP line, for example JimiLife, LocPulse, Beloved, SaaS/PaaS, or another product named by the user;
- region or node: domestic, overseas, China node, overseas node;
- device category: pet tracker, asset tracker, tag, IPC, ring, bracelet, vehicle device, platform-only feature;
- customer or project marker in requirement title, labels, documents, comments, or original TAPD fields;
- whether the change is for sales enablement, customer delivery, internal operations, or hidden testing.

Do not invent customer names, regions, device compatibility, or commercial commitments. When the target is unclear, keep wording broad and note the applicable product surface in the item text. Do not add a separate `目标客户/读者` field to the release note.

## Wiki First

Search version pages first:

```bash
python3 skills/kv-llm-wiki/scripts/search_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --query "V2.8.3" \
  --type version \
  --limit 8 \
  --json
```

Read the best candidate:

```bash
python3 skills/kv-llm-wiki/scripts/read_wiki.py \
  --wiki-root ./docs/llm-wiki \
  --id tapd-iteration-<id>
```

Then read all linked `related_ids` and inline `[[wiki-id]]` requirement references. Use the full requirement/PRD body, comments, documents, screenshots, and original TAPD fields preserved by the Wiki importer.

## TAPD Completeness Check

When the version page contains a TAPD iteration id, run:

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

Interpret output:

- `noop` for the version and all related stories: Wiki is complete enough to draft.
- `create` or `update`: refresh Wiki with the same command without `--dry-run`, then validate.
- suspiciously low `stories=0`: the iteration id is wrong, the version is a container without linked stories, or TAPD access/filtering failed. Stop and resolve before drafting.

After a real import:

```bash
python3 skills/kv-llm-wiki/scripts/validate_wiki.py --wiki-root ./docs/llm-wiki
```

If Python cache writes fail in this environment, rerun with:

```bash
PYTHONPYCACHEPREFIX=/tmp/productai-pycache python3 skills/kv-llm-wiki/scripts/validate_wiki.py --wiki-root ./docs/llm-wiki
```

## Production Defects And Defect-To-Requirement Items

Always supplement the release note with bug-fix evidence after the version requirements are known.

### Query TAPD production-stage defects

Use the same TAPD workspace and iteration id as the version:

```bash
tapd-cli bug list \
  workspaceid=<workspace_id> \
  iteration_id=<tapd_iteration_id> \
  limit=200 \
  page=1 \
  order=modified desc
```

Paginate until a page returns fewer than 200 records. Do not restrict `fields` on the first pass; custom fields may contain the human-facing "缺陷发现阶段" value.

Keep a defect when its discovery phase/found phase is `生产`. The field name may vary by TAPD workspace or CLI output. Inspect the raw record and accept values from fields whose key or label clearly means one of:

- `缺陷发现阶段`
- `发现阶段`
- `discovery_phase`
- `found_phase`
- `detect_phase`
- `discovered_phase`
- a `custom_field_*` value whose displayed value is `生产`

If the phase field is missing from all returned records, keep the defect-query result in the internal validation notes and mark the bug rows as blocked for phase verification rather than guessing.

Exclude rejected defects or defect-to-requirement stories from the release note. Treat TAPD states such as `rejected`, `已驳回`, `duplicated`, or `intentional design` as not customer-facing fixes unless the user explicitly asks to include them.

For each kept defect, capture:

- TAPD bug id;
- title;
- status or `v_status`;
- severity and priority when present;
- resolution when present;
- owner/current owner;
- source URL if available;
- the exact field/value proving `缺陷发现阶段=生产`.

Keep requirement IDs, story IDs, bug IDs, and wiki IDs for internal traceability only. Do not show them in feature requirement headings or bug-fix table rows in the generated Markdown.

### Detect defect-to-requirement items

Treat a version requirement as `BUG&问题修复` when either condition is true:

- TAPD story raw field `bug_id` is non-empty and not `0` or `null`;
- the title contains `Bug转需求` or `缺陷转需求`.

For defect-to-requirement rows, include both the requirement story id and the source `bug_id` when available. If the linked source defect is also returned by the production-defect query, merge them into one bug-fix row instead of duplicating.

### Output placement

Production-stage defects and defect-to-requirement items belong in the `BUG&问题修复` section, even when their TAPD work item is stored as a requirement page in Wiki. Do not place them under APP/SaaS feature requirements unless the same work item also contains a clearly independent feature launch.

The generated bug-fix table must use only `序号 | 问题 | 状态`. Do not include source IDs in the table. Keep TAPD bug IDs and story IDs internally for traceability and mention them only in the agent's final chat summary if useful.

## Missing Version In Wiki

If Wiki search does not find the version:

1. Query TAPD iterations by created date and title/name until the requested version is found. Prefer `created desc` when searching recent versions.
2. Import only the matched iteration and its stories into Wiki:

```bash
python3 skills/kv-llm-wiki/scripts/import_tapd.py \
  --workspace-id "$TAPD_WORKSPACE_IDS" \
  --wiki-root ./docs/llm-wiki \
  --entity all \
  --iteration-id "<tapd_iteration_id>" \
  --include-comments \
  --include-documents \
  --download-inline-images
```

3. Validate Wiki.
4. Generate the release notes from the newly written Wiki pages.

Do not generate final release notes directly from transient TAPD JSON unless Wiki import or validation is blocked. If blocked, produce a clearly marked draft and list the blocker.

## Internal Validation Checks

Before finalizing, verify internally:

- version number and normalized version;
- product name and evidence used for it;
- target customer/reader context and evidence used for it;
- TAPD workspace id and iteration id;
- version `wiki_id`;
- requirement `wiki_id` and TAPD story id for each release-note item;
- production-stage TAPD bug ids, exact discovery-phase field/value, and defect-to-requirement `bug_id` values;
- dry-run or import result, including story and iteration counts;
- `validate_wiki.py` result.

Do not append this checklist to the generated Markdown document.
