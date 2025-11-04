# 前端测试文档

## 概述

本文档详细说明 Autograph.ai 前端应用的测试策略、测试用例和测试实践。

## 测试框架

### Vitest - 单元测试

Vitest 是一个由 Vite 驱动的极速单元测试框架，与 Vue 3 完美集成。

**特点**:
- 极快的测试执行速度
- 与 Vite 配置共享
- 兼容 Jest API
- 原生 ESM 支持
- 智能监听模式

### Playwright - E2E 测试

Playwright 是一个现代化的端到端测试框架，支持多浏览器测试。

**特点**:
- 跨浏览器支持（Chromium、Firefox、WebKit）
- 自动等待机制
- 强大的选择器
- 网络拦截
- 截图和视频录制

## 单元测试

### 组件测试

#### 1. ThemeSwitch 组件测试

**测试文件**: `tests/unit/components/ThemeSwitch.spec.js`

```javascript
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import ThemeSwitch from '@/components/ThemeSwitch.vue'

describe('ThemeSwitch.vue', () => {
  let wrapper

  beforeEach(() => {
    // 清理 localStorage
    localStorage.clear()
    
    // Mock matchMedia
    Object.defineProperty(window, 'matchMedia', {
      writable: true,
      value: vi.fn().mockImplementation(query => ({
        matches: false,
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    })
  })

  it('should render theme switch button', () => {
    wrapper = mount(ThemeSwitch)
    expect(wrapper.find('button').exists()).toBe(true)
  })

  it('should toggle theme on click', async () => {
    wrapper = mount(ThemeSwitch)
    const button = wrapper.find('button')
    
    // 初始主题应该是 light
    expect(wrapper.vm.currentTheme).toBe('light')
    
    // 点击切换到 dark
    await button.trigger('click')
    expect(wrapper.vm.currentTheme).toBe('dark')
    
    // 再次点击切换回 light
    await button.trigger('click')
    expect(wrapper.vm.currentTheme).toBe('light')
  })

  it('should save theme preference to localStorage', async () => {
    wrapper = mount(ThemeSwitch)
    const button = wrapper.find('button')
    
    await button.trigger('click')
    expect(localStorage.setItem).toHaveBeenCalledWith('theme', 'dark')
  })

  it('should apply theme class to document', async () => {
    wrapper = mount(ThemeSwitch)
    const button = wrapper.find('button')
    
    await button.trigger('click')
    expect(document.documentElement.classList.contains('dark')).toBe(true)
  })

  it('should load saved theme on mount', () => {
    localStorage.setItem('theme', 'dark')
    wrapper = mount(ThemeSwitch)
    
    expect(wrapper.vm.currentTheme).toBe('dark')
  })
})
```

#### 2. ErrorBoundary 组件测试

**测试文件**: `tests/unit/components/ErrorBoundary.spec.js`

```javascript
import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import ErrorBoundary from '@/components/ErrorBoundary.vue'

describe('ErrorBoundary.vue', () => {
  it('should render children when no error', () => {
    const wrapper = mount(ErrorBoundary, {
      slots: {
        default: '<div class="child">Child Content</div>'
      }
    })
    
    expect(wrapper.find('.child').exists()).toBe(true)
    expect(wrapper.text()).toContain('Child Content')
  })

  it('should catch and display error', async () => {
    const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
    
    const ThrowError = {
      template: '<div>{{ throwError() }}</div>',
      methods: {
        throwError() {
          throw new Error('Test error')
        }
      }
    }
    
    const wrapper = mount(ErrorBoundary, {
      slots: {
        default: ThrowError
      }
    })
    
    await wrapper.vm.$nextTick()
    
    expect(wrapper.vm.hasError).toBe(true)
    expect(wrapper.text()).toContain('出错了')
    
    errorSpy.mockRestore()
  })

  it('should allow error recovery', async () => {
    const wrapper = mount(ErrorBoundary)
    
    // 模拟错误
    wrapper.vm.hasError = true
    wrapper.vm.errorMessage = 'Test error'
    await wrapper.vm.$nextTick()
    
    // 点击重试按钮
    const retryButton = wrapper.find('button')
    await retryButton.trigger('click')
    
    expect(wrapper.vm.hasError).toBe(false)
  })
})
```

