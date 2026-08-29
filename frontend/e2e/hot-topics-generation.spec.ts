import { test, expect, type Page } from '@playwright/test'

const token = process.env.E2E_TEST_TOKEN ?? `e2e-${Date.now()}-${Math.random().toString(36).slice(2)}`
const topic = {
  id: 'topic-e2e-1',
  title: 'AI 助力内容创作提效',
  platform: 'zhihu',
  heatIndex: 12800,
  trend: 'up',
  description: '人工智能正在改变内容创作工作流。',
  url: 'https://example.com/topics/ai-creation',
}

async function installAuth(page: Page) {
  await page.addInitScript(({ authToken }) => {
    localStorage.setItem('auth_token', authToken)
    localStorage.setItem('userInfo_1', JSON.stringify({
      id: 1,
      username: 'e2e-user',
      email: 'e2e@example.com',
      role: 'user',
      permissions: ['read', 'write'],
    }))
    document.cookie = `token=${encodeURIComponent(authToken)}; path=/`
  }, { authToken: token })
}

async function mockApis(page: Page) {
  await page.route('**/api/v1/**', async (route) => {
    const request = route.request()
    const pathname = new URL(request.url()).pathname

    if (pathname.endsWith('/auth/verify-token')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ valid: true }) })
      return
    }
    if (pathname.endsWith('/auth/user-info')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ success: true, data: { id: 1, username: 'e2e-user', email: 'e2e@example.com' } }) })
      return
    }
    if (pathname.endsWith('/trending/topics')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'success', data: { topics: [topic], source: 'e2e' } }) })
      return
    }
    if (pathname.endsWith('/trending/analyze')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ analysis_status: 'completed', results: [{ title: 'AI 助力内容创作提效', url: topic.url, summary: '围绕 AI 提效展开创作，突出真实工作流收益。', seo_title: 'AI 内容创作提效指南', seo_keywords: ['AI创作', '内容提效'], geo_suggestions: ['补充实践案例'] }] }) })
      return
    }
    if (pathname.endsWith('/trending/refresh')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'success' }) })
      return
    }
    const allowedPaths: Record<string, unknown> = {
      '/api/v1/ai/models': { status: 'success', data: { models: [] } },
      '/api/v1/ai/generation/list': { status: 'success', data: { items: [], total: 0 } },
      '/api/v1/data-collection/list': { status: 'success', data: { items: [], total: 0 } },
      '/api/v1/publishing/list': { status: 'success', data: { records: [], total: 0 } },
    }
    const response = allowedPaths[pathname]
    if (response) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(response) })
      return
    }
    await route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ detail: 'Unmocked E2E endpoint' }) })
  })
}

test('热点加载、AI分析并预填 CreationCenter generation', async ({ page }) => {
  await installAuth(page)
  await mockApis(page)
  await page.goto('/creation-center')

  await expect(page.getByRole('heading', { name: '创作中心' })).toBeVisible()
  await page.getByRole('button', { name: '热门话题' }).click()
  await expect(page.getByText(topic.title)).toBeVisible()

  await page.getByRole('button', { name: 'AI 分析热点' }).click()
  await expect(page.getByText('分析完成')).toBeVisible()
  await expect(page.getByText('AI 内容创作提效指南')).toBeVisible()

  await page.getByRole('button', { name: '使用此热点创作' }).click()
  await expect(page).toHaveURL(/\/creation-center\?tab=generation/)
  await expect(page.locator('.source-topic')).toContainText(topic.title)
  await expect(page.getByPlaceholder('标题')).toHaveValue('AI 内容创作提效指南')
  await expect(page.getByPlaceholder('摘要')).toHaveValue('围绕 AI 提效展开创作，突出真实工作流收益。')
  await expect(page.getByPlaceholder('关键词（逗号分隔）')).toHaveValue('AI创作, 内容提效')
})
