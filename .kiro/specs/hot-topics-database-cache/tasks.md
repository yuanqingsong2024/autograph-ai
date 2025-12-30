# Implementation Plan

- [x] 1. 创建 TrendingRepository 数据库访问层
  - [x] 1.1 创建 `backend/repositories/trending_repository.py` 文件
    - 实现 TrendingRepository 类
    - 实现 get_all_topics 方法（按热度排序）
    - 实现 get_topics_by_platform 方法
    - 实现 upsert_topics 方法（基于 source + source_id 去重）
    - 实现 get_last_update_time 方法
    - 实现 mark_stale_topics 和 delete_expired_topics 方法
    - _Requirements: 1.1, 2.4_

  - [x] 1.2 编写属性测试：Upsert 防止重复条目
    - **Property 3: Upsert prevents duplicate entries**
    - **Validates: Requirements 2.4**

- [x] 2. 修改 TrendingService 使用数据库
  - [x] 2.1 修改 `backend/services/trending_service.py`
    - 注入 TrendingRepository 依赖
    - 修改 get_trending_topics 方法从数据库读取
    - 添加 refresh_topics_from_rsshub 方法更新数据库
    - 保留内存缓存作为二级缓存（可选）
    - _Requirements: 1.1, 1.2, 2.3_

  - [x] 2.2 编写属性测试：数据库读取不触发网络请求
    - **Property 1: Database read returns immediately without network fetch**
    - **Validates: Requirements 1.1, 1.2**

  - [x] 2.3 实现部分成功时只保存成功数据
    - _Requirements: 3.2_

  - [x] 2.4 编写属性测试：部分成功只保存成功数据
    - **Property 4: Partial success saves only successful data**
    - **Validates: Requirements 3.2**

  - [x] 2.5 实现全部失败时保持现有数据不变
    - _Requirements: 3.3_

  - [x] 2.6 编写属性测试：全部失败保持现有数据
    - **Property 5: All-fail preserves existing data**
    - **Validates: Requirements 3.3**

- [x] 3. 修改 BackgroundScheduler 启动检查逻辑
  - [x] 3.1 修改 `backend/services/background_scheduler.py`
    - 启动时检查数据库数据新鲜度
    - 数据过期（>30分钟）或为空时立即触发刷新
    - _Requirements: 2.1, 2.2_

  - [x] 3.2 编写属性测试：启动时检查数据新鲜度
    - **Property 2: Startup freshness check triggers refresh when stale**
    - **Validates: Requirements 2.1, 2.2**

- [x] 4. 修改 API 响应格式
  - [x] 4.1 修改 `/trending/topics` 响应
    - 添加 lastUpdated 字段（从数据库获取）
    - 添加 isStale 字段（数据是否超过30分钟）
    - _Requirements: 4.1, 4.2, 4.3_

  - [x] 4.2 编写属性测试：响应包含正确时间戳
    - **Property 6: Response includes correct timestamp**
    - **Validates: Requirements 4.1, 4.3**

  - [x] 4.3 编写属性测试：过期数据指示器准确
    - **Property 7: Stale data indicator is accurate**
    - **Validates: Requirements 4.2**

- [x] 5. 集成到应用启动流程
  - [x] 5.1 修改 `backend/main.py`
    - 初始化 TrendingRepository
    - 将 repository 注入 TrendingService
    - 确保 BackgroundScheduler 使用新的刷新逻辑
    - _Requirements: 2.1_

  - [x] 5.2 添加日志记录
    - 记录数据库读取耗时
    - 记录刷新任务的数据库写入结果
    - _Requirements: 4.1_

- [x] 6. Checkpoint - 确保所有测试通过
  - All 20 tests passed ✅

