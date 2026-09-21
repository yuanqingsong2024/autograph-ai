# dashboard-ui-reconstruction - Work Plan

## TL;DR (For humans)

**What you'll get:** 仪表盘三个区域的完整重构：统计概览在桌面三列/平板两列/移动单列铺满内容区且浅色主题文字清晰可读；用户入口和菜单对长用户名与邮箱分别截断、不再黏连溢出；四个快捷操作与“新建内容”点击后真实跳转到已有功能页并带有加载与失败反馈。

**Why this approach:** 之前的问题不是单个颜色值，而是布局宽度、展示截断和点击闭环都缺失。方案复用已有路由与语义令牌，用一个固定浏览器 QA 脚本在三端验证“真正生效”的网格列数与交互，避免再次出现“代码存在但视觉没变”的情况。

**What it will NOT do:** 不改后端 API、数据库或认证；不重做推荐内容、图表、成本监控等未指出区域；不迁移框架、不新增依赖；不留任何点击无反馈的按钮。

**Effort:** Medium
**Risk:** Low - 纯前端展示与交互改动，路由目标均已在 router 中存在，且有三断点自动验证把关。
**Decisions to sanity-check:** 快捷操作的目标路由映射（AI 创作→创作中心生成页、SEO 分析→/seo/analyze、GEO 优化→/geo/optimize、AI 监控→/geo/monitor）；顶栏用户名单行 120px 截断、移动端仅显示头像；QA 预览端口固定 4174，与既有 E2E 的 6655 刻意隔离。

Your next move: 通过 `$start-work dashboard-ui-reconstruction` 在独立工作会话执行本计划；执行完成前我不会修改任何产品代码。

---

> TL;DR (machine): Medium effort, Low risk; deliverables = stats grid layout+contrast, account truncation, quick actions routing+feedback.

## Scope
### Must have
- C1 统计概览：桌面三列/平板两列/移动单列，占满内容区，浅色主题文字使用语义令牌保证 WCAG AA，无横向溢出。
- C2 用户信息：顶栏用户名单行截断（建议 max-width 120px + ellipsis），移动端可仅头像；用户菜单身份区固定宽度、用户名与邮箱分列展示、各自单行省略。
- C3 快捷操作与新建内容：四个快捷操作绑定现有真实路由；“新建内容”进入 /creation-center；点击前后提供 loading/disabled 与成功或失败反馈；所有入口具备 hover/active/focus-visible/reduced-motion。
- C4 契约与验收：更新 frontend/DESIGN.md 三块原语；dashboard-ulw-redesign.spec.ts 覆盖新行为（RED→GREEN）；npm test / typecheck / build 通过；Playwright 真实浏览器 1280/768/375 验证。
### Must NOT have (guardrails, anti-slop, scope boundaries)
- 不改后端 API、数据库、认证协议、路由注册表（router 仅新增 child 路由重定向逻辑时需谨慎；推荐只复用现有路由）。
- 不重做推荐内容、图表、最近活动、成本监控等未指出区域。
- 不迁移 Vue/Element Plus、不新增依赖、不删除现有测试。
- 不用静态图片模拟仪表盘、不加无动作装饰动画、不保留无反馈按钮。
- 不引入 `as any` / `@ts-ignore` / `@ts-expect-error`。

## Verification strategy
> Zero human intervention - all verification is agent-executed.
- Test decision: TDD + Vitest (@vue/test-utils, jsdom) 锁定行为契约；随后 Playwright 真实浏览器 QA。
- Evidence: /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-<N>.txt 与截图 .png

## Execution strategy
### Parallel execution waves
- Wave 1（互不依赖或链式）：
  - T1 契约测试扩展（RED）
  - T2 统计区域布局+对比度实现，并创建共享 QA 脚本 `qa_dashboard.py`
  - T3 用户信息截断与菜单实现（依赖 T2：T3 的浏览器 QA 需复用共享脚本）
- Wave 2（依赖 Wave 1）：
  - T4 快捷操作与新建内容交互实现（GREEN，含 router 失败反馈）
  - T5 全局 CSS 级联收敛与 DESIGN.md 同步
- Wave 3（依赖 Wave 2）：
  - T6 类型检查/构建/测试全绿
  - T7 Playwright 三断点手动 QA（复用共享脚本 full 分支）
