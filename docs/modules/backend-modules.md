# 后端模块文档

## 概述

Autograph.ai 后端采用 FastAPI 框架构建，遵循分层架构设计原则。本文档详细描述后端各个模块的职责、接口和使用方法。

## 目录结构

```
backend/
├── core/                  # 核心模块
│   ├── database_config.py # 数据库配置管理
│   ├── database.py       # 数据库连接
│   └── minio_client.py   # 对象存储客户端
├── middleware/            # 中间件
│   ├── auth_middleware.py # 认证中间件
│   └── no_auth_middleware.py # 无认证中间件
├── models/                # 数据模型
│   └── schemas.py        # Pydantic 模型定义
├── repositories/          # 数据仓储层
│   ├── content_repository.py # 内容数据访问
│   └── simple_content_repository.py # 简化内容访问
├── routers/               # 路由层
│   ├── auth_minimal.py   # 认证路由
│   ├── config.py         # 配置路由
│   ├── ai_generation_minimal.py # AI 生成路由
│   ├── publishing_minimal.py # 发布路由
│   ├── data_collection_minimal.py # 数据采集路由
│   ├── statistics_minimal.py # 统计路由
│   └── notification_minimal.py # 通知路由
├── services/              # 业务服务层
│   ├── content_service.py # 内容服务
│   ├── content_analyzer.py # 内容分析
│   └── platform_config_service.py # 平台配置服务
├── utils/                 # 工具函数
└── main.py                # 应用入口
```

## 1. 路由层 (Routers)

路由层负责处理 HTTP 请求，进行参数验证，调用服务层处理业务逻辑。

### 1.1 auth_minimal.py - 认证路由

**职责**
- 用户登录认证
- Token 验证
- 用户信息管理

**API 端点**

#### POST /api/auth/login - 用户登录
```python
@router.post("/login")
async def login(credentials: LoginRequest):
    """
    用户登录
    
    Args:
        credentials: 登录凭据 { username, password }
    
    Returns:
        {
            "success": true,
            "data": {
                "access_token": "jwt_token",
                "user_info": { ... }
            }
        }
    """
    # 验证用户凭据
    user = verify_credentials(credentials.username, credentials.password)
    
    # 生成 JWT Token
    token = create_jwt_token(user)
    
    return {
        "success": True,
        "data": {
            "access_token": token,
            "user_info": user
        }
    }
```

#### POST /api/auth/logout - 用户登出
```python
@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """
    用户登出
    
    Returns:
        { "success": true, "message": "登出成功" }
    """
    # 清理用户会话
    return {"success": True, "message": "登出成功"}
```


#### GET /api/auth/verify-token - 验证 Token
```python
@router.get("/verify-token")
async def verify_token(current_user: dict = Depends(get_current_user)):
    """
    验证 Token 有效性
    
    Returns:
        { "success": true, "data": { "valid": true, "user": {...} } }
    """
    return {
        "success": True,
        "data": {
            "valid": True,
            "user": current_user
        }
    }
```

#### GET /api/auth/user-info - 获取用户信息
```python
@router.get("/user-info")
async def get_user_info(current_user: dict = Depends(get_current_user)):
    """
    获取当前用户信息
    
    Returns:
        { "success": true, "data": { "user": {...} } }
    """
    return {"success": True, "data": {"user": current_user}}
```

**使用示例**
```python
# 在其他路由中使用认证
from routers.auth_minimal import get_current_user

@router.get("/protected-route")
async def protected_route(current_user: dict = Depends(get_current_user)):
    # 只有认证用户才能访问
    return {"user_id": current_user["id"]}
```

### 1.2 config.py - 配置路由

**职责**
- 系统配置管理
- AI 配置管理
- 平台配置管理
- 配置测试

**API 端点**

#### GET /api/configs - 获取配置列表
```python
@router.get("/configs")
async def get_configs(
    config_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取配置列表
    
    Args:
        config_type: 配置类型 (ai, platform, system)
    
    Returns:
        { "success": true, "data": [...] }
    """
    configs = db_manager.execute_query(
        "SELECT * FROM system_configs WHERE user_id = ? AND config_type = ?",
        [current_user["id"], config_type]
    )
    return {"success": True, "data": configs}
```

