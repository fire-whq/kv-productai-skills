# Single File HTML Pattern

The current canonical Web prototype source is a Vite/React project, not a single-file HTML artifact:

- `../../docs/prototypes/web-design/`

If a future task asks for a browser-openable single-file HTML prototype, generate it as a new artifact for that task and validate it with:

```bash
python3 scripts/validate_admin_html.py path/to/prototype.html
```

Do not assume `mi-coin-web-prototype.html` exists in this skill; it was removed when the canonical Web source was corrected to `docs/prototypes/web-design/`.
