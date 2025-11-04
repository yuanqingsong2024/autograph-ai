# 认证机制文档

## 概述

Autograph.ai 采用基于 JWT (JSON Web Token) 的认证机制，支持传统用户名密码登录和 OAuth 2.0 第三方登录。本文档详细描述了系统的认证流程、Token 管理、会话管理和安全措施。

## 1. JWT Token 认证

### 1.1 JWT 基础配置

**配置参数**
```python
# backend/routers/auth_minimal.py
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 24 * 60  # 24小时
```

**安全建议**
- 生产环境必须使用强随机密钥（至少 32 字节）
- 密钥应存储在环境变量中，不要硬编码
- 定期轮换密钥以提高安全性
- 使用 HS256 算法进行签名

### 1.2 Token 结构

JWT Token 包含以下信息：

```json
{
  "sub": "123",           // 用户ID（Subject）
  "username": "john_doe", // 用户名
  "email": "john@example.com", // 邮箱
  "role": "user",         // 角色（user/admin）
  "exp": 1234567890,      // 过期时间（Unix时间戳）
  "iat": 1234567890       // 签发时间（Unix时间戳）
}
```

**字段说明**
- `sub`: 用户唯一标识符，用于识别用户身份
- `username`: 用户名，便于日志记录和调试
- `email`: 用户邮箱，用于通知和验证
- `role`: 用户角色，用于权限控制
- `exp`: Token 过期时间，默认 24 小时
- `iat`: Token 签发时间，用于审计

### 1.3 Token 生成流程

```python
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建JWT访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
```

**生成步骤**
1. 复制用户数据（用户ID、用户名、角色等）
2. 计算过期时间（当前时间 + 有效期）
3. 添加过期时间到 payload
4. 使用密钥和算法签名生成 Token
5. 返回编码后的 JWT 字符串

### 1.4 Token 验证流程

```python
@staticmethod
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), 
                          db: AsyncSession = Depends(get_async_db)):
    """获取当前用户信息（必须登录）"""
    if not credentials:
        raise HTTPException(status_code=401, detail="请先登录")
        
    token = credentials.credentials
    try:
        # 解码并验证Token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        username: str = payload.get("username")
        
        if user_id is None:
            raise HTTPException(status_code=401, detail="请先登录")
        
        # 从数据库验证用户存在性
        result = await db.execute(
            text("SELECT * FROM users WHERE id = :user_id"), 
            {"user_id": int(user_id)}
        )
        user = result.fetchone()
        
        if user is None:
            raise HTTPException(status_code=401, detail="请先登录")
            
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": "admin" if user.is_admin == "true" else "user",
            "permissions": ["read", "write", "admin"] if user.is_admin == "true" else ["read", "write"]
        }
    except JWTError:
        raise HTTPException(status_code=401, detail="请先登录")
```

**验证步骤**
1. 从 Authorization Header 提取 Token
2. 使用密钥和算法解码 Token
3. 验证 Token 签名和过期时间
4. 提取用户 ID
5. 从数据库查询用户信息
6. 验证用户存在且状态正常
7. 返回用户信息

**安全措施**
- 使用参数化查询防止 SQL 注入
- Token 解码失败统一返回 401 错误
- 不暴露具体的错误原因（如 Token 过期、签名无效等）
- 每次请求都验证用户在数据库中的存在性

## 2. 用户登录流程

### 2.1 登录接口

