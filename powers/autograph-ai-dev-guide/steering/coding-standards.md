# 代码规范指南

## 概述

本指南定义了 Autograph.ai 项目的代码规范，涵盖前端 Vue 3、后端 FastAPI、以及通用的编码最佳实践。

## 前端代码规范 (Vue 3 + JavaScript)

### 文件命名

```
组件文件：PascalCase
├── components/
│   ├── PageHeader.vue          ✅ 正确
│   ├── page-header.vue         ❌ 错误
│   └── pageHeader.vue          ❌ 错误

组合式函数：camelCase + use 前缀
├── composables/
│   ├── useDataCollection.js    ✅ 正确
│   ├── dataCollection.js       ❌ 错误
│   └── UseDataCollection.js    ❌ 错误

工具函数：camelCase 或 kebab-case
├── utils/
│   ├── theme-system.js         ✅ 正确
│   ├── themeSystem.js          ✅ 正确
│   └── ThemeSystem.js          ❌ 错误

样式文件：kebab-case
├── styles/
│   ├── dark-theme-global.css   ✅ 正确
│   └── darkThemeGlobal.css     ❌ 错误
```

### Vue 组件结构

```vue
<!-- 推荐的组件结构顺序 -->
<template>
  <!-- 模板内容 -->
</template>

<script setup>
// 1. 导入语句
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

// 2. Props 定义
const props = defineProps({
  title: {
    type: String,
    required: true
  },
  items: {
    type: Array,
    default: () => []
  }
})

// 3. Emits 定义
const emit = defineEmits(['update', 'delete'])

// 4. 组合式函数调用
const router = useRouter()
const userStore = useUserStore()

// 5. 响应式状态
const loading = ref(false)
const data = ref(null)

// 6. 计算属性
const isEmpty = computed(() => !data.value || data.value.length === 0)

// 7. 方法定义
const handleSubmit = async () => {
  loading.value = true
  try {
    // 业务逻辑
    emit('update', data.value)
  } finally {
    loading.value = false
  }
}

// 8. 生命周期钩子
onMounted(() => {
  // 初始化逻辑
})
</script>

<style scoped>
/* 组件样式 */
</style>
```

### Props 定义规范

```javascript
// ✅ 推荐：完整的 Props 定义
const props = defineProps({
  // 必需属性
  id: {
    type: Number,
    required: true
  },
  
  // 带默认值的属性
  title: {
    type: String,
    default: '默认标题'
  },
  
  // 数组/对象默认值使用工厂函数
  items: {
    type: Array,
    default: () => []
  },
  
  // 带验证器的属性
  status: {
    type: String,
    default: 'pending',
    validator: (value) => ['pending', 'success', 'error'].includes(value)
  }
})

// ❌ 避免：简写形式（缺少类型和默认值）
const props = defineProps(['id', 'title', 'items'])
```

### 组合式函数规范

```javascript
// frontend/src/composables/useDataCollection.js

import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'

/**
 * 数据采集组合式函数
 * @param {Object} options - 配置选项
 * @param {string} options.platform - 平台名称
 * @returns {Object} 返回响应式状态和方法
 */
export function useDataCollection(options = {}) {
  // 响应式状态
  const loading = ref(false)
  const error = ref(null)
  const data = ref([])
  
  // 计算属性
  const isEmpty = computed(() => data.value.length === 0)
  const hasError = computed(() => error.value !== null)
  
  // 方法
  const fetchData = async (params) => {
    loading.value = true
    error.value = null
    
    try {
      const response = await api.dataCollection.collect(params)
      data.value = response.data
      return response.data
    } catch (e) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }
  
  const reset = () => {
    data.value = []
    error.value = null
  }
  
  // 返回公开的状态和方法
  return {
    // 状态
    loading,
    error,
    data,
    
    // 计算属性
    isEmpty,
    hasError,
    
    // 方法
    fetchData,
    reset
  }
}
```

### API 调用规范