### Store 测试

#### 1. User Store 测试

**测试文件**: `tests/unit/stores/user.spec.js`

```javascript
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useUserStore } from '@/stores/user'

describe('User Store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
    vi.clearAllMocks()
  })

  it('should initialize with empty state', () => {
    const store = useUserStore()
    
    expect(store.token).toBe('')
    expect(store.userInfo).toEqual({})
    expect(store.isLoggedIn).toBe(false)
  })

  it('should set user info on login', () => {
    const store = useUserStore()
    const userData = {
      token: 'test-token',
      userInfo: {
        id: 1,
        username: 'testuser',
        email: 'test@example.com'
      }
    }
    
    store.setUserInfo(userData)
    
    expect(store.token).toBe('test-token')
    expect(store.userInfo.username).toBe('testuser')
    expect(store.isLoggedIn).toBe(true)
  })

  it('should save user data to localStorage', () => {
    const store = useUserStore()
    const userData = {
      token: 'test-token',
      userInfo: { id: 1, username: 'testuser' }
    }
    
    store.setUserInfo(userData)
    
    const savedData = JSON.parse(localStorage.getItem('user_1'))
    expect(savedData.token).toBe('test-token')
  })

  it('should clear user data on logout', () => {
    const store = useUserStore()
    
    // 先登录
    store.setUserInfo({
      token: 'test-token',
      userInfo: { id: 1, username: 'testuser' }
    })
    
    // 登出
    store.logout()
    
    expect(store.token).toBe('')
    expect(store.userInfo).toEqual({})
    expect(store.isLoggedIn).toBe(false)
  })

  it('should restore user data from localStorage', () => {
    // 模拟已保存的用户数据
    const savedData = {
      token: 'saved-token',
      userInfo: { id: 1, username: 'saveduser' },
      loginTime: new Date().toISOString()
    }
    localStorage.setItem('user_1', JSON.stringify(savedData))
    
    const store = useUserStore()
    store.initializeUser()
    
    expect(store.token).toBe('saved-token')
    expect(store.userInfo.username).toBe('saveduser')
  })
})
```

### 工具函数测试

#### 1. API 客户端测试

**测试文件**: `tests/unit/api/index.spec.js`

```javascript
import { describe, it, expect, beforeEach, vi } from 'vitest'
import axios from 'axios'
import { apiClient, login, getConfigs } from '@/api'

vi.mock('axios')

describe('API Client', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should add authorization header to requests', async () => {
    const mockToken = 'test-token'
    localStorage.setItem('token', mockToken)
    
    axios.create.mockReturnValue({
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() }
      },
      get: vi.fn().mockResolvedValue({ data: {} })
    })
    
    // 测试请求拦截器逻辑
    const config = { headers: {} }
    const interceptor = axios.create().interceptors.request.use.mock.calls[0][0]
    const result = interceptor(config)
    
    expect(result.headers.Authorization).toBe(`Bearer ${mockToken}`)
  })

  it('should handle API errors', async () => {
    const mockError = {
      response: {
        status: 401,
        data: { message: 'Unauthorized' }
      }
    }
    
    axios.create.mockReturnValue({
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() }
      },
      get: vi.fn().mockRejectedValue(mockError)
    })
    
    // 测试响应拦截器错误处理
    const errorInterceptor = axios.create().interceptors.response.use.mock.calls[0][1]
    
    try {
      await errorInterceptor(mockError)
    } catch (error) {
      expect(error.response.status).toBe(401)
    }
  })
})

describe('API Methods', () => {
  it('should call login endpoint', async () => {
    const mockResponse = { data: { token: 'test-token' } }
    axios.post = vi.fn().mockResolvedValue(mockResponse)
    
    const credentials = { username: 'test', password: 'pass' }
    const result = await login(credentials)
    
    expect(axios.post).toHaveBeenCalledWith('/api/auth/login', credentials)
    expect(result.data.token).toBe('test-token')
  })

  it('should call get configs endpoint', async () => {
    const mockResponse = { data: { configs: [] } }
    axios.get = vi.fn().mockResolvedValue(mockResponse)
    
    const result = await getConfigs()
    
    expect(axios.get).toHaveBeenCalledWith('/api/configs')
    expect(result.data.configs).toEqual([])
  })
})
```

