# 发布检查清单

推送或分享发布版本前，请执行本检查清单。

- `python3 scripts/audit_public_safety.py` 没有未解决的发现项。
- `python3 scripts/validate_all_skills.py` 校验通过。
- 已理解 `python3 scripts/compare_mirrors.py` 的输出。
- 已排除 `.DS_Store`、`__pycache__`、`.pyc`、截图、缓存和临时输出。
- 未提交 token、secret、password、cookie、private key 或 authorization header。
- 未提交客户隐私、手机号、邮箱、IMEI、MAC、设备 SN 或私有业务附件。
- `CHANGELOG.md` 已说明本次更新。
