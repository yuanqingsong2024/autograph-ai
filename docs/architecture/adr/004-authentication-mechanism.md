# ADR-004: 认证机制选择

## 状态

已接受

## 日期

2024-01-17

## 背景

Autograph.ai 需要实现安全的用户认证机制，要求：
- 安全可靠的身份验证
- 支持无状态认证（便于水平扩展）
- 支持第三方登录（OAuth）
- 前后端分离架构友好
- 易于实现和维护
- 支持移动端和桌面端

## 决策

采用 **JWT (JSON Web Token) + OAuth 2.0** 混合认证方案：
- **JWT Token**: 主要认证方式，用于 API 访问
- **OAuth 2.0**: 支持第三方登录（Google 等）
- **Cookie 存储**: Token 存储在 HttpOnly Cookie 中
- **7 天过期**: Token 有效期 7 天，自动续期

## 考虑的方案

### 方案 1: Session-Based 认证

**优点:**
- 实现简单，成熟稳定
- 服务器端控制强
- 易于撤销会话
- 安全性高

**缺点:**
- 需要服务器端存储会话
- 不利于水平扩展
- 跨域支持复杂
- 移动端支持不友好
- 需要 Redis 等存储

### 方案 2: JWT Token (选中)

**优点:**
- 无状态，天然支持水平扩展
- 跨域友好
- 移动端支持好
- 包含用户信息，减少数据库查询
- 标准化，生态系统丰富

**缺点:**
- Token 无法主动撤销
- Token 体积较大
- 需要妥善保管密钥
- 过期时间需要权衡

### 方案 3: OAuth 2.0 Only

**优点:**
- 标准化协议
- 支持第三方登录
- 安全性高

**缺点:**
- 实现复杂
- 依赖第三方服务
- 不适合内部用户
- 需要额外配置

### 方案 4: API Key

**优点:**
- 实现简单
- 适合 API 调用

**缺点:**
- 安全性较低
- 不适合用户认证
- 缺少过期机制
- 难以管理

## 后果

### 正面影响

1. **无状态架构**
   - 支持水平扩展
   - 无需服务器端会话存储
   - 降低服务器负担
   - 易于负载均衡

2. **开发友好**
   - 前后端完全分离
   - 跨域支持简单
   - 移动端集成容易
   - 标准化实现

3. **用户体验好**
   - 支持"记住我"功能
   - 7 天免登录
   - 支持第三方快速登录
   - 多端同步

4. **安全性**
   - HttpOnly Cookie 防止 XSS
   - HTTPS 传输加密
   - Token 签名防篡改
   - 过期机制

### 负面影响

1. **Token 撤销困难**
   - 无法主动使 Token 失效
   - 用户登出后 Token 仍然有效
   - 需要黑名单机制

2. **Token 体积**
   - 包含用户信息，体积较大
   - 每次请求都需要传输
   - 增加网络开销

3. **密钥管理**
   - 需要妥善保管 JWT 密钥
   - 密钥泄露风险高
   - 密钥轮换复杂

4. **时间同步**
   - 依赖服务器时间
   - 时间不同步可能导致问题

### 风险

1. **安全风险**
   - Token 被窃取
   - XSS 攻击
   - CSRF 攻击
   - 中间人攻击

2. **性能风险**
   - Token 验证开销
   - 密钥操作性能
   - 大量并发验证

3. **可用性风险**
   - Token 过期用户体验
   - 第三方服务不可用
   - 密钥丢失

### 缓解措施

1. **安全加固**
   - 使用 HttpOnly Cookie 存储 Token
   - 强制 HTTPS
   - 实施 CORS 策略
   - 添加 CSRF Token
   - 实施 Rate Limiting

2. **Token 管理**
   - 实现 Token 刷新机制
   - 维护 Token 黑名单（Redis）
   - 设置合理的过期时间
   - 记录 Token 使用日志

3. **密钥管理**
   - 使用环境变量存储密钥
   - 定期轮换密钥
   - 使用强随机密钥
   - 备份密钥

4. **监控告警**
   - 监控异常登录
   - 检测暴力破解
   - 记录认证日志
   - 异常行为告警

## 技术实现

### JWT Token 结构

```json
{
  "header": {
    "alg": "HS256",
    "typ": "JWT"
  },
  "payload": {
    "sub": "user_id",
    "username": "john_doe",
    "role": "user",
    "exp": 1234567890,
    "iat": 1234567890
  },
  "signature": "..."
}
```

### Token 生成

```python
import jwt
from datetime import datetime, timedelta

def create_access_token(user_id: int, username: str) -> str:
    payload = {
        "sub": str(user_id),
        "username": username,
        "exp": datetime.utcnow() + timedelta(days=7),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
```

### Token 验证

```python
def verify_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")
```

### 认证中间件

```python
async def get_current_user(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(401, "Not authenticated")
    
    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)
    return payload
```

### OAuth 2.0 集成

```python
from authlib.integrations.starlette_client import OAuth

oauth = OAuth()
oauth.register(
    name='google',
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

@app.get('/auth/google')
async def google_login(request: Request):
    redirect_uri = request.url_for('google_callback')
    return await oauth.google.authorize_redirect(request, redirect_uri)
```

## 安全最佳实践

1. **Token 存储**
   - 前端: HttpOnly Cookie
   - 移动端: Secure Storage
   - 避免: LocalStorage (易受 XSS 攻击)

2. **传输安全**
   - 强制 HTTPS
   - 使用 TLS 1.2+
   - 启用 HSTS

3. **密码安全**
   - 使用 bcrypt 哈希
   - 加盐存储
   - 强密码策略
   - 防暴力破解

4. **访问控制**
   - 基于角色的访问控制 (RBAC)
   - 最小权限原则
   - 定期审计

## 相关决策

- ADR-002: 后端框架选择 (FastAPI 支持 JWT)
- ADR-005: 前端状态管理 (存储用户信息)
- ADR-006: API 设计模式

## 参考资料

- [JWT 官方网站](https://jwt.io/)
- [OAuth 2.0 规范](https://oauth.net/2/)
- [OWASP 认证备忘单](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
- [FastAPI 安全指南](https://fastapi.tiangolo.com/tutorial/security/)
