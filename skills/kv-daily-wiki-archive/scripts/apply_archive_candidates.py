#!/usr/bin/env python3
"""Apply approved Wiki archive candidates through the kv-llm-wiki add_entry script."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any


ALLOWED_WIKI_TYPES = {"business-rule", "operation", "version", "retrospective", "requirement"}


def load_candidates(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def selected_candidates(data: dict[str, Any], ids: set[str], include_approved: bool) -> list[dict[str, Any]]:
    selected = []
    for item in data.get("candidates", []):
        if ids and item.get("id") in ids:
            selected.append(item)
        elif include_approved and item.get("decision") == "approved":
            selected.append(item)
    return selected


def run_add_entry(candidate: dict[str, Any], wiki_root: Path, repo_root: Path, apply: bool) -> str:
    wiki_type = candidate.get("wiki_type")
    if wiki_type not in ALLOWED_WIKI_TYPES:
        raise SystemExit(f"Unsupported wiki_type for {candidate.get('id')}: {wiki_type}")

    title = candidate.get("title") or candidate.get("id")
    content = candidate.get("suggested_content") or ""
    tags = ",".join(filter(None, [candidate.get("category"), "日报归档", "Product Work"]))
    add_entry = repo_root / "skills" / "kv-llm-wiki" / "scripts" / "add_entry.py"
    if not add_entry.exists():
        raise SystemExit(f"add_entry.py not found: {add_entry}")

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as handle:
        handle.write(content)
        content_file = Path(handle.name)
    try:
        cmd = [
            "python3",
            str(add_entry),
            "--wiki-root",
            str(wiki_root),
            "--type",
            wiki_type,
            "--title",
            title,
            "--content-file",
            str(content_file),
            "--source",
            "product-work-daily-archive",
            "--source-id",
            candidate["id"],
            "--status",
            "已沉淀",
            "--tags",
            tags,
        ]
        related_ids = candidate.get("related_ids")
        if related_ids:
            cmd.extend(["--related-ids", ",".join(related_ids) if isinstance(related_ids, list) else str(related_ids)])
        if not apply:
            return "DRY-RUN " + " ".join(cmd)
        result = subprocess.run(cmd, cwd=repo_root, check=True, text=True, capture_output=True)
        return result.stdout.strip()
    finally:
        try:
            content_file.unlink()
        except FileNotFoundError:
            pass


def validate_wiki(wiki_root: Path, repo_root: Path) -> str:
    validate = repo_root / "skills" / "kv-llm-wiki" / "scripts" / "validate_wiki.py"
    env = os.environ.copy()
    env.setdefault("PYTHONPYCACHEPREFIX", "/tmp/productai-pycache")
    result = subprocess.run(
        ["python3", str(validate), "--wiki-root", str(wiki_root)],
        cwd=repo_root,
        env=env,
        check=True,
        text=True,
        capture_output=True,
    )
    return result.stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-file", required=True)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--ids", default="", help="Comma-separated candidate ids to apply.")
    parser.add_argument("--apply", action="store_true", help="Actually write Wiki pages. Omit for dry-run.")
    parser.add_argument("--skip-approved", action="store_true", help="Ignore candidates with decision=approved unless --ids includes them.")
    args = parser.parse_args()

    data = load_candidates(Path(args.candidate_file))
    ids = {item.strip() for item in args.ids.split(",") if item.strip()}
    candidates = selected_candidates(data, ids, include_approved=not args.skip_approved)
    if not candidates:
        raise SystemExit("No candidates selected. Mark decision=approved or pass --ids.")

    repo_root = Path(args.repo_root).resolve()
    wiki_root = Path(args.wiki_root).resolve()
    outputs = []
    for candidate in candidates:
        outputs.append(f"{candidate['id']}: {run_add_entry(candidate, wiki_root, repo_root, args.apply)}")

    if args.apply:
        outputs.append(validate_wiki(wiki_root, repo_root))

    print("\n".join(outputs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