### Dependency matrix
| Todo | Depends on | Blocks | Can parallelize with |
| --- | --- | --- | --- |
| 1 契约测试扩展 | none | 4 | 2 |
| 2 统计区域布局+对比度（创建共享脚本） | none | 3,4,5,7 | 1 |
| 3 用户信息截断与菜单 | 2 | 4,5 | none |
| 4 快捷操作交互 GREEN | 1,2,3 | 5 | none |
| 5 全局 CSS 收敛+DESIGN.md | 4 | 6,7 | none |
| 6 测试/typecheck/build 全绿 | 5 | 7 | none |
| 7 Playwright 三断点 QA | 6 | F1-F4 | none |

## 共享 QA 契约（浏览器验证唯一入口）
> 计划内所有“真浏览器”验证（T2/T3/T7 的 failure 场景与 F3 证据）统一使用下面固定脚本。脚本由 **T2 首次创建**，T3（依赖 T2）与 T7 只运行不重建。**端口约定：QA 脚本固定使用 4174；项目既有 E2E/开发服务器使用 6655（playwright.config.ts:11,24-25），两者刻意隔离，QA 预览不与运行中的 dev server 抢端口。** 固定失败路径方案：**router.push reject 场景由 Vitest（T4 failure）覆盖并纳入验收**，Playwright 脚本不模拟后端 500，只做成功导航 + 控制台断言。控制台/pageerror 采集由脚本内监听完成，full 分支将全部消息打印到 stdout（T7 以 `> task-7.txt 2>&1` 重定向即产生控制台证据），并通过 `assert_no_page_errors()` 断言除 localhost:8888 直连环境噪声外无页面自身错误。**未匹配 mock 的 API 请求：脚本不拦截其响应，但注册请求日志并输出 `UNMOCKED <method> <url>`，允许作为环境噪声（若返回 4xx 由页面自身错误断言统一把关）。**

固定脚本文件：`/Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa_dashboard.py`