#### POST /api/configs - 保存配置
```python
@router.post("/configs")
async def save_config(
    config: ConfigRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    保存配置
    
    Args:
        config: 配置数据 { config_type, config_key, config_value }
    
    Returns:
        { "success": true, "message": "配置保存成功" }
    """
    # 敏感信息加密
    if config.is_sensitive:
        config.config_value = encrypt(config.config_value)
    
    # 保存到数据库
    db_manager.execute_update(
        """INSERT OR REPLACE INTO system_configs 
           (user_id, config_type, config_key, config_value, is_encrypted)
           VALUES (?, ?, ?, ?, ?)""",
        [current_user["id"], config.config_type, config.config_key, 
         config.config_value, config.is_sensitive]
    )
    
    return {"success": True, "message": "配置保存成功"}
```

#### POST /api/configs/test/{type} - 测试配置
```python
@router.post("/configs/test/{type}")
async def test_config(
    type: str,
    config: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    测试配置有效性
    
    Args:
        type: 配置类型 (ai, platform)
        config: 配置数据
    
    Returns:
        { "success": true, "message": "配置测试成功" }
    """
    if type == "ai":
        # 测试 AI API 连接
        result = test_ai_connection(config)
    elif type == "platform":
        # 测试平台 API 连接
        result = test_platform_connection(config)
    
    return {"success": result, "message": "配置测试成功" if result else "配置测试失败"}
```

#### GET /api/configs/system-info - 获取系统信息
```python
@router.get("/configs/system-info")
async def get_system_info():
    """
    获取系统信息
    
    Returns:
        {
            "success": true,
            "data": {
                "database_type": "sqlite",
                "version": "1.0.0",
                "python_version": "3.9.0"
            }
        }
    """
    return {
        "success": True,
        "data": {
            "database_type": os.getenv("DATABASE_TYPE", "sqlite"),
            "version": "1.0.0",
            "python_version": sys.version
        }
    }
```

### 1.3 ai_generation_minimal.py - AI 生成路由

**职责**
- AI 内容生成
- 生成历史管理
- 生成配置管理

**API 端点**

#### POST /api/ai-generation/generate - 生成内容
```python
@router.post("/generate")
async def generate_content(
    request: GenerateRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成 AI 内容
    
    Args:
        request: 生成请求 {
            title: str,
            content_type: str,
            style: str,
            length: str,
            source_data_id: Optional[int]
        }
    
    Returns:
        {
            "success": true,
            "data": {
                "id": 1,
                "title": "...",
                "content": "...",
                "word_count": 1500
            }
        }
    """
    # 读取数据源（如果有）
    source_data = None
    if request.source_data_id:
        source_data = get_source_data(request.source_data_id)
    
    # 构建 AI Prompt
    prompt = build_prompt(request, source_data)
    
    # 调用 AI API
    ai_response = await call_ai_api(prompt, request.style)
    
    # 保存生成结果
    content_id = save_generated_content(
        user_id=current_user["id"],
        title=request.title,
        content=ai_response,
        content_type=request.content_type
    )
    
    return {
        "success": True,
        "data": {
            "id": content_id,
            "title": request.title,
            "content": ai_response,
            "word_count": len(ai_response)
        }
    }
```

#### GET /api/ai-generation/list - 获取内容列表
```python
@router.get("/list")
async def get_content_list(
    page: int = 1,
    page_size: int = 20,
    content_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取生成内容列表
    
    Args:
        page: 页码
        page_size: 每页数量
        content_type: 内容类型过滤
    
    Returns:
        {
            "success": true,
            "data": {
                "items": [...],
                "total": 100,
                "page": 1,
                "page_size": 20
            }
        }
    """
    offset = (page - 1) * page_size
    
    query = """
        SELECT * FROM generated_contents 
        WHERE user_id = ?
    """
    params = [current_user["id"]]
    
    if content_type:
        query += " AND content_type = ?"
        params.append(content_type)
    
    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([page_size, offset])
    
    items = db_manager.execute_query(query, params)
    total = get_total_count(current_user["id"], content_type)
    
    return {
        "success": True,
        "data": {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    }
```

