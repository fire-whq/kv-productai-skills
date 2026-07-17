#!/usr/bin/env python3
"""Import TAPD stories and iterations into the local Markdown LLM Wiki."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

from rebuild_index import build_catalog
from wiki_common import (
    activity_score,
    checksum,
    ensure_structure,
    extract_records,
    find_page_by_id,
    format_related_links,
    html_to_markdown,
    now_iso,
    page_path,
    redact_sensitive,
    render_page,
    resolve_page_path,
    split_tags,
    tier_for_score,
)


def load_json(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_cli_json(cli: str, args: list[str]) -> Any:
    env = os.environ.copy()
    env["TAPD_CLI_LOG"] = "silent"
    result = subprocess.run([cli, *args], capture_output=True, text=True, env=env, check=False)
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or f"exit code {result.returncode}"
        raise SystemExit(f"TAPD CLI failed: {' '.join(args[:3])}: {message}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"TAPD CLI returned non-JSON output for {' '.join(args[:3])}: {exc}") from exc


def run_cli(cli: str, entity: str, workspace_id: str, page_size: int, max_pages: int, filters: list[str]) -> list[Any]:
    payloads: list[Any] = []
    for page in range(1, max_pages + 1):
        args = [
            entity, "list", f"workspaceid={workspace_id}",
            f"limit={page_size}", f"page={page}", "all-fields=1",
        ]
        if entity == "story":
            args.append("with_v_status=1")
        args.extend(filters)
        payload = run_cli_json(cli, args)
        payloads.append(payload)
        wrappers = ("Story", "story") if entity == "story" else ("Iteration", "iteration")
        count = len(extract_records(payload, wrappers))
        if count < page_size:
            break
        if page == max_pages:
            raise SystemExit(
                f"TAPD CLI reached --max-pages={max_pages} with a full final page for {entity}; "
                "increase --max-pages to avoid an incomplete import"
            )
    return payloads


def fetch_story_comments(
    cli: str,
    workspace_id: str,
    story_id: str,
    page_size: int,
    max_pages: int,
) -> tuple[list[dict[str, Any]], list[Any]]:
    records: list[dict[str, Any]] = []
    payloads: list[Any] = []
    for page in range(1, max_pages + 1):
        payload = run_cli_json(
            cli,
            [
                "comment", "list", f"workspaceid={workspace_id}",
                "entry_type=stories", f"entry_id={story_id}",
                f"limit={page_size}", f"page={page}", "order=created asc", "--full",
            ],
        )
        payloads.append(payload)
        page_records = extract_records(payload, ("Comment", "comment"))
        verified = [
            record for record in page_records
            if str(record.get("entry_id") or "") == story_id
            and str(record.get("entry_type") or "") in {"stories", "story"}
        ]
        records.extend(verified)
        if len(page_records) < page_size:
            break
        if page == max_pages:
            raise SystemExit(
                f"Comments for story {story_id} reached --max-comment-pages={max_pages}; "
                "increase the limit to avoid an incomplete import"
            )
    return records, payloads


def fetch_story_attachments(
    cli: str,
    workspace_id: str,
    story_id: str,
    page_size: int,
    max_pages: int,
) -> tuple[list[dict[str, Any]], list[Any]]:
    records: list[dict[str, Any]] = []
    payloads: list[Any] = []
    for page in range(1, max_pages + 1):
        payload = run_cli_json(
            cli,
            [
                "attachment", "by-entity", f"workspaceid={workspace_id}",
                f"entry-id={story_id}", f"limit={page_size}", f"page={page}",
            ],
        )
        payloads.append(payload)
        page_records = extract_records(payload, ("Attachment", "attachment"))
        records.extend(page_records)
        if len(page_records) < page_size:
            break
        if page == max_pages:
            raise SystemExit(
                f"Attachments for story {story_id} reached --max-document-pages={max_pages}; "
                "increase the limit to avoid an incomplete import"
            )
    return records, payloads


def safe_asset_name(value: str, fallback: str) -> str:
    name = str(redact_sensitive(Path(value).name.strip())) or fallback
    name = re.sub(r"[^A-Za-z0-9._\-\u4e00-\u9fff]+", "-", name).strip(".-")
    return name[:180] or fallback


def download_url(url: str, target: Path, max_bytes: int) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "kv-llm-wiki/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise ValueError(f"asset exceeds size limit: {length} bytes")
        data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError(f"asset exceeds size limit: >{max_bytes} bytes")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def localize_inline_images(
    cli: str,
    root: Path,
    workspace_id: str,
    story_id: str,
    description_html: str,
    max_asset_bytes: int,
    dry_run: bool,
) -> tuple[str, list[dict[str, Any]]]:
    image_paths = list(dict.fromkeys(re.findall(r"""<img[^>]+src=["']([^"']+)["']""", description_html, re.I)))
    localized = description_html
    assets: list[dict[str, Any]] = []
    for index, image_path in enumerate(image_paths, 1):
        if not image_path.startswith("/tfl/"):
            continue
        payload = run_cli_json(
            cli,
            ["attachment", "get-image", f"workspaceid={workspace_id}", f"image-path={image_path}"],
        )
        records = extract_records(payload, ("Attachment", "attachment"))
        record = records[0] if records else {}
        download_link = str(record.get("download_url") or "")
        filename = safe_asset_name(
            str(record.get("filename") or Path(image_path).name),
            f"inline-image-{index}.bin",
        )
        relative = Path("assets") / "tapd" / story_id / "inline" / filename
        local_target = root / relative
        item = {
            "source_path": image_path,
            "filename": filename,
            "local_path": str(relative),
            "downloaded": False,
        }
        if download_link and not dry_run:
            download_url(download_link, local_target, max_asset_bytes)
            item["downloaded"] = True
        localized = localized.replace(image_path, f"../../{relative.as_posix()}")
        assets.append(item)
    return localized, assets


def download_story_attachments(
    cli: str,
    root: Path,
    workspace_id: str,
    story_id: str,
    attachments: list[dict[str, Any]],
    max_asset_bytes: int,
    dry_run: bool,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    used_names: set[str] = set()
    for index, attachment in enumerate(attachments, 1):
        attachment_id = str(attachment.get("id") or "")
        filename = safe_asset_name(
            str(attachment.get("filename") or attachment.get("name") or ""),
            f"attachment-{attachment_id or index}.bin",
        )
        if filename in used_names:
            stem, suffix = Path(filename).stem, Path(filename).suffix
            filename = f"{stem}-{attachment_id or index}{suffix}"
        used_names.add(filename)
        relative = Path("assets") / "tapd" / story_id / "attachments" / filename
        item = {**attachment, "local_path": str(relative), "downloaded": False}
        if attachment_id:
            payload = run_cli_json(
                cli,
                ["attachment", "download", f"workspaceid={workspace_id}", f"id={attachment_id}"],
            )
            records = extract_records(payload, ("Attachment", "attachment"))
            download_record = records[0] if records else {}
            download_link = str(download_record.get("download_url") or "")
            if download_link and not dry_run:
                download_url(download_link, root / relative, max_asset_bytes)
                item["downloaded"] = True
        results.append(item)
    return results


def flatten_payloads(payloads: list[Any], wrappers: tuple[str, ...]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for payload in payloads:
        records.extend(extract_records(payload, wrappers))
    return records


def select_recent_iterations(cli: str, workspace_id: str, count: int) -> list[dict[str, Any]]:
    payload = run_cli_json(
        cli,
        [
            "iteration", "list", f"workspaceid={workspace_id}",
            "order=created desc", f"limit={count}", "page=1", "all-fields=1",
        ],
    )
    records = extract_records(payload, ("Iteration", "iteration"))
    if len(records) < count:
        raise SystemExit(f"Only {len(records)} iterations were returned, fewer than requested {count}")
    return records[:count]


def tapd_url(site_url: str, workspace_id: str, entity: str, source_id: str) -> str:
    base = site_url.rstrip("/")
    if not base:
        return ""
    if entity == "story":
        return f"{base}/tapd_fe/{workspace_id}/story/detail/{source_id}"
    return f"{base}/{workspace_id}/prong/iterations/view/{source_id}"


def requirement_asset_link(local_path: str) -> str:
    """Return a Markdown link target from a requirement page to a Wiki asset."""
    return f"../../{Path(local_path).as_posix()}"


def story_page(
    story: dict[str, Any],
    workspace_id: str,
    site_url: str,
    root: Path,
    comments: list[dict[str, Any]] | None = None,
    attachments: list[dict[str, Any]] | None = None,
    inline_images: list[dict[str, Any]] | None = None,
    localized_description_html: str | None = None,
) -> tuple[dict[str, Any], str]:
    source_id = str(story.get("id") or "").strip()
    if not source_id:
        raise ValueError("Story is missing id")
    title = str(story.get("name") or f"TAPD Story {source_id}").strip()
    status = story.get("v_status") or story.get("status") or ""
    priority = story.get("priority_label") or story.get("priority") or ""
    iteration_id = story.get("iteration_id") or ""
    updated_at = story.get("modified") or story.get("updated") or story.get("created") or now_iso()
    score = activity_score(updated_at, status, priority, iteration_id)
    comments = comments or []
    attachments = attachments or []
    inline_images = inline_images or []
    description_html = str(story.get("description") or "")
    readable_html = localized_description_html if localized_description_html is not None else description_html
    description_md = html_to_markdown(readable_html) or "[TAPD 需求描述为空]"
    labels = split_tags(story.get("label") or story.get("labels"))
    related = (
        [f"tapd-iteration-{iteration_id}"]
        if str(iteration_id).strip() not in {"", "0"}
        else []
    )
    meta = {
        "wiki_id": f"tapd-story-{source_id}",
        "title": title,
        "entity_type": "requirement",
        "source_system": "TAPD",
        "source_id": source_id,
        "source_url": tapd_url(site_url, workspace_id, "story", source_id),
        "workspace_id": workspace_id,
        "status": status,
        "priority": priority,
        "owner": story.get("owner") or "",
        "creator": story.get("creator") or "",
        "iteration_id": iteration_id,
        "created_at": story.get("created") or "",
        "updated_at": updated_at,
        "synced_at": now_iso(),
        "activity_score": score,
        "activity_tier": tier_for_score(score),
        "tags": ["TAPD", "需求", *labels],
        "aliases": [title],
        "related_ids": related,
        "comment_count": len(comments),
        "document_count": len(attachments),
        "inline_image_count": len(inline_images),
        "content_checksum": checksum({"story": story, "comments": comments, "attachments": attachments}),
    }
    summary_rows = [
        ("状态", status), ("优先级", priority), ("负责人", story.get("owner") or ""),
        ("创建人", story.get("creator") or ""), ("迭代 ID", iteration_id),
        ("创建时间", story.get("created") or ""), ("更新时间", updated_at),
    ]
    summary = "\n".join(f"|{key}|{str(value).replace('|', ' / ')}|" for key, value in summary_rows)
    related_md = format_related_links(root, related, page_path(root, meta))
    comment_sections: list[str] = []
    for comment in sorted(comments, key=lambda item: str(item.get("created") or "")):
        comment_sections.append(
            f"### {comment.get('created') or '[时间未知]'} · {comment.get('author') or '[作者未知]'}\n\n"
            f"**{comment.get('title') or '评论'}**\n\n"
            f"{html_to_markdown(comment.get('description')) or '[空评论]'}\n\n"
            f"- 评论 ID：`{comment.get('id') or ''}`\n"
            f"- 回复关系：root=`{comment.get('root_id') or '0'}`，reply=`{comment.get('reply_id') or '0'}`"
        )
    comments_md = "\n\n".join(comment_sections) if comment_sections else "[无评论]"

    document_lines: list[str] = []
    for attachment in attachments:
        local_path = str(attachment.get("local_path") or "")
        filename = str(attachment.get("filename") or attachment.get("name") or Path(local_path).name or "附件")
        if local_path:
            document_lines.append(
                f"- [{filename}]({requirement_asset_link(local_path)})"
                f"（附件 ID：`{attachment.get('id') or ''}`，已下载：{attachment.get('downloaded', False)}）"
            )
        else:
            document_lines.append(f"- {filename}（附件 ID：`{attachment.get('id') or ''}`）")
    for image in inline_images:
        local_path = str(image.get("local_path") or "")
        filename = str(image.get("filename") or "正文图片")
        document_lines.append(
            f"- [正文图片：{filename}]({requirement_asset_link(local_path)})"
            f"（已下载：{image.get('downloaded', False)}）"
        )
    documents_md = "\n".join(document_lines) if document_lines else "[无附件或内嵌图片]"
    body = (
        f"# {title}\n\n"
        "## 来源与状态\n\n"
        "|字段|值|\n|---|---|\n"
        f"{summary}\n\n"
        "## 完整需求 / PRD\n\n"
        f"{description_md}\n\n"
        "## 评论与评审记录\n\n"
        f"{comments_md}\n\n"
        "## 需求文档与附件\n\n"
        f"{documents_md}\n\n"
        "## 关系与检索线索\n\n"
        f"{related_md}\n\n"
        "## TAPD 原始需求描述（HTML）\n\n"
        "```html\n"
        f"{description_html}\n"
        "```\n\n"
        "## TAPD 原始评论\n\n"
        "```json\n"
        f"{json.dumps(comments, ensure_ascii=False, indent=2, default=str)}\n"
        "```\n\n"
        "## TAPD 原始附件元数据\n\n"
        "```json\n"
        f"{json.dumps(attachments, ensure_ascii=False, indent=2, default=str)}\n"
        "```\n\n"
        "## TAPD 原始字段\n\n"
        "```json\n"
        f"{json.dumps(story, ensure_ascii=False, indent=2, default=str)}\n"
        "```\n"
    )
    return meta, body


def iteration_page(iteration: dict[str, Any], workspace_id: str, site_url: str) -> tuple[dict[str, Any], str]:
    source_id = str(iteration.get("id") or "").strip()
    if not source_id:
        raise ValueError("Iteration is missing id")
    title = str(iteration.get("name") or f"TAPD Iteration {source_id}").strip()
    updated_at = iteration.get("modified") or iteration.get("enddate") or iteration.get("created") or now_iso()
    meta = {
        "wiki_id": f"tapd-iteration-{source_id}",
        "title": title,
        "entity_type": "version",
        "source_system": "TAPD",
        "source_id": source_id,
        "source_url": tapd_url(site_url, workspace_id, "iteration", source_id),
        "workspace_id": workspace_id,
        "status": iteration.get("status") or "",
        "created_at": iteration.get("created") or "",
        "updated_at": updated_at,
        "synced_at": now_iso(),
        "tags": ["TAPD", "版本", "迭代"],
        "aliases": [title],
        "related_ids": [],
        "content_checksum": checksum(iteration),
    }
    body = (
        f"# {title}\n\n"
        "## 版本信息\n\n"
        f"- 状态：{iteration.get('status') or '[未知]'}\n"
        f"- 开始日期：{iteration.get('startdate') or '[未知]'}\n"
        f"- 结束日期：{iteration.get('enddate') or '[未知]'}\n"
        f"- 创建人：{iteration.get('creator') or '[未知]'}\n\n"
        "## TAPD 原始字段\n\n"
        "```json\n"
        f"{json.dumps(iteration, ensure_ascii=False, indent=2, default=str)}\n"
        "```\n"
    )
    return meta, body


def upsert(root: Path, meta: dict[str, Any], body: str, dry_run: bool) -> str:
    old_path = find_page_by_id(root, str(meta["wiki_id"]))
    target = resolve_page_path(root, meta, old_path)
    action = "update" if old_path else "create"
    if dry_run:
        return f"{action}: {meta.get('wiki_id')} | {meta.get('title')} | {target}"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_page(meta, body), encoding="utf-8")
    if old_path and old_path != target and old_path.exists():
        old_path.unlink()
    return f"{action}: {meta.get('wiki_id')} | {meta.get('title')} | {target}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True, help="Single TAPD workspace ID")
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--entity", choices=("story", "iteration", "all"), default="all")
    parser.add_argument("--stories-json")
    parser.add_argument("--iterations-json")
    parser.add_argument("--tapd-cli", default="tapd-cli")
    parser.add_argument("--site-url", default=os.environ.get("TAPD_SITE_URL", "https://www.tapd.cn"))
    parser.add_argument("--page-size", type=int, default=200)
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--max-comment-pages", type=int, default=20)
    parser.add_argument("--max-document-pages", type=int, default=20)
    parser.add_argument("--filter", action="append", default=[], help="Extra key=value argument for story list")
    parser.add_argument(
        "--story-id",
        action="append",
        default=[],
        help="Sync one story by TAPD story ID; repeat for multiple stories",
    )
    parser.add_argument(
        "--iteration-id",
        action="append",
        default=[],
        help="Sync one iteration and its stories; repeat for multiple iterations",
    )
    parser.add_argument(
        "--latest-iterations",
        type=int,
        help="Sync the N most recently created iterations and all their stories",
    )
    parser.add_argument("--keyword", action="append", default=[], help="Keep stories whose title/body/labels contain a keyword")
    parser.add_argument("--include-comments", action="store_true", help="Fetch complete comments for every selected story")
    parser.add_argument(
        "--include-documents",
        action="store_true",
        help="Fetch attachment metadata and download story attachments",
    )
    parser.add_argument(
        "--download-inline-images",
        action="store_true",
        help="Download /tfl/ images embedded in story descriptions",
    )
    parser.add_argument("--max-asset-mb", type=int, default=50)
    parser.add_argument(
        "--no-redact-sensitive",
        action="store_true",
        help="Preserve emails, mobile numbers, and PRC ID numbers; default is to mask them",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not 1 <= args.page_size <= 200:
        parser.error("--page-size must be between 1 and 200")
    if args.max_asset_mb < 1:
        parser.error("--max-asset-mb must be positive")
    if args.latest_iterations is not None and args.latest_iterations < 1:
        parser.error("--latest-iterations must be positive")
    if args.latest_iterations and args.iteration_id:
        parser.error("Use either --latest-iterations or --iteration-id, not both")
    workspace_id = args.workspace_id.split(",")[0].strip()
    if not workspace_id:
        parser.error("--workspace-id cannot be empty")

    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    archive: dict[str, Any] = {"workspace_id": workspace_id, "synced_at": now_iso()}
    stories: list[dict[str, Any]] = []
    iterations: list[dict[str, Any]] = []
    selected_iterations: list[dict[str, Any]] = []
    selected_iteration_ids = [value.strip() for value in args.iteration_id if value.strip()]
    selected_story_ids = list(dict.fromkeys(value.strip() for value in args.story_id if value.strip()))
    if args.latest_iterations:
        selected_iterations = select_recent_iterations(args.tapd_cli, workspace_id, args.latest_iterations)
        selected_iteration_ids = [str(record.get("id") or "") for record in selected_iterations]

    if args.entity in ("story", "all"):
        if args.stories_json:
            story_payloads = [load_json(args.stories_json)]
        elif selected_story_ids:
            story_payloads = []
            for story_id in selected_story_ids:
                story_payloads.extend(
                    run_cli(
                        args.tapd_cli,
                        "story",
                        workspace_id,
                        args.page_size,
                        args.max_pages,
                        [*args.filter, f"id={story_id}"],
                    )
                )
        elif selected_iteration_ids:
            story_payloads = []
            for iteration_id in selected_iteration_ids:
                story_payloads.extend(
                    run_cli(
                        args.tapd_cli,
                        "story",
                        workspace_id,
                        args.page_size,
                        args.max_pages,
                        [*args.filter, f"iteration_id={iteration_id}"],
                    )
                )
        else:
            story_payloads = run_cli(
                args.tapd_cli, "story", workspace_id, args.page_size, args.max_pages, args.filter
            )
        stories = flatten_payloads(story_payloads, ("Story", "story"))
        if args.keyword:
            keywords = [keyword.casefold() for keyword in args.keyword if keyword.strip()]
            stories = [
                story for story in stories
                if all(
                    keyword in " ".join(
                        str(story.get(field) or "")
                        for field in ("name", "description", "label", "module", "feature", "source")
                    ).casefold()
                    for keyword in keywords
                )
            ]
    if args.entity in ("iteration", "all"):
        if args.iterations_json:
            iteration_payloads = [load_json(args.iterations_json)]
            iterations = flatten_payloads(iteration_payloads, ("Iteration", "iteration"))
        elif selected_iterations:
            iterations = selected_iterations
        elif selected_iteration_ids:
            iteration_payloads = []
            for iteration_id in selected_iteration_ids:
                iteration_payloads.extend(
                    run_cli(
                        args.tapd_cli,
                        "iteration",
                        workspace_id,
                        args.page_size,
                        args.max_pages,
                        [f"id={iteration_id}"],
                    )
                )
            iterations = flatten_payloads(iteration_payloads, ("Iteration", "iteration"))
        else:
            iteration_payloads = run_cli(
                args.tapd_cli, "iteration", workspace_id, args.page_size, args.max_pages, []
            )
            iterations = flatten_payloads(iteration_payloads, ("Iteration", "iteration"))
        if args.keyword:
            related_iteration_ids = {
                str(story.get("iteration_id") or "")
                for story in stories
                if str(story.get("iteration_id") or "") not in {"", "0"}
            }
            iterations = [
                iteration for iteration in iterations
                if str(iteration.get("id") or "") in related_iteration_ids
            ]
    archive["stories"] = stories
    archive["iterations"] = iterations
    archive["selection"] = {
        "latest_iterations": args.latest_iterations,
        "iteration_ids": selected_iteration_ids,
        "story_ids": selected_story_ids,
    }

    story_extras: dict[str, dict[str, Any]] = {}
    for story in stories:
        story_id = str(story.get("id") or "")
        extras: dict[str, Any] = {"comments": [], "attachments": [], "inline_images": []}
        if args.include_comments:
            comments, comment_payloads = fetch_story_comments(
                args.tapd_cli, workspace_id, story_id, args.page_size, args.max_comment_pages
            )
            extras["comments"] = comments
            extras["comment_payloads"] = comment_payloads
        if args.include_documents:
            attachments, attachment_payloads = fetch_story_attachments(
                args.tapd_cli, workspace_id, story_id, args.page_size, args.max_document_pages
            )
            extras["attachments"] = download_story_attachments(
                args.tapd_cli,
                root,
                workspace_id,
                story_id,
                attachments,
                args.max_asset_mb * 1024 * 1024,
                args.dry_run,
            )
            extras["attachment_payloads"] = attachment_payloads
        if args.download_inline_images:
            localized_html, inline_images = localize_inline_images(
                args.tapd_cli,
                root,
                workspace_id,
                story_id,
                str(story.get("description") or ""),
                args.max_asset_mb * 1024 * 1024,
                args.dry_run,
            )
            extras["localized_description_html"] = localized_html
            extras["inline_images"] = inline_images
            if extras["comments"]:
                localized_comments: list[dict[str, Any]] = []
                comment_inline_images: list[dict[str, Any]] = []
                for comment in extras["comments"]:
                    localized_comment_html, localized_comment_images = localize_inline_images(
                        args.tapd_cli,
                        root,
                        workspace_id,
                        story_id,
                        str(comment.get("description") or ""),
                        args.max_asset_mb * 1024 * 1024,
                        args.dry_run,
                    )
                    localized_comment = dict(comment)
                    localized_comment["description"] = localized_comment_html
                    localized_comments.append(localized_comment)
                    comment_inline_images.extend(localized_comment_images)
                extras["comments"] = localized_comments
                extras["inline_images"].extend(comment_inline_images)
        story_extras[story_id] = extras
    archive["story_extras"] = story_extras

    if not args.no_redact_sensitive:
        archive = redact_sensitive(archive)
        stories = redact_sensitive(stories)
        iterations = redact_sensitive(iterations)
        story_extras = redact_sensitive(story_extras)

    if not args.dry_run:
        stamp = now_iso().replace(":", "").replace("+", "_")
        archive_path = root / "sources" / "tapd" / f"{stamp}-workspace-{workspace_id}.json"
        archive_path.write_text(json.dumps(archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"archive: {archive_path}")

    actions: list[str] = []
    for iteration in iterations:
        meta, body = iteration_page(iteration, workspace_id, args.site_url)
        actions.append(upsert(root, meta, body, args.dry_run))
    for story in stories:
        extras = story_extras.get(str(story.get("id") or ""), {})
        meta, body = story_page(
            story,
            workspace_id,
            args.site_url,
            root,
            comments=extras.get("comments"),
            attachments=extras.get("attachments"),
            inline_images=extras.get("inline_images"),
            localized_description_html=extras.get("localized_description_html"),
        )
        actions.append(upsert(root, meta, body, args.dry_run))

    for action in actions:
        print(action)
    if not args.dry_run:
        catalog = build_catalog(root)
        (root / "indexes" / "catalog.json").write_text(
            json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"stories={len(stories)} iterations={len(iterations)} dry_run={args.dry_run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
