# 错误处理文档

## 概述

Autograph.ai 实施了统一的错误处理机制，包括前端错误捕获、后端异常处理、用户友好的错误提示和完整的错误日志记录。本文档详细描述了系统的错误处理策略和最佳实践。

## 1. 后端错误处理

### 1.1 HTTP 状态码规范

| 状态码 | 含义 | 使用场景 |
|--------|------|----------|
| 200 | 成功 | 请求成功处理 |
| 201 | 已创建 | 资源创建成功 |
| 204 | 无内容 | 删除成功 |
| 400 | 请求错误 | 参数验证失败 |
| 401 | 未认证 | 未登录或Token无效 |
| 403 | 禁止访问 | 权限不足 |
| 404 | 未找到 | 资源不存在 |
| 422 | 验证错误 | 数据验证失败 |
| 500 | 服务器错误 | 内部错误 |
| 503 | 服务不可用 | 服务维护 |

### 1.2 统一响应格式

**成功响应**
```python
# backend/models/schemas.py
class BaseResponse(BaseModel):
    success: bool = True
    message: str = "操作成功"
    data: Optional[Any] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

# 使用示例
return BaseResponse(
    message="用户创建成功",
    data={"id": user.id, "username": user.username}
)
```

**错误响应**
```python
from fastapi import HTTPException

# 标准错误
raise HTTPException(
    status_code=404,
    detail="用户不存在"
)

# 详细错误
raise HTTPException(
    status_code=422,
    detail={
        "message": "数据验证失败",
        "errors": [
            {"field": "email", "message": "邮箱格式不正确"},
            {"field": "password", "message": "密码长度至少8位"}
        ]
    }
)
```

### 1.3 全局异常处理

**异常处理器**
```python
# backend/main.py
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging

logger = logging.getLogger(__name__)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """处理HTTP异常"""
    logger.error(f"HTTP异常: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": str(exc.detail),
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理验证错误"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.warning(f"验证错误: {errors}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "数据验证失败",
            "errors": errors,
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """处理未捕获的异常"""
    logger.error(f"未处理异常: {type(exc).__name__} - {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "服务器内部错误，请稍后重试",
            "timestamp": datetime.now().isoformat()
        }
    )
```

### 1.4 业务异常处理

**自定义异常类**
```python
# backend/core/exceptions.py
class BusinessException(Exception):
    """业务异常基类"""
    def __init__(self, message: str, code: str = None):
        self.message = message
        self.code = code
        super().__init__(self.message)

class UserNotFoundException(BusinessException):
    """用户不存在异常"""
    def __init__(self, user_id: int):
        super().__init__(
            message=f"用户ID {user_id} 不存在",
            code="USER_NOT_FOUND"
        )

class InsufficientPermissionException(BusinessException):
    """权限不足异常"""
    def __init__(self, required_permission: str):
        super().__init__(
            message=f"权限不足，需要 {required_permission} 权限",
            code="INSUFFICIENT_PERMISSION"
        )

class ResourceNotFoundException(BusinessException):
    """资源不存在异常"""
    def __init__(self, resource_type: str, resource_id: int):
        super().__init__(
            message=f"{resource_type} ID {resource_id} 不存在",
            code="RESOURCE_NOT_FOUND"
        )
```

**异常处理器**
```python
@app.exception_handler(BusinessException)
async def business_exception_handler(request: Request, exc: BusinessException):
    """处理业务异常"""
    logger.warning(f"业务异常: {exc.code} - {exc.message}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "success": False,
            "message": exc.message,
            "code": exc.code,
            "timestamp": datetime.now().isoformat()
        }
    )
```

### 1.5 数据库错误处理

**数据库异常处理**
```python
from sqlalchemy.exc import IntegrityError, OperationalError

@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    """处理数据库完整性错误"""
    logger.error(f"数据库完整性错误: {str(exc)}")
    
    # 解析具体错误
    error_msg = str(exc.orig)
    if "UNIQUE constraint failed" in error_msg:
        message = "数据已存在，请检查唯一字段"
    elif "FOREIGN KEY constraint failed" in error_msg:
        message = "关联数据不存在"
    else:
        message = "数据库操作失败"
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "success": False,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(OperationalError)
async def operational_error_handler(request: Request, exc: OperationalError):
    """处理数据库操作错误"""
    logger.error(f"数据库操作错误: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "success": False,
            "message": "数据库服务暂时不可用，请稍后重试",
            "timestamp": datetime.now().isoformat()
        }
    )
```

## 2. 前端错误处理

### 2.1 Axios 响应拦截器