```javascript
// frontend/src/api/index.js

import request from '@/utils/request'

// ✅ 推荐：模块化 API 定义
export const dataCollectionApi = {
  // 获取列表
  getList(params) {
    return request.get('/api/data-collection/list', { params })
  },
  
  // 获取详情
  getDetail(id) {
    return request.get(`/api/data-collection/${id}`)
  },
  
  // 创建
  create(data) {
    return request.post('/api/data-collection', data)
  },
  
  // 更新
  update(id, data) {
    return request.put(`/api/data-collection/${id}`, data)
  },
  
  // 删除
  delete(id) {
    return request.delete(`/api/data-collection/${id}`)
  }
}

// ❌ 避免：散落的 API 调用
// axios.get('/api/data-collection/list')
```

### 状态管理规范 (Pinia)

```javascript
// frontend/src/stores/user.js

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api'

// ✅ 推荐：Setup Store 语法
export const useUserStore = defineStore('user', () => {
  // State
  const token = ref(localStorage.getItem('token') || '')
  const userInfo = ref(null)
  
  // Getters
  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => userInfo.value?.username || '')
  
  // Actions
  const login = async (credentials) => {
    const response = await authApi.login(credentials)
    token.value = response.access_token
    userInfo.value = response.user
    localStorage.setItem('token', response.access_token)
  }
  
  const logout = () => {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
  }
  
  return {
    // State
    token,
    userInfo,
    
    // Getters
    isLoggedIn,
    username,
    
    // Actions
    login,
    logout
  }
})
```

### CSS 规范

```css
/* ✅ 推荐：使用 CSS 变量 */
.card {
  background: var(--card-bg);
  border-radius: var(--border-radius-lg);
  padding: var(--spacing-lg);
  color: var(--text-color-primary);
}

/* ✅ 推荐：BEM 命名 */
.stats-card { }
.stats-card__header { }
.stats-card__title { }
.stats-card__value { }
.stats-card--highlight { }

/* ✅ 推荐：主题适配 */
[data-theme="dark"] .card {
  background: var(--card-bg-dark);
  border: 1px solid var(--border-color-dark);
}

/* ❌ 避免：硬编码颜色值 */
.card {
  background: #ffffff;
  color: #333333;
}

/* ❌ 避免：过深的选择器嵌套 */
.page .container .card .header .title span { }
```

## 后端代码规范 (FastAPI + Python)

### 文件命名

```
后端目录结构：snake_case
├── routers/
│   ├── data_collection.py      ✅ 正确
│   ├── dataCollection.py       ❌ 错误
│   └── DataCollection.py       ❌ 错误

├── services/
│   ├── ai_model_service.py     ✅ 正确
│   └── AIModelService.py       ❌ 错误

├── models/
│   ├── user_model.py           ✅ 正确
│   └── UserModel.py            ❌ 错误
```

### 路由定义规范

```python
# backend/routers/data_collection.py

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter(
    prefix="/api/data-collection",
    tags=["数据采集"]
)

# ✅ 推荐：完整的请求/响应模型
class CollectionRequest(BaseModel):
    """采集请求模型"""
    platform: str
    keywords: List[str] = []
    limit: int = 50
    
    class Config:
        json_schema_extra = {
            "example": {
                "platform": "weibo",
                "keywords": ["热点", "新闻"],
                "limit": 50
            }
        }

class CollectionResponse(BaseModel):
    """采集响应模型"""
    success: bool
    data: List[dict]
    total: int
    message: str = ""

# ✅ 推荐：完整的路由定义
@router.post(
    "/collect",
    response_model=CollectionResponse,
    summary="执行数据采集",
    description="根据指定平台和关键词采集数据"
)
async def collect_data(
    request: CollectionRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    执行数据采集
    
    - **platform**: 目标平台 (weibo, zhihu, douyin)
    - **keywords**: 关键词列表
    - **limit**: 采集数量限制
    """
    try:
        result = await collection_service.collect(
            platform=request.platform,
            keywords=request.keywords,
            limit=request.limit,
            user_id=current_user["id"]
        )
        return CollectionResponse(
            success=True,
            data=result,
            total=len(result)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ✅ 推荐：查询参数使用 Query
@router.get("/history")
async def get_history(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    platform: Optional[str] = Query(None, description="平台筛选"),
    current_user: dict = Depends(get_current_user)
):
    """获取采集历史"""
    pass
```

