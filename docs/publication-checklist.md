# Publication Checklist

Run this checklist before pushing or sharing a release.

- `python3 scripts/audit_public_safety.py` has no unresolved findings.
- `python3 scripts/validate_all_skills.py` passes.
- `python3 scripts/compare_mirrors.py` output is understood.
- `.DS_Store`, `__pycache__`, `.pyc`, screenshots, caches, and temporary outputs are excluded.
- No token, secret, password, cookie, private key, or authorization header is committed.
- No customer privacy, phone number, email, IMEI, MAC, device SN, or private business attachment is committed.
- `CHANGELOG.md` explains the update.