```python
#!/usr/bin/env python3
# 共享 QA 脚本（Python playwright.sync_api）。用法：
#   python3 qa_dashboard.py <no-overflow|menu|navigate|full> <width>
# mock 认证：/auth/login 返回 access_token+user；verify-token 返回 valid；
# user-info 返回 username='超长用户名用于截断测试验证一二三四五' email='qa@example.com'；
# statistics/user-stats 返回数字对象；notification/trending 返回空；其余返回 {}
# 控制台采集：注册 console 与 pageerror 监听，full 分支将全部消息打印到 stdout
# （T7 以 > task-7.txt 2>&1 重定向即产生控制台证据），并断言除 localhost:8888
# 直连后端 401 环境噪声外无页面自身错误（断言失败即脚本非零退出）。
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:4174"
CONSOLE_LOG = []
UNMOCKED_LOG = []

def mock(route):
    u = route.request().url
    if "/auth/login" in u:
        return route.fulfill(status=200, content_type="application/json",
            body='{"access_token":"qa-token","user":{"id":"qa-1","username":"超长用户名用于截断测试验证一二三四五","email":"qa@example.com","avatar":"","role":"user","permissions":[]}}')
    if "verify-token" in u:
        return route.fulfill(status=200, content_type="application/json",
            body='{"valid":true,"data":{"valid":true,"user":{"id":"qa-1","username":"超长用户名用于截断测试验证一二三四五","email":"qa@example.com","avatar":"","role":"user","permissions":[]}}}')
    if "user-info" in u:
        return route.fulfill(status=200, content_type="application/json",
            body='{"data":{"username":"超长用户名用于截断测试验证一二三四五","email":"qa@example.com","avatar":""}}')
    if "statistics" in u or "user-stats" in u:
        return route.fulfill(status=200, content_type="application/json",
            body='{"data":{"dataCollectionCount":12,"aiGenerationCount":8,"publishedCount":4,"draftCount":2}}')
    if "notification" in u:
        return route.fulfill(status=200, content_type="application/json", body='{"data":{"items":[]}}')
    if "trending" in u:
        return route.fulfill(status=200, content_type="application/json", body='{"data":[]}}')
    UNMOCKED_LOG.append(f"UNMOCKED {route.request.method} {u}")
    return route.fulfill(status=200, content_type="application/json", body="{}")

def on_console(msg):
    CONSOLE_LOG.append(f"[{msg.type}] {msg.text}")

def on_pageerror(exc):
    CONSOLE_LOG.append(f"[pageerror] {exc}")

def assert_no_page_errors():
    # 排除环境噪声：直连 localhost:8888 后端的 401（未 mock 的 verify-token 直连）
    real = [l for l in CONSOLE_LOG if l.startswith("[error]") and "localhost:8888" not in l]
    real += [l for l in CONSOLE_LOG if l.startswith("[pageerror]")]
    assert not real, f"页面自身错误: {real}"

def run(check, width):
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 900})
        pg.on("console", on_console)
        pg.on("pageerror", on_pageerror)
        pg.route("**/api/**", mock)
        pg.goto(f"{BASE}/login")
        pg.get_by_placeholder("请输入用户名或邮箱").fill("qa")
        pg.get_by_placeholder("请输入密码").fill("test")
        pg.get_by_role("button", name="立即登录").click()
        pg.wait_for_timeout(1800)
        assert "/dashboard" in pg.url, f"未进入仪表盘: {pg.url}"
        if check == "no-overflow":
            ok = pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            assert ok, f"{width}px 横向溢出"
            pg.screenshot(path=f"/Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa-{width}.png", full_page=True)
            print("PASS no-overflow", width)
        elif check == "menu":
            pg.set_viewport_size({"width": 1280, "height": 900})
            pg.locator(".user-container").click()
            pg.wait_for_timeout(300)
            text = pg.locator(".user-menu-meta").inner_text()
            assert "\n" in text, "用户名与邮箱必须分两行（独立节点）"
            pg.screenshot(path="/Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa-menu.png")
            print("PASS menu", repr(text))
        elif check == "navigate":
            pg.locator('[data-action="ai-creation"]').click()
            pg.wait_for_timeout(600)
            assert "creation-center" in pg.url, f"AI 创作未导航: {pg.url}"
            pg.goto(f"{BASE}/dashboard")
            pg.wait_for_timeout(600)
            pg.get_by_role("button", name="新建内容").click()
            pg.wait_for_timeout(600)
            assert "creation-center" in pg.url, f"新建内容未导航: {pg.url}"
            print("PASS navigate")
        elif check == "full":
            EXPECTED_COLS = {1280: 3, 768: 2, 375: 1}
            for w in (1280, 768, 375):
                pg.set_viewport_size({"width": w, "height": 900})
                pg.wait_for_timeout(300)
                assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), f"{w}px 溢出"
                assert pg.locator('[data-testid="stats-grid"]').count() == 1
                assert pg.locator('[data-testid="quick-actions"]').count() == 1
                cols = pg.evaluate(
                    "getComputedStyle(document.querySelector('[data-testid=\"stats-grid\"]')).gridTemplateColumns"
                )
                col_count = len([c for c in cols.split() if c.strip()])
                assert col_count == EXPECTED_COLS[w], (
                    f"{w}px 统计网格应为 {EXPECTED_COLS[w]} 列，实际 {col_count} 列 ({cols})"
                )
                pg.screenshot(path=f"/Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa-{w}.png", full_page=True)
            pg.locator(".user-container").click()
            pg.wait_for_timeout(300)
            assert "\n" in pg.locator(".user-menu-meta").inner_text()
            pg.screenshot(path="/Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa-menu.png")
            pg.locator('[data-action="ai-creation"]').click()
            pg.wait_for_timeout(600)
            assert "creation-center" in pg.url
            assert_no_page_errors()
            print("PASS full")
            for line in UNMOCKED_LOG:
                print("UNMOCKED", line)
            for line in CONSOLE_LOG:
                print("CONSOLE", line)
            if not CONSOLE_LOG:
                print("CONSOLE none")
        b.close()

if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1280)
```

## Todos
> Implementation + Test = ONE todo. Never separate.
<!-- APPEND TASK BATCHES BELOW THIS LINE - never rewrite headers above. -->

