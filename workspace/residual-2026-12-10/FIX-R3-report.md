# FIX-R3 · 修 `@click` 无括号导致事件对象污染函数实参（4 处）+ 机械门禁

- **任务**：`t_fa95fb98` · FIX-R3
- **分支**：`wt/FIX-R3`（worktree `/Volumes/software/new-code/autograph.ai/.worktrees/t_fa95fb98`）
- **基线 HEAD**：`bdd47f24`（已含 FIX-R1 `60631d2f` / FIX-R2，⛔ 未再合并任何分支）
- **执行人**：frontend
- **产出路径**：本文件
- **新增门禁脚本**：`frontend/scripts/check-unparenthesized-handlers.mjs`
- **新增用例**：`frontend/src/test/__tests__/fixR3UnparenthesizedHandlers.spec.ts`（静态门禁，13 例）
  ＋ `frontend/src/views/GEO/__tests__/fixR3EventPollutionRuntime.spec.ts`（运行时，4 例）

---

## 0. 结论速览

| # | 缺陷 | 根因 | 修复位置 | 状态 |
|---|------|------|----------|------|
| ① | **GeoCitability URL 模式恒 422**（QA-R2 N-新3 P0） | 模板 `@click="analyzeUrl"` 无括号 ⇒ MouseEvent 落入 `forceRefresh` ⇒ `force_refresh` 非布尔 ⇒ 后端 `bool` 校验 422 | `views/GEO/GeoCitability.vue` | ✅ 已修 + 变异鉴别 |
| ② | **GeoCitability 文本模式同型缺陷** | 模板 `@click="analyzeText"` 无括号 | `views/GEO/GeoCitability.vue` | ✅ 已修 + 变异鉴别 |
| ③ | **AIVisibilityResults 详情「重试」必失败** | 模板 `@click="loadDetail"` 无括号 ⇒ MouseEvent 当 `trackerId` ⇒ `getTrackerDetail(MouseEvent)` ID 非法 | `views/GEO/AIVisibilityResults.vue` | ✅ 已修 + 变异鉴别 |
| ④ | **AIVisibilityResults 结果「重试」必失败** | 模板 `@click="loadResults"` 无括号 ⇒ 第一个实参就错 | `views/GEO/AIVisibilityResults.vue` | ✅ 已修 + 变异鉴别 |
| ⑤ | **机械门禁**（防再犯） | —— | `scripts/check-unparenthesized-handlers.mjs` + 2 个 spec | ✅ 已落地，自证有鉴别力 |

**门禁三绿**：`vue-tsc --noEmit` **rc=0** · `vitest run` **122 文件 / 1235 passed / 3 skipped / 0 failed** · `vite build` **rc=0（built in 6.97s）**。
**机械门禁自证**：把 4 处改回无括号 ⇒ **rc=1，报红 4 处**；还原 ⇒ **rc=0，转绿**。
⛔ `ImageDisplay.vue` **git diff 为空**（一个字节都没动）。
⛔ 未部署线上（按编排方要求，部署由编排方在复核后执行）。

---

## 1. 逐项修复详述

### 1.1 缺陷原理（与 FIX-R1 的 C-S2 同型）

Vue 模板中**无括号**的方法引用会把 `MouseEvent` / `KeyboardEvent` 作为第一个实参传入：

```vue
@click="analyzeUrl"        ← 无括号 ⇒ analyzeUrl(MouseEvent)
@keydown.enter.ctrl="sendMessage"   ← 无括号 ⇒ sendMessage(KeyboardEvent)
```

而函数签名是 `analyzeUrl(forceRefresh = false)` —— 事件对象落进 `forceRefresh` ⇒ 请求体里
`force_refresh` 不是布尔值 ⇒ 后端 `GEOScoreRequest.force_refresh: bool` 校验失败 ⇒ **422**。

后端侧证据（`backend/routers/geo_score.py`）：

```python
class GEOScoreRequest(BaseModel):
    url: str = Field(..., description="要分析的 URL")
    include_sentences: bool = Field(True, ...)
    force_refresh: bool = Field(False, description="强制刷新，绕过缓存")   # ← 必须是 bool
```

### 1.2 四处修复的前后对照

