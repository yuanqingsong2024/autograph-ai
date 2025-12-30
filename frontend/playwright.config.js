/**
 * Playwright 配置文件
 * 用于视觉回归测试
 */

import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/visual-regression',
  
  // 测试超时
  timeout: 60000,
  
  // 期望超时
  expect: {
    timeout: 10000
  },
  
  // 完全并行运行测试
  fullyParallel: false,
  
  // 失败时不重试
  retries: 0,
  
  // 单个worker（确保截图一致性）
  workers: 1,
  
  // 报告配置
  reporter: [
    ['html', { outputFolder: 'tests/visual-regression/reports' }],
    ['list']
  ],
  
  // 共享配置
  use: {
    // 基础URL
    baseURL: 'http://localhost:5173',
    
    // 截图配置
    screenshot: 'only-on-failure',
    
    // 视频配置
    video: 'retain-on-failure',
    
    // 追踪配置
    trace: 'retain-on-failure',
    
    // 浏览器配置
    headless: true,
    
    // 视口大小（默认）
    viewport: { width: 1920, height: 1080 },
    
    // 忽略HTTPS错误
    ignoreHTTPSErrors: true,
    
    // 等待网络空闲
    waitForLoadState: 'networkidle'
  },
  
  // 项目配置
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] }
    }
  ],
  
  // Web服务器配置
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:5173',
    reuseExistingServer: !process.env.CI,
    timeout: 120000
  }
});