- [ ] 1. 扩展 dashboard-ulw-redesign.spec.ts 契约（RED）
  What to do / Must NOT do: 在 /Volumes/software/new-code/autograph.ai/frontend/src/test/dashboard-ulw-redesign.spec.ts 追加 Given/When/Then 用例，锁定：(a) stats-grid 桌面类含 l-grid-cols-3 + l-grid-desktop-3，平板含 l-grid-tablet-2，移动含 l-grid-mobile-1，无内联固定像素列宽；(b) 统计数值/标签样式引用语义令牌（源码断言：css 含 var(--text-ink)/var(--text-muted) 或等价令牌，不做快照）；(c) Navbar 顶栏用户名的 `<span class="username">` 外层再包一层含 `text-overflow: ellipsis; max-width: 120px; white-space: nowrap` 语义的截断类；用户菜单 `.user-menu-meta` 内用户名与邮箱必须渲染为**两个独立 span**（断言 `wrapper.findAll('.user-menu-meta span')` 数量 ≥ 2，且两个文本节点可分别取到「超长用户名…」与「qa@example.com」，不黏连）；(d) 点击快捷操作（data-action）与“新建内容”触发 router.push 且携带上表映射路由；mock `router.push` 抛错时断言 ElMessage.error 被调用且文案含「无法打开」。不得断言英文旧文案，不得使用快照/any/@ts-ignore。
  Parallelization: Wave 1 | Blocked by: none | Blocks: 4
  References: frontend/src/test/dashboard-ulw-redesign.spec.ts:100-269; frontend/src/views/Dashboard/index.vue:16-63; frontend/src/layout/components/Navbar.vue:223-251; frontend/src/styles/layout/grid.css:12-24,81-139; frontend/src/router/index.ts:100-224
  Acceptance criteria (agent-executable): `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts` 退出码非 0，且输出包含新增用例的 FAIL 断言信息（RED 证明）。
  QA scenarios:
    happy: 运行 `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts > /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-1-red.txt 2>&1`，期望退出码非 0 且该文件包含“缺少 data-testid/类/处理器”类断言失败，证据=task-1-red.txt。
    failure: 若新增用例对旧代码意外通过（退出码 0），说明断言过弱，必须加强断言后重跑直至 RED，证据=task-1-red.txt。
  Commit: Y | test(dashboard): 扩展三块契约测试（RED 基线）

- [ ] 2. 统计区域布局与浅色主题对比度实现
  What to do / Must NOT do: 创建共享 QA 脚本 `/Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa_dashboard.py`（内容见本计划「## 共享 QA 契约」节，一字不改，含 UNMOCKED 日志与 console/pageerror 采集）；修改 /Volumes/software/new-code/autograph.ai/frontend/src/views/Dashboard/index.vue stats-grid 模板为 `l-grid l-grid-cols-3 l-grid-desktop-3 l-grid-tablet-2 l-grid-mobile-1`；检查并修复父容器宽度（.dashboard / .page-content / .main-content-area 的 width、overflow、min-width），确保三列真正横向铺满且右侧无空白；将快捷操作区 QuickAction 内 scoped 颜色统一为语义令牌；不修改后端、不重排其他页面。可修改文件仅限：Dashboard/index.vue、components/StatCard.vue、styles/layout/grid.css、styles/components/unified-cards.css、styles/layout/page-background.css、styles/layout/unified-page-layout.css、styles/layout/unified-section-spacing.css。若发现 unified-cards.css 再次覆盖组件样式（.stat-card background 等），记录到 T5。
  Parallelization: Wave 1 | Blocked by: none | Blocks: 4,5
  References: frontend/src/views/Dashboard/index.vue:16-35,111-235; frontend/src/styles/layout/grid.css:12-24,81-139; frontend/src/components/StatCard.vue:50-114; frontend/src/styles/components/unified-cards.css:103-150
  Acceptance criteria (agent-executable): `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts` 网格用例由 RED 转 GREEN；`npm run typecheck` 退出码 0。
  QA scenarios:
    happy: 运行 `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts > /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-2-green.txt 2>&1`，期望网格断言 GREEN，证据=task-2-green.txt。
    failure: 先启动 `cd /Volumes/software/new-code/autograph.ai/frontend && npm run build && npm run preview -- --host 127.0.0.1 --port 4174 > /tmp/ulw-preview.log 2>&1 &`，然后运行 `python3 /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa_dashboard.py no-overflow 375`；期望脚本输出 PASS no-overflow 375；若断言失败按输出修复宽度后重跑，截图由脚本落盘 qa-375.png，证据=qa_dashboard.py stdout 追加到 task-2-green.txt + qa-375.png。验证后 kill preview 进程。
  Commit: Y | feat(dashboard): 统计区域横向响应式网格与语义对比度

