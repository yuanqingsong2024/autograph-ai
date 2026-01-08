# Implementation Plan

- [x] 1. 创建 Pinia Store 实现全局状态管理
  - [x] 1.1 创建 `frontend/src/stores/hotTopics.js`
    - 实现 state: topics, loading, error, lastFetchTime, dataSource, isPreloaded
    - 实现 getters: hasTopics, isCacheValid
    - 实现 actions: fetchTopics, preload, loadFromCache, saveToCache, clearCache
    - 将缓存 TTL 从 5 分钟改为 30 分钟
    - _Requirements: 1.1, 1.2, 2.1, 2.2, 3.1, 3.2_

  - [x] 1.2 编写属性测试：缓存 TTL 一致性













    - **Property 4: Cache TTL consistency**
    - **Validates: Requirements 2.1, 2.2**

- [x] 2. 重构 useHotTopics composable
  - [x] 2.1 修改 `frontend/src/views/CreationCenter/composables/useHotTopics.js`
    - 改为从 hotTopicsStore 读取状态
    - 保持原有 API 接口不变，确保向后兼容
    - 移除独立的状态管理逻辑
    - _Requirements: 3.1, 3.2, 3.3_



  - [x] 2.2 编写属性测试：单例状态共享














    - **Property 5: Singleton state sharing**
    - **Validates: Requirements 3.1, 3.2**

- [x] 3. 实现预加载机制
  - [x] 3.1 在 `frontend/src/App.vue` 或 `main.js` 中添加预加载逻辑
    - 应用启动后 3 秒内触发预加载
    - 预加载完成后设置 isPreloaded 标志
    - _Requirements: 1.3, 1.4_



  - [x] 3.2 编写属性测试：预加载完成时间






    - **Property 3: Preload completes within timeout**
    - **Validates: Requirements 1.3, 1.4**

- [x] 4. 修复后端 description 字段问题
  - [x] 4.1 检查并修复 `backend/services/trending_service.py` 中的 `_convert_to_topic` 方法
    - 确保 description 字段从 RSSHub 数据正确传递 ✓ (已正确实现)
    - 确保 content 字段也被正确设置 ✓ (已正确实现)
    - _Requirements: 5.3, 5.4_

  - [x] 4.2 检查并修复 `backend/repositories/trending_repository.py` 中的 `upsert_topics` 方法
    - 确保 description 字段被正确存储到数据库 ✓ (已正确实现)
    - _Requirements: 5.3_


  - [x] 4.3 编写属性测试：description 字段保留




    - **Property 6: Description field preservation**
    - **Validates: Requirements 5.3, 5.4**

- [x] 5. 优化加载状态显示
  - [x] 5.1 修改 `frontend/src/views/CreationCenter/components/FloatingToolbar/HotTopicsContent.vue`
    - 有缓存数据时不显示 loading 骨架屏
    - 后台刷新时显示轻量级刷新指示器（刷新按钮旋转）
    - _Requirements: 4.1, 4.2_




- [x] 6. Checkpoint - 确保所有测试通过




  - 运行前端测试验证功能
  - 手动测试首次加载体验
  - 验证"查看详情"按钮正常显示