#### 2. 主题系统测试

**测试文件**: `tests/unit/utils/theme-system.spec.js`

```javascript
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { ThemeSystem } from '@/utils/theme-system'

describe('ThemeSystem', () => {
  let themeSystem

  beforeEach(() => {
    themeSystem = new ThemeSystem()
    localStorage.clear()
    document.documentElement.className = ''
  })

  it('should initialize with default theme', () => {
    expect(themeSystem.currentTheme).toBe('light')
  })

  it('should switch theme', () => {
    themeSystem.setTheme('dark')
    
    expect(themeSystem.currentTheme).toBe('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)
  })

  it('should save theme preference', () => {
    themeSystem.setTheme('dark')
    
    expect(localStorage.getItem('theme')).toBe('dark')
  })

  it('should load saved theme', () => {
    localStorage.setItem('theme', 'dark')
    
    const newThemeSystem = new ThemeSystem()
    expect(newThemeSystem.currentTheme).toBe('dark')
  })

  it('should detect system theme', () => {
    window.matchMedia = vi.fn().mockImplementation(query => ({
      matches: query === '(prefers-color-scheme: dark)',
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn()
    }))
    
    const systemTheme = themeSystem.getSystemTheme()
    expect(systemTheme).toBe('dark')
  })
})
```

## E2E 测试

### 用户认证流程测试

**测试文件**: `tests/e2e/auth.spec.js`

```javascript
import { test, expect } from '@playwright/test'

test.describe('User Authentication', () => {
  test('should login with valid credentials', async ({ page }) => {
    await page.goto('/login')
    
    // 填写登录表单
    await page.fill('input[name="username"]', 'testuser')
    await page.fill('input[name="password"]', 'password123')
    
    // 点击登录按钮
    await page.click('button[type="submit"]')
    
    // 验证跳转到仪表盘
    await expect(page).toHaveURL('/dashboard')
    
    // 验证用户信息显示
    await expect(page.locator('.user-info')).toContainText('testuser')
  })

  test('should show error with invalid credentials', async ({ page }) => {
    await page.goto('/login')
    
    await page.fill('input[name="username"]', 'wronguser')
    await page.fill('input[name="password"]', 'wrongpass')
    await page.click('button[type="submit"]')
    
    // 验证错误提示
    await expect(page.locator('.error-message')).toBeVisible()
    await expect(page.locator('.error-message')).toContainText('用户名或密码错误')
  })

  test('should logout successfully', async ({ page }) => {
    // 先登录
    await page.goto('/login')
    await page.fill('input[name="username"]', 'testuser')
    await page.fill('input[name="password"]', 'password123')
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL('/dashboard')
    
    // 点击登出
    await page.click('.user-menu')
    await page.click('text=退出登录')
    
    // 验证跳转到登录页
    await expect(page).toHaveURL('/login')
  })

  test('should redirect to login when accessing protected route', async ({ page }) => {
    await page.goto('/dashboard')
    
    // 未登录应该重定向到登录页
    await expect(page).toHaveURL(/\/login/)
  })
})
```

### 数据采集流程测试

**测试文件**: `tests/e2e/data-collection.spec.js`