- [ ] 3. 用户信息截断与账户菜单实现
  What to do / Must NOT do: 在 /Volumes/software/new-code/autograph.ai/frontend/src/layout/components/Navbar.vue 顶栏用户名包裹 span（class 含 truncate 语义类，max-width:120px、ellipsis、nowrap）；移动端（<768px）可仅显示头像隐藏文字；用户菜单身份区（.user-menu-header/.user-menu-meta）固定 max-width，用户名与邮箱各自单行省略且分成独立 span；中文标签 个人资料/系统设置/退出登录 保持不变；不得把用户名与邮箱渲染到同一文本节点。样式写入 /Volumes/software/new-code/autograph.ai/frontend/src/styles/components/navigation.css 的 .user-dropdown-menu 区域，新增类随 DESIGN.md 记录。可修改文件仅限：Navbar.vue、styles/components/navigation.css、DESIGN.md。
  Parallelization: Wave 1 | Blocked by: 2 | Blocks: 4,5
  References: frontend/src/layout/components/Navbar.vue:223-251; frontend/src/styles/components/navigation.css:1016-1082; frontend/src/test/dashboard-ulw-redesign.spec.ts:228-268
  Acceptance criteria (agent-executable): `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts` 用户名截断/菜单不黏连用例 GREEN；`npm run typecheck` 退出码 0。
  QA scenarios:
    happy: 运行 `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts > /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-3-green.txt 2>&1`，断言长用户名用例 GREEN，证据=task-3-green.txt。
    failure: 启动 preview（命令同 T2 failure），运行 `python3 /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa_dashboard.py menu 1280`；脚本断言 `.user-menu-meta` innerText 含换行（两节点不黏连）；脚本输出追加 task-3-green.txt，截图 qa-menu.png；若断言失败修复后重跑，验证后 kill preview，证据=task-3-green.txt + qa-menu.png。
  Commit: Y | feat(navbar): 用户入口截断与菜单身份区重构

- [ ] 4. 快捷操作与新建内容交互实现（GREEN）
  What to do / Must NOT do: 在 /Volumes/software/new-code/autograph.ai/frontend/src/views/Dashboard/index.vue 添加 @click 处理器，**data-action → 路由映射表（逐字实现，不得自行推断）**：
  ```typescript
  const QUICK_ACTION_ROUTES: Record<string, string> = {
    "ai-creation": "/creation-center?tab=generation",
    "seo-analysis": "/seo/analyze",
    "geo-optimization": "/geo/optimize",
    "ai-monitoring": "/geo/monitor",
  };
  // 新建内容按钮 → "/creation-center"（无 query）
  ```
  实现方式：`const handleQuickAction = (route: string) => { navigating.value = true; router.push(route).catch(() => { ElMessage.error("无法打开，请稍后重试"); }).finally(() => { navigating.value = false; }); }`；四个快捷按钮 `@click="handleQuickAction(QUICK_ACTION_ROUTES[action])"`，新建内容 `@click="handleQuickAction('/creation-center')"`；导航前设置 navigating 状态（按钮 loading/disabled）。**失败路径唯一方案：Vitest 中 mock router.push 抛错并断言 ElMessage.error 被调用（纳入验收）；Playwright 脚本不模拟后端 500。** Vitest mock 指导（用于 T1 扩展的失败反馈用例）：`vi.mock("vue-router", () => ({ useRouter: () => ({ push: vi.fn().mockRejectedValue(new Error("导航失败")) }) }))`。为按钮补充 hover/active/focus-visible/reduced-motion 样式（沿用既有 .quick-action 模式）。不得新增路由表条目、不得调用不存在的 API、不得静默失败。可修改文件仅限：Dashboard/index.vue、styles/components/unified-cards.css、styles/components/stat-card.css、DESIGN.md。
  Parallelization: Wave 2 | Blocked by: 1,2,3 | Blocks: 5
  References: frontend/src/views/Dashboard/index.vue:37-63,143-235; frontend/src/router/index.ts:100-224; frontend/src/components/QuickActionPanel/QuickActionPanel.vue:97-115; frontend/src/test/dashboard-ulw-redesign.spec.ts:100-167
  Acceptance criteria (agent-executable): `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts` 快捷操作/新建内容用例 GREEN（含失败反馈用例）；`npm run typecheck` 退出码 0。
  QA scenarios:
    happy: 运行 `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts > /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-4-green.txt 2>&1`，断言点击后 router.push 收到目标路径且 GREEN，证据=task-4-green.txt。
    failure: 同一 Vitest 运行中 mock router.push 抛出错误，断言 ElMessage.error 被调用且文案含「无法打开」；若断言失败修复 handler 后重跑同一命令直至 GREEN，证据=task-4-green.txt。
  Commit: Y | feat(dashboard): 快捷操作与新建内容真实导航与反馈

