# 单文件 HTML 模式

当前规范 Web 原型源代码是 Vite/React 项目，而非单文件 HTML 成品：

- `../../docs/prototypes/web-design/`

若未来任务要求可直接在浏览器打开的单文件 HTML 原型，请为该任务生成新成品，并通过以下方式校验：

```bash
python3 scripts/validate_admin_html.py path/to/prototype.html
```

不要假设此技能中存在 `mi-coin-web-prototype.html`；在规范 Web 源代码更正为 `docs/prototypes/web-design/` 时，它已被移除。