### 服务层规范

```python
# backend/services/collection_service.py

from typing import List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class CollectionService:
    """数据采集服务"""
    
    def __init__(self, db_manager, cache_manager=None):
        """
        初始化采集服务
        
        Args:
            db_manager: 数据库管理器
            cache_manager: 缓存管理器（可选）
        """
        self.db = db_manager
        self.cache = cache_manager
        self.adapters = self._init_adapters()
    
    async def collect(
        self,
        platform: str,
        keywords: List[str],
        limit: int = 50,
        user_id: Optional[int] = None
    ) -> List[dict]:
        """
        执行数据采集
        
        Args:
            platform: 目标平台
            keywords: 关键词列表
            limit: 采集数量限制
            user_id: 用户ID
            
        Returns:
            采集结果列表
            
        Raises:
            ValueError: 不支持的平台
            CollectionError: 采集失败
        """
        # 参数验证
        if platform not in self.adapters:
            raise ValueError(f"不支持的平台: {platform}")
        
        # 检查缓存
        cache_key = f"collection:{platform}:{':'.join(keywords)}"
        if self.cache:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info(f"命中缓存: {cache_key}")
                return cached
        
        # 执行采集
        try:
            adapter = self.adapters[platform]
            result = await adapter.collect(keywords=keywords, limit=limit)
            
            # 保存到数据库
            await self._save_results(result, platform, user_id)
            
            # 更新缓存
            if self.cache:
                await self.cache.set(cache_key, result, ttl=300)
            
            return result
            
        except Exception as e:
            logger.error(f"采集失败: {platform}, {e}")
            raise CollectionError(f"采集失败: {e}")
    
    def _init_adapters(self) -> dict:
        """初始化平台适配器"""
        return {
            "weibo": WeiboAdapter(),
            "zhihu": ZhihuAdapter(),
            "douyin": DouyinAdapter(),
        }
    
    async def _save_results(
        self,
        results: List[dict],
        platform: str,
        user_id: Optional[int]
    ):
        """保存采集结果到数据库"""
        for item in results:
            await self.db.insert("collection_results", {
                "platform": platform,
                "user_id": user_id,
                "title": item.get("title"),
                "content": item.get("content"),
                "url": item.get("url"),
                "collected_at": datetime.now()
            })
```

### 数据模型规范

```python
# backend/models/collection.py

from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime
from enum import Enum

class PlatformEnum(str, Enum):
    """支持的平台枚举"""
    WEIBO = "weibo"
    ZHIHU = "zhihu"
    DOUYIN = "douyin"

class CollectionStatus(str, Enum):
    """采集状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"

class CollectionItem(BaseModel):
    """采集项模型"""
    id: Optional[int] = None
    title: str = Field(..., min_length=1, max_length=500)
    content: str = Field(default="")
    url: str = Field(..., pattern=r"^https?://")
    platform: PlatformEnum
    hot_value: int = Field(default=0, ge=0)
    collected_at: datetime = Field(default_factory=datetime.now)
    
    @validator("title")
    def title_not_empty(cls, v):
        if not v.strip():
            raise ValueError("标题不能为空")
        return v.strip()
    
    class Config:
        use_enum_values = True
        json_schema_extra = {
            "example": {
                "title": "示例标题",
                "content": "示例内容",
                "url": "https://example.com",
                "platform": "weibo",
                "hot_value": 1000
            }
        }

class CollectionTask(BaseModel):
    """采集任务模型"""
    id: Optional[int] = None
    user_id: int
    platform: PlatformEnum
    keywords: List[str] = Field(default_factory=list)
    status: CollectionStatus = CollectionStatus.PENDING
    result_count: int = 0
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
```