- [ ] 5. 全局 CSS 级联收敛与 DESIGN.md 同步
  What to do / Must NOT do: 检查 /Volumes/software/new-code/autograph.ai/frontend/src/styles/components/unified-cards.css，确保 .stat-card/.page-card 等不再用 `background: white` 覆盖语义令牌（改为 var(--surface-card)）；若在 styles/components/stat-card.css、styles/components/cards.css、styles/components/unified-cards.css 中发现其它强制 `white`/低对比覆盖一并收敛；同步更新 /Volumes/software/new-code/autograph.ai/frontend/DESIGN.md：新增“统计指标带”“账户入口”“快捷动作工作台”三节，说明断点、截断、交互状态与令牌来源。不得引入新依赖，不得调整白名单之外的选择器。可修改文件仅限：styles/components/{unified-cards,stat-card,cards,page-header,content-card-header,card-header-unified}.css、styles/layout/{page-background,unified-page-layout,unified-section-spacing}.css、DESIGN.md。
  Parallelization: Wave 2 | Blocked by: 4 | Blocks: 6,7
  References: frontend/src/styles/components/unified-cards.css:65-150; frontend/src/styles/components/stat-card.css:31-325; frontend/DESIGN.md:18-83
  Acceptance criteria (agent-executable): `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run src/test/dashboard-ulw-redesign.spec.ts` 全绿；`grep -rn "background:\s*white" frontend/src/styles/components/unified-cards.css frontend/src/styles/components/stat-card.css frontend/src/styles/components/cards.css | grep -v "\.dark\|html\.dark\|\[data-theme"` 无匹配（退出码 1）；`grep -c "统计指标带\|统计卡片\|账户入口\|快捷动作工作台" frontend/DESIGN.md` ≥ 3。
  QA scenarios:
    happy: 执行上述四条命令并将输出保存到 /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-5.txt，证据=task-5.txt。
    failure: 若 grep 有匹配或 DESIGN.md 缺节或测试非全绿，修复后重跑，证据=task-5.txt。
  Commit: Y | style(cards): 收敛全局卡片语义令牌并同步 DESIGN.md

- [ ] 6. 全量测试/类型检查/构建验证
  What to do / Must NOT do: 运行 `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run`、`npm run typecheck`、`npm run build`；将三个命令的标准输出与退出码追加写入 /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-6.txt；修复本次改动引入的错误；若构建出现仓库既有 lightningcss `:deep` 警告，记录为既有问题不阻塞。不得为通过测试删除或弱化断言。
  Parallelization: Wave 3 | Blocked by: 5 | Blocks: 7
  References: frontend/package.json:11-19; frontend/src/test/dashboard-ulw-redesign.spec.ts
  Acceptance criteria (agent-executable): 三条命令 `echo "exit=$?"` 均为 exit=0。
  QA scenarios:
    happy: `cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run; echo "exit=$?"; npm run typecheck; echo "exit=$?"; npm run build; echo "exit=$?"` 追加到 task-6.txt，期望三个 exit=0，证据=task-6.txt。
    failure: 任一 exit≠0 时按输出定位修复后重跑，直到三 exit=0，证据=task-6.txt。
  Commit: Y | chore(dashboard): 全量测试/类型/构建验证

