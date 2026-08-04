# 更新流程

## 常规更新

1. 在本仓库中修改 `skills/<skill-name>/`。
2. 运行 `python3 scripts/audit_public_safety.py`。
3. 运行 `python3 scripts/validate_all_skills.py`。
4. 更新 `CHANGELOG.md`。
5. 使用 `python3 scripts/sync_to_productai.py --apply` 同步至 ProductAI。
6. 使用 `python3 scripts/sync_to_workbuddy.py --apply` 同步至 WorkBuddy。
7. 需要时使用 `python3 scripts/sync_to_codex.py --apply` 同步至 Codex。

## ProductAI 现场更新

若在实际 ProductAI 工作中优化了技能：

1. 完成 ProductAI 任务并校验本地行为。
2. 运行 `python3 scripts/compare_mirrors.py`。
3. 将目标 ProductAI `skills/<skill-name>/` 修改回流至本仓库。
4. 运行安全检查和校验。
5. 更新 `CHANGELOG.md`。
6. 从本仓库重新同步回 ProductAI / WorkBuddy / Codex。