#### ① ② `views/GEO/GeoCitability.vue`

| | 修复前 | 修复后 |
|---|---|---|
| 模板（URL） | `:42  @click="analyzeUrl"` | `:42  @click="analyzeUrl()"` |
| 模板（文本） | `:63  @click="analyzeText"` | `:63  @click="analyzeText()"` |

函数签名与防御（照 FIX-R1 C-S2 的修法：模板带括号 **+** 函数内 `typeof` 防御）：

```ts
// 修复前
async function analyzeUrl(forceRefresh = false) {
  ...
  const response = await geoScore.analyze({
    url: inputUrl.value,
    force_refresh: forceRefresh          // ← 可能是 MouseEvent
  });

// 修复后
async function analyzeUrl(forceRefresh: unknown = false) {
  if (!inputUrl.value.trim()) return;

  // FIX-R3：入参类型防御 —— 模板必须写 `analyzeUrl()`（带括号）。
  // 若写成 `@click="analyzeUrl"`（无括号），Vue 会把 MouseEvent 当作第一个实参传入，
  // ⇒ force_refresh 收到 MouseEvent ⇒ 后端 422（QA-R2 N-新3 P0）。
  // 这里的 `typeof` 防御保证即便将来又漏了括号，也不会把事件对象发给后端。
  const forceRefreshFlag = typeof forceRefresh === 'boolean' ? forceRefresh : false;
  ...
    const response = await geoScore.analyze({
      url: inputUrl.value,
      force_refresh: forceRefreshFlag     // ← 恒为布尔
    });
```

文本模式同理（`analyzeText(forceRefresh: unknown = false)` + `typeof` 防御）。
⛔ 注意：`analyzeText` 目前**不消费** `forceRefresh`（正文接口只收 `content` / `label`），
所以 ② 的缺陷是**潜伏型**（不产生 422，但语义已错、随时会因接口改动而爆）。这正是需要机械门禁的理由。

#### ③ ④ `views/GEO/AIVisibilityResults.vue`

模板：

```diff
- <el-button size="small" @click="loadDetail">重试</el-button>
+ <el-button size="small" @click="retryDetail">重试</el-button>

- <el-button size="small" @click="loadResults">重试</el-button>
+ <el-button size="small" @click="retryResults">重试</el-button>
```

新增两个**无参**handler，从**当前上下文**取 ID（⛔ 不用 `$event` 凑 —— `$event` 是 MouseEvent，不是 ID）：

```ts
/**
 * FIX-R3：详情「重试」按钮。
 *
 * 根因：模板此前写 `@click="loadDetail"`（无括号）⇒ Vue 把 MouseEvent 当作
 * `trackerIdValue` 传给 loadDetail ⇒ getTrackerDetail(MouseEvent) ⇒ 请求 ID 非法
 * ⇒ 重试必失败。
 *
 * 修法：模板改调无参的 retryDetail，由它从**当前上下文**取 trackerId
 * （⛔ 不用 $event 凑 —— $event 是 MouseEvent，不是 ID）。
 */
function retryDetail(): void {
  if (trackerId.value) void loadDetail(trackerId.value);
}

/**
 * FIX-R3：结果「重试」按钮。同 retryDetail：
 * 必须传当前上下文的 trackerId + selectedRunId，⛔ 不能传 $event。
 */
function retryResults(): void {
  if (trackerId.value && selectedRunId.value)
    void loadResults(trackerId.value, selectedRunId.value);
}
```

`trackerId` 取自路由参数（`const trackerId = computed(() => Number(route.params.trackerId))`），
`selectedRunId` 取自当前选中的 run —— 两者都在模板上下文中**可取到**，⛔ 未使用 `$event` 兜底。

函数内另加**入参类型防御**（第二层保险）：

```ts
async function loadDetail(trackerIdValue: number): Promise<void> {
  ...
  try {
    // FIX-R3：入参类型防御 —— 若模板再写成无括号绑定（`@click="loadDetail"`），
    // Vue 会把 MouseEvent 当作 trackerIdValue 传进来 ⇒ 请求 ID 非法 ⇒ 重试必失败。
    // 这里显式校验：非有限数字一律视为无效，直接走错误分支，绝不拿事件对象发请求。
    if (!Number.isFinite(trackerIdValue)) {
      detailError.value = "追踪器加载失败：追踪器 ID 非法";
      return;
    }
    const detail = await getTrackerDetail(trackerIdValue);
```