```python
@router.post("/login")
async def login(user_login: UserLogin):
    """用户登录"""
    try:
        # 1. 查找用户（支持用户名或邮箱登录）
        user_query = """
            SELECT id, username, email, password_hash, is_admin, last_login 
            FROM users 
            WHERE username = ? OR email = ?
        """
        user_result = db_manager.execute_query(
            user_query, 
            [user_login.username, user_login.username]
        )
        
        # 2. 验证用户存在
        if not user_result:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        user = user_result[0]
        
        # 3. 验证密码
        if not verify_password(user_login.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        # 4. 更新最后登录时间
        update_query = "UPDATE users SET last_login = datetime('now') WHERE id = ?"
        db_manager.execute_update(update_query, [user["id"]])
        
        # 5. 创建JWT令牌
        token_data = {
            "sub": str(user["id"]),
            "username": user["username"],
            "email": user["email"],
            "role": "admin" if user["is_admin"] == "true" else "user"
        }
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data=token_data, 
            expires_delta=access_token_expires
        )
        
        # 6. 返回Token和用户信息
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "role": "admin" if user["is_admin"] == "true" else "user",
                "permissions": ["read", "write", "admin"] if user["is_admin"] == "true" else ["read", "write"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"登录失败: {str(e)}")
```

### 2.2 登录流程图

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 前端
    participant A as 后端API
    participant D as 数据库
    
    U->>F: 输入用户名密码
    F->>A: POST /api/auth/login
    A->>D: 查询用户信息
    D-->>A: 返回用户数据
    A->>A: 验证密码（bcrypt）
    alt 密码正确
        A->>D: 更新最后登录时间
        A->>A: 生成JWT Token
        A-->>F: 返回Token和用户信息
        F->>F: 保存Token到Cookie
        F->>F: 保存用户信息到Store
        F->>U: 跳转到首页
    else 密码错误
        A-->>F: 返回401错误
        F->>U: 显示错误提示
    end
```

### 2.3 密码安全

**密码哈希**
```python
def hash_password(password: str) -> str:
    """bcrypt密码哈希"""
    return bcrypt.hashpw(
        password.encode('utf-8'), 
        bcrypt.gensalt()
    ).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    try:
        return bcrypt.checkpw(
            password.encode('utf-8'), 
            hashed.encode('utf-8')
        )
    except:
        # 向后兼容旧的SHA256哈希
        return hashlib.sha256(password.encode()).hexdigest() == hashed
