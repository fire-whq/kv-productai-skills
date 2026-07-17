#!/usr/bin/env python3
"""Validate ProductAI translation xlsx files without external dependencies."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {
    "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pkgrel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

ALLOWED_LANGS = ["zh", "en", "fr", "es", "it", "tr", "pt", "ru"]
KNOWN_LANG_TOKENS = {
    "zh", "en", "fr", "es", "de", "it", "pt", "nl", "ru", "ar", "ja", "ko", "hi",
    "th", "vi", "sv", "no", "da", "el", "tr", "he", "hu", "pl", "fi", "cs", "ro",
    "uk", "sr", "bg", "sl",
}
LANG_NAME_MARKERS = [
    "English", "中文", "Français", "Español", "Deutsch", "Italiano", "Português",
    "Nederlands", "Русский", "العربية", "日本語", "한국어", "हिन्दी", "ภาษาไทย",
    "Tiếng Việt", "Svenska", "Norsk", "Dansk", "Ελληνικά", "Türkçe", "עִבְרִית",
    "Magyar", "Polski", "Suomi", "Čeština", "Română", "Українська", "Српски",
    "Български", "Slovenščina",
]


def col_to_index(col: str) -> int:
    value = 0
    for ch in col:
        value = value * 26 + ord(ch.upper()) - 64
    return value - 1


def cell_ref_parts(ref: str) -> tuple[int, int]:
    match = re.match(r"([A-Z]+)([0-9]+)", ref)
    if not match:
        raise ValueError(f"Bad cell ref: {ref}")
    return int(match.group(2)) - 1, col_to_index(match.group(1))


def read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    values = []
    for si in root.findall("main:si", NS):
        values.append("".join(t.text or "" for t in si.findall(".//main:t", NS)))
    return values


def workbook_first_sheet_path(zf: zipfile.ZipFile) -> str:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    sheet = workbook.find("main:sheets/main:sheet", NS)
    if sheet is None:
        raise RuntimeError("No worksheets found.")
    rid = sheet.attrib[f"{{{NS['rel']}}}id"]
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    for rel in rels:
        if rel.attrib.get("Id") == rid:
            target = rel.attrib["Target"]
            if target.startswith("/"):
                return target.lstrip("/")
            return "xl/" + target.lstrip("/")
    raise RuntimeError("First worksheet relationship not found.")


def read_sheet_matrix(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path) as zf:
        shared = read_shared_strings(zf)
        sheet_path = workbook_first_sheet_path(zf)
        root = ET.fromstring(zf.read(sheet_path))
        rows: dict[int, dict[int, str]] = {}
        max_row = max_col = 0
        for c in root.findall(".//main:sheetData/main:row/main:c", NS):
            ref = c.attrib.get("r")
            if not ref:
                continue
            r, col = cell_ref_parts(ref)
            max_row = max(max_row, r)
            max_col = max(max_col, col)
            value = ""
            cell_type = c.attrib.get("t")
            if cell_type == "inlineStr":
                value = "".join(t.text or "" for t in c.findall(".//main:t", NS))
            else:
                v = c.find("main:v", NS)
                if v is not None and v.text is not None:
                    value = shared[int(v.text)] if cell_type == "s" else v.text
            rows.setdefault(r, {})[col] = value
        return [[rows.get(r, {}).get(c, "") for c in range(max_col + 1)] for r in range(max_row + 1)]


def looks_like_language_header(value: str) -> bool:
    v = value.strip()
    if not v:
        return False
    if v in KNOWN_LANG_TOKENS:
        return True
    return any(marker in v for marker in LANG_NAME_MARKERS)


def placeholders(text: str) -> set[str]:
    patterns = [
        r"%[sdif]",
        r"\{\d+\}",
        r"\{\{[^{}]+\}\}",
    ]
    found: set[str] = set()
    for pattern in patterns:
        found.update(re.findall(pattern, text or ""))
    return found


def validate(path: Path) -> dict:
    matrix = read_sheet_matrix(path)
    if not matrix:
        return {"ok": False, "errors": ["Workbook first sheet is empty."], "warnings": []}
    header = matrix[0]
    errors: list[str] = []
    warnings: list[str] = []

    lang_cols = [(idx, value.strip()) for idx, value in enumerate(header) if looks_like_language_header(value)]
    lang_headers = [value for _, value in lang_cols]
    unexpected = [h for h in lang_headers if h not in ALLOWED_LANGS]
    missing = [h for h in ALLOWED_LANGS if h not in lang_headers]
    duplicates = sorted({h for h in lang_headers if lang_headers.count(h) > 1})

    if unexpected:
        errors.append(f"Unexpected or non-short language headers: {unexpected}")
    if missing:
        errors.append(f"Missing required language headers: {missing}")
    if not unexpected and not missing and lang_headers != ALLOWED_LANGS:
        errors.append(f"Language headers must be in this exact order: {ALLOWED_LANGS}; got: {lang_headers}")
    if duplicates:
        errors.append(f"Duplicate language headers: {duplicates}")

    # Ensure no trailing non-empty columns after the last allowed language column.
    if lang_cols:
        last_lang_col = max(idx for idx, h in lang_cols if h in ALLOWED_LANGS)
        for row_idx, row in enumerate(matrix, start=1):
            trailing = [(idx + 1, cell) for idx, cell in enumerate(row[last_lang_col + 1:], start=last_lang_col + 1) if str(cell).strip()]
            if trailing:
                errors.append(f"Row {row_idx} has extra content after last language column: {trailing[:5]}")
                break

    lang_index = {h: idx for idx, h in lang_cols if h in ALLOWED_LANGS}
    for row_num, row in enumerate(matrix[1:], start=2):
        if not any(str(cell).strip() for cell in row):
            continue
        for lang in ALLOWED_LANGS:
            idx = lang_index.get(lang)
            if idx is None:
                continue
            if idx >= len(row) or not str(row[idx]).strip():
                errors.append(f"Row {row_num} missing translation for {lang}.")
        source_text = ""
        for lang in ("zh", "en"):
            idx = lang_index.get(lang)
            if idx is not None and idx < len(row) and str(row[idx]).strip():
                source_text = str(row[idx])
                break
        source_placeholders = placeholders(source_text)
        if source_placeholders:
            for lang in ALLOWED_LANGS:
                idx = lang_index.get(lang)
                if idx is None or idx >= len(row):
                    continue
                target_placeholders = placeholders(str(row[idx]))
                if source_placeholders - target_placeholders:
                    errors.append(
                        f"Row {row_num} {lang} missing placeholders: {sorted(source_placeholders - target_placeholders)}"
                    )

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "language_headers": lang_headers,
        "rows": len(matrix),
        "cols": len(header),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate ProductAI translation xlsx headers, blanks, and placeholders.")
    parser.add_argument("xlsx", type=Path)
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args()

    result = validate(args.xlsx)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("OK" if result["ok"] else "FAILED")
        print(f"Rows: {result['rows']}  Columns: {result['cols']}")
        print(f"Language headers: {', '.join(result['language_headers'])}")
        for warning in result["warnings"]:
            print(f"WARNING: {warning}")
        for error in result["errors"]:
            print(f"ERROR: {error}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