```ts
async function loadResults(trackerIdValue: number, runId: number): Promise<void> {
  ...
  try {
    // FIX-R3：入参类型防御 —— 模板若写成无括号绑定（`@click="loadResults"`），
    // Vue 会把 MouseEvent 当作第一个实参传入 ⇒ 请求 ID 非法 ⇒ 重试必失败。
    if (!Number.isFinite(trackerIdValue) || !Number.isFinite(runId)) {
      resultsError.value = "结果加载失败：追踪器 ID 或运行 ID 非法";
      return;
    }
    const data = await getResults(trackerIdValue, runId, {
```

### 1.3 `ImageDisplay.vue` 为何不改

`components/ImageDisplay.vue` 的 4 处 `@click="retryLoad"`（**实际是 4 处，任务书列了 3 处**，
漏了 `:67` 的 `@click.stop="retryLoad"`）**不是缺陷**：

```ts
// frontend/src/components/ImageDisplay.vue:339
const retryLoad = async (event) => {
  ...
  event?.stopPropagation();     // ← 主动调用，靠事件对象阻止冒泡
  ...
  emit("retryLoad", event);
};
```

- 函数**首形参就是 `event`**，且函数体**主动调用** `event?.stopPropagation()` ⇒
  它**需要**那个事件对象 ⇒ 无括号绑定是**故意且正确**的。
- ⛔ 若给它加括号（`@click="retryLoad()"`），`event` 会变成 `undefined` ⇒
  `event?.stopPropagation()` 不再执行 ⇒ **破坏 stopPropagation**（点击会冒泡到父层）⇒
  反而引入新缺陷。

**实测 `git diff` 为空**：

```console
$ cd /Volumes/software/new-code/autograph.ai/.worktrees/t_fa95fb98
$ git diff -- frontend/src/components/ImageDisplay.vue
(无输出 —— 文件一个字节都没动)
```

门禁对这 4 处的处理（`--explain` 实测输出）：

```
components/ImageDisplay.vue:23 @click="retryLoad" → 白名单（有意为之的无括号绑定）
components/ImageDisplay.vue:64 @click="retryLoad" → 白名单（有意为之的无括号绑定）
components/ImageDisplay.vue:67 @click.stop="retryLoad" → 白名单（有意为之的无括号绑定）
components/ImageDisplay.vue:113 @click="retryLoad" → 白名单（有意为之的无括号绑定）
```

> 注：`@load="handleImageLoad"` / `@error="handleImageError"` 同样不报，
> 但走的不是白名单而是**「首形参名为 event（作者有意接收事件对象）」**这条更本质的判据。
> 白名单只是双保险。

---

## 2. 机械门禁

### 2.1 用法

```bash
cd frontend
export PATH="$HOME/.local/bin:$PATH"

# 扫描（默认扫 frontend/src）
node scripts/check-unparenthesized-handlers.mjs

# 指定扫描根
node scripts/check-unparenthesized-handlers.mjs --root src

# 机器可读输出（CI 用）
node scripts/check-unparenthesized-handlers.mjs --json

# 打印被排除项及排除理由（调参 / 审阅误报时用）
node scripts/check-unparenthesized-handlers.mjs --explain
```

- **退出码**：`0` = 通过；`1` = 有违规（门禁红）；`2` = 用法 / IO 错误。
- 可直接挂进 CI：`node scripts/check-unparenthesized-handlers.mjs || exit 1`。

### 2.2 判据（三段式，缺一不可）

1. 模板里存在 `@事件[.修饰符]="标识符"` 形式的绑定（**无括号**、无点号、无表达式）；
2. 同文件 script 段里能找到该标识符的**函数定义**，且**第一个形参不是事件名**
   （`event` / `$event` / `e` / `evt` / `nativeEvent` / …）—— 即作者**并不想**接收事件对象；
