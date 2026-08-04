# APP 原型源文件映射

规范源目录：

- `../../docs/prototypes/app-design/`: copied from `/Users/jim-kevin/Worker/AI 库/ai-product-os/h5-call`.

这是此技能的规范 APP 原型源。它是一个 Vite/React/TypeScript 移动 H5 原型，包含源代码、包元数据、Vite/Tailwind/PostCSS 配置、公共资源、hooks、store 和页面组件。

原型源有意存放在 `docs/prototypes/` 下，而不在技能目录内。

迁移时排除：

- `node_modules/`
- `dist/`
- `.DS_Store`
- 临时构建/缓存文件

将此目录作为生成 APP/H5 原型时的实现示例。除非用户要求保留，否则不要复制一次性的业务文案、URL 或占位资源。
