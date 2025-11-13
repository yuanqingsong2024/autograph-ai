# 内容版本控制系统

## 功能概述

内容版本控制系统为 Autograph.ai 提供了完整的内容历史追踪、版本对比和回滚功能。

## 已完成功能

### 后端实现

✅ **数据库设计** (`database/migrations/002_content_versions.sql`)
- content_versions 表：存储所有版本
- version_comparisons 表：缓存对比结果
- 自动触发器：版本号更新、唯一当前版本
- 索引优化：提升查询性能

✅ **版本服务** (`backend/services/version_service.py`)
- `create_version()`: 创建新版本
- `get_version_history()`: 获取版本历史
- `get_version_detail()`: 获取版本详情
- `compare_versions()`: 版本对比（支持缓存）
- `restore_version()`: 版本回滚
- `delete_old_versions()`: 清理旧版本

✅ **API 路由** (`backend/routers/versions.py`)
- POST `/api/versions/create` - 创建版本
- GET `/api/versions/history/{content_id}` - 版本历史
- GET `/api/versions/detail/{content_id}/{version}` - 版本详情
- GET `/api/versions/compare/{content_id}` - 版本对比
- POST `/api/versions/restore` - 版本回滚
- DELETE `/api/versions/cleanup/{content_id}` - 清理旧版本

## 核心特性

### 1. 自动版本管理
- 每次内容修改自动创建新版本
- 版本号自动递增
- 记录变更类型和变更字段

### 2. 智能版本对比
- 使用 difflib 进行文本对比
- 统计新增、删除、修改行数
- 生成 unified diff 格式
- 对比结果自动缓存

### 3. 一键回滚
- 支持回滚到任意历史版本
- 回滚操作创建新版本（保留历史）
- 自动更新主表内容

### 4. 版本清理
- 支持保留最近 N 个版本
- 自动清理旧版本节省空间

## 数据结构

### content_versions 表字段

```sql
- id: 版本ID
- content_id: 内容ID
- version: 版本号
- title: 标题
- content: 内容
- summary: 摘要
- change_summary: 变更说明
- change_type: 变更类型
- changed_fields: 变更字段（JSON）
- is_current: 是否当前版本
- created_by: 创建者
- created_at: 创建时间
```

## API 使用示例

### 创建版本

```bash
curl -X POST "http://localhost:8888/api/versions/create" \
  -H "Content-Type: application/json" \
  -d '{
    "content_id": 1,
    "title": "更新后的标题",
    "content": "更新后的内容",
    "change_summary": "修改了标题和部分内容",
    "change_type": "edited"
  }'
```

### 获取版本历史

```bash
curl "http://localhost:8888/api/versions/history/1?limit=10&offset=0"
```

### 版本对比

```bash
curl "http://localhost:8888/api/versions/compare/1?version_from=1&version_to=2"
```

### 版本回滚

```bash
curl -X POST "http://localhost:8888/api/versions/restore" \
  -H "Content-Type: application/json" \
  -d '{
    "content_id": 1,
    "version": 1
  }'
```

## 前端集成（待实现）

需要实现的前端组件：
- 版本历史列表组件
- 版本对比可视化组件
- 版本回滚确认对话框

## 性能优化

1. **索引优化**: 为常用查询字段添加索引
2. **对比缓存**: 版本对比结果自动缓存
3. **分页查询**: 版本历史支持分页
4. **定期清理**: 可配置自动清理旧版本

## 下一步

- [ ] 实现前端版本历史界面
- [ ] 实现前端版本对比可视化
- [ ] 实现前端版本回滚功能
- [ ] 添加自动保存功能
- [ ] 添加版本标签功能
- [ ] 添加版本导出功能

## 注意事项

1. 版本数据会占用存储空间，建议定期清理
2. 大文件内容对比可能较慢，已限制返回行数
3. 回滚操作不可撤销，建议添加二次确认
4. 建议为重要版本添加标签或备注
