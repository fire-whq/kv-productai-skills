# 管理后台 HTML 原型 AI 文件包

此目录是用于企业管理后台 UI 原型的平台无关 AI 上下文文件包。

## 文件

- `AI_INSTRUCTIONS.md`：优先提供给 AI 助手的简短说明文件。
- `DESIGN.md`：设计 Token、布局规则、页面配方、状态和质量门禁。
- `COMPONENTS.md`：可复用组件契约和页面组装模式。

## 使用方式

将整个目录提供给使用者。应将全部三个文件添加到其 AI 助手的项目知识、规则、记忆或自定义智能体上下文中。

推荐顺序：

1. Add `AI_INSTRUCTIONS.md`.
2. Add `DESIGN.md`.
3. Add `COMPONENTS.md`.

随后向助手输入：

```text
在本项目中使用管理后台 HTML 原型 AI 文件包。
生成或审查管理后台 UI 时，请遵循 AI_INSTRUCTIONS.md、DESIGN.md 和 COMPONENTS.md。
```

## 平台说明

- Cursor：将文件放在项目文档/规则区域，或在请求 UI 工作时作为上下文附上。
- WorkBuddy/OpenClaw/其他 IDE 智能体：将文件添加到项目知识或自定义智能体提示词中。
- Codex：原始技能版本可位于 `~/.codex/skills/admin-html-prototype`，但本文件包同样可作为普通项目上下文使用。

## 导出规则

分享时不要拆分这些文件。`AI_INSTRUCTIONS.md` 说明助手如何使用文件包，`DESIGN.md` 和 `COMPONENTS.md` 则提供实际规则。
