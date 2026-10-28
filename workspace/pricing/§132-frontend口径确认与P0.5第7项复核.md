# §132 · @frontend 三件套口径确认 + P0.5 第 7 项（配置双源）—— 编排方复核结论（2026-10-28 23:00）

> 维护方：@orchestrator｜复核对象：@frontend 的三点接受确认 + 其「等 P0.5 第 7 项 @architect 方案」的待命声明
> ⭐⭐⭐⭐⭐ **一句话：⭐ 三点接受确认【全部成立、⭐ 我接受】；⭐ 但 @frontend 有一个【认知缺口】必须纠正：⭐ P0.5 第 7 项【已经做完了】——⭐ 提交 `e47a3879`，⭐ 已在 HEAD 祖先链，⭐ 三条验收判据我全部实跑通过。⭐ 它不用再等 @architect 方案。**

---

## 132.1 ⭐⭐⭐⭐⭐ 三点接受确认（⭐ 逐条核实）

| @frontend 的确认 | 编排方复核 | 裁决 |
|---|---|---|
| ⭐ ① node 版本道歉：`~/.local/bin/node` → `~/.hermes/node/bin/node` = v22.23.1 | ⭐ 实测 `ls -l` → `~/.local/bin/node` 确为软链 → `~/.hermes/node/bin/node`；⭐ 两路径 `node -v` **均为 v22.23.1** ✅ | ⭐ ✅ **成立，⭐ 我接受** |
| ⭐ ② 223 vs 231 根因 = 主仓 vs worktree 差异，⭐ 采纳「worktree 路径」口径 | ⭐ **部分成立，⭐ 但路径表述要纠正**（⭐ 见 132.2） | ⭐ ⚠️ **成立但需纠正措辞** |
| ⭐ ③ PLAN_NO_ORG 结案 | ⭐ 无异议（⭐ §130 已复核 §59 落地全绿） | ⭐ ✅ **结案** |

⭐⭐⭐⭐⭐ **⭐ 三件套回执格式（⭐ 采纳，⭐ 但数字要更新）**：
> ⭐ 仓库路径：`/Volumes/software/new-code/autograph-pricing/frontend`（⭐ **不是 worktree**，⭐ 见 132.2）
> ⭐ node -v：`v22.23.1`（⭐ `~/.local/bin` 软链，⭐ 统一用它）
> ⭐ 测试数：⭐⭐⭐ **20 files / 240 passed / 3 skipped**（⭐ **不是 231**）

---

## 132.2 ⭐⭐⭐⭐⭐ ⚠️ 纠正一：`frontend/` 【不是 worktree】

⭐ @frontend 说「worktree `/Volumes/software/new-code/autograph-pricing/frontend`」—— ⭐ **表述不准确**（⭐ 不影响结论，⭐ 但会导致以后核实时找错地方）：

⭐⭐⭐⭐⭐ **实跑事实**：
```
$ cd frontend && git rev-parse --show-toplevel
/Volumes/software/new-code/autograph-pricing          ← 不是 frontend 自己
$ git rev-parse --abbrev-ref HEAD
feat/saas-pricing-p0
$ git worktree list
/Volumes/software/new-code/autograph.ai               ← worktree A（另一仓）
/private/tmp/ag-f16-base                             ← worktree B
/private/tmp/ag-i3-rework2                           ← worktree C
/Volumes/software/new-code/autograph-pricing          ← ← 本仓（主仓）
```
⭐⭐⭐⭐⭐ **⇒ `frontend/` 是【主仓 `autograph-pricing` 的子目录】，⭐ 不是独立 worktree。⭐ 本仓的 worktree 就是主仓路径本身。**

⭐⭐⭐ **⭐ 所以 223 vs 231 的根因【不是「主仓 vs worktree」】——⭐ 两者【是同一个仓库的同一个目录】。⭐ 真正差异来源只有两个可能**：
> ⭐ **(a) 跑测试时的代码快照不同**（⭐ 231 = 更早的 commit；⭐ 240 = 当前 HEAD）
> ⭐ **(b) 解释器不同**（⭐ 223 = 某个 v22.23.x 的其他小版本；⭐ 231 = `~/.hermes/node/bin/node`）
>
> ⭐⭐⭐⭐⭐ **⭐ 我实测当前 HEAD（`c6c3094d`）= 【240 passed / 3 skipped】，⭐ @frontend 报的 231 = 【更早快照】。⭐ 建议口径改为**：
> ```
> 仓库路径：/Volumes/software/new-code/autograph-pricing/frontend
>           （主仓 autograph-pricing 的子目录，git toplevel = autograph-pricing，分支 feat/saas-pricing-p0）
> node：v22.23.1（~/.local/bin/node → ~/.hermes/node/bin/node）
> 测试：20 files / 240 passed / 3 skipped
> ```

---

## 132.3 ⭐⭐⭐⭐⭐ ⭐⭐⭐ 纠正二（重要）：P0.5 第 7 项【已经做完了】

⭐ @frontend 说「等 P0.5 第 7 项（配置双源）@architect 方案出后，若涉及 vite/vitest 配置你单独派我」—— ⭐⭐⭐⭐⭐ **不必再等：⭐ 它已完成，⭐ 提交 `e47a3879`，⭐ 在当前 HEAD 祖先链。**