- [ ] 7. Playwright 三断点真实浏览器 QA
  What to do / Must NOT do: 复用 T2 已创建的共享脚本 `/Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa_dashboard.py`（不重建）。在 /Volumes/software/new-code/autograph.ai/frontend 启动 `npm run build && npm run preview -- --host 127.0.0.1 --port 4174 > /tmp/ulw-preview.log 2>&1 &`；运行 `python3 /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/qa_dashboard.py full 1280 > /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction/task-7.txt 2>&1`；脚本依次完成：三视口（1280/768/375）无横向溢出、stats-grid/quick-actions 各计数 1、**统计网格列数按断点断言为 3/2/1（getComputedStyle 读 gridTemplateColumns）**并截图 qa-<width>.png；菜单身份区不黏连截图 qa-menu.png；点击「AI 创作」断言 URL 含 creation-center；`assert_no_page_errors()` 排除 localhost:8888 环境噪声后断言无页面自身错误；全部 console/pageerror 消息打印到 task-7.txt（无消息时打印 `CONSOLE none`）。**失败反馈证据由 T4 的 Vitest mock push reject 用例提供（task-4-green.txt），本脚本不模拟后端 500。** 验证后 kill preview 进程。不得声称完成而不附截图与控制台日志。
  Parallelization: Wave 3 | Blocked by: 6 | Blocks: F1-F4
  References: frontend/package.json:10-23; .omo/evidence/dashboard-ui-reconstruction/qa_dashboard.py; task-4-green.txt
  Acceptance criteria (agent-executable): qa-1280.png/qa-768.png/qa-375.png/qa-menu.png 存在且非空；task-7.txt 包含 PASS full、以及 `CONSOLE <行>` 或 `CONSOLE none`（二者必居其一），脚本退出码 0（意味着 assert_no_page_errors 与统计网格 3/2/1 列断言均通过）；task-4-green.txt 包含 ElMessage.error「无法打开」断言 GREEN。
  QA scenarios:
    happy: 运行上述 `python3 qa_dashboard.py full 1280` 输出 PASS full，截图与控制台日志齐全，证据=task-7.txt + qa-*.png。
    failure: 任一断点横向溢出、菜单黏连、导航无反馈时修复后重跑同一命令直至 PASS，证据=task-7.txt + qa-*.png。
  Commit: Y | test(dashboard): 三断点真实浏览器 QA 证据