```

**安全特性**
- 使用 bcrypt 算法进行密码哈希
- 自动生成随机盐值（salt）
- 计算成本可配置，防止暴力破解
- 向后兼容旧的 SHA256 哈希（逐步迁移）
- 密码永不明文存储或传输

## 3. 前端认证管理

### 3.1 Token 存储

```javascript
// frontend/src/stores/user.js
const setToken = (newToken) => {
  token.value = newToken
  if (newToken) {
    // 存储到Cookie，7天过期
    Cookies.set('token', newToken, { expires: 7 })
  } else {
    Cookies.remove('token')
  }
}
```

**存储策略**
- Token 存储在 Cookie 中（HttpOnly 可选）
- 有效期 7 天，自动过期
- 用户信息存储在 Pinia Store（内存）
- 用户信息备份到 localStorage（按用户ID隔离）

### 3.2 路由守卫

```javascript
// frontend/src/router/index.js
router.beforeEach(async (to, from, next) => {
  // 检查是否需要认证
  if (to.meta.requiresAuth !== false) {
    const userStore = useUserStore()
    
    // 同步检查Token
    const syncLoginStatus = userStore.checkUserStatusSync()
    
    if (!syncLoginStatus) {
      // 异步恢复用户状态
      try {
        await userStore.initializeUser()
        
        if (userStore.token) {
          // 用户已登录，允许访问
          next()
        } else {
          // 未登录，重定向到登录页
          next({
            path: '/login',
            query: { redirect: to.fullPath }
          })
        }
      } catch (error) {
        next({ path: '/login', query: { redirect: to.fullPath } })
      }
    } else {
      // 已登录，允许访问
      next()
    }
  } else {
    // 不需要认证，直接访问
    next()
  }
})
```

**守卫逻辑**
1. 检查路由是否需要认证（`requiresAuth`）
2. 同步检查本地 Token 是否存在
3. 如果 Token 不存在，尝试异步恢复状态
4. 验证 Token 有效性（调用后端 API）
5. Token 有效则允许访问，否则重定向到登录页
6. 保存原始目标路径，登录后自动跳转

### 3.3 请求拦截器

```javascript
// frontend/src/api/index.js
service.interceptors.request.use(
  config => {
    const userStore = useUserStore()
    
    // 添加Token到请求头
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    
    // 更新用户最后活跃时间
    userStore.updateLastActiveTime()
    
    return config
  },
  error => {
    return Promise.reject(error)
  }
)
```

**拦截器功能**
- 自动添加 Authorization Header
- 使用 Bearer Token 格式
- 更新用户活跃时间
- 统一处理请求错误

### 3.4 响应拦截器

```javascript
service.interceptors.response.use(
  response => {
    // 请求成功，返回数据
    return response.data
  },
  error => {
    if (error.response) {
      const { status } = error.response
      
      if (status === 401) {
        // Token过期或无效
        if (!isLoggingOut && !authErrorShown) {
          authErrorShown = true
          isLoggingOut = true
          
          ElMessage.error('登录已过期，请重新登录')
          
          // 执行登出
          userStore.logout().finally(() => {
            router.push('/login')
            setTimeout(() => {
              isLoggingOut = false
              authErrorShown = false
            }, 1000)
          })
        }
      }
    }
    
    return Promise.reject(error)
  }
)
```

**错误处理**
- 捕获 401 认证失败错误
- 防止重复显示错误提示
- 自动执行登出操作
- 清除本地认证状态
- 重定向到登录页

## 4. OAuth 2.0 第三方登录

### 4.1 支持的OAuth提供商

当前支持：
- Google OAuth 2.0

未来计划支持：
- GitHub OAuth
- 微信登录
- 微博登录

### 4.2 OAuth 登录流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 前端
    participant A as 后端
    participant O as OAuth提供商
    participant D as 数据库
    
    U->>F: 点击OAuth登录按钮
    F->>O: 重定向到OAuth授权页面
    U->>O: 授权应用访问
    O->>F: 重定向回调（带授权码）
    F->>A: 发送授权码
    A->>O: 交换访问令牌
    O-->>A: 返回访问令牌
    A->>O: 获取用户信息
    O-->>A: 返回用户信息
    A->>D: 创建或更新用户
    A->>A: 生成JWT Token
    A-->>F: 返回Token和用户信息
    F->>F: 保存Token
    F->>U: 登录成功，跳转首页
```

### 4.3 OAuth 配置

```javascript
// frontend/src/layout/components/OAuthLogin.vue
const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID
const redirectUri = `${window.location.origin}/auth/success`

const handleGoogleLogin = () => {
  const authUrl = `https://accounts.google.com/o/oauth2/v2/auth?` +
    `client_id=${googleClientId}&` +
    `redirect_uri=${redirectUri}&` +
    `response_type=code&` +
    `scope=openid email profile&` +
    `access_type=offline`
  
  window.location.href = authUrl
}
```

**配置参数**
- `client_id`: OAuth 应用客户端ID
- `redirect_uri`: 授权回调地址
- `response_type`: 授权类型（code）
- `scope`: 请求的权限范围
- `access_type`: 访问类型（offline 可获取刷新令牌）

## 5. 会话管理

### 5.1 会话状态

```javascript
// frontend/src/stores/user.js
const userInfo = ref({
  id: null,
  username: '',
  email: '',
  avatar: '',
  role: 'user',
  permissions: []
})

const loginTime = ref('')
const lastActiveTime = ref(Date.now())
```

**状态字段**
- `userInfo`: 用户基本信息
- `loginTime`: 登录时间
- `lastActiveTime`: 最后活跃时间

### 5.2 会话保持

**活跃时间更新**
```javascript
const updateLastActiveTime = () => {
  lastActiveTime.value = Date.now()
}

