#!/usr/bin/env python3
"""Create a standalone competitor-analysis Markdown document."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import unicodedata
from pathlib import Path


def safe_slug(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).strip()
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value)
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip(".-")
    return value[:80] or "untitled"


def prd_link(prd: str | None, output_path: Path) -> str:
    if not prd:
        return "[待补充]"
    source = Path(prd).resolve()
    if not source.is_file():
        raise SystemExit(f"PRD does not exist: {source}")
    return os.path.relpath(source, output_path.parent)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--owner", default="[待确认]")
    parser.add_argument("--output-dir", default="./docs/prd")
    parser.add_argument("--prd", help="Optional related PRD path.")
    args = parser.parse_args()

    template_path = Path(__file__).resolve().parent.parent / "assets" / "competitor-analysis-template.md"
    output_dir = Path(args.output_dir).resolve() / "_competitive"
    output_dir.mkdir(parents=True, exist_ok=True)

    today = dt.date.today().isoformat()
    output_path = output_dir / f"{today}-{safe_slug(args.title)}-竞品分析.md"
    try:
        handle = output_path.open("x", encoding="utf-8")
    except FileExistsError:
        raise SystemExit(f"Refusing to overwrite existing competitor analysis: {output_path}")

    try:
        content = template_path.read_text(encoding="utf-8")
        content = (
            content.replace("{{TITLE}}", args.title.strip())
            .replace("{{OWNER}}", args.owner.strip())
            .replace("{{DATE}}", today)
            .replace("{{PRD_LINK}}", prd_link(args.prd, output_path))
        )
        handle.write(content)
    except Exception:
        handle.close()
        output_path.unlink(missing_ok=True)
        raise
    else:
        handle.close()

    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