```javascript
import { test, expect } from '@playwright/test'

test.describe('Data Collection', () => {
  test.beforeEach(async ({ page }) => {
    // 登录
    await page.goto('/login')
    await page.fill('input[name="username"]', 'testuser')
    await page.fill('input[name="password"]', 'password123')
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL('/dashboard')
  })

  test('should collect data from platform', async ({ page }) => {
    await page.goto('/data-collection')
    
    // 选择平台
    await page.click('.platform-selector')
    await page.click('text=微博')
    
    // 输入关键词
    await page.fill('input[placeholder*="关键词"]', 'AI人工智能')
    
    // 设置采集数量
    await page.fill('input[type="number"]', '10')
    
    // 开始采集
    await page.click('button:has-text("开始采集")')
    
    // 等待采集完成
    await expect(page.locator('.collection-status')).toContainText('采集完成', {
      timeout: 30000
    })
    
    // 验证结果列表
    const resultItems = page.locator('.result-item')
    await expect(resultItems).toHaveCount(10)
  })

  test('should view collected data details', async ({ page }) => {
    await page.goto('/data-collection')
    
    // 点击第一条数据
    await page.click('.result-item:first-child')
    
    // 验证详情对话框
    await expect(page.locator('.detail-dialog')).toBeVisible()
    await expect(page.locator('.detail-title')).toBeVisible()
    await expect(page.locator('.detail-content')).toBeVisible()
  })

  test('should delete collected data', async ({ page }) => {
    await page.goto('/data-collection')
    
    // 点击删除按钮
    await page.click('.result-item:first-child .delete-btn')
    
    // 确认删除
    await page.click('button:has-text("确定")')
    
    // 验证删除成功提示
    await expect(page.locator('.success-message')).toContainText('删除成功')
  })
})
```

### AI 内容生成流程测试

**测试文件**: `tests/e2e/ai-generation.spec.js`

```javascript
import { test, expect } from '@playwright/test'

test.describe('AI Content Generation', () => {
  test.beforeEach(async ({ page }) => {
    // 登录
    await page.goto('/login')
    await page.fill('input[name="username"]', 'testuser')
    await page.fill('input[name="password"]', 'password123')
    await page.click('button[type="submit"]')
  })

  test('should generate content with AI', async ({ page }) => {
    await page.goto('/ai-generation')
    
    // 输入标题
    await page.fill('input[placeholder*="标题"]', '人工智能的未来发展')
    
    // 选择内容类型
    await page.selectOption('select[name="contentType"]', 'article')
    
    // 选择写作风格
    await page.selectOption('select[name="style"]', 'professional')
    
    // 点击生成
    await page.click('button:has-text("生成内容")')
    
    // 等待生成完成（AI 调用可能需要较长时间）
    await expect(page.locator('.generated-content')).toBeVisible({
      timeout: 120000
    })
    
    // 验证生成的内容不为空
    const content = await page.locator('.generated-content').textContent()
    expect(content.length).toBeGreaterThan(0)
  })

  test('should edit generated content', async ({ page }) => {
    await page.goto('/ai-generation')
    
    // 假设已有生成的内容
    await page.click('.content-item:first-child')
    
    // 点击编辑按钮
    await page.click('button:has-text("编辑")')
    
    // 修改内容
    await page.fill('.editor textarea', '修改后的内容')
    
    // 保存
    await page.click('button:has-text("保存")')
    
    // 验证保存成功
    await expect(page.locator('.success-message')).toContainText('保存成功')
  })
})
```

### 内容发布流程测试

**测试文件**: `tests/e2e/publishing.spec.js`