**统一错误处理**
```javascript
// frontend/src/api/index.js
service.interceptors.response.use(
  response => {
    const { data } = response
    
    if (data.success === false) {
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message || '请求失败'))
    }
    
    return data
  },
  error => {
    const appStore = useAppStore()
    const userStore = useUserStore()
    appStore.setGlobalLoading(false)
    
    let message = '网络错误'
    let shouldShowMessage = true
    
    if (error.response) {
      const { status, data } = error.response
      
      switch (status) {
        case 401:
          if (!isLoggingOut && !authErrorShown) {
            authErrorShown = true
            isLoggingOut = true
            message = '登录已过期，请重新登录'
            ElMessage.error(message)
            userStore.logout().finally(() => {
              router.push('/login')
              setTimeout(() => {
                isLoggingOut = false
                authErrorShown = false
              }, 1000)
            })
          }
          shouldShowMessage = false
          break
          
        case 403:
          message = '拒绝访问'
          break
          
        case 404:
          message = '请求的资源不存在'
          break
          
        case 422:
          if (data?.detail && Array.isArray(data.detail)) {
            const errorMessages = data.detail.map(err => {
              if (err.type === 'missing') {
                return `字段 ${err.loc?.join('.') || '未知'} 缺失`
              }
              return err.msg || '验证错误'
            })
            message = `数据验证失败: ${errorMessages.join(', ')}`
          } else if (data?.detail) {
            message = `数据验证失败: ${data.detail}`
          } else {
            message = '数据验证失败'
          }
          break
          
        case 500:
          message = '服务器内部错误'
          break
          
        default:
          message = data?.message || data?.detail || `请求失败 (${status})`
      }
    } else if (error.code === 'ECONNABORTED') {
      message = '请求超时'
    } else if (error.message === 'Network Error') {
      message = '网络连接失败'
    }
    
    if (shouldShowMessage) {
      ElMessage.error(message)
    }
    
    console.error('响应错误:', error)
    return Promise.reject(error)
  }
)
```

### 2.2 Vue 错误处理

**全局错误处理器**
```javascript
// frontend/src/main.js
app.config.errorHandler = (err, instance, info) => {
  console.error('Vue错误:', err)
  console.error('组件:', instance)
  console.error('错误信息:', info)
  
  // 发送错误到监控系统
  if (window.errorTracker) {
    window.errorTracker.captureError(err, {
      component: instance?.$options?.name,
      info: info
    })
  }
  
  // 显示用户友好的错误提示
  ElMessage.error('页面出现错误，请刷新重试')
}

app.config.warnHandler = (msg, instance, trace) => {
  console.warn('Vue警告:', msg)
  console.warn('组件:', instance)
  console.warn('追踪:', trace)
}
```

**错误边界组件**
```vue
<!-- frontend/src/components/ErrorBoundary.vue -->
<template>
  <div v-if="error" class="error-boundary">
    <div class="error-content">
      <el-icon class="error-icon"><WarningFilled /></el-icon>
      <h3>页面加载失败</h3>
      <p>{{ error.message }}</p>
      <el-button type="primary" @click="handleRetry">重试</el-button>
      <el-button @click="handleGoHome">返回首页</el-button>
    </div>
  </div>
  <slot v-else></slot>
</template>

<script setup>
import { ref, onErrorCaptured } from 'vue'
import { useRouter } from 'vue-router'
import { WarningFilled } from '@element-plus/icons-vue'

const router = useRouter()
const error = ref(null)

onErrorCaptured((err, instance, info) => {
  error.value = err
  console.error('捕获错误:', err, info)
  return false // 阻止错误继续传播
})

const handleRetry = () => {
  error.value = null
  window.location.reload()
}

const handleGoHome = () => {
  error.value = null
  router.push('/')
}
</script>
```

### 2.3 Promise 错误处理

**未捕获的 Promise 错误**
```javascript
// frontend/src/main.js
window.addEventListener('unhandledrejection', event => {
  console.error('未处理的Promise拒绝:', event.reason)
  
  // 发送到错误追踪系统
  if (window.errorTracker) {
    window.errorTracker.captureError(event.reason, {
      type: 'unhandledRejection'
    })
  }
  
  // 防止默认行为
  event.preventDefault()
})
```

### 2.4 资源加载错误

**图片加载失败**
```vue
<template>
  <img 
    :src="imageSrc" 
    @error="handleImageError"
    :alt="alt"
  />
</template>

<script setup>
const handleImageError = (event) => {
  // 使用默认图片
  event.target.src = '/default-image.png'
  console.warn('图片加载失败:', imageSrc)
}
</script>
```

**脚本加载失败**
```javascript
window.addEventListener('error', event => {
  if (event.target.tagName === 'SCRIPT') {
    console.error('脚本加载失败:', event.target.src)
    ElMessage.error('部分功能加载失败，请刷新页面')
  }
}, true)
```

## 3. 错误日志记录

### 3.1 后端日志配置

**日志配置**
```python
# backend/main.py
import logging
from datetime import datetime

log_config = {
    "version": 1,
    "formatters": {
        "default": {
            "fmt": "%(asctime)s - %(levelprefix)s %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        }
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
        },
        "file": {
            "formatter": "default",
            "class": "logging.FileHandler",
            "filename": "logs/app.log"
        }
    },
    "loggers": {
        "uvicorn": {"handlers": ["default", "file"], "level": "INFO"},
        "app": {"handlers": ["default", "file"], "level": "INFO"}
    }
}
```