#### GET /api/ai-generation/config/styles - 获取写作风格
```python
@router.get("/config/styles")
async def get_writing_styles():
    """
    获取可用的写作风格列表
    
    Returns:
        {
            "success": true,
            "data": [
                { "value": "professional", "label": "专业正式" },
                { "value": "casual", "label": "轻松随意" }
            ]
        }
    """
    styles = [
        {"value": "professional", "label": "专业正式"},
        {"value": "casual", "label": "轻松随意"},
        {"value": "creative", "label": "创意文艺"},
        {"value": "technical", "label": "技术专业"},
        {"value": "marketing", "label": "营销推广"}
    ]
    return {"success": True, "data": styles}
```

### 1.4 publishing_minimal.py - 发布路由

**职责**
- 内容发布
- 发布记录管理
- 平台管理

**API 端点**

#### POST /api/publishing/publish - 单平台发布
```python
@router.post("/publish")
async def publish_content(
    request: PublishRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    发布内容到单个平台
    
    Args:
        request: 发布请求 {
            content_id: int,
            platform: str,
            title: Optional[str],
            tags: Optional[List[str]]
        }
    
    Returns:
        {
            "success": true,
            "data": {
                "record_id": 1,
                "status": "success",
                "publish_url": "https://..."
            }
        }
    """
    # 读取内容
    content = get_content(request.content_id)
    
    # 获取平台配置
    platform_config = get_platform_config(current_user["id"], request.platform)
    
    # 内容适配
    adapted_content = adapt_content_for_platform(content, request.platform)
    
    # 调用平台 API
    try:
        result = await publish_to_platform(
            platform=request.platform,
            content=adapted_content,
            config=platform_config
        )
        
        # 保存发布记录
        record_id = save_publish_record(
            user_id=current_user["id"],
            content_id=request.content_id,
            platform=request.platform,
            status="success",
            publish_url=result["url"]
        )
        
        return {
            "success": True,
            "data": {
                "record_id": record_id,
                "status": "success",
                "publish_url": result["url"]
            }
        }
    except Exception as e:
        # 保存失败记录
        save_publish_record(
            user_id=current_user["id"],
            content_id=request.content_id,
            platform=request.platform,
            status="failed",
            error_message=str(e)
        )
        raise HTTPException(500, f"发布失败: {str(e)}")
```

#### POST /api/publishing/batch-publish - 批量发布
```python
@router.post("/batch-publish")
async def batch_publish(
    request: BatchPublishRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    批量发布到多个平台
    
    Args:
        request: 批量发布请求 {
            content_id: int,
            platforms: List[str]
        }
    
    Returns:
        {
            "success": true,
            "data": {
                "results": [
                    { "platform": "weibo", "status": "success" },
                    { "platform": "wechat", "status": "failed", "error": "..." }
                ]
            }
        }
    """
    results = []
    
    # 并发发布到多个平台
    tasks = [
        publish_to_single_platform(request.content_id, platform, current_user)
        for platform in request.platforms
    ]
    
    responses = await asyncio.gather(*tasks, return_exceptions=True)
    
    for platform, response in zip(request.platforms, responses):
        if isinstance(response, Exception):
            results.append({
                "platform": platform,
                "status": "failed",
                "error": str(response)
            })
        else:
            results.append({
                "platform": platform,
                "status": "success",
                "record_id": response["record_id"]
            })
    
    return {"success": True, "data": {"results": results}}
```


#### GET /api/publishing/list - 获取发布记录
```python
@router.get("/list")
async def get_publish_records(
    page: int = 1,
    page_size: int = 20,
    platform: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取发布记录列表
    
    Args:
        page: 页码
        page_size: 每页数量
        platform: 平台过滤
        status: 状态过滤
    
    Returns:
        { "success": true, "data": { "items": [...], "total": 100 } }
    """
    # 构建查询
    # 返回分页结果
```

### 1.5 data_collection_minimal.py - 数据采集路由

**职责**
- 数据采集
- 采集记录管理
- 平台支持查询

**API 端点**