```javascript
import { test, expect } from '@playwright/test'

test.describe('Content Publishing', () => {
  test.beforeEach(async ({ page }) => {
    // 登录
    await page.goto('/login')
    await page.fill('input[name="username"]', 'testuser')
    await page.fill('input[name="password"]', 'password123')
    await page.click('button[type="submit"]')
  })

  test('should publish content to platform', async ({ page }) => {
    await page.goto('/publishing')
    
    // 选择要发布的内容
    await page.click('.content-selector')
    await page.click('.content-option:first-child')
    
    // 选择发布平台
    await page.check('input[value="weibo"]')
    
    // 点击发布
    await page.click('button:has-text("发布")')
    
    // 等待发布完成
    await expect(page.locator('.publish-status')).toContainText('发布成功', {
      timeout: 30000
    })
  })

  test('should batch publish to multiple platforms', async ({ page }) => {
    await page.goto('/publishing')
    
    // 选择内容
    await page.click('.content-selector')
    await page.click('.content-option:first-child')
    
    // 选择多个平台
    await page.check('input[value="weibo"]')
    await page.check('input[value="wechat"]')
    await page.check('input[value="zhihu"]')
    
    // 批量发布
    await page.click('button:has-text("批量发布")')
    
    // 验证发布结果
    await expect(page.locator('.publish-result')).toBeVisible()
    await expect(page.locator('.success-count')).toContainText('3')
  })

  test('should view publish history', async ({ page }) => {
    await page.goto('/publishing')
    
    // 切换到历史记录标签
    await page.click('text=发布历史')
    
    // 验证历史记录列表
    await expect(page.locator('.history-list')).toBeVisible()
    await expect(page.locator('.history-item')).toHaveCount(5)
  })
})
```

## 可访问性测试

**测试文件**: `tests/a11y/accessibility.spec.js`

```javascript
import { test, expect } from '@playwright/test'
import { injectAxe, checkA11y } from 'axe-playwright'

test.describe('Accessibility Tests', () => {
  test('login page should not have accessibility violations', async ({ page }) => {
    await page.goto('/login')
    await injectAxe(page)
    await checkA11y(page, null, {
      detailedReport: true,
      detailedReportOptions: {
        html: true
      }
    })
  })

  test('dashboard should not have accessibility violations', async ({ page }) => {
    // 登录
    await page.goto('/login')
    await page.fill('input[name="username"]', 'testuser')
    await page.fill('input[name="password"]', 'password123')
    await page.click('button[type="submit"]')
    
    await injectAxe(page)
    await checkA11y(page)
  })

  test('should support keyboard navigation', async ({ page }) => {
    await page.goto('/login')
    
    // Tab 键导航
    await page.keyboard.press('Tab')
    await expect(page.locator('input[name="username"]')).toBeFocused()
    
    await page.keyboard.press('Tab')
    await expect(page.locator('input[name="password"]')).toBeFocused()
    
    await page.keyboard.press('Tab')
    await expect(page.locator('button[type="submit"]')).toBeFocused()
    
    // Enter 键提交
    await page.keyboard.press('Enter')
  })

  test('should have proper ARIA labels', async ({ page }) => {
    await page.goto('/dashboard')
    
    // 验证 ARIA 标签
    await expect(page.locator('[aria-label="主导航"]')).toBeVisible()
    await expect(page.locator('[aria-label="用户菜单"]')).toBeVisible()
  })

  test('should have sufficient color contrast', async ({ page }) => {
    await page.goto('/login')
    await injectAxe(page)
    
    // 检查颜色对比度
    await checkA11y(page, null, {
      rules: {
        'color-contrast': { enabled: true }
      }
    })
  })
})
```

## 性能测试

**测试文件**: `tests/performance/performance.spec.js`

