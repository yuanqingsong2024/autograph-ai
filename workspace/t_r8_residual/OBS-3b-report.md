# OBS-3b · 「对象存储：未配置」文案澄清 + 顶底同源映射（PM 裁决 P3）

**结论：已完成。** `disabled` 文案由「未配置」改为「**未启用**」，顶底共用同一张文案表，总体结论仍「正常」，加载期骨架屏未回退。前端回归与 typecheck 均通过。

---

## 一、改动点

| 文件 | 改动 |
|------|------|
| `frontend/src/utils/healthStatus.js` | **唯一文案表** `HEALTH_LABELS.disabled`：`"未配置"` → `"未启用"`；同步更新模块头/`deriveOverallStatus` 的注释措辞 |
| `frontend/src/views/Dashboard/components/RecentActivity.vue` | 仅注释：四态含「未配置」→「未启用」 |
| `frontend/src/views/Dashboard/components/StatsCards.vue` | 仅注释：降级/异常/未配置/未知 → 未启用 |
| `frontend/src/services/dashboard-stats-service.js` | 仅注释：disabled（未配置）→（未启用） |
| `frontend/src/test/healthConsistency.spec.ts` | 旧断言「未配置」改「未启用」；新增 2 条用例（顶底同源互不污染、底部总体仍「正常」无后缀）；新增「旧措辞彻底下线」断言 |

**措辞选择理由**：采用 PM 在清单中明确点名的「未启用」。它直接点明「这是个可选组件、当前没开」，从根本上消除「未配置」被误读成「漏配了必须项」的问题。不再另造等价文案（如「未开启/未接入」），避免自造词增加理解成本。样式类 `HEALTH_CLASSES.disabled` 保持 `status-unknown`（中性灰）不变——「未启用」既不是正常也不是故障，用中性色最贴合语义，PM 也未要求改配色。

---

## 二、顶底同源的证明方式

### 2.1 结构上本就同源（无需各写一份）

R3 红线要求「顶部 `StatsCards.vue` 与底部 `RecentActivity.vue` 使用同一映射函数/同一文案表」。**本次核查确认：同源在上一轮已成立**，两个组件都 `import { healthText } from "@/utils/healthStatus"`，渲染时都调同一个函数：

- 底部 `RecentActivity.vue:275` — `const serviceText = (status) => healthText(status);`（对象存储行 `{{ serviceText(systemHealth.minio) }}`、服务状态行 `{{ healthLabel }}`）
- 顶部 `StatsCards.vue:293` — `const systemHealthLabel = computed(() => healthText(props.systemHealth?.status));`（总体徽章）

因此**只改 `HEALTH_LABELS.disabled` 这一处，顶底自动同步**，天然满足「不得各写一份」。本次未在任一组件里写死「未启用」字符串，杜绝了双份文案。

### 2.2 为什么改共享表不会污染顶部总体结论（关键安全性论证）

顶部徽章渲染的是**总体 status**，其来源链路：
- `dashboard-stats-service.js` 的 `readSystemHealth`：`status` 只取探针的 healthy/degraded/unhealthy，缺失时由 `deriveOverallStatus` 推导；
- `deriveOverallStatus`（healthStatus.js:59）的返回值**只可能是 healthy / degraded / unknown 三者之一，绝不会是 disabled**（`disabled` 在该函数里只被当作「已知但不降级」处理，永不作为返回值）。

所以 `disabled` 文案**只可能出现在底部逐项（对象存储行）**，顶部总体徽章永远走 healthy/degraded/unknown 分支。改共享表 `disabled` 文案 ⇒ 只影响底部逐项，顶部总体结论零污染。这既是「顶底同源」，又是「改动安全」的关键。

---

## 三、验收标准逐条对照