3. **且该绑定实际拿到的第一个载荷确实是 DOM Event 对象** —— 由**发射方（emitter）**决定：
   - 原生 HTML 标签 ⇒ 任何 `@事件` 都是 DOM Event；
   - Element Plus 组件 ⇒ 读其源码 `emit(...)` 调用的**第一个实参**
     （`emit("click", evt)` 是事件；`emit("change", value)` 是业务载荷）；
   - 本地子组件 ⇒ 解析该子组件源码里的 `emit("evt", 第一个实参)`
     （脚本段 **+ 模板段**都扫 —— 本地组件常在模板里写 `@click="$emit('evt', arg)"`）；
   - 无法解析 ⇒ **不判定**（保守，不误报）。

**条件 3 是本门禁的关键**。若无条件 3，纯「签名有参 + 无括号」规则在全仓会报 **73 处**，
而其中绝大多数是**组件自定义事件携带业务载荷**（如 `@select="handleSelect"` 收到的是 `id`，
`@change="handleChange"` 收到的是选中值）—— 那是**正确写法**，全报即全废。
加上条件 3 后：**真阳性 4 处（= 待修清单全中），零误报**。

### 2.3 ⛔ 误报项说明（除 ImageDisplay 外）

**零误报**。全仓 235 个 `.vue` 扫描后，共 774 项无括号绑定被**排除**，真阳性恰好 4 处：

| 分类 | 数量 | 说明 |
|---|---|---|
| **判为缺陷** | **4** | = 待修清单 4 处，无一遗漏、无一多报 |
| 「函数无形参，事件对象传进去也无害」 | 567 | 如 `@click="goBack"` |
| 「发射方交付的是业务载荷（非 DOM Event）」 | 126 | 正确的无括号绑定（如 `@select="handleSelect"` 收到的是 `id`） |
| 「同文件内找不到函数定义（外部注入/组合式函数）」 | 49 | handler 来自 `useXxx()` 组合式函数，非本文件定义 ⇒ 不判定 |
| 「首形参名为 event（作者有意接收事件对象）」 | 16 | 正确的无括号绑定（如 ImageDisplay 的 `@load` / `@error`） |
| 「无法确定发射方载荷（保守不判定）」 | **8** | 见下逐条核验 |
| 「白名单（有意为之的无括号绑定）」 | 4 | ImageDisplay 的 4 处 `retryLoad` |
| 「形参为解构写法，无法判定」 | 4 | 保守不判定 |

合计 774 = 567 + 126 + 49 + 16 + 8 + 4 + 4。

**8 个「无法确定」项已逐个人工核验，全部为业务载荷或死绑定，无一隐藏缺陷**：

| 位置 | 绑定 | 发射方实际交付 | 结论 |
|---|---|---|---|
| `components/TemplateLibrary.vue:359` | `@apply="handleApplyFromPreview"` | `TemplatePreview` 的 `emit("apply", props.template, response)` | 业务载荷 |
| `views/CreationCenter/components/FloatingToolbar/HotTopicsContent.vue:2` | `@topic-click="handleTopicClick"` | `HotTopicsPanel` 的 `emit("topic-click", topic)` | 业务载荷 |
| `views/CreationCenter/index.vue:120` | `@send-to-publishing="handleSendToPublishing"` | `PublishingTab` 未声明/未发射该事件（死绑定） | 无害 |
| `views/CreationCenter/index.vue:143` | `@config-click="handleConfigClick"` | `FloatingToolbar` 只在 `defineEmits` 里**声明**了 `config-click`，源码中**从未真正 emit**（死绑定） | 无害 |
| `views/DataCollection/components/FloatingToolbar/HotTopicsPanel.vue:2` | `@topic-click="handleTopicClick"` | 共享 `HotTopicsPanel` 的 `emit("topic-click", topic)` | 业务载荷 |
| `views/DataCollection/index.vue:108` | `@view="viewData"` | `CollectionHistory` 在 `defineEmits` 里声明了 `view`，但源码中**从未真正 emit**；`viewData(row)` 形参名为 `row`（业务对象）⇒ 即便真发也传的是行数据 | 无害（业务载荷语义） |
| `views/UserProfile/index.vue:49` | `@save="handleProfileSave"` | `ProfileForm` 只声明/发射 `update:success` / `update:error`，**没有 `save`** ⇒ 死绑定 | 无害 |
| `views/UserProfile/index.vue:75` | `@update="handlePreferencesUpdate"` | `PreferencesPanel` 只声明/发射 `update:preferences`，**没有 `update`** ⇒ 死绑定 | 无害 |