```javascript
import { test, expect } from '@playwright/test'

test.describe('Performance Tests', () => {
  test('page load time should be under 3 seconds', async ({ page }) => {
    const startTime = Date.now()
    await page.goto('/dashboard')
    const loadTime = Date.now() - startTime
    
    expect(loadTime).toBeLessThan(3000)
  })

  test('API response time should be acceptable', async ({ page }) => {
    await page.goto('/dashboard')
    
    // 监听 API 请求
    const [response] = await Promise.all([
      page.waitForResponse(resp => resp.url().includes('/api/statistics')),
      page.reload()
    ])
    
    const timing = response.timing()
    expect(timing.responseEnd - timing.requestStart).toBeLessThan(1000)
  })

  test('should handle large data sets efficiently', async ({ page }) => {
    await page.goto('/data-collection')
    
    // 加载大量数据
    await page.evaluate(() => {
      // 模拟加载 1000 条数据
      window.testData = Array.from({ length: 1000 }, (_, i) => ({
        id: i,
        title: `Item ${i}`,
        content: `Content ${i}`
      }))
    })
    
    // 验证渲染性能
    const startTime = Date.now()
    await page.locator('.result-item').first().waitFor()
    const renderTime = Date.now() - startTime
    
    expect(renderTime).toBeLessThan(2000)
  })
})
```

## 测试覆盖率要求

### 覆盖率目标

| 模块 | 行覆盖率 | 函数覆盖率 | 分支覆盖率 |
|------|---------|-----------|-----------|
| 核心业务逻辑 | ≥ 80% | ≥ 80% | ≥ 75% |
| 工具函数 | ≥ 90% | ≥ 90% | ≥ 85% |
| 组件 | ≥ 70% | ≥ 70% | ≥ 65% |
| Store | ≥ 85% | ≥ 85% | ≥ 80% |
| 整体 | ≥ 70% | ≥ 70% | ≥ 65% |

### 查看覆盖率报告

```bash
# 生成覆盖率报告
npm run test:coverage

# 打开 HTML 报告
open coverage/index.html
```

## 测试最佳实践

### 1. 测试隔离

每个测试应该独立运行，不依赖其他测试：

```javascript
beforeEach(() => {
  // 重置状态
  localStorage.clear()
  sessionStorage.clear()
  vi.clearAllMocks()
})
```

### 2. 使用有意义的测试名称

```javascript
// ❌ 不好
it('test 1', () => {})

// ✅ 好
it('should display error message when login fails', () => {})
```

### 3. 遵循 AAA 模式

```javascript
it('should add item to cart', () => {
  // Arrange - 准备测试数据
  const item = { id: 1, name: 'Product' }
  
  // Act - 执行操作
  addToCart(item)
  
  // Assert - 验证结果
  expect(cart.items).toContain(item)
})
```

### 4. 避免测试实现细节

```javascript
// ❌ 测试实现细节
it('should call fetchData method', () => {
  const spy = vi.spyOn(component, 'fetchData')
  component.loadData()
  expect(spy).toHaveBeenCalled()
})

// ✅ 测试行为
it('should display data after loading', async () => {
  await component.loadData()
  expect(component.data).not.toBeEmpty()
})
```

### 5. 使用 Fixtures 管理测试数据

```javascript
// tests/fixtures/user.js
export const mockUser = {
  id: 1,
  username: 'testuser',
  email: 'test@example.com'
}

// 在测试中使用
import { mockUser } from '../fixtures/user'

it('should display user info', () => {
  renderUserProfile(mockUser)
  expect(screen.getByText('testuser')).toBeInTheDocument()
})
```

## 常见问题

### 1. 测试运行缓慢

**解决方案**:
- 使用 `test.concurrent` 并行运行测试
- 减少不必要的等待时间
- 使用 Mock 替代真实 API 调用

### 2. 测试不稳定（Flaky Tests）

**解决方案**:
- 使用 Playwright 的自动等待机制
- 避免使用固定的 `setTimeout`
- 确保测试数据的一致性

### 3. 覆盖率不足

**解决方案**:
- 识别未覆盖的代码路径
- 添加边界条件测试
- 测试错误处理逻辑

## 参考资源

- [Vitest 官方文档](https://vitest.dev/)
- [Vue Test Utils 文档](https://test-utils.vuejs.org/)
- [Playwright 文档](https://playwright.dev/)
- [Testing Library 最佳实践](https://testing-library.com/docs/guiding-principles)
