# Data Collection Error Handler - Quick Reference

## 快速导入

```javascript
import { 
  handleDataCollectionError,
  showDataCollectionSuccess,
  showDataCollectionWarning,
  DataCollectionErrorHandler,
  ErrorCategory,
  ErrorSeverity
} from '@/utils/data-collection-error-handler'
```

## 基础用法

### 处理错误
```javascript
try {
  await api.dataCollection.collect(params)
} catch (error) {
  handleDataCollectionError(error, {
    context: '数据采集',
    onRetry: () => api.dataCollection.collect(params)
  })
}
```

### 显示成功消息
```javascript
showDataCollectionSuccess('数据采集完成，共采集100条数据')
```

### 显示警告消息
```javascript
showDataCollectionWarning('部分平台采集失败', [
  '检查平台配置',
  '稍后重试',
  '联系技术支持'
])
```

## 预定义错误类型

### 网络错误
- `NETWORK_TIMEOUT` - 请求超时
- `NETWORK_OFFLINE` - 网络断开
- `NETWORK_ERROR` - 网络请求失败

### API配置错误
- `API_NOT_CONFIGURED` - API未配置
- `API_KEY_INVALID` - API密钥无效
- `API_QUOTA_EXCEEDED` - API配额已用完
- `API_CONNECTION_FAILED` - API连接失败

### 采集错误
- `PLATFORM_NOT_AVAILABLE` - 平台不可用
- `COLLECTION_FAILED` - 数据采集失败
- `NO_DATA_FOUND` - 未找到数据
- `RATE_LIMIT_EXCEEDED` - 请求频率过高

### 验证错误
- `INVALID_KEYWORDS` - 关键词无效
- `INVALID_PLATFORM_SELECTION` - 平台选择无效

### 权限错误
- `PERMISSION_DENIED` - 权限不足

### 系统错误
- `SYSTEM_ERROR` - 系统错误
- `STORAGE_ERROR` - 存储错误

## 高级用法

### 创建自定义错误处理器
```javascript
const customHandler = new DataCollectionErrorHandler({
  debug: true,
  maxLogSize: 200,
  onRetry: defaultRetryHandler
})

customHandler.handleError(error, {
  context: '自定义操作',
  showNotification: true
})
```

### 获取错误统计
```javascript
import { dataCollectionErrorHandler } from '@/utils/data-collection-error-handler'

const stats = dataCollectionErrorHandler.getErrorStats()
console.log('错误统计:', stats)
// {
//   total: 10,
//   byCategory: { network: 5, api_config: 3, collection: 2 },
//   bySeverity: { low: 2, medium: 5, high: 3 },
//   recent: [...]
// }
```

### 获取错误日志
```javascript
const logs = dataCollectionErrorHandler.getErrorLog({
  category: ErrorCategory.NETWORK,
  severity: ErrorSeverity.HIGH,
  startTime: new Date(Date.now() - 24 * 60 * 60 * 1000)
})
```

### 清除错误日志
```javascript
dataCollectionErrorHandler.clearErrorLog()
```

## 错误处理选项

```javascript
handleDataCollectionError(error, {
  context: '操作上下文',        // 错误发生的上下文
  showNotification: true,       // 是否显示通知（默认true）
  onRetry: retryFunction,       // 重试回调函数
  silent: false                 // 静默模式（默认false）
})
```

## 错误分类

### 按类别
- `ErrorCategory.NETWORK` - 网络错误
- `ErrorCategory.VALIDATION` - 验证错误
- `ErrorCategory.BUSINESS` - 业务逻辑错误
- `ErrorCategory.SYSTEM` - 系统错误
- `ErrorCategory.API_CONFIG` - API配置错误
- `ErrorCategory.COLLECTION` - 采集错误
- `ErrorCategory.PERMISSION` - 权限错误

