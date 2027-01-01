import { test, expect, type Page } from '@playwright/test'

const user = { id: 1, username: 'e2e-user', email: 'e2e@example.com', role: 'user', permissions: ['read', 'write'] }

const EMPTY_LIST = { success: true, message: 'ok', data: { items: [], total: 0, limit: 20, offset: 0 } }

async function mockApis(page: Page) {
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/auth/verify-token')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ valid: true, user }) })
    }
    if (path.endsWith('/auth/user-info')) {
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ success: true, data: user }) })
    }
    if (path.endsWith('/user/preferences')) {
      return route.fulfill({ json: { success: true, data: { theme: 'light', density: 'default' } } })
    }
    // 品牌列表：提供一个 Campaign 供工作台恢复
    if (path.endsWith('/geo-promotion/brands')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true, message: 'ok', data: {
            items: [{
              campaign: { id: 1, name: 'E2E 活动', status: 'active', locale: 'zh-CN', created_at: '2026-01-01T00:00:00Z' },
              brand: { id: 1, user_id: 1, canonical_name: 'E2E 品牌', website_url: null, locale: 'zh-CN', aliases: null, industry: null, description: null, created_at: '2026-01-01T00:00:00Z', updated_at: '2026-01-01T00:00:00Z' },
            }],
            total: 1, limit: 20, offset: 0,
          },
        }),
      })
    }
    // 其余 GEO promotion 端点返回空列表/空状态
    if (path.includes('/geo-promotion/')) {
      if (path.endsWith('/metrics')) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            success: true, message: 'ok',
            data: {
              campaign_id: 1, baseline_run_id: 0, retest_run_id: null,
              window_start: '2026-01-01T00:00:00Z', window_end: '2026-01-02T00:00:00Z',
              question_set_hash: 'hash', metrics: {}, delta: null,
            },
          }),
        })
      }
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(EMPTY_LIST) })
    }
    return route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ detail: 'Unmocked' }) })
  })
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(({ user }) => {
    localStorage.setItem('auth_token', 'e2e-token')
    document.cookie = 'token=e2e-token; path=/'
    localStorage.setItem('user', JSON.stringify(user))
  }, { user })
  await mockApis(page)
})

test('GEO 推广工作台渲染五个视图标签', async ({ page }) => {
  await page.goto('/geo/promotion')
  // 页面加载，标题存在
  await expect(page.getByRole('heading', { name: 'GEO 推广工作台', exact: true, level: 2 })).toBeVisible()
  // 五个视图标签
  await expect(page.locator('body')).toContainText(/品牌知识/)
  await expect(page.locator('body')).toContainText(/可见度诊断/)
  await expect(page.locator('body')).toContainText(/内容生产/)
  await expect(page.locator('body')).toContainText(/内容资产/)
  await expect(page.locator('body')).toContainText(/效果监测/)
})

test('品牌知识视图默认渲染空态', async ({ page }) => {
  await page.goto('/geo/promotion')
  await expect(page.locator('body')).toContainText(/暂无知识条目|暂无条目/)
})

test('效果监测视图显示未测量空态', async ({ page }) => {
  await page.goto('/geo/promotion')
  await page.getByRole('tab', { name: '效果监测' }).click()
  await expect(page.locator('body')).toContainText(/未测量/)
  // 不应显示 0% 充当已测指标
  const text = await page.locator('body').innerText()
  expect(text).not.toContain('0%')
})

// ============================================================================
// 移动端视口（390×844）响应式验证
// ============================================================================

test.describe('移动端视口 390×844', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('五视图标签可切换且无横向溢出', async ({ page }) => {
    await page.goto('/geo/promotion')
    await expect(page.getByRole('heading', { name: 'GEO 推广工作台', exact: true, level: 2 })).toBeVisible()
    for (const tab of ['品牌知识', '可见度诊断', '内容生产', '内容资产', '效果监测']) {
      await page.getByRole('tab', { name: tab }).click()
      await expect(page.getByRole('tab', { name: tab })).toHaveAttribute('aria-selected', 'true')
    }
    // 无横向滚动溢出
    const overflowX = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth)
    expect(overflowX).toBe(false)
  })
})

// ============================================================================
// 平板视口（1024×768）响应式验证
// ============================================================================

test.describe('平板视口 1024×768', () => {
  test.use({ viewport: { width: 1024, height: 768 } })

  test('品牌知识空态在平板正常渲染', async ({ page }) => {
    await page.goto('/geo/promotion')
    await expect(page.locator('body')).toContainText(/暂无知识条目|暂无条目/)
    const overflowX = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth)
    expect(overflowX).toBe(false)
  })
})