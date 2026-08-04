# 安装到 Codex

Codex 从 `~/.codex/skills` 发现技能。

在本仓库中运行：

```bash
python3 scripts/sync_to_codex.py --apply
```

执行前，先预览变更：

```bash
python3 scripts/sync_to_codex.py
```

安装后，校验镜像：

```bash
python3 scripts/compare_mirrors.py
```