#### POST /api/data-collection/collect - 执行采集
```python
@router.post("/collect")
async def collect_data(
    request: CollectRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    执行数据采集
    
    Args:
        request: 采集请求 {
            platforms: List[str],
            keywords: List[str],
            max_count: int,
            date_range: Optional[str]
        }
    
    Returns:
        {
            "success": true,
            "data": {
                "collected_count": 50,
                "items": [...]
            }
        }
    """
    collected_items = []
    
    # 并发采集多个平台
    for platform in request.platforms:
        scraper = get_scraper(platform)
        items = await scraper.scrape(
            keywords=request.keywords,
            max_count=request.max_count
        )
        
        # 数据清洗
        cleaned_items = clean_data(items)
        
        # 保存到数据库
        for item in cleaned_items:
            item_id = save_collected_data(
                user_id=current_user["id"],
                platform=platform,
                **item
            )
            collected_items.append({**item, "id": item_id})
    
    return {
        "success": True,
        "data": {
            "collected_count": len(collected_items),
            "items": collected_items
        }
    }
```

#### GET /api/data-collection/list - 获取采集列表
```python
@router.get("/list")
async def get_collected_data(
    page: int = 1,
    page_size: int = 20,
    platform: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取采集数据列表
    
    Returns:
        { "success": true, "data": { "items": [...], "total": 100 } }
    """
    # 查询数据库
    # 返回分页结果
```

### 1.6 statistics_minimal.py - 统计路由

**职责**
- 用户统计数据
- 增长趋势分析

**API 端点**

#### GET /api/statistics/user - 获取用户统计
```python
@router.get("/user")
async def get_user_statistics(
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户统计数据
    
    Returns:
        {
            "success": true,
            "data": {
                "collected_count": 100,
                "generated_count": 50,
                "published_count": 30
            }
        }
    """
    stats = {
        "collected_count": get_count("collected_data", current_user["id"]),
        "generated_count": get_count("generated_contents", current_user["id"]),
        "published_count": get_count("publish_records", current_user["id"])
    }
    
    return {"success": True, "data": stats}
```

#### GET /api/statistics/growth - 获取增长统计
```python
@router.get("/growth")
async def get_growth_statistics(
    days: int = 7,
    current_user: dict = Depends(get_current_user)
):
    """
    获取增长趋势数据
    
    Args:
        days: 统计天数
    
    Returns:
        {
            "success": true,
            "data": {
                "dates": ["2024-01-01", "2024-01-02"],
                "collected": [10, 15],
                "generated": [5, 8],
                "published": [3, 5]
            }
        }
    """
    # 查询每日数据
    # 返回趋势数据
```

### 1.7 notification_minimal.py - 通知路由

**职责**
- 通知消息管理
- 已读状态管理

**API 端点**

#### GET /api/notifications - 获取通知列表
```python
@router.get("/notifications")
async def get_notifications(
    page: int = 1,
    page_size: int = 20,
    type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    获取通知列表
    
    Returns:
        { "success": true, "data": { "items": [...], "unread_count": 5 } }
    """
```

#### PUT /api/notifications/{id}/read - 标记已读
```python
@router.put("/notifications/{id}/read")
async def mark_as_read(
    id: int,
    current_user: dict = Depends(get_current_user)
):
    """
    标记通知为已读
    
    Returns:
        { "success": true, "message": "标记成功" }
    """
```

## 2. 服务层 (Services)

服务层负责处理业务逻辑，协调多个仓储层操作。

### 2.1 content_service.py - 内容服务

**职责**
- 内容创建和更新
- 内容查询和过滤
- 内容状态管理

**主要方法**

```python
class ContentService:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.repository = ContentRepository(db_manager)
    
    def create_content(self, user_id: int, data: dict) -> int:
        """
        创建内容
        
        Args:
            user_id: 用户 ID
            data: 内容数据
        
        Returns:
            content_id: 内容 ID
        """
        # 数据验证
        self.validate_content_data(data)
        
        # 保存内容
        content_id = self.repository.create(user_id, data)
        
        # 创建通知
        self.create_notification(user_id, "content_created", content_id)
        
        return content_id
    
    def update_content(self, content_id: int, data: dict) -> bool:
        """
        更新内容
        
        Args:
            content_id: 内容 ID
            data: 更新数据
        
        Returns:
            success: 是否成功
        """
        return self.repository.update(content_id, data)
    
    def get_content(self, content_id: int) -> dict:
        """
        获取内容详情
        
        Args:
            content_id: 内容 ID
        
        Returns:
            content: 内容数据
        """
        return self.repository.get_by_id(content_id)
    
    def list_contents(self, user_id: int, filters: dict) -> List[dict]:
        """
        获取内容列表
        
        Args:
            user_id: 用户 ID
            filters: 过滤条件
        
        Returns:
            contents: 内容列表
        """
        return self.repository.list_by_user(user_id, filters)
    
    def delete_content(self, content_id: int) -> bool:
        """
        删除内容
        
        Args:
            content_id: 内容 ID
        
        Returns:
            success: 是否成功
        """
        return self.repository.delete(content_id)
```

