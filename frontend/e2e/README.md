# E2E 测试指南

## 概述

Autograph.ai 使用 Playwright 进行端到端测试，确保核心用户旅程的正确性。

## 测试文件

| 文件 | 覆盖范围 |
|------|----------|
| `auth.spec.ts` | 登录/注册/找回密码 |
| `seo-geo-publishing.spec.ts` | SEO/GEO/发布路由 |
| `geo-promotion.spec.ts` | GEO 推广功能 |
| `hot-topics-generation.spec.ts` | 热点话题生成 |

## 运行测试

```bash
# 开发环境（本地）
cd frontend
npm run test:e2e

# UI 模式（可视化调试）
npm run test:e2e:ui

# 有头模式（浏览器可见）
npm run test:e2e:headed

# 调试模式（Playwright Inspector）
npm run test:e2e:debug
```

## CI 执行

E2E 测试在 GitHub Actions CI 中自动运行：

```yaml
# .github/workflows/ci.yml
e2e:
  name: Frontend · Playwright E2E
  runs-on: ubuntu-latest
  steps:
    - uses: actions/cache@v4
      with:
        path: ~/.cache/ms-playwright
        key: playwright-${{ runner.os }}-${{ hashFiles('frontend/package-lock.json') }}
    - run: npx playwright install --with-deps chromium
    - run: npx playwright test
```

## 测试数据

E2E 测试使用 Mock 数据，不依赖真实后端：

```typescript
const user = {
  id: 1,
  username: 'e2e-user',
  email: 'e2e@example.com',
  role: 'user',
  permissions: ['read', 'write'],
}

async function mockApis(page: Page) {
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    // 根据路径返回 Mock 数据
  })
}
```

## 添加新测试

```typescript
import { test, expect, type Page } from '@playwright/test'

test.describe('功能模块', () => {
  test.beforeEach(async ({ page }) => {
    // 设置测试前置条件
    await setupTestUser(page)
  })

  test('用户场景描述', async ({ page }) => {
    await page.goto('/target-route')
    
    // 执行操作
    await page.click('button')
    
    // 验证结果
    await expect(page.locator('.result')).toBeVisible()
  })
})
```

## 测试报告

CI 运行后，报告保存在 `playwright-report/`，可通过 GitHub Artifacts 下载。

## 覆盖目标

| 用户旅程 | 状态 |
|----------|------|
| 登录 → 仪表盘 | ✅ 已覆盖 |
| 登录 → 关键词研究 | ✅ 已覆盖 |
| 登录 → GEO 分析 | ✅ 已覆盖 |
| 登录 → 发布管理 | ✅ 已覆盖 |
| 设置页面 | ⚠️ 待补充 |
| 管理后台 | ⚠️ 待补充 |
| 错误状态 | ⚠️ 待补充 |
