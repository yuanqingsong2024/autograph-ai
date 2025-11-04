# ADR-006: API 设计模式

## 状态

已接受

## 日期

2024-01-19

## 背景

Autograph.ai 需要设计一套清晰、一致的 API 规范，要求：
- RESTful 风格
- 统一的响应格式
- 清晰的错误处理
- 版本控制
- 良好的文档
- 易于扩展

## 决策

采用 **RESTful API + 统一响应格式** 设计模式：
- 遵循 REST 原则
- 统一的 JSON 响应格式
- HTTP 状态码语义化
- 自动生成 OpenAPI 文档
- 分层架构（Router → Service → Repository）

## 考虑的方案

### 方案 1: RESTful API (选中)

**优点:**
- 标准化，易于理解
- 资源导向，语义清晰
- HTTP 方法语义明确
- 缓存友好
- 工具支持好

**缺点:**
- 复杂查询表达困难
- 可能产生过多请求
- 关系数据处理复杂

### 方案 2: GraphQL

**优点:**
- 灵活的查询
- 减少网络请求
- 强类型系统
- 自动文档

**缺点:**
- 学习曲线陡
- 缓存复杂
- 实现复杂
- 性能优化困难

### 方案 3: RPC (gRPC)

**优点:**
- 高性能
- 强类型
- 双向流

**缺点:**
- 浏览器支持差
- 调试困难
- 不适合 Web 应用

## 后果

### 正面影响

1. **标准化**
   - 遵循 REST 原则
   - 易于理解和使用
   - 工具支持丰富

2. **可维护性**
   - 清晰的代码结构
   - 分层架构
   - 易于测试

3. **文档自动化**
   - FastAPI 自动生成 OpenAPI 文档
   - Swagger UI 交互式文档
   - 减少文档维护成本

4. **开发效率**
   - 统一的响应格式
   - 标准化错误处理
   - 代码复用

### 负面影响

1. **灵活性限制**
   - 复杂查询需要多次请求
   - 可能过度获取或不足获取数据

2. **性能开销**
   - 多次请求增加延迟
   - 数据传输冗余

### 风险

1. **API 设计不当**
   - 资源划分不合理
   - 端点过多或过少

2. **版本管理**
   - 破坏性变更影响客户端
   - 多版本维护成本

### 缓解措施

1. **设计规范**
   - 制定 API 设计指南
   - 代码审查
   - 使用 API 设计工具

2. **版本控制**
   - URL 版本控制 (/api/v1/)
   - 向后兼容
   - 废弃通知机制

3. **性能优化**
   - 批量操作端点
   - 字段过滤
   - 分页和限流

## API 设计规范

### URL 设计

```
# 资源集合
GET    /api/contents          # 获取内容列表
POST   /api/contents          # 创建内容

# 单个资源
GET    /api/contents/{id}     # 获取内容详情
PUT    /api/contents/{id}     # 更新内容
DELETE /api/contents/{id}     # 删除内容

# 子资源
GET    /api/contents/{id}/comments  # 获取内容的评论
POST   /api/contents/{id}/publish   # 发布内容（动作）
```

### HTTP 方法

- **GET**: 获取资源
- **POST**: 创建资源
- **PUT**: 完整更新资源
- **PATCH**: 部分更新资源
- **DELETE**: 删除资源

### 统一响应格式

**成功响应**
```json
{
  "success": true,
  "data": {
    "id": 1,
    "title": "Content Title"
  },
  "message": "操作成功"
}
```

**错误响应**
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "参数验证失败",
    "details": [
      {
        "field": "title",
        "message": "标题不能为空"
      }
    ]
  }
}
```

**列表响应**
```json
{
  "success": true,
  "data": {
    "items": [...],
    "total": 100,
    "page": 1,
    "page_size": 20
  }
}
```

### HTTP 状态码

- **200 OK**: 成功
- **201 Created**: 创建成功
- **204 No Content**: 删除成功
- **400 Bad Request**: 请求参数错误
- **401 Unauthorized**: 未认证
- **403 Forbidden**: 无权限
- **404 Not Found**: 资源不存在
- **422 Unprocessable Entity**: 验证失败
- **500 Internal Server Error**: 服务器错误

### 分页

```
GET /api/contents?page=1&page_size=20&sort=-created_at
```

### 过滤

```
GET /api/contents?status=published&author=john
```

### 字段选择

```
GET /api/contents?fields=id,title,created_at
```

## 分层架构

### Router 层

```python
@router.get("/contents")
async def get_contents(
    page: int = 1,
    page_size: int = 20,
    current_user: dict = Depends(get_current_user)
):
    """获取内容列表"""
    result = await content_service.get_contents(
        user_id=current_user["sub"],
        page=page,
        page_size=page_size
    )
    return {"success": True, "data": result}
```

### Service 层

```python
class ContentService:
    def __init__(self, repository: ContentRepository):
        self.repository = repository
    
    async def get_contents(self, user_id: int, page: int, page_size: int):
        """业务逻辑"""
        # 权限检查
        # 数据处理
        # 调用 repository
        contents = await self.repository.find_by_user(
            user_id, page, page_size
        )
        return {
            "items": contents,
            "total": await self.repository.count_by_user(user_id),
            "page": page,
            "page_size": page_size
        }
```

### Repository 层

```python
class ContentRepository:
    def __init__(self, db: Database):
        self.db = db
    
    async def find_by_user(self, user_id: int, page: int, page_size: int):
        """数据访问"""
        offset = (page - 1) * page_size
        query = """
            SELECT * FROM contents 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT ? OFFSET ?
        """
        return await self.db.fetch_all(query, [user_id, page_size, offset])
```

## 错误处理

### 自定义异常

```python
class APIException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

class ValidationError(APIException):
    def __init__(self, message: str, details: list = None):
        super().__init__("VALIDATION_ERROR", message, 422)
        self.details = details
```

### 异常处理器

```python
@app.exception_handler(APIException)
async def api_exception_handler(request: Request, exc: APIException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message
            }
        }
    )
```

## API 版本控制

### URL 版本控制

```python
# v1 API
app.include_router(v1_router, prefix="/api/v1")

# v2 API
app.include_router(v2_router, prefix="/api/v2")
```

### 废弃通知

```python
@router.get("/old-endpoint", deprecated=True)
async def old_endpoint():
    """
    已废弃，请使用 /api/v2/new-endpoint
    将在 2024-12-31 移除
    """
    return {"message": "This endpoint is deprecated"}
```

## 相关决策

- ADR-002: 后端框架选择 (FastAPI)
- ADR-004: 认证机制选择
- ADR-003: 数据库架构设计

## 参考资料

- [RESTful API 设计指南](https://restfulapi.net/)
- [HTTP 状态码](https://httpstatuses.com/)
- [OpenAPI 规范](https://swagger.io/specification/)
- [FastAPI 最佳实践](https://fastapi.tiangolo.com/tutorial/)
