# KV ProductAI Skills

ProductAI 团队 Codex / WorkBuddy skills 集合，用于沉淀 JimiLife / ProductAI 产品工作中的 PRD、原型、Wiki、版本说明、产品台账、多语言和设备资料分析流程。

## Skills

- `kv-app-design`: 移动 APP 高保真原型生成、修订和评审。
- `kv-web-design`: SaaS / Web 管理后台高保真原型生成、修订和评审。
- `kv-write-prd`: PRD 需求澄清、拆分、撰写、原型回写和 TAPD 发布辅助。
- `kv-pm-work`: ProductAI 日常产品工作台账、工作大屏、日报和周检视。
- `kv-llm-wiki`: JimiLife 本地 Markdown LLM Wiki 维护、检索和 TAPD 同步。
- `kv-release-notes`: 基于 Wiki / TAPD 的版本更新说明生成。
- `kv-translate-doc`: ProductAI 多语言文案和翻译表处理。
- `kv-device-analysis`: IoT 硬件资料分析并转化为 APP 产品需求。
- `kv-daily-wiki-archive`: Product Work 日常上下文归档到长期 Wiki 的候选生成和确认流程。

## Source Of Truth

本仓库是 `kv-*` skills 的上游主源。

- ProductAI 项目内的 `skills/` 是运行镜像。
- ProductAI 项目内的 `.workbuddy/skills/` 是 WorkBuddy 项目镜像。
- `~/.codex/skills/` 是 Codex 全局镜像。

修改 skill 时优先修改本仓库。若因为 ProductAI 现场任务临时修改了 ProductAI 项目内的 `skills/`，完成后必须把差异回流到本仓库。

## Basic Flow

1. 修改本仓库 `skills/<skill-name>/`。
2. 运行安全扫描和 skill 校验。
3. 更新 `CHANGELOG.md`。
4. 同步到 ProductAI 项目镜像。
5. 同步到 WorkBuddy / Codex 镜像。
6. 在真实 ProductAI 任务中验证。

## History

- See `CHANGELOG.md` for release-style update records.
- See `docs/update-history.md` for migrated ProductAI skill history and mirror-sync context.

## Safety

即使当前仅用于团队内部，也按可公开仓库标准检查：

- 不提交 token、cookie、password、secret、private key。
- 不提交客户隐私、手机号、邮箱、IMEI、MAC、设备 SN。
- 不提交 `.DS_Store`、`__pycache__`、`.pyc` 等缓存文件。
- 不提交临时输出、截图缓存或大体积业务附件。

运行：

```bash
python3 scripts/audit_public_safety.py
python3 scripts/validate_all_skills.py
```