| 验收项 | 结果 | 证据 |
|--------|------|------|
| disabled 状态文案「未配置」→「未启用」 | ✅ | `healthStatus.js` `HEALTH_LABELS.disabled = "未启用"`；用例「探针 disabled ⇒ 显示未启用…」通过 |
| ⛔ 顶底同一映射函数/文案表 | ✅ | 两组件同 `import healthText`；未在组件内写死字符串。用例「顶底同源：disabled 文案来自同一张表…」通过 |
| ⛔ 顶部总体徽章不带「未启用」后缀 | ✅ | 用例断言 `top.find(".status-badge").text()` 恰为「正常」且 `not.toContain("未启用")`，通过 |
| ⛔ 底部总体结论仍「正常」，无后缀 | ✅ | 用例「底部总体结论在 minio=disabled 下仍为正常，不带后缀」：断言服务状态行含「正常」、全文 `not.toContain("正常（")`，通过 |
| 其余服务四态文案不回退 | ✅ | healthy→正常 / degraded→降级 / unhealthy→异常 / disabled→未启用 / 缺省→未知，用例「healthText 覆盖四态」通过 |
| 加载期仍是骨架屏（未回退） | ✅ | `health-loading-badge` / `system-health-loading` 的 4 条 OBS-3 用例全部仍通过（未改动该逻辑） |
| 顶底总体结论一致（都「正常」） | ✅ | R3-① 三态用例 + 探针不可用用例仍通过（R3 未回退） |
| 新增/更新测试覆盖 | ✅ | 顶底同源、总体结论无后缀、disabled→未启用、加载骨架均覆盖 |
| 变异验证 | ✅ | 见下节 |
| 前端回归全绿 + typecheck exit 0 | ✅ | 见下节 |

---

## 四、变异验证（Mutation Testing）

把修复点故意改坏，对应用例必须转红，否则说明用例是空跑。

**变异 1：把共享表 `disabled` 改回「未配置」**
```
sed 's/disabled: "未启用"/disabled: "未配置"/'  src/utils/healthStatus.js
```
结果：**3 failed / 15 passed**，转红的正是三条相关用例：
- 「探针 disabled ⇒ 显示未启用…也不显示旧措辞未配置」
- 「顶底同源：disabled 文案来自同一张表…」
- 「文案：healthText 覆盖四态 → disabled→未启用」

证明新增断言（含 `not.toContain("未配置")` 的旧措辞下线断言）能捕获文案回退。改后已 `git checkout` 还原并复跑 = 18 passed。

**顶底同源的变异防线（既有用例即覆盖）**：若有人在组件内另写一份 disabled 文案而非共用 `healthText`，则「顶底同源」用例中顶部/底部对同一 fixture 的渲染会与共享表脱钩，配合 R3-①「顶底同真同假」用例会转红。本次未引入任何组件级硬编码文案，同源结构保持不变。

---

## 五、前端回归与静态检查

- **目标 spec** `healthConsistency.spec.ts`：**18 passed**（改动前 16 passed，新增 2 条）。
- **全仓 `npx vitest run`**：`623 passed / 3 skipped`（基线 622 passed，+2 新增用例 = 预期）。
  - ⚠️ 如实说明：全量跑时**偶发 1 个失败**，失败文件在两次运行间**不一致**（一次 `lazyView.spec.ts`、一次 `dataCollectionRoute.spec.ts`），且两者**单独跑均通过**。用 `git stash` 验证：**基线（不含本次改动）全量跑同样失败在同一 `dataCollectionRoute.spec.ts`**（基线 621 passed）。根因是这两个 spec 依赖 `await import()` 动态导入远程/重模块，在全量并发下偶发超时——属**基线既有 flaky，与本次文案改动无关**。目标 spec `healthConsistency.spec.ts` 在全量与单独跑下均稳定全绿。
- **`npm run typecheck`（vue-tsc）**：exit 0。
- **eslint（改动文件）**：exit 0，0 errors（216 warnings 全为既有 prettier 风格提示，非本次引入）。
- 构建：本卡不涉及，未跑 build。

---

## 六、给下游的指引

- **改动落点唯一**：要再调对象存储文案，只改 `frontend/src/utils/healthStatus.js` 的 `HEALTH_LABELS.disabled`，顶底自动同步，**不要**在 `StatsCards.vue` / `RecentActivity.vue` 里写死文案（会破坏 R3 同源）。
- **不要动** `deriveOverallStatus` 的返回值语义（disabled 不得成为总体结论、不得参与降级）——这是「底部总体仍正常」和「顶部不被污染」的共同基石。
- **不需要部署**：本卡由 orchestrator 统一合并部署。
- **遗留提示**：全量测试的 `lazyView` / `dataCollectionRoute` 偶发 flaky 是既有问题，建议后续单独立卡排查动态导入的测试稳定性，不属本卡范围。

---

## 七、本卡未做（按 PM 裁决）

- Q1：底部总体结论**不改**，保持「正常」（已验证未回退）。
- Q3：不触发对象存储启用（需用户拍板 + 凭据）。
- Q4：加载骨架屏**未重复做**，仅确认未回退（4 条 OBS-3 用例仍绿）。
- 富文本上传隐患（`file_storage.py`）：另开卡，不在本卡。