**使用示例**
```python
# 在路由中使用
content_service = ContentService(db_manager)

@router.post("/content")
async def create_content(data: ContentRequest, current_user: dict = Depends(get_current_user)):
    content_id = content_service.create_content(current_user["id"], data.dict())
    return {"success": True, "data": {"id": content_id}}
```

### 2.2 content_analyzer.py - 内容分析服务

**职责**
- 关键词提取
- 情感分析
- 内容质量评分

**主要方法**

```python
class ContentAnalyzer:
    def extract_keywords(self, content: str, top_k: int = 10) -> List[str]:
        """
        提取关键词
        
        Args:
            content: 内容文本
            top_k: 返回前 k 个关键词
        
        Returns:
            keywords: 关键词列表
        """
        # 使用 NLP 算法提取关键词
        # 返回关键词列表
    
    def analyze_sentiment(self, content: str) -> dict:
        """
        情感分析
        
        Args:
            content: 内容文本
        
        Returns:
            {
                "sentiment": "positive" | "negative" | "neutral",
                "score": 0.85
            }
        """
        # 使用情感分析模型
        # 返回情感分类和得分
    
    def score_quality(self, content: str) -> float:
        """
        内容质量评分
        
        Args:
            content: 内容文本
        
        Returns:
            score: 质量得分 (0-100)
        """
        # 综合多个指标评分
        # 返回质量得分
    
    def suggest_seo_improvements(self, content: str) -> List[str]:
        """
        SEO 优化建议
        
        Args:
            content: 内容文本
        
        Returns:
            suggestions: 优化建议列表
        """
        # 分析 SEO 因素
        # 返回优化建议
```

**使用示例**
```python
analyzer = ContentAnalyzer()

# 分析内容
keywords = analyzer.extract_keywords(content)
sentiment = analyzer.analyze_sentiment(content)
quality_score = analyzer.score_quality(content)
seo_suggestions = analyzer.suggest_seo_improvements(content)
```

### 2.3 platform_config_service.py - 平台配置服务

**职责**
- 平台配置管理
- 平台凭据验证
- 平台 API 调用封装

**主要方法**

```python
class PlatformConfigService:
    def save_platform_config(self, user_id: int, platform: str, config: dict) -> bool:
        """
        保存平台配置
        
        Args:
            user_id: 用户 ID
            platform: 平台名称
            config: 配置数据
        
        Returns:
            success: 是否成功
        """
        # 加密敏感信息
        encrypted_config = self.encrypt_credentials(config)
        
        # 保存到数据库
        return self.save_to_db(user_id, platform, encrypted_config)
    
    def get_platform_config(self, user_id: int, platform: str) -> dict:
        """
        获取平台配置
        
        Args:
            user_id: 用户 ID
            platform: 平台名称
        
        Returns:
            config: 配置数据
        """
        # 从数据库读取
        encrypted_config = self.load_from_db(user_id, platform)
        
        # 解密敏感信息
        return self.decrypt_credentials(encrypted_config)
    
    def test_platform_connection(self, platform: str, config: dict) -> bool:
        """
        测试平台连接
        
        Args:
            platform: 平台名称
            config: 配置数据
        
        Returns:
            success: 是否连接成功
        """
        adapter = self.get_platform_adapter(platform)
        return adapter.test_connection(config)
    
    def publish_to_platform(self, platform: str, content: dict, config: dict) -> dict:
        """
        发布到平台
        
        Args:
            platform: 平台名称
            content: 内容数据
            config: 平台配置
        
        Returns:
            result: 发布结果
        """
        adapter = self.get_platform_adapter(platform)
        return adapter.publish(content, config)
```

## 3. 仓储层 (Repositories)

仓储层负责数据访问，封装数据库操作。

### 3.1 content_repository.py - 内容仓储

**职责**
- CRUD 操作封装
- 复杂查询构建
- 数据映射

**主要方法**

