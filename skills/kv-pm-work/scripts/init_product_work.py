#!/usr/bin/env python3
"""Initialize ProductAI product work storage."""

from __future__ import annotations

import argparse

from product_work_common import init_storage, root_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    args = parser.parse_args()
    root = root_path(args.root)
    init_storage(root)
    print(root / "data" / "product-work.db")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
