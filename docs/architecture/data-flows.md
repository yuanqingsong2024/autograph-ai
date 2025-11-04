# 数据流图

本文档详细描述了 Autograph.ai 系统中的各种数据流，包括请求处理、数据采集、AI 生成、内容发布和配置管理等核心业务流程。

## 目录

1. [请求处理数据流](#1-请求处理数据流)
2. [数据采集数据流](#2-数据采集数据流)
3. [AI 生成数据流](#3-ai-生成数据流)
4. [内容发布数据流](#4-内容发布数据流)
5. [配置管理数据流](#5-配置管理数据流)

---

## 1. 请求处理数据流

### 1.1 概述

描述用户请求从前端发起，经过 API 处理，访问数据库，最终返回响应的完整流程。

### 1.2 数据流图

```mermaid
sequenceDiagram
    participant User as 用户浏览器
    participant Frontend as Vue.js 前端
    participant Router as Vue Router
    participant API as Axios API Client
    participant Backend as FastAPI 后端
    participant Auth as 认证中间件
    participant Handler as 路由处理器
    participant Service as 业务服务层
    participant DB as 数据库
    
    User->>Frontend: 1. 用户操作（点击/输入）
    Frontend->>Router: 2. 触发路由/组件方法
    Router->>API: 3. 调用 API 方法
    
    API->>API: 4. 添加请求头（Token）
    API->>Backend: 5. HTTP 请求（GET/POST/PUT/DELETE）
    
    Backend->>Auth: 6. 验证 JWT Token
    Auth->>Auth: 7. 解析用户信息
    
    alt Token 无效
        Auth-->>Backend: 8a. 返回 401 未授权
        Backend-->>API: 8b. 错误响应
        API-->>Frontend: 8c. 触发错误处理
        Frontend-->>User: 8d. 显示错误提示
    else Token 有效
        Auth->>Handler: 9. 传递请求到处理器
        Handler->>Service: 10. 调用业务逻辑
        
        Service->>DB: 11. 执行数据库查询/更新
        DB->>DB: 12. 处理 SQL 操作
        DB-->>Service: 13. 返回数据结果
        
        Service->>Service: 14. 数据处理/转换
        Service-->>Handler: 15. 返回处理结果
        
        Handler-->>Backend: 16. 构造响应对象
        Backend-->>API: 17. HTTP 响应（JSON）
        
        API->>API: 18. 解析响应数据
        API-->>Frontend: 19. 返回数据对象
        
        Frontend->>Frontend: 20. 更新组件状态
        Frontend-->>User: 21. 渲染 UI 更新
    end
```


### 1.3 关键数据节点

| 节点 | 数据格式 | 说明 |
|------|---------|------|
| 前端请求 | JavaScript Object | 用户操作触发的数据对象 |
| HTTP 请求 | JSON | RESTful API 请求体 |
| JWT Token | String | 认证令牌（Header: Authorization） |
| 数据库查询 | SQL | SQLite/PostgreSQL 查询语句 |
| 数据库结果 | Row Objects | 数据库返回的记录集 |
| HTTP 响应 | JSON | 标准化响应格式 `{success, data, message}` |
| 前端状态 | Reactive Object | Vue 响应式数据对象 |

### 1.4 性能指标

- **前端请求准备**: < 10ms
- **网络传输**: 50-200ms（取决于网络）
- **认证验证**: < 5ms
- **数据库查询**: 10-100ms（简单查询）
- **业务逻辑处理**: 10-50ms
- **响应构造**: < 5ms
- **总体响应时间**: < 500ms（目标）

---

## 2. 数据采集数据流

### 2.1 概述

描述爬虫采集数据、清洗处理、存储到数据库的完整流程。

### 2.2 数据流图

```mermaid
flowchart TD
    Start([用户触发采集任务]) --> Input[输入采集参数]
    Input --> Config{读取采集配置}
    
    Config --> Crawler[爬虫引擎启动]
    
    Crawler --> Request[发送 HTTP 请求]
    Request --> Target[目标网站/API]
    Target --> Response[接收响应数据]
    
    Response --> Parse[HTML/JSON 解析]
    Parse --> Extract[提取目标字段]
    
    Extract --> Validate{数据验证}
    Validate -->|验证失败| Log1[记录错误日志]
    Log1 --> Skip[跳过该条数据]
    
    Validate -->|验证通过| Clean[数据清洗]
    Clean --> Format[格式标准化]
    Format --> Dedupe{去重检查}
    
    Dedupe -->|重复| Log2[记录重复日志]
    Log2 --> Skip
    
    Dedupe -->|不重复| Transform[数据转换]
    Transform --> Enrich[数据增强]
    
    Enrich --> Store[存储到数据库]
    Store --> Index[更新索引]
    Index --> Cache[更新缓存]
    
    Cache --> Notify[发送通知]
    Notify --> End([采集完成])
    
    Skip --> CheckMore{还有更多数据?}
    CheckMore -->|是| Request
    CheckMore -->|否| Summary[生成采集报告]
    Summary --> End
    
    style Start fill:#e1f5e1
    style End fill:#ffe1e1
    style Crawler fill:#e1e5ff
    style Clean fill:#fff5e1
    style Store fill:#f5e1ff
```


### 2.3 数据处理阶段

#### 阶段 1: 数据采集
- **输入**: 采集配置（URL、选择器、频率）
- **处理**: HTTP 请求、响应接收
- **输出**: 原始 HTML/JSON 数据

#### 阶段 2: 数据解析
- **输入**: 原始响应数据
- **处理**: DOM 解析、JSON 解析、字段提取
- **输出**: 结构化数据对象

#### 阶段 3: 数据清洗
- **输入**: 结构化数据对象
- **处理**: 
  - 去除 HTML 标签
  - 清理特殊字符
  - 统一编码格式
  - 标准化日期时间
  - 验证数据完整性
- **输出**: 清洗后的数据对象

#### 阶段 4: 数据存储
- **输入**: 清洗后的数据对象
- **处理**: 
  - 去重检查
  - 数据库插入
  - 索引更新
  - 缓存刷新
- **输出**: 存储确认、数据 ID

### 2.4 数据格式示例

```json
{
  "raw_data": {
    "html": "<div class='content'>...</div>",
    "url": "https://example.com/article/123",
    "timestamp": "2024-01-15T10:30:00Z"
  },
  "parsed_data": {
    "title": "示例文章标题",
    "content": "文章内容...",
    "author": "作者名",
    "publish_date": "2024-01-15",
    "tags": ["标签1", "标签2"]
  },
  "cleaned_data": {
    "title": "示例文章标题",
    "content": "清洗后的文章内容...",
    "author": "作者名",
    "publish_date": "2024-01-15T00:00:00Z",
    "tags": ["标签1", "标签2"],
    "word_count": 1500,
    "language": "zh-CN"
  }
}
```

---

## 3. AI 生成数据流

### 3.1 概述

描述从数据源读取、调用 AI API 生成内容、存储结果的完整流程。

### 3.2 数据流图

```mermaid
sequenceDiagram
    participant User as 用户
    participant Frontend as 前端界面
    participant Backend as 后端服务
    participant Queue as 任务队列
    participant AIService as AI 服务层
    participant Cache as 缓存层
    participant AIProvider as AI API 提供商
    participant DB as 数据库
    participant Storage as 文件存储
    
    User->>Frontend: 1. 填写生成参数
    Frontend->>Frontend: 2. 表单验证
    Frontend->>Backend: 3. 提交生成请求
    
    Backend->>Backend: 4. 验证用户权限
    Backend->>Queue: 5. 创建生成任务
    Queue-->>Backend: 6. 返回任务 ID
    Backend-->>Frontend: 7. 返回任务 ID
    Frontend->>Frontend: 8. 显示生成中状态
    
    Queue->>AIService: 9. 分发任务
    AIService->>DB: 10. 读取参考数据
    DB-->>AIService: 11. 返回参考内容
    
    AIService->>AIService: 12. 构造 Prompt
    AIService->>Cache: 13. 检查缓存
    
    alt 缓存命中
        Cache-->>AIService: 14a. 返回缓存结果
    else 缓存未命中
        AIService->>AIProvider: 14b. 调用 AI API
        AIProvider->>AIProvider: 14c. 模型推理
        AIProvider-->>AIService: 14d. 返回生成结果
        AIService->>Cache: 14e. 更新缓存
    end
    
    AIService->>AIService: 15. 后处理（格式化）
    AIService->>DB: 16. 保存生成记录
    AIService->>Storage: 17. 保存内容文件
    
    Storage-->>AIService: 18. 返回文件路径
    AIService->>Queue: 19. 更新任务状态
    
    Frontend->>Backend: 20. 轮询任务状态
    Backend->>Queue: 21. 查询任务状态
    Queue-->>Backend: 22. 返回完成状态
    Backend-->>Frontend: 23. 返回生成结果
    
    Frontend->>Frontend: 24. 渲染生成内容
    Frontend-->>User: 25. 显示生成结果
```


### 3.3 AI 生成流程详解

#### 步骤 1: 请求准备
```python
generation_request = {
    "title": "文章标题",
    "content_type": "article",  # article, post, tweet
    "style": "professional",
    "length": "medium",
    "keywords": ["关键词1", "关键词2"],
    "reference_ids": [123, 456]  # 参考内容 ID
}
```

#### 步骤 2: Prompt 构造
```python
prompt = f"""
请根据以下要求生成内容：

标题：{title}
类型：{content_type}
风格：{style}
长度：{length}
关键词：{keywords}

参考内容：
{reference_content}

要求：
1. 内容原创，避免抄袭
2. 语言流畅，逻辑清晰
3. 包含所有关键词
4. 符合指定风格和长度
"""
```

#### 步骤 3: AI API 调用
```python
response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[
        {"role": "system", "content": "你是一个专业的内容创作助手"},
        {"role": "user", "content": prompt}
    ],
    temperature=0.7,
    max_tokens=2000
)

generated_content = response.choices[0].message.content
```

#### 步骤 4: 结果存储
```python
generation_record = {
    "id": uuid.uuid4(),
    "user_id": current_user.id,
    "title": title,
    "content": generated_content,
    "content_type": content_type,
    "model": "gpt-4",
    "prompt": prompt,
    "tokens_used": response.usage.total_tokens,
    "created_at": datetime.now(),
    "status": "completed"
}
```

### 3.4 性能优化

- **缓存策略**: 相似 Prompt 缓存 24 小时
- **批量处理**: 支持批量生成任务
- **异步处理**: 长时间任务异步执行
- **流式输出**: 支持 SSE 实时返回生成内容
- **失败重试**: 自动重试机制（最多 3 次）

---

## 4. 内容发布数据流

### 4.1 概述

描述从读取内容、适配不同平台格式、调用平台 API 发布的完整流程。

### 4.2 数据流图

```mermaid
flowchart TD
    Start([用户选择发布内容]) --> SelectContent[选择内容]
    SelectContent --> SelectPlatform[选择发布平台]
    
    SelectPlatform --> LoadContent[从数据库加载内容]
    LoadContent --> LoadConfig[加载平台配置]
    
    LoadConfig --> Validate{验证配置}
    Validate -->|配置无效| Error1[显示配置错误]
    Error1 --> End1([发布失败])
    
    Validate -->|配置有效| Adapter[选择平台适配器]
    
    Adapter --> Transform[内容格式转换]
    Transform --> FormatCheck{格式检查}
    
    FormatCheck -->|不符合| Adjust[自动调整]
    Adjust --> LengthCheck{长度检查}
    
    FormatCheck -->|符合| LengthCheck
    
    LengthCheck -->|超长| Truncate[截断/分段]
    Truncate --> MediaCheck{媒体检查}
    
    LengthCheck -->|合适| MediaCheck
    
    MediaCheck -->|有媒体| UploadMedia[上传媒体文件]
    UploadMedia --> GetMediaURL[获取媒体 URL]
    GetMediaURL --> BuildPayload[构造发布载荷]
    
    MediaCheck -->|无媒体| BuildPayload
    
    BuildPayload --> CallAPI[调用平台 API]
    CallAPI --> APIResponse{API 响应}
    
    APIResponse -->|失败| Retry{重试次数 < 3?}
    Retry -->|是| Wait[等待重试]
    Wait --> CallAPI
    Retry -->|否| LogError[记录错误日志]
    LogError --> End1
    
    APIResponse -->|成功| ParseResponse[解析响应]
    ParseResponse --> SaveRecord[保存发布记录]
    SaveRecord --> UpdateStatus[更新内容状态]
    UpdateStatus --> Notify[发送通知]
    Notify --> End2([发布成功])
    
    style Start fill:#e1f5e1
    style End1 fill:#ffe1e1
    style End2 fill:#e1ffe1
    style Adapter fill:#e1e5ff
    style CallAPI fill:#fff5e1
    style SaveRecord fill:#f5e1ff
```


### 4.3 平台适配流程

#### 微博适配器
```python
class WeiboAdapter:
    def adapt_content(self, content):
        # 1. 长度限制：140 字
        if len(content.text) > 140:
            content.text = content.text[:137] + "..."
        
        # 2. 话题标签转换
        content.text = self.convert_hashtags(content.text)
        
        # 3. 图片处理（最多 9 张）
        if len(content.images) > 9:
            content.images = content.images[:9]
        
        return content
    
    def publish(self, content, config):
        # 构造请求
        payload = {
            "status": content.text,
            "pic_id": self.upload_images(content.images)
        }
        
        # 调用微博 API
        response = requests.post(
            "https://api.weibo.com/2/statuses/share.json",
            headers={"Authorization": f"Bearer {config.access_token}"},
            data=payload
        )
        
        return response.json()
```

#### 微信公众号适配器
```python
class WeChatAdapter:
    def adapt_content(self, content):
        # 1. 富文本格式
        html_content = self.markdown_to_html(content.text)
        
        # 2. 图片处理（上传到微信服务器）
        media_ids = []
        for image in content.images:
            media_id = self.upload_to_wechat(image)
            media_ids.append(media_id)
        
        # 3. 构造图文消息
        article = {
            "title": content.title,
            "content": html_content,
            "thumb_media_id": media_ids[0] if media_ids else None
        }
        
        return article
    
    def publish(self, content, config):
        # 上传图文素材
        material = self.upload_news(content)
        
        # 群发消息
        response = requests.post(
            f"https://api.weixin.qq.com/cgi-bin/message/mass/sendall?access_token={config.access_token}",
            json={
                "filter": {"is_to_all": True},
                "mpnews": {"media_id": material["media_id"]},
                "msgtype": "mpnews"
            }
        )
        
        return response.json()
```

### 4.4 发布记录数据结构

```json
{
  "id": "pub_123456",
  "content_id": "content_789",
  "platform": "weibo",
  "status": "published",
  "platform_post_id": "4567890123456789",
  "platform_url": "https://weibo.com/4567890123456789",
  "published_at": "2024-01-15T14:30:00Z",
  "metrics": {
    "views": 0,
    "likes": 0,
    "comments": 0,
    "shares": 0
  },
  "error": null,
  "retry_count": 0
}
```

---

## 5. 配置管理数据流

### 5.1 概述

描述用户在前端配置平台信息、加密敏感数据、持久化到数据库的完整流程。

### 5.2 数据流图

```mermaid
sequenceDiagram
    participant User as 用户
    participant ConfigUI as 配置界面
    participant Validator as 前端验证器
    participant API as API 客户端
    participant Backend as 后端服务
    participant Crypto as 加密服务
    participant DB as 数据库
    participant Cache as 配置缓存
    
    User->>ConfigUI: 1. 打开配置页面
    ConfigUI->>API: 2. 请求现有配置
    API->>Backend: 3. GET /api/config
    Backend->>DB: 4. 查询配置
    DB-->>Backend: 5. 返回配置数据
    Backend->>Crypto: 6. 解密敏感字段
    Crypto-->>Backend: 7. 返回解密数据
    Backend-->>API: 8. 返回配置（脱敏）
    API-->>ConfigUI: 9. 显示配置表单
    ConfigUI-->>User: 10. 渲染配置界面
    
    User->>ConfigUI: 11. 修改配置
    ConfigUI->>Validator: 12. 实时验证
    Validator-->>ConfigUI: 13. 显示验证结果
    
    User->>ConfigUI: 14. 点击保存
    ConfigUI->>Validator: 15. 完整验证
    
    alt 验证失败
        Validator-->>ConfigUI: 16a. 返回错误信息
        ConfigUI-->>User: 16b. 显示错误提示
    else 验证通过
        Validator-->>ConfigUI: 16c. 验证通过
        ConfigUI->>API: 17. 提交配置
        API->>Backend: 18. POST /api/config
        
        Backend->>Backend: 19. 服务端验证
        Backend->>Crypto: 20. 加密敏感字段
        Crypto-->>Backend: 21. 返回加密数据
        
        Backend->>DB: 22. 保存配置
        DB-->>Backend: 23. 确认保存
        
        Backend->>Cache: 24. 更新缓存
        Cache-->>Backend: 25. 缓存更新完成
        
        Backend-->>API: 26. 返回成功响应
        API-->>ConfigUI: 27. 显示成功消息
        ConfigUI-->>User: 28. 提示保存成功
    end
```


### 5.3 配置数据结构

#### 前端配置对象
```javascript
const platformConfig = {
  platform: 'weibo',
  enabled: true,
  credentials: {
    app_key: 'your_app_key',
    app_secret: '********',  // 脱敏显示
    access_token: '********',
    refresh_token: '********'
  },
  settings: {
    auto_publish: false,
    default_visibility: 'public',
    add_watermark: true,
    max_images: 9
  },
  validation: {
    is_valid: true,
    last_checked: '2024-01-15T10:00:00Z',
    error_message: null
  }
}
```

#### 后端存储格式
```python
# 数据库记录
config_record = {
    "id": 1,
    "user_id": 123,
    "platform": "weibo",
    "enabled": True,
    "encrypted_credentials": "AES256_ENCRYPTED_DATA...",  # 加密后的凭证
    "settings": json.dumps({
        "auto_publish": False,
        "default_visibility": "public",
        "add_watermark": True,
        "max_images": 9
    }),
    "created_at": "2024-01-15T10:00:00Z",
    "updated_at": "2024-01-15T14:30:00Z"
}
```

### 5.4 加密流程

#### 加密过程
```python
from cryptography.fernet import Fernet
import json

class ConfigEncryption:
    def __init__(self, secret_key):
        self.cipher = Fernet(secret_key)
    
    def encrypt_credentials(self, credentials):
        """加密敏感凭证"""
        # 1. 序列化为 JSON
        json_data = json.dumps(credentials)
        
        # 2. 转换为字节
        bytes_data = json_data.encode('utf-8')
        
        # 3. 加密
        encrypted = self.cipher.encrypt(bytes_data)
        
        # 4. 转换为字符串存储
        return encrypted.decode('utf-8')
    
    def decrypt_credentials(self, encrypted_data):
        """解密敏感凭证"""
        # 1. 转换为字节
        bytes_data = encrypted_data.encode('utf-8')
        
        # 2. 解密
        decrypted = self.cipher.decrypt(bytes_data)
        
        # 3. 解析 JSON
        json_data = decrypted.decode('utf-8')
        
        # 4. 返回对象
        return json.loads(json_data)
```

#### 脱敏处理
```python
def mask_sensitive_data(config):
    """脱敏处理，用于返回给前端"""
    masked_config = config.copy()
    
    # 脱敏敏感字段
    if 'app_secret' in masked_config['credentials']:
        masked_config['credentials']['app_secret'] = '********'
    
    if 'access_token' in masked_config['credentials']:
        token = masked_config['credentials']['access_token']
        masked_config['credentials']['access_token'] = token[:8] + '********'
    
    if 'refresh_token' in masked_config['credentials']:
        masked_config['credentials']['refresh_token'] = '********'
    
    return masked_config
```

### 5.5 配置验证流程

#### 前端验证
```javascript
class ConfigValidator {
  validateWeiboConfig(config) {
    const errors = []
    
    // 验证 App Key
    if (!config.credentials.app_key) {
      errors.push('App Key 不能为空')
    } else if (!/^[0-9]+$/.test(config.credentials.app_key)) {
      errors.push('App Key 格式不正确')
    }
    
    // 验证 App Secret
    if (!config.credentials.app_secret) {
      errors.push('App Secret 不能为空')
    } else if (config.credentials.app_secret.length < 32) {
      errors.push('App Secret 长度不足')
    }
    
    // 验证 Access Token
    if (!config.credentials.access_token) {
      errors.push('Access Token 不能为空')
    }
    
    return {
      valid: errors.length === 0,
      errors: errors
    }
  }
}
```

#### 后端验证
```python
class ConfigValidator:
    async def validate_weibo_config(self, config):
        """验证微博配置并测试连接"""
        try:
            # 1. 验证必填字段
            required_fields = ['app_key', 'app_secret', 'access_token']
            for field in required_fields:
                if field not in config['credentials']:
                    return {
                        "valid": False,
                        "error": f"缺少必填字段: {field}"
                    }
            
            # 2. 测试 API 连接
            response = requests.get(
                "https://api.weibo.com/2/account/get_uid.json",
                headers={
                    "Authorization": f"Bearer {config['credentials']['access_token']}"
                }
            )
            
            if response.status_code == 200:
                return {
                    "valid": True,
                    "uid": response.json()['uid']
                }
            else:
                return {
                    "valid": False,
                    "error": "Access Token 无效或已过期"
                }
                
        except Exception as e:
            return {
                "valid": False,
                "error": str(e)
            }
```

### 5.6 配置缓存策略

```python
class ConfigCache:
    def __init__(self, redis_client):
        self.redis = redis_client
        self.ttl = 3600  # 1 小时
    
    def get_config(self, user_id, platform):
        """从缓存获取配置"""
        cache_key = f"config:{user_id}:{platform}"
        cached = self.redis.get(cache_key)
        
        if cached:
            return json.loads(cached)
        return None
    
    def set_config(self, user_id, platform, config):
        """设置配置缓存"""
        cache_key = f"config:{user_id}:{platform}"
        self.redis.setex(
            cache_key,
            self.ttl,
            json.dumps(config)
        )
    
    def invalidate_config(self, user_id, platform=None):
        """清除配置缓存"""
        if platform:
            cache_key = f"config:{user_id}:{platform}"
            self.redis.delete(cache_key)
        else:
            # 清除用户所有配置缓存
            pattern = f"config:{user_id}:*"
            keys = self.redis.keys(pattern)
            if keys:
                self.redis.delete(*keys)
```

---

## 6. 数据流性能优化

### 6.1 通用优化策略

#### 缓存策略
- **请求缓存**: 相同请求 5 分钟内返回缓存
- **数据缓存**: 热点数据缓存 1 小时
- **配置缓存**: 配置信息缓存 1 小时
- **AI 结果缓存**: 相似 Prompt 缓存 24 小时

#### 异步处理
- **长时间任务**: 使用任务队列异步处理
- **批量操作**: 支持批量请求减少往返
- **并发控制**: 限制并发数避免资源耗尽

#### 数据库优化
- **索引优化**: 为常用查询字段建立索引
- **连接池**: 使用连接池复用数据库连接
- **查询优化**: 避免 N+1 查询，使用 JOIN
- **分页查询**: 大数据集使用分页加载

### 6.2 监控指标

| 指标 | 目标值 | 告警阈值 |
|------|--------|----------|
| API 响应时间 | < 500ms | > 2s |
| 数据库查询时间 | < 100ms | > 500ms |
| AI 生成时间 | < 30s | > 60s |
| 发布成功率 | > 95% | < 90% |
| 缓存命中率 | > 80% | < 60% |
| 错误率 | < 1% | > 5% |

---

## 7. 总结

本文档详细描述了 Autograph.ai 系统中的五大核心数据流：

1. **请求处理数据流**: 完整的前后端交互流程
2. **数据采集数据流**: 爬虫采集、清洗、存储流程
3. **AI 生成数据流**: AI 内容生成的完整链路
4. **内容发布数据流**: 多平台内容发布流程
5. **配置管理数据流**: 配置的加密存储和验证流程

每个数据流都包含：
- 清晰的流程图
- 详细的数据格式
- 关键节点说明
- 性能优化建议
- 错误处理机制

这些数据流设计确保了系统的：
- **可靠性**: 完善的错误处理和重试机制
- **安全性**: 敏感数据加密和脱敏处理
- **性能**: 缓存、异步处理等优化措施
- **可维护性**: 清晰的流程和标准化的数据格式
