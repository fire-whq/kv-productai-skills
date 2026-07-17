# TAPD CLI 同步与字段映射

## 目录

1. 前置条件
2. 自动同步
3. 手动同步
4. 字段映射
5. 安全与失败处理

## 前置条件

TAPD CLI 官方仓库：<https://cnb.cool/tapd.cn/skills/tapd-cli>

必要环境变量：

```bash
export TAPD_API_ENDPOINT="https://api.tapd.cn"
export TAPD_TOKEN="..."
export TAPD_WORKSPACE_IDS="12345678"
```

验证：

```bash
tapd-cli --version
tapd-cli user info
tapd-cli story list --help
tapd-cli iteration list --help
```

不要打印、记录或提交 `TAPD_TOKEN`。

## 自动同步

脚本通过以下只读命令分页拉取数据：

```bash
tapd-cli story list workspaceid=12345678 with_v_status=1 limit=200 page=1 all-fields=1
tapd-cli iteration list workspaceid=12345678 limit=200 page=1 all-fields=1
tapd-cli comment list workspaceid=12345678 entry_type=stories entry_id=456 limit=200 page=1 --full
tapd-cli attachment by-entity workspaceid=12345678 entry-id=456 limit=200 page=1
```

可重复传入过滤条件：

```bash
python3 import_tapd.py \
  --workspace-id 12345678 \
  --filter "modified=>=2026-01-01" \
  --filter "order=modified desc"
```

脚本将 `TAPD_CLI_LOG` 强制设为 `silent`，stdout 只解析 JSON；stderr 只在失败时显示，且不得包含 Token。

注意：评论查询固定使用 `entry_type` 和 `entry_id`。部分 CLI 版本虽然帮助中展示 `entry-type`、`entry-id`，但连字符形式可能被 TAPD API 忽略。

最近版本按迭代创建时间定义：

```bash
python3 import_tapd.py --latest-iterations 10 ...
```

脚本先执行 `iteration list order=created desc`，再逐个 `iteration_id` 分页拉取需求，避免跨版本漏页或混入长期需求池容器。

## 手动同步

用户可先执行 CLI 并保存 JSON，再离线导入：

```bash
tapd-cli story list workspaceid=12345678 limit=200 page=1 all-fields=1 > tapd-stories.json
tapd-cli iteration list workspaceid=12345678 limit=200 page=1 all-fields=1 > tapd-iterations.json
```

多个分页文件可合并为 JSON 数组，也可多次运行导入脚本。相同 `wiki_id` 会更新。

## 字段映射

|TAPD 字段|Wiki 字段/位置|
|---|---|
|`id`|`source_id`、`wiki_id=tapd-story-{id}`|
|`name`|`title`|
|`description`|“完整需求 / PRD”及原始 HTML|
|`status` / `v_status`|`status`|
|`priority_label`|`priority`|
|`owner`|`owner`|
|`creator`|`creator`|
|`iteration_id`|`iteration_id`、`related_ids`|
|`created`|`created_at`|
|`modified`|`updated_at`|
|`category_id`|`category_id`|
|`label`|`tags`|
|全部字段|“TAPD 原始字段”JSON|
|需求评论|“评论与评审记录”及原始评论 JSON|
|需求附件|“需求文档与附件”、本地文件及原始元数据|
|正文 `/tfl/` 图片|下载到 `assets/tapd/{story_id}/inline/` 并改写本地引用|

迭代使用 `wiki_id=tapd-iteration-{id}`，存放在 `versions/`。

## 安全与失败处理

- 默认只调用 `list`，不调用 `add`、`update` 或 `batch-update`。
- 首次对真实项目运行时使用 `--dry-run --max-pages 1`。
- 单次页面上限遵循 CLI 的最大值 200。
- CLI 失败立即停止，不写入不完整批次。
- 批次原始 JSON 先归档，再生成页面。
- 默认遮盖常见邮箱、中国大陆手机号和身份证号；仅在受控环境中显式使用 `--no-redact-sensitive`。
- 不自动删除源端已不存在的页面；把删除检测作为人工审计任务。