// 每次API请求时更新
service.interceptors.request.use(config => {
  userStore.updateLastActiveTime()
  return config
})
```

**会话恢复**
```javascript
const initializeUser = async () => {
  if (token.value) {
    // 验证Token有效性
    const result = await checkUserStatus()
    return result
  }
  return { success: false, message: '没有token' }
}
```

### 5.3 自动登出

**Token过期处理**
- Token 过期时间：24 小时
- Cookie 过期时间：7 天
- Token 过期后自动登出
- 保存原始访问路径，登录后恢复

**手动登出**
```javascript
const logout = async () => {
  try {
    // 清除用户数据
    if (userInfo.value?.id) {
      clearUserData()
    }
    
    // 清除Token
    setToken('')
    setUserInfo({
      id: null,
      username: '',
      email: '',
      avatar: '',
      role: 'user',
      permissions: []
    })
    
    Cookies.remove('loginTime')
    ElMessage.success('已退出登录')
    return { success: true }
  } catch (error) {
    console.error('登出失败:', error)
    return { success: false, error: error.message }
  }
}
```

## 6. 安全最佳实践

### 6.1 Token 安全

✅ **推荐做法**
- 使用强随机密钥（至少 32 字节）
- 密钥存储在环境变量中
- 设置合理的过期时间（24小时）
- 使用 HTTPS 传输 Token
- Token 仅在 Authorization Header 中传递

❌ **避免做法**
- 不要在 URL 参数中传递 Token
- 不要在日志中记录 Token
- 不要使用弱密钥或默认密钥
- 不要设置过长的过期时间

### 6.2 密码安全

✅ **推荐做法**
- 使用 bcrypt 进行密码哈希
- 强制密码复杂度要求
- 限制登录失败次数
- 记录登录尝试日志

❌ **避免做法**
- 不要明文存储密码
- 不要使用简单哈希（如 MD5、SHA1）
- 不要在错误消息中暴露用户存在性
- 不要允许弱密码

### 6.3 会话安全

✅ **推荐做法**
- 设置合理的会话超时
- 更新用户活跃时间
- 支持多设备登录管理
- 提供手动登出功能

❌ **避免做法**
- 不要无限期保持会话
- 不要在多个标签页共享敏感状态
- 不要忽略会话固定攻击

### 6.4 前端安全

✅ **推荐做法**
- 使用 HttpOnly Cookie 存储敏感信息
- 实施 CSRF 保护
- 验证所有用户输入
- 使用内容安全策略（CSP）

❌ **避免做法**
- 不要在 localStorage 存储敏感信息
- 不要信任客户端数据
- 不要在前端进行权限判断（仅作为 UI 优化）

## 7. 故障排查

### 7.1 常见问题

**问题：Token 验证失败**
- 检查 Token 是否过期
- 验证密钥配置是否正确
- 确认 Token 格式是否正确（Bearer Token）
- 检查数据库用户是否存在

**问题：登录后立即退出**
- 检查 Token 存储是否成功
- 验证路由守卫逻辑
- 确认用户信息是否正确保存
- 检查浏览器 Cookie 设置

**问题：OAuth 登录失败**
- 验证 OAuth 配置参数
- 检查回调地址是否正确
- 确认 OAuth 应用状态
- 查看浏览器控制台错误

### 7.2 调试技巧

**启用详细日志**
```javascript
// 前端调试
console.log('Token:', userStore.token)
console.log('User Info:', userStore.userInfo)
console.log('Login Status:', userStore.isLoggedIn)
```

```python
# 后端调试
import logging
logging.basicConfig(level=logging.DEBUG)
logger.info(f"User login attempt: {username}")
logger.debug(f"Token payload: {payload}")
```

**测试 Token**
```bash
# 使用 curl 测试
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8888/api/auth/verify-token
```

## 8. 总结

Autograph.ai 的认证机制具有以下特点：

**安全性**
- JWT Token 认证，无状态设计
- bcrypt 密码哈希，防止暴力破解
- Token 过期机制，限制会话时间
- 统一错误处理，不暴露敏感信息

**易用性**
- 支持用户名和邮箱登录
- OAuth 第三方登录
- 自动会话恢复
- 友好的错误提示

**可扩展性**
- 支持多种 OAuth 提供商
- 灵活的权限系统
- 可配置的过期时间
- 易于集成新的认证方式

通过遵循本文档的最佳实践，可以确保系统的认证安全性和用户体验。
