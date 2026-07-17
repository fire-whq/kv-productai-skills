# Update Flow

## Normal Update

1. Edit `skills/<skill-name>/` in this repository.
2. Run `python3 scripts/audit_public_safety.py`.
3. Run `python3 scripts/validate_all_skills.py`.
4. Update `CHANGELOG.md`.
5. Sync to ProductAI with `python3 scripts/sync_to_productai.py --apply`.
6. Sync to WorkBuddy with `python3 scripts/sync_to_workbuddy.py --apply`.
7. Sync to Codex with `python3 scripts/sync_to_codex.py --apply` when needed.

## ProductAI Field Update

If a skill is optimized during live ProductAI work:

1. Finish the ProductAI task and validate the local behavior.
2. Run `python3 scripts/compare_mirrors.py`.
3. Copy the intended ProductAI `skills/<skill-name>/` changes back into this repository.
4. Run safety audit and validation.
5. Update `CHANGELOG.md`.
6. Re-sync from this repository back to ProductAI / WorkBuddy / Codex.

