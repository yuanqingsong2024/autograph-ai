# 主题与 CSS 架构深度重构实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Each step is independently verifiable.

**Goal:** 在保持现有视觉效果基本不变的前提下，建立单一主题变量契约、拆分暗色主题巨石文件，并逐步收敛页面级暗色覆盖。

**Architecture:** `frontend/src/styles/index.css` 继续作为唯一全局入口；设计系统负责原始色板和语义变量，主题层负责亮/暗主题变量，Element Plus、通用组件和页面覆盖按层级分文件。旧变量先保留兼容别名，页面级覆盖只在对应组件迁移并验证后删除。

**Tech Stack:** Vue 3、Vite、TypeScript、Element Plus、CSS custom properties、PostCSS/Vite CSS bundling。

## Global Constraints

- 视觉基本不变：本阶段不重新设计产品整体视觉风格。
- 不一次性删除页面级覆盖文件。
- 不改变主题偏好存储、系统主题监听和主题切换交互。
- CSS 入口保持 `frontend/src/styles/index.css`。
- 每个 CSS 批次完成后运行 `npx vue-tsc --noEmit` 和 `npm run build`。
- 后端相关改动完成后运行 `python3 -m pytest tests -q --disable-warnings`。
- 不新增硬编码颜色；兼容变量必须指向语义变量。
- 不提交构建产物、`.mimosa` 状态目录或计划文件以外的生成噪音。

---

## 当前文件职责地图

- `frontend/src/styles/design-system/colors.css`：HSL 色板和第一套语义变量。
- `frontend/src/styles/tokens/colors.css`：Element Plus/历史 CSS 兼容变量和大量色阶。
- `frontend/src/styles/themes/theme-base.css`：当前未由 `index.css` 直接加载的历史主题基础文件，需要先确认消费者后处理。
- `frontend/src/styles/themes/light.css`：当前未由 `index.css` 直接加载的亮色历史文件，需要先确认消费者后处理。
- `frontend/src/styles/themes/dark-unified.css`：8681 行暗色主题巨石文件，当前由 `index.css` 直接加载。
- `frontend/src/styles/components/dark-theme-unified.css`：929 行组件级暗色覆盖。
- `frontend/src/styles/pages/data-collection-dark-theme.css`：2463 行数据采集页面级暗色覆盖。
- `frontend/src/styles/index.css`：全局 CSS import 入口和历史工具类/Element Plus 覆盖。
- `frontend/src/utils/theme-system.ts`：主题偏好、系统主题监听、DOM class 和 meta 管理。
- `frontend/src/config/theme.ts`：历史 JavaScript 主题配置类，需要在后续阶段确认是否仍有独立消费者。

---

## Task 1: 建立主题契约测试和变量清单

**Files:**
- Create: `frontend/src/styles/theme-contract.css`
- Create: `frontend/src/styles/__tests__/theme-contract.test.ts`（若项目当前没有 CSS 测试运行器，则改为 Node 静态断言脚本 `frontend/scripts/verify-theme-contract.mjs`）
- Modify: `frontend/src/styles/design-system/index.css`
- Modify: `frontend/src/styles/design-system/colors.css`
- Modify: `frontend/src/styles/tokens/colors.css`

**Interfaces:**
- Produces semantic variables: `--surface-page`, `--surface-card`, `--surface-elevated`, `--text-primary`, `--text-secondary`, `--text-tertiary`, `--border-default`, `--border-subtle`, `--action-primary`, `--status-success`, `--status-warning`, `--status-danger`, `--shadow-card`, `--glass-background`.
- Preserves existing compatibility variables such as `--color-bg-page`, `--color-text-primary`, `--theme-bg-*` through aliases.

- [ ] **Step 1: Write the failing contract check**

```ts
import { readFileSync } from "node:fs";

const css = readFileSync("src/styles/theme-contract.css", "utf8");

for (const name of [
  "--surface-page",
  "--surface-card",
  "--text-primary",
  "--border-default",
  "--action-primary",
  "--glass-background",
]) {
  if (!css.includes(name)) throw new Error(`missing theme variable: ${name}`);
}
```

- [ ] **Step 2: Run the check and verify it fails because the contract file does not exist**

Run: `node scripts/verify-theme-contract.mjs`

Expected: FAIL with a missing-file or missing-variable error.

- [ ] **Step 3: Add the semantic contract**

Define light values in `:root` and dark overrides in the canonical selector block. Map legacy variables to the new names, for example:

