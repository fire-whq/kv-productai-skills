#!/usr/bin/env python3
"""Create a local discovery brief without allocating a formal PRD number."""

from __future__ import annotations

import argparse
import datetime as dt
import re
import unicodedata
from pathlib import Path


def safe_slug(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).strip()
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", value)
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip(".-")
    return value[:80] or "untitled"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--output-dir", default="./docs/prd")
    parser.add_argument("--raw-request", default="[待补充]")
    args = parser.parse_args()

    template_path = Path(__file__).resolve().parent.parent / "assets" / "discovery-brief-template.md"
    output_dir = Path(args.output_dir).resolve() / "_discovery"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{safe_slug(args.title)}-discovery.md"
    if output_path.exists():
        raise SystemExit(f"Refusing to overwrite existing discovery brief: {output_path}")

    today = dt.date.today().isoformat()
    content = template_path.read_text(encoding="utf-8")
    content = (
        content.replace("{{TITLE}}", args.title.strip())
        .replace("{{DATE}}", today)
        .replace("{{RAW_REQUEST}}", args.raw_request.strip())
    )
    try:
        with output_path.open("x", encoding="utf-8") as handle:
            handle.write(content)
    except FileExistsError:
        raise SystemExit(f"Refusing to overwrite existing discovery brief: {output_path}")
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