> 这些项之所以判「未知」，是因为发射方解析没能定位到对应发射点：
> 本地组件或是 `defineAsyncComponent` 动态导入、或是只声明 `defineEmits` 而从未真正 emit。
> 门禁对它们**保守不判定**（宁漏不误杀），并已逐条人工核实 —— 无一隐藏缺陷。

### 2.4 自证输出（改坏 ⇒ 红 / 还原 ⇒ 绿）

**改坏**（把 4 处改回无括号）：

```console
$ node scripts/check-unparenthesized-handlers.mjs
[FIX-R3 门禁] 扫描 235 个 .vue 文件（根目录: .../frontend/src）
❌ 发现 4 处「无括号事件绑定 ⇒ 事件对象污染实参」缺陷：
   views/GEO/AIVisibilityResults.vue:108  <el-button> @click="loadDetail"  →  loadDetail(trackerIdValue)
      修法：模板写 @click="loadDetail()"，或在函数内加形参类型防御
   views/GEO/AIVisibilityResults.vue:292  <el-button> @click="loadResults"  →  loadResults(trackerIdValue, runId)
      修法：模板写 @click="loadResults()"，或在函数内加形参类型防御
   views/GEO/GeoCitability.vue:42  <el-button> @click="analyzeUrl"  →  analyzeUrl(forceRefresh)
      修法：模板写 @click="analyzeUrl()"，或在函数内加形参类型防御
   views/GEO/GeoCitability.vue:63  <el-button> @click="analyzeText"  →  analyzeText(forceRefresh)
      修法：模板写 @click="analyzeText()"，或在函数内加形参类型防御
$ echo $?
1
```

**还原**：

```console
$ node scripts/check-unparenthesized-handlers.mjs
[FIX-R3 门禁] 扫描 235 个 .vue 文件（根目录: .../frontend/src）
✅ 未发现「无括号事件绑定污染函数实参」缺陷
$ echo $?
0
```

### 2.5 用例的鉴别力（变异 ⇒ 打红 ⇒ 还原 ⇒ 转绿）

新增 2 个 spec，共 **17 例**：

**A. 静态门禁** `src/test/__tests__/fixR3UnparenthesizedHandlers.spec.ts`（13 例）

- 全仓扫描无违规（4 处已修）—— 回归保护；
- `ImageDisplay.vue` 的 `retryLoad` 不被误判 —— **且断言实际是 4 处不是 3 处**
  （编写时发现任务书清单漏了 `:67` 的 `@click.stop="retryLoad"`，已按实测修正）；
- **4 个变异用例**：把 `analyzeUrl()` / `analyzeText()` / `retryDetail` / `retryResults`
  分别改回无括号 ⇒ 门禁**必须报红** ⇒ 还原 ⇒ **必须转绿**；
- 单元级：形参解析（含解构 ⇒ null）、签名提取（function / 箭头 / 对象方法）、
  绑定提取（只取裸标识符）、`splitSfc` 穿透嵌套 `<template #slot>`、载荷分类。

**B. 运行时验证** `src/views/GEO/__tests__/fixR3EventPollutionRuntime.spec.ts`（4 例）

真的挂载组件、真的点按钮、真的断言**发出去的请求参数**：

| 用例 | 断言 |
|---|---|
| URL 模式点「开始分析」 | `geoScore.analyze` 收到的 `force_refresh` **`typeof === "boolean"`**（修复前是 MouseEvent ⇒ 422） |
| 文本模式点「开始分析」 | `analyzeText` 请求体只含 `content` / `label`，**⛔ 不含任何 Event 实例** |
| 详情「重试」 | `getTrackerDetail` 实参 **=== 7**（路由参数），`typeof === "number"`，**⛔ 全程无 MouseEvent 实参** |
| 结果「重试」 | `getResults` 实参 **=== 7 / === 101**，两个都是数字，**⛔ 非 Event** |