### 异常处理规范

```python
# backend/core/exceptions.py

from fastapi import HTTPException
from typing import Optional

class AppException(Exception):
    """应用基础异常"""
    def __init__(self, message: str, code: str = "ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)

class CollectionError(AppException):
    """采集异常"""
    def __init__(self, message: str):
        super().__init__(message, code="COLLECTION_ERROR")

class AuthenticationError(AppException):
    """认证异常"""
    def __init__(self, message: str = "认证失败"):
        super().__init__(message, code="AUTH_ERROR")

class ValidationError(AppException):
    """验证异常"""
    def __init__(self, message: str, field: Optional[str] = None):
        self.field = field
        super().__init__(message, code="VALIDATION_ERROR")

# 异常处理器
from fastapi import Request
from fastapi.responses import JSONResponse

async def app_exception_handler(request: Request, exc: AppException):
    """应用异常处理器"""
    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message
            }
        }
    )

# 注册异常处理器
# app.add_exception_handler(AppException, app_exception_handler)
```

### 日志规范

```python
# backend/core/logging_config.py

import logging
import sys
from datetime import datetime

# 日志格式
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

def setup_logging(level: str = "INFO"):
    """配置日志"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(f"logs/app_{datetime.now():%Y%m%d}.log")
        ]
    )

# 使用示例
logger = logging.getLogger(__name__)

# ✅ 推荐：结构化日志
logger.info("用户登录", extra={"user_id": 123, "ip": "192.168.1.1"})
logger.error("采集失败", extra={"platform": "weibo", "error": str(e)})

# ✅ 推荐：使用适当的日志级别
logger.debug("调试信息")      # 开发调试
logger.info("操作信息")       # 正常操作
logger.warning("警告信息")    # 潜在问题
logger.error("错误信息")      # 错误但可恢复
logger.critical("严重错误")   # 系统级错误

# ❌ 避免：使用 print
print("这是调试信息")  # 不要使用
```

## 通用规范

### Git 提交规范

```bash
# 提交格式
<type>(<scope>): <subject>

<body>

<footer>

# Type 类型
feat:     新功能
fix:      Bug 修复
docs:     文档更新
style:    代码格式（不影响功能）
refactor: 重构（不是新功能也不是修复）
perf:     性能优化
test:     测试相关
chore:    构建/工具变动
ci:       CI 配置变动

# 示例
feat(data-collection): 添加微博关键词搜索功能

- 实现 WeiboAdapter.search_by_keyword 方法
- 添加关键词搜索的速率限制
- 更新 API 文档

Closes #123
```

### 注释规范

```javascript
// JavaScript/Vue 注释

/**
 * 计算内容相关性分数
 * @param {string} content - 内容文本
 * @param {string[]} keywords - 关键词列表
 * @returns {number} 相关性分数 (0-100)
 */
function calculateRelevance(content, keywords) {
  // 实现逻辑
}

// 单行注释：解释为什么，而不是做什么
// 使用 Set 去重以提高查找效率
const uniqueKeywords = new Set(keywords)
```

```python
# Python 注释

def calculate_relevance(content: str, keywords: List[str]) -> float:
    """
    计算内容相关性分数
    
    Args:
        content: 内容文本
        keywords: 关键词列表
        
    Returns:
        相关性分数 (0.0-1.0)
        
    Example:
        >>> calculate_relevance("Python 教程", ["Python", "学习"])
        0.75
    """
    pass
```

### 错误处理规范

```javascript
// 前端错误处理

// ✅ 推荐：统一的错误处理
try {
  const result = await api.fetchData()
  // 处理成功
} catch (error) {
  if (error.response?.status === 401) {
    // 认证失败，跳转登录
    router.push('/login')
  } else if (error.response?.status === 403) {
    // 权限不足
    ElMessage.error('权限不足')
  } else {
    // 其他错误
    ElMessage.error(error.message || '操作失败')
  }
}

// ✅ 推荐：使用 finally 清理状态
const loading = ref(false)
try {
  loading.value = true
  await doSomething()
} finally {
  loading.value = false
}
```