```css
:root {
  --surface-page: var(--color-bg-page);
  --surface-card: var(--color-bg-base);
  --surface-elevated: var(--color-bg-overlay);
  --text-primary: var(--color-text-primary);
  --text-secondary: var(--color-text-regular);
  --text-tertiary: var(--color-text-secondary);
  --border-default: var(--color-border-base);
  --border-subtle: var(--color-border-lighter);
  --action-primary: var(--color-primary-500);
  --status-success: var(--color-success-500);
  --status-warning: var(--color-warning-500);
  --status-danger: var(--color-danger-500);
  --shadow-card: var(--shadow-md, var(--color-shadow-base));
  --glass-background: var(--gradient-glass);
}

html.dark,
[data-theme="dark"] {
  --surface-page: var(--color-bg-page);
  --surface-card: var(--color-bg-base);
  --surface-elevated: var(--color-bg-overlay);
}
```

- [ ] **Step 4: Load the contract exactly once from `design-system/index.css`**

Place `@import "../theme-contract.css";` after `colors.css` and before component imports. Do not add another direct import in `index.css`.

- [ ] **Step 5: Run the contract check, type check, and build**

Run: `node scripts/verify-theme-contract.mjs && npx vue-tsc --noEmit && npm run build`

Expected: all commands pass; no page CSS is deleted in this task.

- [ ] **Step 6: Commit the isolated contract change**

```bash
git add frontend/src/styles/theme-contract.css frontend/src/styles/design-system/index.css frontend/src/styles/design-system/colors.css frontend/src/styles/tokens/colors.css frontend/scripts/verify-theme-contract.mjs
git commit -m "refactor(ui): establish semantic theme contract"
```

---

## Task 2: Make theme-base/light ownership explicit

**Files:**
- Modify: `frontend/src/styles/index.css`
- Modify: `frontend/src/styles/themes/theme-base.css`
- Modify: `frontend/src/styles/themes/light.css`
- Modify: `frontend/scripts/css-code-split-config.js`
- Test: `frontend/scripts/verify-theme-contract.mjs`

**Interfaces:**
- `index.css` remains the runtime CSS entry.
- No runtime consumer may depend on an unimported file without an explicit comment and static check.

- [ ] **Step 1: Add a static import graph assertion**

The assertion must parse `index.css` imports and verify that every active theme variable source is either imported by the graph or explicitly marked as an inactive legacy file. It must fail if `theme-base.css` or `light.css` are accidentally assumed to be active without an import.

- [ ] **Step 2: Run the assertion and record the current result**

Run: `node scripts/verify-theme-contract.mjs`

Expected current result: it reports `theme-base.css` and `light.css` as legacy/unloaded files, not as active sources.

- [ ] **Step 3: Choose one canonical path without changing behavior**

Use `design-system/colors.css` + `theme-contract.css` as the active source. Keep `theme-base.css` and `light.css` out of the runtime import graph for this task, add a header comment identifying them as legacy compatibility references, and remove their entries from `css-code-split-config.js` only if that script is confirmed not to run in the build.

- [ ] **Step 4: Run `npx vue-tsc --noEmit` and `npm run build`**

Expected: no visual-layer compile or bundling regression.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/styles/index.css frontend/src/styles/themes/theme-base.css frontend/src/styles/themes/light.css frontend/scripts/css-code-split-config.js frontend/scripts/verify-theme-contract.mjs
git commit -m "refactor(ui): clarify active theme sources"
```

---

## Task 3: Split dark-unified.css without changing selectors or values

**Files:**
- Create: `frontend/src/styles/themes/dark/variables.css`
- Create: `frontend/src/styles/themes/dark/element-plus.css`
- Create: `frontend/src/styles/themes/dark/components.css`
- Create: `frontend/src/styles/themes/dark/pages.css`
- Create: `frontend/src/styles/themes/dark/accessibility.css`
- Create: `frontend/src/styles/themes/dark/index.css`
- Modify: `frontend/src/styles/index.css`
- Preserve temporarily: `frontend/src/styles/themes/dark-unified.css`

**Interfaces:**
- `themes/dark/index.css` is the only new active dark-theme import.
- Each split file contains complete CSS rules; no selector may be split between files.
- `dark-unified.css` remains available as a rollback reference until the new bundle is verified.

- [ ] **Step 1: Write a rule inventory script**

Create `frontend/scripts/split-dark-theme-inventory.mjs` that reads `dark-unified.css`, classifies blocks by existing section headings, and writes a deterministic inventory containing source line ranges and destination file names. It must not alter source CSS.

- [ ] **Step 2: Run inventory and verify expected sections**

Run: `node scripts/split-dark-theme-inventory.mjs`

Expected sections include MessageBox/Element Plus, global component rules, page-specific rules, text optimization, accessibility and reduced-motion rules.

- [ ] **Step 3: Move rules mechanically by section**

Use the inventory to copy complete blocks:

- `variables.css`: token import and dark variable declarations only.
- `element-plus.css`: MessageBox, input, select, table, dropdown, dialog, tooltip, pagination, loading, empty and other Element Plus selectors.
- `components.css`: cards, stats, page header, tags, navigation and component-specific selectors.
- `pages.css`: AI generation, publishing, settings, dashboard, data collection and page containers.
- `accessibility.css`: print, high-contrast, reduced-motion, focus-visible and accessibility helpers.

Do not normalize colors or selectors during this task; visual equivalence comes first.

- [ ] **Step 4: Replace the active import in `index.css`**

Change:

```css
@import "./themes/dark-unified.css";
```

to:

```css
@import "./themes/dark/index.css";
```

- [ ] **Step 5: Add a temporary CSS rule-count/hash comparison**

The verification script must compare normalized rule counts and report selectors present only in the old bundle or only in the new bundle. The first migration may permit only known ordering differences; any missing selector fails the check.

- [ ] **Step 6: Run all frontend checks**

Run: `node scripts/split-dark-theme-inventory.mjs && npx vue-tsc --noEmit && npm run build`

Expected: no missing-selector report and successful build.

- [ ] **Step 7: Commit the split**

```bash
git add frontend/src/styles/themes/dark frontend/src/styles/index.css frontend/scripts/split-dark-theme-inventory.mjs