```python
class ContentRepository:
    def __init__(self, db_manager):
        self.db = db_manager
    
    def create(self, user_id: int, data: dict) -> int:
        """
        创建内容记录
        
        Args:
            user_id: 用户 ID
            data: 内容数据
        
        Returns:
            content_id: 内容 ID
        """
        query = """
            INSERT INTO generated_contents 
            (user_id, title, content, content_type, word_count, status, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        params = [
            user_id,
            data["title"],
            data["content"],
            data.get("content_type", "article"),
            len(data["content"]),
            data.get("status", "draft"),
            json.dumps(data.get("tags", []))
        ]
        
        return self.db.execute_update(query, params)
    
    def get_by_id(self, content_id: int) -> dict:
        """
        根据 ID 获取内容
        
        Args:
            content_id: 内容 ID
        
        Returns:
            content: 内容数据
        """
        query = "SELECT * FROM generated_contents WHERE id = ?"
        results = self.db.execute_query(query, [content_id])
        return results[0] if results else None
    
    def list_by_user(self, user_id: int, filters: dict = None) -> List[dict]:
        """
        获取用户的内容列表
        
        Args:
            user_id: 用户 ID
            filters: 过滤条件
        
        Returns:
            contents: 内容列表
        """
        query = "SELECT * FROM generated_contents WHERE user_id = ?"
        params = [user_id]
        
        if filters:
            if filters.get("content_type"):
                query += " AND content_type = ?"
                params.append(filters["content_type"])
            
            if filters.get("status"):
                query += " AND status = ?"
                params.append(filters["status"])
        
        query += " ORDER BY created_at DESC"
        
        if filters and filters.get("limit"):
            query += " LIMIT ?"
            params.append(filters["limit"])
        
        return self.db.execute_query(query, params)
    
    def update(self, content_id: int, data: dict) -> bool:
        """
        更新内容
        
        Args:
            content_id: 内容 ID
            data: 更新数据
        
        Returns:
            success: 是否成功
        """
        set_clauses = []
        params = []
        
        for key, value in data.items():
            set_clauses.append(f"{key} = ?")
            params.append(value)
        
        params.append(content_id)
        
        query = f"""
            UPDATE generated_contents 
            SET {', '.join(set_clauses)}, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """
        
        return self.db.execute_update(query, params) > 0
    
    def delete(self, content_id: int) -> bool:
        """
        删除内容
        
        Args:
            content_id: 内容 ID
        
        Returns:
            success: 是否成功
        """
        query = "DELETE FROM generated_contents WHERE id = ?"
        return self.db.execute_update(query, [content_id]) > 0
```


### 3.2 simple_content_repository.py - 简化内容仓储

**职责**
- 基础 CRUD 操作
- 简单查询
- 轻量级实现

**使用场景**
- 简单的数据访问需求
- 不需要复杂查询的场景
- 快速原型开发

## 4. 核心层 (Core)

核心层提供基础设施支持，包括数据库连接、配置管理等。

### 4.1 database_config.py - 数据库配置管理

**职责**
- 统一数据库管理
- SQLite/PostgreSQL 双支持
- 连接池管理

**UnifiedDatabaseManager 类**

```python
class UnifiedDatabaseManager:
    def __init__(self):
        self.db_type = os.getenv("DATABASE_TYPE", "sqlite")
        self.db_url = os.getenv("DATABASE_URL")
        
        if self.db_type == "sqlite":
            self.init_sqlite()
        else:
            self.init_postgresql()
    
    def init_sqlite(self):
        """初始化 SQLite 连接"""
        self.db_path = self.db_url or "database/autograph_ai.db"
        # 创建连接池
    
    def init_postgresql(self):
        """初始化 PostgreSQL 连接"""
        self.engine = create_engine(
            self.db_url,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True
        )
    
    def execute_query(self, query: str, params: list = None) -> List[Dict]:
        """
        执行查询
        
        Args:
            query: SQL 查询语句
            params: 查询参数
        
        Returns:
            results: 查询结果列表
        """
        if self.db_type == "sqlite":
            return self._execute_sqlite_query(query, params)
        else:
            return self._execute_postgresql_query(query, params)
    
    def execute_update(self, query: str, params: list = None) -> int:
        """
        执行更新
        
        Args:
            query: SQL 更新语句
            params: 更新参数
        
        Returns:
            affected_rows: 影响的行数
        """
        if self.db_type == "sqlite":
            return self._execute_sqlite_update(query, params)
        else:
            return self._execute_postgresql_update(query, params)
    
    def test_connection(self) -> bool:
        """
        测试数据库连接
        
        Returns:
            success: 是否连接成功
        """
        try:
            self.execute_query("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def get_sqlite_connection(self):
        """获取 SQLite 连接"""
        return sqlite3.connect(self.db_path)
    
    def get_postgresql_session(self):
        """获取 PostgreSQL 会话"""
        return Session(self.engine)
```

