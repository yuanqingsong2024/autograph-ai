import { test, expect, type Page } from '@playwright/test'

const user = {
  id: 1,
  username: 'e2e-user',
  email: 'e2e@example.com',
  role: 'user',
  permissions: ['read', 'write'],
}
const e2eToken = process.env.E2E_TEST_TOKEN ?? `e2e-${Date.now()}`

async function mockDashboardApis(page: Page) {
  await page.route('**/api/v1/**', async (route) => {
    const url = new URL(route.request().url())
    if (url.pathname.endsWith('/auth/login')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ access_token: e2eToken, token_type: 'bearer', user }) })
      return
    }
    if (url.pathname.endsWith('/auth/verify-token')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ valid: true, user }) })
      return
    }
    if (url.pathname.endsWith('/auth/user-info')) {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ success: true, data: user }) })
      return
    }
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'success', data: {} }) })
  })
}

test('匿名访问 dashboard 会跳转到登录页', async ({ page }) => {
  await page.goto('/dashboard')
  await expect(page).toHaveURL(/\/login\?redirect=\/dashboard/)
  await expect(page.getByText('欢迎回来')).toBeVisible()
})

test('登录页空输入显示校验提示', async ({ page }) => {
  await page.goto('/login')
  await page.getByRole('button', { name: '立即登录' }).click()
  await expect(page.getByText('请输入用户名')).toBeVisible()
  await expect(page.getByText('请输入密码')).toBeVisible()
})

test('mock 登录成功后进入 dashboard', async ({ page }) => {
  await mockDashboardApis(page)
  await page.goto('/login')
  await page.getByPlaceholder('请输入用户名或邮箱').fill('e2e-user')
  await page.getByPlaceholder('请输入密码').fill('password123')
  await page.getByRole('button', { name: '立即登录' }).click()
  await expect(page).toHaveURL(/\/dashboard/)
  await expect(page.getByRole('link', { name: /仪表盘/, exact: false }).first()).toBeVisible()
})

test('忘记密码对话框可以打开和取消', async ({ page }) => {
  await page.goto('/login')
  await page.getByText('忘记密码？').click()
  await expect(page.getByText('重置密码')).toBeVisible()
  await expect(page.getByPlaceholder('请输入您的注册邮箱')).toBeVisible()
  const resetDialog = page.locator('.el-dialog').filter({ hasText: '重置密码' })
  await expect(resetDialog).toBeVisible()
  const cancelButton = resetDialog.locator('button.text-btn')
  await expect(cancelButton).toBeVisible()
  await cancelButton.click({ force: true })
  await expect(page.getByPlaceholder('请输入您的注册邮箱')).not.toBeVisible()
})