git commit -m "refactor(ui): split dark theme styles by responsibility"
```

---

## Task 4: Migrate high-traffic shared components to semantic variables

**Files:**
- Modify: `frontend/src/layout/components/Navbar.vue`
- Modify: `frontend/src/layout/components/Sidebar.vue`
- Modify: `frontend/src/styles/components/buttons.css`
- Modify: `frontend/src/styles/components/cards.css`
- Modify: `frontend/src/styles/components/forms.css`
- Test: `frontend/scripts/verify-theme-contract.mjs`

**Interfaces:**
- Components use semantic variables from Task 1.
- Component-specific variables are allowed only when a shared semantic variable cannot express the behavior.

- [ ] **Step 1: Add a static hardcoded-color regression check**

The script must scan the targeted component styles and fail for new hex/rgb color literals outside the design-system/token files. Existing platform-brand colors must be explicitly allowlisted by selector or variable declaration, not silently ignored.

- [ ] **Step 2: Run the check and record the baseline**

Expected: baseline identifies current literals in targeted files.

- [ ] **Step 3: Replace literals with semantic variables**

Use `--surface-*`, `--text-*`, `--border-*`, `--action-primary`, `--status-*`, `--glass-background` and shadow variables. Preserve gradients and platform brand colors by defining them once in the token layer.

- [ ] **Step 4: Verify both theme selector paths**

Use a static assertion that every changed selector has a light fallback and a dark variable path; do not add another independent `.dark` color block.

- [ ] **Step 5: Run type check and build**

Run: `npx vue-tsc --noEmit && npm run build`

- [ ] **Step 6: Commit**

```bash
git add frontend/src/layout/components/Navbar.vue frontend/src/layout/components/Sidebar.vue frontend/src/styles/components/buttons.css frontend/src/styles/components/cards.css frontend/src/styles/components/forms.css frontend/scripts/verify-theme-contract.mjs
git commit -m "refactor(ui): migrate shared components to semantic theme tokens"
```

---

## Task 5: Migrate DataCollection scoped styles before deleting page overrides

**Files:**
- Modify: `frontend/src/views/DataCollection/components/CollectionForm.vue`
- Modify: `frontend/src/views/DataCollection/components/CollectionHistory.vue`
- Modify: `frontend/src/views/DataCollection/components/CollectionProgress.vue`
- Modify: `frontend/src/views/DataCollection/components/CollectionMethodDialog.vue`
- Modify: `frontend/src/styles/pages/data-collection-dark-theme.css`
- Modify: `frontend/src/styles/components/collection-form-themes.css`
- Test: `frontend/scripts/verify-theme-contract.mjs`

**Interfaces:**
- Existing component class names and props remain unchanged.
- Page-level styles may be removed only when the static selector inventory proves no remaining consumer.

- [ ] **Step 1: Add a page override inventory**

Extend `verify-theme-contract.mjs` to list each selector in the two DataCollection override files and the matching component/template class. A selector with no component consumer is reported for review, not automatically deleted.

- [ ] **Step 2: Run inventory before editing**

Run: `node scripts/verify-theme-contract.mjs`

Expected: a baseline report of duplicate selectors and unmatched rules.

- [ ] **Step 3: Migrate one component group at a time**

For each component, replace local color/background/border literals with semantic variables. Keep scoped structure and interactions unchanged. Add any truly page-specific variable under a `--collection-*` namespace in the theme contract.

- [ ] **Step 4: Run frontend type check and build after each component group**

Run: `npx vue-tsc --noEmit && npm run build`

Expected: pass after each group; do not proceed if a group changes build output unexpectedly without review.

- [ ] **Step 5: Remove only proven duplicate rules**

Delete a page-level rule only when the component now supplies the same behavior and the inventory shows no other consumer. Preserve teleport/global Element Plus rules.

- [ ] **Step 6: Commit each component group separately**

```bash
git add frontend/src/views/DataCollection frontend/src/styles/pages/data-collection-dark-theme.css frontend/src/styles/components/collection-form-themes.css frontend/scripts/verify-theme-contract.mjs
git commit -m "refactor(ui): migrate datacollection theme overrides"
```

---

## Task 6: Consolidate theme selectors and legacy files

**Files:**
- Modify: `frontend/src/utils/theme-system.ts`
- Modify: `frontend/src/config/theme.ts`
- Modify: `frontend/src/styles/themes/theme-transition.css`
- Modify: `frontend/src/styles/theme-layout-stability.css`
- Modify: `frontend/src/styles/index.css`
- Remove only after inventory proves unused: `frontend/src/styles/themes/theme-base.css`, `frontend/src/styles/themes/light.css`

**Interfaces:**
- `themeUtils.switchTheme`, `getCurrentTheme`, `getEffectiveTheme`, `isDark`, `isLight`, `isAuto` keep their current signatures.
- `html.dark` is the canonical selector; compatibility classes remain until Task 5 inventory is clean.

- [ ] **Step 1: Add a theme state test/DOM contract**

Verify that switching to dark produces `html.dark`, `body.dark`, `html.theme-dark`, `body.theme-dark`, and the correct meta color; switching to light removes dark classes. Use the existing theme manager test setup or add a minimal DOM test harness.

- [ ] **Step 2: Run the test before changes**

Expected: existing behavior passes; this protects the public theme API.

- [ ] **Step 3: Remove duplicate JS variable writes**

Keep `ThemeSystemManager` as the state coordinator. Move visual values into CSS variables and reduce `ThemeConfig` to compatibility helpers only when its consumers have been migrated.

- [ ] **Step 4: Consolidate selectors in new modules**

Use `html.dark` and `[data-theme="dark"]` at the theme-variable layer; avoid adding new `body.dark` rules. Existing page exceptions are migrated in Task 5.

- [ ] **Step 5: Run DOM contract, type check, build and backend tests**

Run:

```bash
npx vue-tsc --noEmit
npm run build
cd ../backend && python3 -m pytest tests -q --disable-warnings
```

- [ ] **Step 6: Remove legacy files only after zero active consumers**

Run the import graph check and delete only files with no runtime or build-time consumers. Update `css-code-split-config.js` and documentation in the same change.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/utils/theme-system.ts frontend/src/config/theme.ts frontend/src/styles frontend/scripts/verify-theme-contract.mjs

git commit -m "refactor(ui): consolidate theme selectors and legacy sources"
```