**使用示例**
```python
# 初始化数据库管理器
db_manager = UnifiedDatabaseManager()

# 执行查询
users = db_manager.execute_query(
    "SELECT * FROM users WHERE id = ?",
    [user_id]
)

# 执行更新
affected = db_manager.execute_update(
    "UPDATE users SET email = ? WHERE id = ?",
    [new_email, user_id]
)

# 测试连接
if db_manager.test_connection():
    print("Database connected successfully")
```

### 4.2 database.py - 数据库连接

**职责**
- 数据库连接初始化
- 会话管理
- 依赖注入

**使用示例**
```python
from core.database import get_db

@router.get("/data")
async def get_data(db: Session = Depends(get_db)):
    # 使用数据库会话
    result = db.query(User).all()
    return result
```

### 4.3 minio_client.py - 对象存储客户端

**职责**
- 文件上传
- 文件下载
- 文件删除
- 预签名 URL 生成

**MinioClient 类**

```python
class MinioClient:
    def __init__(self):
        self.client = Minio(
            endpoint=os.getenv("MINIO_ENDPOINT"),
            access_key=os.getenv("MINIO_ACCESS_KEY"),
            secret_key=os.getenv("MINIO_SECRET_KEY"),
            secure=True
        )
        self.bucket_name = os.getenv("MINIO_BUCKET", "autograph")
    
    def upload_file(self, file_path: str, object_name: str) -> str:
        """
        上传文件
        
        Args:
            file_path: 本地文件路径
            object_name: 对象名称
        
        Returns:
            url: 文件 URL
        """
        self.client.fput_object(
            self.bucket_name,
            object_name,
            file_path
        )
        return f"https://{self.bucket_name}/{object_name}"
    
    def download_file(self, object_name: str, file_path: str):
        """
        下载文件
        
        Args:
            object_name: 对象名称
            file_path: 本地保存路径
        """
        self.client.fget_object(
            self.bucket_name,
            object_name,
            file_path
        )
    
    def delete_file(self, object_name: str):
        """
        删除文件
        
        Args:
            object_name: 对象名称
        """
        self.client.remove_object(self.bucket_name, object_name)
    
    def get_presigned_url(self, object_name: str, expires: int = 3600) -> str:
        """
        生成预签名 URL
        
        Args:
            object_name: 对象名称
            expires: 过期时间（秒）
        
        Returns:
            url: 预签名 URL
        """
        return self.client.presigned_get_object(
            self.bucket_name,
            object_name,
            expires=timedelta(seconds=expires)
        )
```

## 5. 中间件层 (Middleware)

中间件层负责请求预处理，包括认证、日志等。

### 5.1 auth_middleware.py - 认证中间件

**职责**
- JWT Token 验证
- 用户身份提取
- 权限检查

**实现**

```python
async def auth_middleware(request: Request, call_next):
    """
    认证中间件
    
    验证 JWT Token 并提取用户信息
    """
    # 跳过不需要认证的路径
    if request.url.path in ["/api/auth/login", "/api/health"]:
        return await call_next(request)
    
    # 获取 Token
    authorization = request.headers.get("Authorization")
    if not authorization:
        return JSONResponse(
            status_code=401,
            content={"success": False, "message": "未提供认证信息"}
        )
    
    # 验证 Token
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    
    if not payload:
        return JSONResponse(
            status_code=401,
            content={"success": False, "message": "Token 无效或已过期"}
        )
    
    # 将用户信息添加到请求状态
    request.state.user = payload
    
    # 继续处理请求
    response = await call_next(request)
    return response
```

