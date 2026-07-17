# Install For Codex

Codex discovers skills from `~/.codex/skills`.

From this repository:

```bash
python3 scripts/sync_to_codex.py --apply
```

Before applying, preview the changes:

```bash
python3 scripts/sync_to_codex.py
```

After installation, verify the mirror:

```bash
python3 scripts/compare_mirrors.py
```

