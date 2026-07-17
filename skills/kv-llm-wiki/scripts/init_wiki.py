#!/usr/bin/env python3
"""Initialize the local JimiLife Markdown LLM Wiki."""

from __future__ import annotations

import argparse
from pathlib import Path

from wiki_common import ensure_structure


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wiki-root", default="./docs/llm-wiki")
    args = parser.parse_args()
    root = Path(args.wiki_root).resolve()
    ensure_structure(root)
    print(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