---

## Task 7: Final verification and documentation

**Files:**
- Modify: `docs/optimization/CSS_THEME_OPTIMIZATION.md`
- Modify: `frontend/OPTIMIZATION_PLAN.md`
- Modify: `frontend/scripts/verify-theme-contract.mjs`
- Test: `frontend/scripts/verify-theme-contract.mjs`

- [ ] **Step 1: Update the documentation with actual active imports**

Record the final CSS import graph, canonical variables, compatibility aliases, retained page overrides and removal criteria. Do not claim files are removed unless they are absent from the runtime graph.

- [ ] **Step 2: Run the complete verification set**

```bash
cd frontend
node scripts/verify-theme-contract.mjs
npx vue-tsc --noEmit
npm run build
cd ../backend
python3 -m compileall -q backend
python3 -m pytest tests -q --disable-warnings
```

Expected: all commands exit 0; backend test summary records passed/skipped/xfail counts; any build warnings are documented separately from failures.

- [ ] **Step 3: Check the final diff**

```bash
git diff --check
git status --short
```

Expected: no whitespace errors; generated `.mimosa` state and build output are not included in source commits.

- [ ] **Step 4: Commit documentation and verification scripts**

```bash
git add docs/optimization/CSS_THEME_OPTIMIZATION.md frontend/OPTIMIZATION_PLAN.md frontend/scripts/verify-theme-contract.mjs
git commit -m "docs(ui): document consolidated theme architecture"
```

---

## First implementation slice

The first independently useful slice is **Task 1 only**:

1. Add semantic theme contract and static verification.
2. Load it once from `design-system/index.css`.
3. Keep all existing page overrides and `dark-unified.css` unchanged.
4. Run `node scripts/verify-theme-contract.mjs`, `npx vue-tsc --noEmit`, and `npm run build`.

This slice can be reviewed or reverted without touching page behavior. Tasks 2–7 proceed only after this slice remains visually and technically stable.