**变异鉴别实测**（把 4 处改回**修复前的原始形态**，即 `git show HEAD:` 版本）：

```console
$ npx vitest run src/views/GEO/__tests__/fixR3EventPollutionRuntime.spec.ts
× URL 模式：点「开始分析」⇒ force_refresh 是布尔值（不再是 MouseEvent）
× 详情「重试」⇒ getTrackerDetail 收到数字 trackerId（不是 MouseEvent）
× 结果「重试」⇒ getResults 收到数字 trackerId + runId
 Test Files  1 failed (1)
      Tests  3 failed | 1 passed (4)
```

失败详情正是 QA 报告的症状：

```
AssertionError: expected MouseEvent{ isTrusted: false, …(2), …(1) } to be 7
- Expected: 7
+ Received: MouseEvent { "isTrusted": false, "stopImmediatePropagation": [Function] }
```

```
AssertionError: expected 'object' to be 'number'
Expected: "number"
Received: "object"
```

> **文本模式那 1 例在原始代码上仍绿** —— 因为 `analyzeText` 从不消费 `forceRefresh`，
> 该缺陷**没有运行时症状**（潜伏型）。它由**静态门禁**与**函数内类型防御**覆盖，
> 不是用例漏洞。这一点在 §1.2 ② 已说明。

**⚠️ 用例编写中发现的一个坑（已修正）**：`el-button` 的 stub 最初写成
`@click="$emit('click')"`（不传事件对象）—— 此时**缺陷在用例里根本无法复现**，
用例会变成假绿。已改为 `@click="$emit('click', $event)"`（与 Element Plus `ElButton`
的 `emit('click', evt)` 语义一致），缺陷才得以复现。

---

## 3. 三套门禁的真实输出

### 3.1 `vue-tsc --noEmit`

```console
$ cd frontend
$ export PATH="$HOME/.local/bin:$PATH"
$ env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vue-tsc --noEmit
$ echo $?
0
```
（无任何输出 = 无类型错误）

### 3.2 `vitest run`（全量）

```console
$ env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vitest run
 Test Files  122 passed (122)
      Tests  1235 passed | 3 skipped (1238)
   Start at  01:03:29
   Duration  17.96s
```

（基线 FIX-R1 为 **120 文件 / 1218 passed / 3 skipped** ⇒ 本次 **+2 文件 / +17 例**，
即新增的 2 个 FIX-R3 spec 全部通过，**0 failed**。输出里另有若干
`Error: Not implemented: navigation` 的 jsdom 噪声，属基线既有现象，与本次改动无关。）

### 3.3 `vite build`

```console
$ rm -rf node_modules/.vite
$ env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vite build
...
✓ built in 6.97s
BUILD_EXIT=0
```

（⛔ `vite build` 必跑 —— `vue-tsc` 与 `vitest` **都不解析未被测试渲染的模板**，
模板语法错只有真实构建能暴露。）

### 3.4 机械门禁（本次新增，第四道）

```console
$ node scripts/check-unparenthesized-handlers.mjs
[FIX-R3 门禁] 扫描 235 个 .vue 文件（根目录: .../frontend/src）
✅ 未发现「无括号事件绑定污染函数实参」缺陷
$ echo $?
0
```

### 3.5 ESLint（附带确认，非验收项）

```console
$ npx eslint scripts/check-unparenthesized-handlers.mjs \
    src/test/__tests__/fixR3UnparenthesizedHandlers.spec.ts \
    src/views/GEO/__tests__/fixR3EventPollutionRuntime.spec.ts \
    src/views/GEO/GeoCitability.vue \
    src/views/GEO/AIVisibilityResults.vue
✖ 223 problems (0 errors, 223 warnings)
LINT_EXIT=0
```

- **0 errors**。3 个新增文件 **0 error / 0 warning**。
- 两个被改的 `.vue` 仍有 222 个 `prettier/prettier` warning —— 这是**文件基线就有的**
  （仓库里这两个文件本来就没按 prettier 格式化过）。⛔ **本次刻意没有对它们跑 `prettier --write`**：
  首次尝试时 `prettier --write GeoCitability.vue` 把整个文件重排成
  **432 insertions / 216 deletions**（把单引号全改成双引号、拆行全部重排），
  远超「修 4 处缺陷」的范围、且会污染 review diff ⇒ **已整体回退**，只保留 22 行最小改动。
