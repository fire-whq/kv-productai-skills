# Release Note Format

Use the same concise Markdown style as the provided version update sample, but replace product-specific headings with the actual target product.

## Structure

```markdown
# <product> <version> 版本更新说明

## 版本更新说明

> **版本号**：<version>
> **产品名称**：<product>
> **发布日期**：<国内、海外 yyyy年m月d日 or TBD>
> **SaaS 状态**：已上线
> **<APP/产品面> 状态**：已上线

> **简要说明**：<用 1-3 句话说明本版本主要变化和客户价值>

---

### APP 版本信息

**<APP/产品名称>**：

* 安卓最新版本号：<version>
* iOS 最新版本号：<version>
* 海外下载地址：<url>
* 国内下载地址：<url>

**<其他 APP/产品名称，可选>**：

* 安卓最新版本号：<version>
* iOS 最新版本号：<version>
* 海外下载地址：<url>

---

### 版本更新内容
```

For JimiLife release notes, add this block only after the APP release-information gate is completed. Use the four user-confirmed version numbers exactly as provided; do not derive them from the release version or substitute `TBD`. List each APP's store availability separately. If the user explicitly confirms that the version has no APP release, omit this block and the app-store availability block.

```markdown
### APP 版本信息

**JimiLife APP**：

* 安卓最新版本号：<JimiLife Android version>

* iOS 最新版本号：<JimiLife iOS version>

* 海外下载地址：[https://lifeapp.jimiiot.com/?appName=1005](https://lifeapp.jimiiot.com/?appName=1005)

* 国内下载地址：[https://lifeapp.jimicloud.com/?appName=1005](https://lifeapp.jimicloud.com/?appName=1005)

**LocPulse APP**：

* 安卓最新版本号：<LocPulse Android version>

* iOS 最新版本号：<LocPulse iOS version>

* 海外下载地址：[https://locpulse-app.heshnova.com/?appName=jm100001](https://locpulse-app.heshnova.com/?appName=jm100001)

**应用商店上架状态**：

* JimiLife：<已上架、审核中或不发布的应用商店及状态>

* LocPulse：<已上架、审核中或不发布的应用商店及状态>
```

Then add sections as needed. Omit sections with no customer-facing release content and number the remaining sections consecutively:

- `#### 一、APP 功能需求`
- `#### 二、SaaS 功能需求`
- `#### 三、BUG&问题修复`

Do not include an `内部功能` section, including empty "not found" text.

## Requirement Item Pattern

For feature requirements:

```markdown
**1. <需求标题>**【核心需求】

| 功能 | 说明 |
| --- | --- |
| **客户价值** | <客户能获得什么好处，销售可如何解释> |
| **适用对象** | <适用客户、设备、区域、APP/SaaS，未知则写 TBD 或通用> |
| **<能力点>** | <一句话说明> |

> 背景：<only when useful>

> 限制条件：<only when useful>

> UI 截图：待补充（<页面或功能标题>）
```

Rules:

- Keep `【核心需求】` only for user-visible major features or product launch highlights.
- Use a two-column table for feature points when there are two or more points.
- Use a simple paragraph when the item is small.
- Do not embed flowcharts, prototype images, or Wiki inline images in the generated document.
- When a feature needs UI evidence, add only `> UI 截图：待补充（<页面或功能标题>）` after the item so the user can manually add screenshots later.
- Include firmware versions, app visibility conditions, whitelist rules, region/node limits, role limits, or delayed availability as blockquotes.
- If TAPD status says shipped but the requirement text says "temporarily unavailable" or similar, keep the caveat.
- Do not add any `（ID<id>）`, `（关联 ID<id>）`, story id, bug id, or wiki id suffix to headings. If an item is only derived from another requirement, write a clean customer-facing heading without the association suffix.

For bug fixes:

```markdown
#### 三、BUG&问题修复

| 序号 | 问题 | 状态 |
| --- | --- | --- |
| 1 | <问题> | <已修复 or TAPD 状态> |
```

Rules:

- Include TAPD defects whose `缺陷发现阶段` is `生产`.
- Include defect-to-requirement stories where `bug_id` is non-empty and not `0`/`null`, or where the title contains `Bug转需求` / `缺陷转需求`.
- Merge duplicate rows when a defect-to-requirement story points to a production-stage defect already included from `bug list`.
- Use the user-visible problem summary as the `问题`; do not copy full reproduction steps unless they are needed to understand the fix.
- Do not include a `来源` column or source IDs in the generated table.
- Map TAPD `closed` / `已关闭` to `已修复`.
- Omit rejected/已驳回 defects or requirements from `BUG&问题修复`.
- If the defect phase cannot be verified from TAPD output, mark the row as `待确认（缺陷发现阶段未返回）` instead of assuming it is production.

## Classification Guide

- APP 功能需求: mobile app UX, device pages, Bluetooth flows, login/registration, map selection, notifications shown in APP.
- SaaS 功能需求: backend/admin/product configuration, PaaS/SaaS protocol parsing, server-side feature switches, message dispatch, web management pages.
- BUG&问题修复: defect corrections, copy fixes, inconsistent state fixes, failure handling fixes.
- BUG&问题修复 also includes TAPD bugs whose discovery phase is `生产` and TAPD stories converted from defects.

If one TAPD requirement spans APP and SaaS, place it under the primary user-facing surface and mention backend support in its table. Split only when the Wiki evidence clearly describes independent APP and SaaS deliverables.

Do not output internal-only testing, hidden developer modes, whitelist-only tooling, diagnostics, or data collection as an `内部功能` release section. If such items have no customer-visible change, leave them out of the generated document.

## Writing Style

- Write for sales, customer success, and customers. The document should help them quickly understand what changed, why it matters, who can use it, and what to注意.
- Prefer release-note language over PRD language: what changed, where users see it, what customer value it creates, and what constraints matter.
- Use simple Chinese and short sentences. Avoid professional jargon, internal system names, raw field names, class names, protocol details, API names, and implementation terms unless they affect customer use.
- When a technical term is unavoidable, explain it once in plain language, for example `设备无线升级（OTA）` or `蓝牙辅助连接（用于近距离配网/唤醒）`.
- Convert technical details into customer-facing meaning:
  - "新增字段/接口/协议" -> "支持展示/配置/同步某类信息";
  - "服务端策略/开关" -> "可按客户或设备场景灵活开启";
  - "兼容某固件版本" -> "仅适用于指定固件及以上设备".
- If a requirement is customer-specific, mention the customer or customer type only when Wiki/TAPD evidence supports it. Otherwise use `销售、客户（通用版）`.
- Do not include full acceptance criteria, task breakdowns, internal debates, or raw TAPD fields.
- Keep IDs only in internal validation notes for traceability. Do not show requirement/story IDs in feature headings.
- Use `TBD` for missing non-APP release metadata, such as dates. Never use it for APP versions or app-store availability after the APP release-information gate; request the missing information instead.
- Do not include `内部功能`, `版本进度`, `目标客户/读者`, or `证据与校验记录` sections/fields in the generated document.
- Default SaaS, APP, and named product-surface statuses to `已上线` unless the user or evidence provides a different value.