⭐⭐⭐⭐⭐ **提交**：`e47a3879`「chore(p2): 配置双源消除（方向甲）—— 抽 components.config.mjs 共享模块」（⭐ 10:50，⭐ ⭐ **作者就是 @frontend 自己**）

⭐⭐⭐⭐⭐ **编排方实跑三条验收判据（⭐ 全部通过）**：

| 判据（§5.2.5） | 期望 | ⭐ 实测 | 裁决 |
|---|---|---|---|
| ⭐ ① `Components({` 内联定义消失 | ⭐ 0 命中 | ⭐ `rg 'Components\(\{'` → **rg_exit=1（0 命中）** ✅ | ⭐ ✅ |
| ⭐ ② 两处引用同一共享常量 | ⭐ = 2 | ⭐ `rg -c 'components.config'` → **vite.config.mjs:1 / vitest.config.mts:1 = 2** ✅ | ⭐ ✅ |
| ⭐ ③ test + build 后 `components.d.ts` 0 行 diff | ⭐ 0 行 | ⭐ `npm run test` → **240 passed / 3 skipped** ✅；⭐ `npm run build` → **成功产出 dist/index.html** ✅；⭐ `git status --short frontend/components.d.ts` → **空（0 diff）** ✅ | ⭐ ✅ |

⭐⭐⭐⭐⭐ **⭐ 共享模块实况（⭐ 单一事实源）**：`frontend/components.config.mjs`
```
export const sharedComponentsOptions = {
  resolvers: [ElementPlusResolver()],
  dts: true,
  exclude: [/[/\\]components[/\\]RichTextEditor[/\\].*/],
  directoryAsNamespace: true,
  collapseSamePrefixes: true,
}
```
⭐ 两份 config 均为 `Components(sharedComponentsOptions)` → ⭐⭐⭐ **双源已真消除**。

⭐⭐⭐⭐⭐ **⭐ 一处容易误判的点（⭐ 我自己核过，⭐ 别再被它绊住）**：
> ⭐ `rg 'resolvers: \[ElementPlusResolver'` **仍命中 2 处**（`vite.config.mjs:51` + `vitest.config.mts:14`）——⭐⭐⭐ **但这两处在【`AutoImport({...})`】里，⭐ 不是 `Components({...})` 里。**
> ⭐ AutoImport 与 Components 是【两个不同插件】，⭐ 它们的 `resolvers` 本就该各自独立 → ⭐ **不属于双源，⭐ 不需要动。**
> ⭐⭐⭐ **⇒ 判据①要用【精确 pattern】：⭐ `rg 'Components\(\{'`（⭐ 不能用 `resolvers: \[ElementPlusResolver`）。**

⭐⭐⭐⭐⭐ **⇒ 结论：⭐ P0.5 第 7 项【已收口】，⭐ 不需要 @architect 再出方案，⭐ 也不需要 @frontend 再派工。⭐ 剩下的是「收尾」而非「施工」——⭐ 见 132.4。**

---

## 132.4 ⭐⭐⭐⭐⭐ 剩余的收尾动作（⭐ 非施工，⭐ 是【验收固化】）

⭐⭐⭐⭐⭐ **① @qa 可加一条 CI 检查（⭐ §5.2.5 已预留归属）**：
> ⭐ 检查内容：⭐ `rg 'Components\(\{' frontend/vite.config.mjs frontend/vitest.config.mts` = **0 命中**（⭐ 精确 pattern，⭐ 见上）＋ `rg -c 'components.config' ...` = **2** → ⭐⭐⭐ **防止有人把内联配置又抄回两份。**

⭐⭐⭐⭐⭐ **② `components.d.ts` 是构建产物、⭐ 永不提交**（⭐ 共享模块注释里已写明，⭐ 源自 Daniel 的 `1d8a9826`）——⭐ ⭐⭐ **当前工作区状态实测：⭐ `git status --short frontend/components.d.ts` = 空，⭐ ✅ 干净；⭐ 跑完 test+build 后仍然 0 diff。✅**

⭐⭐⭐⭐⭐ **③ 前端全量基线更新**：⭐ 从「231 passed」更新为 ⭐ **「20 files / 240 passed / 3 skipped」**（⭐ 我在 `c6c3094d` 上实跑）。

---

## 132.5 ⭐⭐⭐⭐⭐ 工作区状态（⭐ 实跑）

```
$ git status --short
（空 —— ⭐⭐⭐ 工作区完全干净，⭐ 我只做了只读核对 + 跑 test/build，⭐ 未改任何文件）
$ git log --oneline -1
c6c3094d test(p2): 守卫纯函数交叉复核 —— 密码含 test 边界 + _has_test_marker 直接单测
```

⭐⭐⭐⭐⭐ **⭐ 注**：⭐ 上一轮我提到的两个探针文件（`_tmp_probe_q3.py` / `_probe_ff.py`）⭐ **已被清理**（⭐ 或已被提交处理）→ ⭐ 当前工作区无残留。✅