**使用示例**
```python
# 在 main.py 中注册中间件
app.add_middleware(BaseHTTPMiddleware, dispatch=auth_middleware)

# 在路由中获取用户信息
@router.get("/profile")
async def get_profile(request: Request):
    user = request.state.user
    return {"user_id": user["id"]}
```

### 5.2 no_auth_middleware.py - 无认证中间件

**职责**
- 开发环境模拟用户
- 测试用户注入
- 跳过认证检查

**使用场景**
- 开发环境快速测试
- 集成测试
- 演示环境

**实现**
```python
async def no_auth_middleware(request: Request, call_next):
    """
    无认证中间件（仅用于开发环境）
    
    自动注入测试用户
    """
    # 注入测试用户
    request.state.user = {
        "id": 1,
        "username": "testuser",
        "role": "admin"
    }
    
    response = await call_next(request)
    return response
```

## 6. 数据模型层 (Models)

### 6.1 schemas.py - Pydantic 模型定义

**职责**
- 请求数据验证
- 响应数据序列化
- 类型定义

**主要模型**

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)

class UserResponse(BaseModel):
    """用户响应"""
    id: int
    username: str
    email: str
    avatar: Optional[str]
    role: str
    created_at: datetime

class GenerateRequest(BaseModel):
    """AI 生成请求"""
    title: str = Field(..., max_length=255)
    content_type: str = Field(..., regex="^(article|post|title|summary)$")
    style: str = Field(..., regex="^(professional|casual|creative|technical)$")
    length: str = Field(default="medium", regex="^(short|medium|long)$")
    source_data_id: Optional[int] = None

class ContentResponse(BaseModel):
    """内容响应"""
    id: int
    title: str
    content: str
    content_type: str
    word_count: int
    status: str
    tags: List[str]
    created_at: datetime
    updated_at: datetime

class PublishRequest(BaseModel):
    """发布请求"""
    content_id: int
    platform: str
    title: Optional[str] = None
    tags: Optional[List[str]] = None

class CollectRequest(BaseModel):
    """采集请求"""
    platforms: List[str]
    keywords: List[str]
    max_count: int = Field(default=20, ge=1, le=100)
    date_range: Optional[str] = None

class ConfigRequest(BaseModel):
    """配置请求"""
    config_type: str
    config_key: str
    config_value: str
    is_sensitive: bool = False
```

**使用示例**
```python
@router.post("/generate")
async def generate_content(request: GenerateRequest):
    # Pydantic 自动验证请求数据
    # request.title, request.content_type 等已验证
    
    # 处理业务逻辑
    result = await ai_service.generate(request.dict())
    
    # 返回响应（自动序列化）
    return ContentResponse(**result)
```

## 7. 模块依赖关系

```mermaid
graph TD
    A[Routers 路由层] --> B[Services 服务层]
    A --> C[Middleware 中间件]
    A --> D[Models 数据模型]
    
    B --> E[Repositories 仓储层]
    B --> F[External APIs]
    
    E --> G[Core 核心层]
    
    G --> H[Database]
    G --> I[MinIO]
    
    C --> J[JWT Verification]
    
    D --> K[Pydantic Validation]
    
    L[main.py] --> A
    L --> C
    L --> G
```

## 8. 最佳实践

### 8.1 路由设计

- 使用 RESTful API 规范
- 统一的响应格式
- 适当的 HTTP 状态码
- 详细的错误信息

### 8.2 服务层设计

- 单一职责原则
- 业务逻辑封装
- 事务管理
- 错误处理

### 8.3 仓储层设计

- 数据访问抽象
- SQL 注入防护
- 连接池管理
- 查询优化

### 8.4 安全实践

- JWT Token 认证
- 敏感信息加密
- SQL 参数化查询
- CORS 配置
- 输入验证

### 8.5 性能优化

- 数据库连接池
- 异步处理
- 查询缓存
- 批量操作
- 索引优化

## 9. 总结

后端模块采用清晰的分层架构：

- **路由层**: 处理 HTTP 请求，参数验证
- **服务层**: 业务逻辑处理，协调多个仓储
- **仓储层**: 数据访问抽象，封装数据库操作
- **核心层**: 基础设施，数据库连接，配置管理
- **中间件层**: 请求预处理，认证授权

各层职责明确，依赖关系清晰，易于维护和扩展。通过合理的模块划分和接口设计，实现了高内聚、低耦合的架构。