```python
# 后端错误处理

# ✅ 推荐：具体的异常类型
try:
    result = await external_api.call()
except httpx.TimeoutException:
    logger.warning("API 调用超时")
    raise CollectionError("服务响应超时，请稍后重试")
except httpx.HTTPStatusError as e:
    logger.error(f"API 返回错误: {e.response.status_code}")
    raise CollectionError(f"服务返回错误: {e.response.status_code}")
except Exception as e:
    logger.exception("未知错误")
    raise CollectionError("服务暂时不可用")
```

### 测试规范

```javascript
// 前端测试 (Vitest)

import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import CollectionForm from '../CollectionForm.vue'

describe('CollectionForm', () => {
  // 测试用例命名：should + 预期行为
  it('should render form with default values', () => {
    const wrapper = mount(CollectionForm)
    expect(wrapper.find('form').exists()).toBe(true)
  })
  
  it('should emit submit event with form data', async () => {
    const wrapper = mount(CollectionForm)
    await wrapper.find('input[name="keyword"]').setValue('测试')
    await wrapper.find('form').trigger('submit')
    
    expect(wrapper.emitted('submit')).toBeTruthy()
    expect(wrapper.emitted('submit')[0][0]).toEqual({
      keyword: '测试'
    })
  })
  
  it('should show error message when validation fails', async () => {
    const wrapper = mount(CollectionForm)
    await wrapper.find('form').trigger('submit')
    
    expect(wrapper.find('.error-message').text()).toBe('请输入关键词')
  })
})
```

```python
# 后端测试 (pytest)

import pytest
from unittest.mock import AsyncMock, patch

class TestCollectionService:
    """采集服务测试"""
    
    @pytest.fixture
    def service(self):
        """创建服务实例"""
        return CollectionService(db_manager=AsyncMock())
    
    @pytest.mark.asyncio
    async def test_collect_success(self, service):
        """测试采集成功"""
        result = await service.collect(
            platform="weibo",
            keywords=["测试"],
            limit=10
        )
        
        assert len(result) > 0
        assert all("title" in item for item in result)
    
    @pytest.mark.asyncio
    async def test_collect_invalid_platform(self, service):
        """测试无效平台"""
        with pytest.raises(ValueError, match="不支持的平台"):
            await service.collect(platform="invalid", keywords=[])
    
    @pytest.mark.asyncio
    async def test_collect_with_cache(self, service):
        """测试缓存命中"""
        service.cache = AsyncMock()
        service.cache.get.return_value = [{"title": "缓存数据"}]
        
        result = await service.collect(platform="weibo", keywords=["测试"])
        
        assert result == [{"title": "缓存数据"}]
        service.cache.get.assert_called_once()
```

## 代码审查清单

### 提交前检查

- [ ] 代码通过 ESLint/Flake8 检查
- [ ] 代码已格式化 (Prettier/Black)
- [ ] 新功能有对应的测试
- [ ] 测试全部通过
- [ ] 没有 console.log/print 调试语句
- [ ] 敏感信息没有硬编码
- [ ] 注释清晰且必要
- [ ] 提交信息符合规范

### 代码审查要点

- [ ] 逻辑正确性
- [ ] 边界条件处理
- [ ] 错误处理完善
- [ ] 性能考虑
- [ ] 安全性检查
- [ ] 代码可读性
- [ ] 是否有重复代码
- [ ] 是否符合项目规范

## 相关文件

- `docs/frontend/vue3-best-practices.md` - Vue 3 最佳实践
- `docs/frontend/composables-guide.md` - 组合式函数指南
- `docs/testing/testing-strategy.md` - 测试策略
- `.eslintrc.js` - ESLint 配置
- `.prettierrc` - Prettier 配置