**日志记录**
```python
import logging

logger = logging.getLogger("app")

# 信息日志
logger.info(f"用户 {user_id} 登录成功")

# 警告日志
logger.warning(f"用户 {user_id} 尝试访问未授权资源")

# 错误日志
logger.error(f"数据库查询失败: {str(e)}", exc_info=True)

# 调试日志
logger.debug(f"请求参数: {params}")
```

### 3.2 前端错误追踪

**错误追踪服务**
```javascript
// frontend/src/utils/error-tracker.js
class ErrorTracker {
  captureError(error, context = {}) {
    const errorData = {
      message: error.message,
      stack: error.stack,
      context: context,
      url: window.location.href,
      userAgent: navigator.userAgent,
      timestamp: new Date().toISOString(),
      userId: this.getUserId()
    }
    
    // 发送到后端
    this.sendToBackend(errorData)
    
    // 保存到本地（用于离线分析）
    this.saveToLocal(errorData)
  }
  
  captureApiError(error, config) {
    const errorData = {
      url: config.url,
      method: config.method,
      status: error.response?.status,
      message: error.message,
      timestamp: new Date().toISOString()
    }
    
    this.sendToBackend(errorData)
  }
  
  sendToBackend(errorData) {
    // 使用 navigator.sendBeacon 确保发送
    const blob = new Blob([JSON.stringify(errorData)], {
      type: 'application/json'
    })
    navigator.sendBeacon('/api/errors/log', blob)
  }
  
  saveToLocal(errorData) {
    try {
      const errors = JSON.parse(localStorage.getItem('errorLogs') || '[]')
      errors.push(errorData)
      // 只保留最近100条
      if (errors.length > 100) {
        errors.shift()
      }
      localStorage.setItem('errorLogs', JSON.stringify(errors))
    } catch (e) {
      console.error('保存错误日志失败:', e)
    }
  }
  
  getUserId() {
    const userStore = useUserStore()
    return userStore.userInfo?.id || 'anonymous'
  }
}

export default new ErrorTracker()
```

## 4. 用户友好的错误提示

### 4.1 错误消息设计原则

✅ **推荐做法**
- 使用简单明了的语言
- 提供具体的错误原因
- 给出解决建议
- 避免技术术语
- 保持友好的语气

❌ **避免做法**
- 不要暴露技术细节
- 不要使用错误代码（对用户）
- 不要责怪用户
- 不要使用模糊的描述

### 4.2 错误消息示例

**好的错误消息**
```
❌ 登录失败：用户名或密码错误
💡 请检查您的用户名和密码是否正确

❌ 文件上传失败：文件大小超过限制
💡 请选择小于 10MB 的文件

❌ 网络连接失败
💡 请检查您的网络连接后重试
```

**不好的错误消息**
```
❌ Error: 500 Internal Server Error
❌ Exception in thread "main" java.lang.NullPointerException
❌ 操作失败
```

### 4.3 错误提示组件

**Toast 提示**
```javascript
// 成功提示
ElMessage.success('操作成功')

// 警告提示
ElMessage.warning('请先保存当前内容')

// 错误提示
ElMessage.error('操作失败，请重试')

// 信息提示
ElMessage.info('正在处理中...')
```

**确认对话框**
```javascript
ElMessageBox.confirm(
  '删除后无法恢复，确定要删除吗？',
  '确认删除',
  {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }
).then(() => {
  // 确认操作
}).catch(() => {
  // 取消操作
})
```

## 5. 安全最佳实践

### 5.1 错误信息安全

✅ **推荐做法**
- 生产环境隐藏详细错误
- 不暴露系统架构信息
- 不暴露数据库结构
- 记录完整错误到日志
- 向用户显示友好消息

❌ **避免做法**
- 不要在错误消息中包含敏感信息
- 不要暴露文件路径
- 不要显示SQL查询
- 不要暴露API密钥

### 5.2 错误日志安全

**敏感信息过滤**
```python
def sanitize_log_data(data: dict) -> dict:
    """过滤日志中的敏感信息"""
    sensitive_fields = ['password', 'token', 'api_key', 'secret']
    
    sanitized = data.copy()
    for field in sensitive_fields:
        if field in sanitized:
            sanitized[field] = '***REDACTED***'
    
    return sanitized

# 使用
logger.info(f"用户登录: {sanitize_log_data(user_data)}")
```

## 6. 总结

Autograph.ai 的错误处理机制具有以下特点：

**完整性**
- 后端全局异常处理
- 前端统一错误拦截
- 完整的错误日志记录
- 用户友好的错误提示

**安全性**
- 不暴露敏感信息
- 过滤日志中的敏感数据
- 统一的错误响应格式
- 防止信息泄露

**可维护性**
- 清晰的错误分类
- 详细的错误日志
- 便于调试和追踪
- 支持错误监控

通过实施完善的错误处理机制，系统能够提供更好的用户体验和更高的可维护性。
