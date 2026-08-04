# 文档中文化实施计划

> **供自动化执行者使用：** 必须使用 `superpowers:subagent-driven-development`（推荐）或 `superpowers:executing-plans` 按任务逐项实施。步骤使用复选框记录进度。

**目标：** 将 `docs/` 下的使用者说明转换为简体中文，同时保持命令、链接和技术标识可用。

**实施方式：** 逐份改写说明性自然语言，保留原有 Markdown 层级、代码块、文件路径和命令。以文本检查和人工复核共同确认中文化完整性及可执行内容未受损。

**技术栈：** Markdown、Git、`rg`

## 全局约束

- 标题、正文、列表与检查项使用简体中文。
- 保留代码块、命令、文件路径、配置键、环境变量、版本号、链接地址和标识符。
- 保留 `ProductAI`、`WorkBuddy`、`Codex`、`TAPD`、`SQLite`、`Markdown` 与 GitHub 等专有名称。
- 不修改历史事实、命令参数或文件名。

---

### 任务一：中文化流程与安装文档

**文件：**
- 修改：`docs/contribution-flow.md`
- 修改：`docs/install-codex.md`
- 修改：`docs/install-workbuddy.md`
- 修改：`docs/publication-checklist.md`
- 修改：`docs/update-flow.md`

**输入：** 现有 Markdown 文档及全局约束。

**输出：** 五份中文说明文档，保留全部命令和文件引用。

- [ ] **步骤一：改写贡献与安装说明**

将所有说明性标题、段落和列表改为自然简体中文；保留 `SKILL.md`、`references/`、`~/.codex/skills` 及全部代码块原样。

- [ ] **步骤二：改写发布与更新流程**

将检查项和流程步骤改为简体中文；保留 `python3` 命令、脚本路径、`--apply` 参数和镜像名称原样。

- [ ] **步骤三：检查 Markdown 与可执行内容**

运行：`git diff --check`

预期：命令返回成功，且没有空白或 Markdown 格式错误。

### 任务二：中文化历史记录并检查术语

**文件：**
- 修改：`docs/update-history.md`

**输入：** 历史记录中的时间、文件名、命令、产品名称和更新事实。

**输出：** 不改变历史事实的中文更新记录。

- [ ] **步骤一：逐节翻译历史记录**

翻译所有标题、日期描述和事项说明；保留提交含义、版本号、脚本名、端口号、目录、技能标识与产品名称。

- [ ] **步骤二：检查剩余英文**

运行：`rg -n --glob '*.md' '[A-Za-z]{4,}' docs`

预期：结果只包含代码、路径、命令、标识符或已明确保留的专有名称；不得出现英文自然语言句子或标题。

- [ ] **步骤三：人工复核术语一致性**

确认“技能”“镜像同步”“工作台”“发布”“验证”等术语在六份文档中的表述一致，且 Markdown 链接与代码块保持完整。

### 任务三：记录中文优先规范并提交

**文件：**
- 新增：`docs/superpowers/specs/2026-08-03-docs-chinese-localization-design.md`
- 新增：`docs/superpowers/plans/2026-08-03-docs-chinese-localization.md`
- 修改：`docs/contribution-flow.md`
- 修改：`docs/install-codex.md`
- 修改：`docs/install-workbuddy.md`
- 修改：`docs/publication-checklist.md`
- 修改：`docs/update-flow.md`
- 修改：`docs/update-history.md`

**输入：** 任务一和任务二的文档修改。

**输出：** 可审计的中文化规范、实施计划与翻译提交。

- [ ] **步骤一：最终检查**

运行：`git diff --check && git status --short`

预期：格式检查通过，状态只列出本计划中规定的文件。

- [ ] **步骤二：创建提交**

运行：`git add docs && git commit -m "docs: localize repository documentation to Chinese"`

预期：生成包含规范、计划和六份中文文档的本地提交。
