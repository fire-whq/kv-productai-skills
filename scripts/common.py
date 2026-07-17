#!/usr/bin/env python3
"""Shared helpers for kv-productai-skills maintenance scripts."""

from __future__ import annotations

import filecmp
import hashlib
import os
import shutil
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = REPO_ROOT / "skills"
DEFAULT_PRODUCTAI_ROOT = REPO_ROOT.parent / "ProductAI"
DEFAULT_PRODUCTAI_SKILLS = DEFAULT_PRODUCTAI_ROOT / "skills"
DEFAULT_WORKBUDDY_SKILLS = DEFAULT_PRODUCTAI_ROOT / ".workbuddy" / "skills"
DEFAULT_CODEX_SKILLS = Path.home() / ".codex" / "skills"

IGNORED_NAMES = {".DS_Store", "__pycache__", ".git"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}


def is_ignored(path: Path) -> bool:
    return any(part in IGNORED_NAMES for part in path.parts) or path.suffix in IGNORED_SUFFIXES


def iter_files(root: Path):
    if not root.exists():
        return
    for path in sorted(root.rglob("*")):
        if path.is_file() and not is_ignored(path.relative_to(root)):
            yield path


def relative_file_map(root: Path) -> dict[str, Path]:
    return {str(path.relative_to(root)): path for path in iter_files(root) or []}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def source_top_levels(source_files: dict[str, Path]) -> set[str]:
    return {Path(key).parts[0] for key in source_files if Path(key).parts}


def compare_roots(source: Path, target: Path) -> dict[str, list[str]]:
    source_files = relative_file_map(source)
    target_files = relative_file_map(target)
    source_keys = set(source_files)
    top_levels = source_top_levels(source_files)
    target_keys = {key for key in target_files if Path(key).parts and Path(key).parts[0] in top_levels}

    changed = []
    for key in sorted(source_keys & target_keys):
        if sha256(source_files[key]) != sha256(target_files[key]):
            changed.append(key)

    return {
        "missing_in_target": sorted(source_keys - target_keys),
        "extra_in_target": sorted(target_keys - source_keys),
        "changed": changed,
    }


def copy_tree(source: Path, target: Path, apply: bool) -> list[str]:
    source_files = relative_file_map(source)
    target_files = relative_file_map(target)
    top_levels = source_top_levels(source_files)
    planned: list[str] = []

    for rel, src in source_files.items():
        dst = target / rel
        if not dst.exists() or not filecmp.cmp(src, dst, shallow=False):
            planned.append(f"copy {rel}")
            if apply:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

    removable_target_files = {
        rel for rel in target_files if Path(rel).parts and Path(rel).parts[0] in top_levels
    }
    for rel in sorted(removable_target_files - set(source_files)):
        dst = target / rel
        planned.append(f"remove {rel}")
        if apply:
            dst.unlink()

    return planned


def print_plan(title: str, planned: list[str], apply: bool) -> None:
    mode = "APPLIED" if apply else "DRY-RUN"
    print(f"{title} [{mode}]")
    if not planned:
        print("  no changes")
        return
    for item in planned:
        print(f"  {item}")