### 按严重程度
- `ErrorSeverity.LOW` - 低严重度（5秒后关闭）
- `ErrorSeverity.MEDIUM` - 中等严重度（8秒后关闭）
- `ErrorSeverity.HIGH` - 高严重度（10秒后关闭）
- `ErrorSeverity.CRITICAL` - 严重（不自动关闭）

## 常见场景

### 场景1: 数据采集失败
```javascript
try {
  await collectData()
} catch (error) {
  handleDataCollectionError(error, {
    context: '数据采集',
    onRetry: collectData
  })
}
```

### 场景2: API配置测试
```javascript
try {
  await testAPIConnection()
} catch (error) {
  handleDataCollectionError(error, {
    context: 'API连接测试',
    onRetry: testAPIConnection
  })
}
```

### 场景3: 表单验证
```javascript
if (!validateForm()) {
  handleDataCollectionError(
    new Error('INVALID_KEYWORDS'),
    {
      context: '表单验证',
      showNotification: true
    }
  )
  return
}
```

### 场景4: 批量操作
```javascript
try {
  await batchDelete(ids)
  showDataCollectionSuccess(`成功删除 ${ids.length} 条数据`)
} catch (error) {
  handleDataCollectionError(error, {
    context: '批量删除',
    onRetry: () => batchDelete(ids)
  })
}
```

### 场景5: 静默错误处理
```javascript
try {
  await loadOptionalData()
} catch (error) {
  // 不显示通知，只记录日志
  handleDataCollectionError(error, {
    context: '加载可选数据',
    silent: true
  })
}
```

## 最佳实践

### ✅ 推荐做法

```javascript
// 1. 提供清晰的上下文
handleDataCollectionError(error, {
  context: '从微博采集热门话题'
})

// 2. 提供重试回调
handleDataCollectionError(error, {
  context: '数据采集',
  onRetry: startCollection
})

// 3. 使用专用的成功/警告消息
showDataCollectionSuccess('操作成功')
showDataCollectionWarning('注意事项', ['建议1', '建议2'])
```

### ❌ 不推荐做法

```javascript
// 1. 上下文不清晰
handleDataCollectionError(error, {
  context: '操作'
})

// 2. 不提供重试回调
handleDataCollectionError(error, {
  context: '数据采集'
  // 缺少 onRetry
})

// 3. 使用通用的Element Plus消息
ElMessage.error('错误')  // 应该使用 handleDataCollectionError
```

## 调试技巧

### 启用调试模式
```javascript
const handler = new DataCollectionErrorHandler({
  debug: true  // 在控制台输出详细日志
})
```

### 查看错误详情
```javascript
// 在浏览器控制台
window.__dataCollectionErrorHandler = dataCollectionErrorHandler
window.__dataCollectionErrorHandler.getErrorStats()
window.__dataCollectionErrorHandler.getErrorLog()
```

## 与后端集成

### 后端错误响应格式
```python
# 推荐的后端错误响应格式
{
  "detail": {
    "message": "用户友好的错误消息",
    "code": "ERROR_CODE",  # 对应前端错误类型
    "data": {}  # 额外的错误数据
  }
}
```

### HTTP状态码映射
- `400` → `VALIDATION_ERROR` 或 `COLLECTION_FAILED`
- `401` → `API_KEY_INVALID`
- `403` → `PERMISSION_DENIED`
- `404` → `NO_DATA_FOUND`
- `429` → `RATE_LIMIT_EXCEEDED`
- `503` → `PLATFORM_NOT_AVAILABLE`
- `500+` → `SYSTEM_ERROR`

## 性能考虑

- 错误日志自动限制大小（默认100条）
- 通知根据严重程度自动设置显示时长
- 支持静默模式避免过多通知
- 异步记录日志不阻塞主线程

## 支持

如有问题或建议，请查看：
- 完整文档: `TASK_7.1_IMPLEMENTATION_SUMMARY.md`
- 集成指南: `ERROR_HANDLER_INTEGRATION_GUIDE.md`
- 源代码: `frontend/src/utils/data-collection-error-handler.js`
