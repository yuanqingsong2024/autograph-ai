# Implementation Plan

## 1. 创建系统预设模板数据和工具函数

- [x] 1.1 创建系统预设模板数据文件
  - 在 `frontend/src/config/` 目录下创建 `systemTemplates.js`
  - 定义 6 个系统预设模板（专业文章、社交媒体、营销文案、短视频脚本、新闻稿、幽默博客）
  - 包含完整的模板内容、变量定义、示例内容和适用场景
  - _Requirements: 5.1, 5.3_

- [x] 1.2 创建模板工具函数
  - 在 `frontend/src/utils/` 目录下创建 `templateUtils.js`
  - 实现模板筛选函数 `filterTemplatesByCategory`
  - 实现模板搜索函数 `searchTemplates`
  - 实现模板应用函数 `applyTemplateToForm`
  - 实现使用历史管理函数 `updateRecentTemplates`
  - _Requirements: 1.4, 1.5, 3.4, 5.5_

- [x] 1.3 编写属性测试：分类筛选正确性
  - **Property 2: 分类筛选正确性**
  - **Validates: Requirements 1.4**

- [x] 1.4 编写属性测试：搜索结果包含性
  - **Property 10: 搜索结果包含性**
  - **Validates: Requirements 5.5**

## 2. 创建用户偏好管理 composable

- [x] 2.1 创建 useTemplatePreferences composable
  - 在 `frontend/src/composables/` 目录下创建 `useTemplatePreferences.js`
  - 实现最近使用模板的读取和保存
  - 实现面板展开状态的读取和保存
  - 实现帮助文档已读状态的管理
  - 使用 localStorage 进行持久化
  - _Requirements: 2.5, 3.1, 6.3_

- [x] 2.2 编写属性测试：用户偏好持久化
  - **Property 11: 用户偏好持久化**
  - **Validates: Requirements 2.5, 6.3**

- [x] 2.3 编写属性测试：最近使用模板数量限制
  - **Property 4: 最近使用模板数量限制**
  - **Validates: Requirements 3.1**

## 3. 优化 TemplateLibrary 组件

- [ ] 3.1 增强 TemplateLibrary 组件支持多种显示模式
  - 修改 `frontend/src/components/TemplateLibrary.vue`
  - 添加 `mode` prop 支持 dialog/sidebar/embedded 三种模式
  - 根据模式调整布局和样式
  - 添加系统模板标签显示
  - _Requirements: 4.2, 5.2_

- [ ] 3.2 添加系统预设模板加载逻辑
  - 在组件初始化时合并系统模板和用户模板
  - 系统模板显示"系统"标签
  - 实现使用次数统计
  - _Requirements: 1.1, 5.1, 5.4_

- [ ] 3.3 优化空状态显示
  - 添加友好的空状态提示
  - 显示创建模板的引导按钮
  - 添加系统模板推荐
  - _Requirements: 1.2_

- [x] 3.4 编写属性测试：系统模板数量保证
  - **Property 1: 系统模板数量保证**
  - **Validates: Requirements 1.1, 5.1**

- [x] 3.5 编写属性测试：系统模板标识正确性
  - **Property 7: 系统模板标识正确性**
  - **Validates: Requirements 5.2**

## 4. Checkpoint - 确保所有测试通过

- [ ] 4. Checkpoint
  - Ensure all tests pass, ask the user if questions arise.

## 5. 创建 QuickTemplatePanel 组件

- [ ] 5.1 创建快速模板面板组件
  - 在 `frontend/src/components/` 目录下创建 `QuickTemplatePanel.vue`
  - 显示最近使用的 3 个模板
  - 显示系统推荐的热门模板
  - 支持一键应用模板
  - 添加"更多模板"按钮
  - _Requirements: 3.1, 3.2, 3.3, 3.5_

- [x] 5.2 编写属性测试：使用历史更新正确性
  - **Property 5: 使用历史更新正确性**
  - **Validates: Requirements 3.4**

## 6. 创建 HelpDocPanel 组件

- [ ] 6.1 创建帮助文档面板组件
  - 在 `frontend/src/components/` 目录下创建 `HelpDocPanel.vue`
  - 包含功能介绍、使用步骤（1-2-3）、内容类型说明、写作风格说明、常见问题解答
  - 支持折叠/展开
  - 支持步骤点击高亮
  - _Requirements: 2.1, 2.2, 2.3, 2.4_

## 7. 创建 AIGenerationSidebar 组件

- [ ] 7.1 创建 AI 生成页面侧边栏组件
  - 在 `frontend/src/views/AIGeneration/components/` 目录下创建 `AIGenerationSidebar.vue`
  - 集成 QuickTemplatePanel、HelpDocPanel
  - 按优先级排列面板：快速模板、帮助文档、历史记录
  - 支持面板折叠/展开
  - _Requirements: 6.1, 6.2_

- [ ] 7.2 添加侧边栏视觉样式
  - 使用毛玻璃效果背景
  - 统一圆角卡片设计
  - 渐变色标题栏
  - 平滑悬停动画
  - 流畅过渡动画（0.3s ease）
  - _Requirements: 7.1, 7.2, 7.3, 7.4_

- [ ] 7.3 添加深色/浅色主题适配
  - 使用 CSS 变量实现主题切换
  - 统一图标尺寸（20px）和颜色风格
  - _Requirements: 7.5, 7.6_

- [ ] 7.4 编写属性测试：主题适配正确性
  - **Property 12: 主题适配正确性**
  - **Validates: Requirements 7.5**

## 8. 集成侧边栏到 AI 生成页面

- [ ] 8.1 修改 AI 生成页面布局
  - 修改 `frontend/src/views/AIGeneration/index.vue`
  - 添加侧边栏区域
  - 实现响应式布局（小屏幕收起为浮动按钮）
  - _Requirements: 6.4, 6.5_

- [ ] 8.2 连接侧边栏与主内容区域
  - 实现模板应用到表单的数据流
  - 实现步骤高亮功能
  - 保存用户面板偏好
  - _Requirements: 1.5, 2.4, 6.3_

- [x] 8.3 编写属性测试：模板应用数据一致性
  - **Property 3: 模板应用数据一致性**
  - **Validates: Requirements 1.5, 3.2**

## 9. 优化创作中心模板库集成

- [ ] 9.1 更新创作中心的模板库调用
  - 修改 `frontend/src/views/CreationCenter/components/AIGenerationTab.vue`
  - 使用增强版 TemplateLibrary 组件
  - 确保与 AI 生成页面使用相同的组件
  - _Requirements: 4.1, 4.3_

- [ ] 9.2 编写属性测试：显示模式配置正确性
  - **Property 6: 显示模式配置正确性**
  - **Validates: Requirements 4.2**

## 10. 添加模板卡片内容完整性验证

- [x] 10.1 编写属性测试：模板卡片内容完整性
  - **Property 8: 模板卡片内容完整性**
  - **Validates: Requirements 5.3**

- [x] 10.2 编写属性测试：使用次数统计正确性
  - **Property 9: 使用次数统计正确性**
  - **Validates: Requirements 5.4**

## 11. Final Checkpoint - 确保所有测试通过

- [ ] 11. Final Checkpoint
  - Ensure all tests pass, ask the user if questions arise.
