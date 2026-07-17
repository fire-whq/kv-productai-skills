#!/usr/bin/env python3
"""Copy a local file into product-work attachments and link it to a record."""

from __future__ import annotations

import argparse
from pathlib import Path

from product_work_common import RECORD_TABLES, add_event, add_relation, connect, copy_attachment, find_record, root_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="./docs/product-work")
    parser.add_argument("--type", required=True, choices=sorted(RECORD_TABLES))
    parser.add_argument("--id-or-title", required=True)
    parser.add_argument("--file", action="append", required=True)
    parser.add_argument("--description", default="")
    args = parser.parse_args()

    root = root_path(args.root)
    with connect(root) as conn:
        record = find_record(conn, args.type, args.id_or_title)
        if not record:
            raise SystemExit(f"Record not found: {args.type} {args.id_or_title}")
        for file_value in args.file:
            source = Path(file_value).expanduser().resolve()
            attachment_id, rel_path, mime, digest = copy_attachment(root, source)
            conn.execute(
                """
                INSERT OR REPLACE INTO attachments(id, target_type, target_id, file_path, original_name,
                  mime_type, sha256, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                """,
                (attachment_id, args.type, record["id"], rel_path, source.name, mime, digest, args.description),
            )
            add_relation(conn, args.type, record["id"], "has_attachment", "attachment", attachment_id)
            add_event(conn, "attach_file", args.type, record["id"], {"attachment_id": attachment_id, "file_path": rel_path})
            print(rel_path)
        conn.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
