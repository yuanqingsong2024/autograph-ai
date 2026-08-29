import { test, expect, type Page } from '@playwright/test'

const user = { id: 1, username: 'e2e-user', email: 'e2e@example.com', role: 'user', permissions: ['read', 'write'] }

async function mockApis(page: Page) {
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/auth/verify-token')) return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ valid: true, user }) })
    if (path.endsWith('/auth/user-info')) return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ success: true, data: user }) })
    const responses: Record<string, unknown> = {
      '/api/v1/seo/dashboard/overview': { status: 'success', data: { health_score: 82, total_keywords: 12, organic_traffic: 340 } },
      '/api/v1/seo/dashboard/alerts': { status: 'success', data: [] },
      '/api/v1/seo/dashboard/competitor-overview': { status: 'success', data: { competitors: [] } },
      '/api/v1/seo/dashboard/score-distribution': { status: 'success', data: [] },
      '/api/v1/seo/keywords/track': { status: 'success', data: { keywords: [] } },
      '/api/v1/geo/dashboard/overview': { status: 'success', data: { total_mentions: 3, average_rank: 2.4 } },
      '/api/v1/geo/dashboard/brand-mentions': { status: 'success', data: { mentions: [] } },
      '/api/v1/geo/dashboard/platforms': { status: 'success', data: { platforms: [] } },
      '/api/v1/geo/dashboard/eeat-analysis': { status: 'success', data: {} },
      '/api/v1/publishing/health': { status: 'success', data: { healthy: true } },
      '/api/v1/publishing/platforms/list': { status: 'success', data: { platforms: [] } },
      '/api/v1/publishing/list': { status: 'success', data: { records: [], total: 0 } },
      '/api/v1/publishing/stats/overview': { status: 'success', data: { totalPublished: 0, totalFailed: 0 } },
    }
    const response = responses[path]
    if (response) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(response) })
      return
    }
    await route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ detail: 'Unmocked E2E endpoint' }) })
  })
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(({ user }) => {
    // The auth store reads auth_token (and the token cookie), not the legacy token key.
    localStorage.setItem('auth_token', 'e2e-token')
    document.cookie = 'token=e2e-token; path=/'
    localStorage.setItem('user', JSON.stringify(user))
  }, { user })
  await mockApis(page)
})

test('SEO dashboard loads its primary view', async ({ page }) => {
  await page.goto('/dashboard')
  await expect(page.locator('body')).toContainText(/SEO|仪表盘/)
})

test('SEO keywords route renders', async ({ page }) => {
  await page.goto('/seo/keywords')
  await expect(page.locator('body')).toContainText(/关键词|Keyword/i)
})

test('GEO analyze route renders', async ({ page }) => {
  await page.goto('/geo/analyze')
  await expect(page.locator('body')).toContainText(/GEO|分析/)
})

test('publishing route renders', async ({ page }) => {
  await page.goto('/publishing')
  await expect(page.locator('body')).toContainText(/发布|Publishing/i)
})