- 全仓 `npm run lint:ci` 报 **3 errors**，全部是**基线既有**的 ESLint 配置问题
  （`Definition for rule '@typescript-eslint/no-explicit-any' was not found` 等），
  位于**我未触碰**的文件里；`npx eslint . --quiet`（只报 error）**rc=0**。

---

## 4. 变更文件清单

| 路径 | 类型 | 说明 |
|---|---|---|
| `frontend/src/views/GEO/GeoCitability.vue` | 修改 | ①②：模板带括号 + `typeof` 防御 |
| `frontend/src/views/GEO/AIVisibilityResults.vue` | 修改 | ③④：新增 `retryDetail`/`retryResults` + `Number.isFinite` 防御 |
| `frontend/scripts/check-unparenthesized-handlers.mjs` | **新增** | 机械门禁脚本 |
| `frontend/src/test/__tests__/fixR3UnparenthesizedHandlers.spec.ts` | **新增** | 静态门禁用例（13 例） |
| `frontend/src/views/GEO/__tests__/fixR3EventPollutionRuntime.spec.ts` | **新增** | 运行时验证用例（4 例） |
| `workspace/residual-2026-12-10/FIX-R3-report.md` | **新增** | 本报告 |

⛔ `frontend/src/components/ImageDisplay.vue` —— **未改动**（`git diff` 为空）。
⛔ 未改后端、未改 alembic、未改密码/登录/支付逻辑、未动 CF 隧道、未改 `deploy/docker/.env.test`。
⛔ 未部署线上。

---

## 5. 给下游的指引

### 5.1 给 QA

- **URL 模式 422 已闭环**：修复后 `force_refresh` 恒为布尔，后端 `bool` 校验不再失败。
  请复测 `views/GEO/GeoCitability.vue` 的 URL 模式「开始分析」，确认 **不再 422**。
- **文本模式**为潜伏缺陷（原本也不产生 422），修复后语义正确，请一并复测。
- **两处「重试」按钮**现在会发出**带合法 ID** 的请求，请复测
  `views/GEO/AIVisibilityResults.vue`：
  - 详情「重试」⇒ `GET /api/v1/geo/ai-visibility/trackers/{trackerId}`，`trackerId` = 路由参数；
  - 结果「重试」⇒ `GET /api/v1/geo/ai-visibility/trackers/{trackerId}/runs/{runId}/results`，
    两个 ID 均为数字。
  （自动化侧已断言实参 `=== 7` / `=== 101`，见 §2.5；请在真实客户端再确认一次。）
- **门禁已可复用**：把 `node frontend/scripts/check-unparenthesized-handlers.mjs` 接进 CI，
  今后任何新的「无括号事件绑定污染实参」都会在 CI 里报红。

### 5.2 给编排方

- 本批次**未发现第 5 处缺陷**。全仓 235 个 `.vue` 扫描后，真阳性恰好是任务书给的 4 处。
- ⚠️ **任务书清单的一处小疏漏**：`ImageDisplay.vue` 的无括号绑定实际是 **4 处**
  （`:23` / `:64` / `:67` / `:113`），任务书写了 3 处、漏了 `:67` 的 `@click.stop="retryLoad"`。
  已按实测修正为 4 处（用例里已断言）。⛔ 4 处**都未改动**。
- 若后续要扩大防线，可把该脚本推广到 `backend` 侧的模板渲染或把判据 3 的「未知」项
  （8 个）继续收敛到 0 —— 但这属于**增量优化**，非本批次验收项。

### 5.3 复现命令

```bash
cd /Volumes/software/new-code/autograph.ai/.worktrees/t_fa95fb98/frontend
export PATH="$HOME/.local/bin:$PATH"

# 机械门禁
node scripts/check-unparenthesized-handlers.mjs
node scripts/check-unparenthesized-handlers.mjs --explain   # 看排除理由

# 三套门禁
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vue-tsc --noEmit
env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vitest run
rm -rf node_modules/.vite && env -u ALL_PROXY -u HTTP_PROXY -u HTTPS_PROXY npx vite build
```