## Final verification wave
> Runs in parallel after ALL todos. ALL must APPROVE. Surface results and wait for the user's explicit okay before declaring complete. 每条最终验证任务独立给出可执行验收定义与证据路径（区别于前置 todo 的产出，须重跑关键命令，不采信执行者自述）。
- [ ] F1. Plan compliance audit
  What to do / Must NOT do: 逐条核对 todo 1-7 的产出文件与证据路径是否真实存在且非空；对照 Acceptance criteria 重跑 1-7 的关键命令；不得仅凭执行者自述通过。
  References: .omo/plans/dashboard-ui-reconstruction.md（Todos 全会话）；.omo/evidence/dashboard-ui-reconstruction/*
  Acceptance criteria (agent-executable): 1-7 的证据文件均存在且非空；`cd /Volumes/software/new-code/autograph.ai/frontend && npm run test -- --run` 退出码 0。
  QA scenarios: happy=`find /Volumes/software/new-code/autograph.ai/.omo/evidence/dashboard-ui-reconstruction -type f` 列出全部 7 类证据且非空；failure=任一证据缺失或测试非 0，审计结果 REVISE 并附缺失清单，Evidence `.omo/evidence/dashboard-ui-reconstruction/F1.txt`
  Commit: N
- [ ] F2. Code quality review
  What to do / Must NOT do: 静态检查本次改动的 vue/ts/css 文件：无 any/@ts-ignore/@ts-expect-error、无未使用 import/变量、无空 catch、无静默按钮（每个 on click 都通向 router.push、ElMessage 或状态变更）；语义令牌一致性（无新增散落 #hex，若必须新增则必须先在 DESIGN.md 记录）。不得修复非计划内代码风格。
  References: frontend/src/views/Dashboard/index.vue; frontend/src/components/StatCard.vue; frontend/src/layout/components/Navbar.vue; frontend/src/styles/components/navigation.css; frontend/src/styles/components/unified-cards.css; frontend/src/styles/components/stat-card.css; frontend/src/styles/layout/grid.css; frontend/DESIGN.md
  Acceptance criteria (agent-executable): `cd /Volumes/software/new-code/autograph.ai/frontend && npx vue-tsc --noEmit` 退出码 0；`grep -rn "as any\|@ts-ignore\|@ts-expect-error" src/views/Dashboard src/layout/components/Navbar.vue` 无匹配（退出码 1）。
  QA scenarios: happy=上述命令全部通过；failure=出现类型抑制/未使用符号/空 catch，评审 REVISE 并给出 file:line，Evidence `.omo/evidence/dashboard-ui-reconstruction/F2.txt`
  Commit: N
- [ ] F3. Real manual QA
  What to do / Must NOT do: 独立评审员（oracle）审阅 task-7 的 qa-1280/768/375.png、qa-menu.png、task-7.txt，并从源码独立判断三条用户路径（统计可读、账户不黏连、快捷操作有反馈）是否成立；不修改代码。
  References: .omo/evidence/dashboard-ui-reconstruction/qa-*.png; task-7.txt; task-4-green.txt
  Acceptance criteria (agent-executable): 评审员输出 VERDICT PASS 且无 [product] BLOCKING。
  QA scenarios: happy=oracle PASS；failure=oracle 给出 [product] BLOCKING（对比度/黏连/无反馈），返回给执行会话修复后重跑 task-7 并以同一标准重审，Evidence `.omo/evidence/dashboard-ui-reconstruction/F3.txt`
  Commit: N
- [ ] F4. Scope fidelity
  What to do / Must NOT do: `git status`/`git diff --stat` 核对本次改动文件集合仅限下列白名单；确认后端、router 表、非计划页面未被触碰（预置 dirty_worktree 改动除外，需在报告中列出）；不得破坏既有 worktree 未提交改动。
  References: .omo/plans/dashboard-ui-reconstruction.md 的 Scope IN/OUT 与各 todo 可修改文件清单；`git status --short` 输出
  Acceptance criteria (agent-executable): 改动文件集合 ⊆ 白名单 = {frontend/src/views/Dashboard/index.vue, frontend/src/layout/components/Navbar.vue, frontend/src/components/StatCard.vue, frontend/src/components/PageCard.vue, frontend/src/components/PageTemplate.vue, frontend/src/styles/components/navigation.css, frontend/src/styles/components/unified-cards.css, frontend/src/styles/components/stat-card.css, frontend/src/styles/components/cards.css, frontend/src/styles/components/page-header.css, frontend/src/styles/components/content-card-header.css, frontend/src/styles/components/card-header-unified.css, frontend/src/styles/layout/grid.css, frontend/src/styles/layout/page-background.css, frontend/src/styles/layout/unified-page-layout.css, frontend/src/styles/layout/unified-section-spacing.css, frontend/src/styles/theme-contract.css, frontend/DESIGN.md, frontend/src/test/dashboard-ulw-redesign.spec.ts, .omo/evidence/dashboard-ui-reconstruction/*}。
  QA scenarios: happy=diff --stat 集合符合白名单且后端/路由表无改动；failure=越界文件出现则评审 REVISE 并说明，Evidence `.omo/evidence/dashboard-ui-reconstruction/F4.txt`
  Commit: N

## Commit strategy
遵循仓库 Conventional Commits（中文摘要），一次提交一个 todo，提交信息在每条 todo 的 Commit 行；commit 前 `git status`/`git diff` 只暂存本 todo 相关文件，不混入预置 worktree 改动。

## Success criteria
- 桌面端三个统计卡片横向铺满且右侧无空白；平板两列、移动单列，无横向溢出。
- 浅色主题统计数字/标签使用语义令牌且对比度达 WCAG AA。
- 长用户名顶栏单行截断，菜单身份区用户名/邮箱分列、各自省略、不黏连。
- 四个快捷操作与“新建内容”点击后真实导航并带 loading/失败反馈，无静默按钮。
- dashboard-ulw-redesign.spec.ts 全绿、typecheck/build 通过。
- Playwright 三断点证据（截图+控制台）与独立视觉 QA 通过。
