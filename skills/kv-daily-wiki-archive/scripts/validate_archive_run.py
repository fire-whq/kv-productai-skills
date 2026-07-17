#!/usr/bin/env python3
"""Validate a daily Wiki archive candidate file and the target Wiki structure."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path


REQUIRED_FIELDS = {
    "id",
    "title",
    "category",
    "wiki_type",
    "target_dir",
    "confidence",
    "source_refs",
    "reasons",
    "suggested_content",
    "decision",
}
ALLOWED_TYPES = {"business-rule", "operation", "version", "retrospective", "requirement"}


def validate_candidate_file(path: Path) -> list[str]:
    errors: list[str] = []
    data = json.loads(path.read_text(encoding="utf-8"))
    seen: set[str] = set()
    for index, item in enumerate(data.get("candidates", []), start=1):
        missing = REQUIRED_FIELDS - set(item)
        if missing:
            errors.append(f"candidate {index} missing fields: {', '.join(sorted(missing))}")
        candidate_id = item.get("id")
        if candidate_id in seen:
            errors.append(f"duplicate candidate id: {candidate_id}")
        seen.add(candidate_id)
        if item.get("wiki_type") not in ALLOWED_TYPES:
            errors.append(f"{candidate_id}: unsupported wiki_type {item.get('wiki_type')}")
        if not item.get("source_refs"):
            errors.append(f"{candidate_id}: source_refs is empty")
        if not str(item.get("suggested_content") or "").strip():
            errors.append(f"{candidate_id}: suggested_content is empty")
    return errors


def run_wiki_validate(wiki_root: Path, repo_root: Path) -> str:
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
    parser.add_argument("--skip-wiki-validate", action="store_true")
    args = parser.parse_args()

    errors = validate_candidate_file(Path(args.candidate_file))
    if errors:
        print("\n".join(errors))
        return 1
    print("candidate-file: ok")

    if not args.skip_wiki_validate:
        print(run_wiki_validate(Path(args.wiki_root).resolve(), Path(args.repo_root).resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
