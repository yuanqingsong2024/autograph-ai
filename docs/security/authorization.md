# 授权机制文档

## 概述

Autograph.ai 采用基于角色的访问控制（RBAC）授权机制，通过路由守卫、API 权限验证和细粒度权限控制，确保用户只能访问其被授权的资源和功能。本文档详细描述了系统的授权架构、权限模型和实施策略。

## 1. 权限模型

### 1.1 角色定义

系统定义了以下角色：

| 角色 | 标识 | 描述 | 权限范围 |
|------|------|------|----------|
| 超级管理员 | `super_admin` | 系统最高权限 | 所有权限 |
| 管理员 | `admin` | 系统管理员 | 管理权限 + 用户权限 |
| 普通用户 | `user` | 标准用户 | 基础功能权限 |
| 访客 | `guest` | 未登录用户 | 仅公开资源 |

### 1.2 权限列表

系统定义了以下权限：

| 权限 | 标识 | 描述 | 适用角色 |
|------|------|------|----------|
| 读取 | `read` | 查看数据和内容 | user, admin, super_admin |
| 写入 | `write` | 创建和修改数据 | user, admin, super_admin |
| 删除 | `delete` | 删除数据 | user, admin, super_admin |
| 管理 | `admin` | 系统管理功能 | admin, super_admin |
| 配置 | `config` | 系统配置管理 | admin, super_admin |
| 用户管理 | `user_manage` | 管理其他用户 | admin, super_admin |

### 1.3 角色权限映射

```python
# 角色权限映射表
ROLE_PERMISSIONS = {
    'super_admin': ['read', 'write', 'delete', 'admin', 'config', 'user_manage'],
    'admin': ['read', 'write', 'delete', 'admin', 'config'],
    'user': ['read', 'write', 'delete'],
    'guest': ['read']  # 仅限公开资源
}
```

**权限继承**
- `super_admin` 拥有所有权限
- `admin` 拥有除用户管理外的所有权限
- `user` 拥有基础的读写删除权限
- `guest` 仅能访问公开资源

## 2. 后端授权机制

### 2.1 认证中间件

```python
# backend/middleware/auth_middleware.py
class AuthMiddleware:
    """认证中间件类"""
    
    @staticmethod
    async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security), 
        db: AsyncSession = Depends(get_async_db)
    ):
        """获取当前用户信息（必须登录）"""
        if not credentials:
            raise HTTPException(status_code=401, detail="请先登录")
            
        token = credentials.credentials
        try:
            # 解码Token
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id: str = payload.get("sub")
            
            if user_id is None:
                raise HTTPException(status_code=401, detail="请先登录")
            
            # 从数据库获取用户信息
            result = await db.execute(
                text("SELECT * FROM users WHERE id = :user_id"), 
                {"user_id": int(user_id)}
            )
            user = result.fetchone()
            
            if user is None:
                raise HTTPException(status_code=401, detail="请先登录")
                
            # 返回用户信息和权限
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

**中间件功能**
- 验证 JWT Token 有效性
- 从数据库获取用户信息
- 提取用户角色和权限
- 统一处理认证失败

### 2.2 API 权限验证

**基础权限验证**
```python
from fastapi import Depends
from backend.middleware.auth_middleware import get_current_user

@router.get("/protected-resource")
async def get_protected_resource(
    current_user: dict = Depends(get_current_user)
):
    """受保护的资源，需要登录"""
    return {
        "message": "访问成功",
        "user": current_user["username"]
    }
```

**角色权限验证**
```python
def require_role(required_role: str):
    """角色权限装饰器"""
    async def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] != required_role and current_user["role"] != "super_admin":
            raise HTTPException(
                status_code=403, 
                detail="权限不足，需要 {} 角色".format(required_role)
            )
        return current_user
    return role_checker

@router.post("/admin/users")
async def create_user(
    user_data: dict,
    current_user: dict = Depends(require_role("admin"))
):
    """创建用户，需要管理员权限"""
    return {"message": "用户创建成功"}
```

**细粒度权限验证**
```python
def require_permission(required_permission: str):
    """权限检查装饰器"""
    async def permission_checker(current_user: dict = Depends(get_current_user)):
        if required_permission not in current_user["permissions"]:
            raise HTTPException(
                status_code=403, 
                detail=f"权限不足，需要 {required_permission} 权限"
            )
        return current_user
    return permission_checker

@router.delete("/content/{content_id}")
async def delete_content(
    content_id: int,
    current_user: dict = Depends(require_permission("delete"))
):
    """删除内容，需要删除权限"""
    return {"message": "内容删除成功"}
```

### 2.3 资源所有权验证

```python
async def verify_resource_ownership(
    resource_id: int,
    resource_type: str,
    current_user: dict,
    db: AsyncSession
):
    """验证用户是否拥有资源"""
    # 管理员可以访问所有资源
    if current_user["role"] in ["admin", "super_admin"]:
        return True
    
    # 查询资源所有者
    query = f"SELECT user_id FROM {resource_type} WHERE id = :resource_id"
    result = await db.execute(
        text(query), 
        {"resource_id": resource_id}
    )
    resource = result.fetchone()
    
    if not resource:
        raise HTTPException(status_code=404, detail="资源不存在")
    
    if resource.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="无权访问此资源")
    
    return True

@router.get("/content/{content_id}")
async def get_content(
    content_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """获取内容，验证所有权"""
    await verify_resource_ownership(
        content_id, 
        "generated_contents", 
        current_user, 
        db
    )
    
    # 返回内容
    return {"message": "内容获取成功"}
```

### 2.4 可选认证

```python
@staticmethod
async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials = Depends(security), 
    db: AsyncSession = Depends(get_async_db)
) -> Optional[dict]:
    """可选的用户认证，未登录返回None"""
    try:
        return await AuthMiddleware.get_current_user(credentials, db)
    except HTTPException:
        return None

@router.get("/public-content")
async def get_public_content(
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """公开内容，可选登录"""
    if current_user:
        # 已登录用户，返回个性化内容
        return {"message": f"欢迎回来，{current_user['username']}"}
    else:
        # 未登录用户，返回公开内容
        return {"message": "欢迎访问"}
```

## 3. 前端授权机制

### 3.1 路由守卫

```javascript
// frontend/src/router/index.js
router.beforeEach(async (to, from, next) => {
  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - Autograph.ai`
  }
  
  // 检查是否需要认证
  if (to.meta.requiresAuth !== false) {
    const userStore = useUserStore()
    
    // 同步检查登录状态
    const syncLoginStatus = userStore.checkUserStatusSync()
    
    if (!syncLoginStatus) {
      // 异步恢复用户状态
      try {
        await userStore.initializeUser()
        
        if (userStore.token) {
          // 检查角色权限
          if (to.meta.roles && !to.meta.roles.includes(userStore.userInfo.role)) {
            ElMessage.error('权限不足')
            next({ path: '/dashboard' })
            return
          }
          
          // 检查细粒度权限
          if (to.meta.permissions) {
            const hasPermission = to.meta.permissions.every(
              permission => userStore.userInfo.permissions.includes(permission)
            )
            
            if (!hasPermission) {
              ElMessage.error('权限不足')
              next({ path: '/dashboard' })
              return
            }
          }
          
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
      // 已登录，检查权限
      if (to.meta.roles && !to.meta.roles.includes(userStore.userInfo.role)) {
        ElMessage.error('权限不足')
        next({ path: '/dashboard' })
        return
      }
      
      next()
    }
  } else {
    // 不需要认证，直接访问
    next()
  }
})
```

### 3.2 路由权限配置

```javascript
const routes = [
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    meta: {
      title: '仪表盘',
      requiresAuth: true,  // 需要登录
      roles: ['user', 'admin', 'super_admin'],  // 允许的角色
      permissions: ['read']  // 需要的权限
    }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: Settings,
    meta: {
      title: '系统设置',
      requiresAuth: true,
      roles: ['admin', 'super_admin'],  // 仅管理员
      permissions: ['admin', 'config']  // 需要管理和配置权限
    }
  },
  {
    path: '/admin/users',
    name: 'UserManagement',
    component: UserManagement,
    meta: {
      title: '用户管理',
      requiresAuth: true,
      roles: ['super_admin'],  // 仅超级管理员
      permissions: ['user_manage']
    }
  }
]
```

### 3.3 组件级权限控制

**权限指令**
```javascript
// frontend/src/directives/permission.js
export default {
  mounted(el, binding) {
    const { value } = binding
    const userStore = useUserStore()
    
    if (value && value.length > 0) {
      const hasPermission = value.some(permission => 
        userStore.userInfo.permissions.includes(permission)
      )
      
      if (!hasPermission) {
        el.parentNode && el.parentNode.removeChild(el)
      }
    }
  }
}
```

**使用示例**
```vue
<template>
  <div>
    <!-- 仅有删除权限的用户可见 -->
    <el-button 
      v-permission="['delete']"
      type="danger"
      @click="handleDelete"
    >
      删除
    </el-button>
    
    <!-- 仅管理员可见 -->
    <el-button 
      v-permission="['admin']"
      type="primary"
      @click="handleManage"
    >
      管理
    </el-button>
  </div>
</template>
```

### 3.4 权限检查方法

```javascript
// frontend/src/stores/user.js
export const useUserStore = defineStore('user', () => {
  // 计算属性
  const isAdmin = computed(() => 
    userInfo.value.role === 'admin' || userInfo.value.role === 'super_admin'
  )
  
  const isSuperAdmin = computed(() => 
    userInfo.value.role === 'super_admin'
  )
  
  const hasPermission = computed(() => (permission) => {
    return userInfo.value.permissions.includes(permission)
  })
  
  const hasAnyPermission = computed(() => (permissions) => {
    return permissions.some(permission => 
      userInfo.value.permissions.includes(permission)
    )
  })
  
  const hasAllPermissions = computed(() => (permissions) => {
    return permissions.every(permission => 
      userInfo.value.permissions.includes(permission)
    )
  })
  
  const hasRole = computed(() => (role) => {
    return userInfo.value.role === role
  })
  
  return {
    isAdmin,
    isSuperAdmin,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    hasRole
  }
})
```

**使用示例**
```vue
<script setup>
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

// 检查单个权限
if (userStore.hasPermission('delete')) {
  console.log('用户有删除权限')
}

// 检查多个权限（任一）
if (userStore.hasAnyPermission(['admin', 'config'])) {
  console.log('用户有管理或配置权限')
}

// 检查多个权限（全部）
if (userStore.hasAllPermissions(['read', 'write'])) {
  console.log('用户有读写权限')
}

// 检查角色
if (userStore.isAdmin) {
  console.log('用户是管理员')
}
</script>
```

## 4. RBAC 实施策略

### 4.1 数据库设计

**用户表**
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'user',  -- 用户角色
    is_admin VARCHAR(10) DEFAULT 'false',  -- 是否管理员
    is_active VARCHAR(10) DEFAULT 'true',  -- 账号状态
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**角色权限表（未来扩展）**
```sql
-- 角色表
CREATE TABLE roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 权限表
CREATE TABLE permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    resource VARCHAR(50),  -- 资源类型
    action VARCHAR(50),    -- 操作类型
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 角色权限关联表
CREATE TABLE role_permissions (
    role_id INTEGER NOT NULL,
    permission_id INTEGER NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    FOREIGN KEY (role_id) REFERENCES roles(id),
    FOREIGN KEY (permission_id) REFERENCES permissions(id)
);

-- 用户角色关联表
CREATE TABLE user_roles (
    user_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (role_id) REFERENCES roles(id)
);
```

### 4.2 权限检查流程

```mermaid
flowchart TD
    A[用户请求] --> B{需要认证?}
    B -->|否| C[允许访问]
    B -->|是| D{Token有效?}
    D -->|否| E[返回401]
    D -->|是| F{需要角色?}
    F -->|否| G{需要权限?}
    F -->|是| H{角色匹配?}
    H -->|否| I[返回403]
    H -->|是| G
    G -->|否| J{资源所有权?}
    G -->|是| K{权限匹配?}
    K -->|否| I
    K -->|是| J
    J -->|需要| L{是所有者?}
    J -->|不需要| C
    L -->|否| I
    L -->|是| C
```

### 4.3 权限缓存策略

**后端权限缓存**
```python
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_user_permissions(user_id: int) -> List[str]:
    """获取用户权限（带缓存）"""
    # 从数据库查询用户权限
    query = """
        SELECT DISTINCT p.name 
        FROM permissions p
        JOIN role_permissions rp ON p.id = rp.permission_id
        JOIN user_roles ur ON rp.role_id = ur.role_id
        WHERE ur.user_id = ?
    """
    result = db_manager.execute_query(query, [user_id])
    return [row["name"] for row in result]

def clear_user_permissions_cache(user_id: int):
    """清除用户权限缓存"""
    get_user_permissions.cache_clear()
```

**前端权限缓存**
```javascript
// 用户信息和权限存储在 Pinia Store 中
// 登录时加载，登出时清除
// 避免每次都从后端获取
```

## 5. 安全最佳实践

### 5.1 最小权限原则

✅ **推荐做法**
- 默认授予最小权限
- 按需授予额外权限
- 定期审查用户权限
- 及时回收不需要的权限

❌ **避免做法**
- 不要给所有用户管理员权限
- 不要使用单一的"超级用户"账号
- 不要忽略权限审计

### 5.2 权限验证

✅ **推荐做法**
- 后端必须验证所有权限
- 前端权限检查仅用于 UI 优化
- 验证资源所有权
- 记录权限检查失败

❌ **避免做法**
- 不要仅在前端验证权限
- 不要信任客户端传递的权限信息
- 不要跳过资源所有权验证

### 5.3 角色管理

✅ **推荐做法**
- 使用预定义角色
- 角色权限清晰明确
- 支持角色继承
- 记录角色变更

❌ **避免做法**
- 不要创建过多角色
- 不要角色权限重叠
- 不要随意修改角色权限

### 5.4 审计日志

```python
async def log_permission_check(
    user_id: int,
    resource: str,
    action: str,
    result: bool
):
    """记录权限检查"""
    log_entry = {
        "user_id": user_id,
        "resource": resource,
        "action": action,
        "result": "允许" if result else "拒绝",
        "timestamp": datetime.now().isoformat()
    }
    
    # 保存到日志表
    query = """
        INSERT INTO permission_logs 
        (user_id, resource, action, result, created_at)
        VALUES (?, ?, ?, ?, ?)
    """
    db_manager.execute_update(query, [
        user_id, resource, action, 
        "allowed" if result else "denied",
        datetime.now()
    ])
```

## 6. 故障排查

### 6.1 常见问题

**问题：403 权限不足**
- 检查用户角色是否正确
- 验证用户权限列表
- 确认资源所有权
- 查看权限检查日志

**问题：前端显示但后端拒绝**
- 前端权限检查仅用于 UI
- 后端必须独立验证权限
- 检查前后端权限配置一致性

**问题：管理员无法访问**
- 验证管理员角色配置
- 检查权限映射表
- 确认 Token 中的角色信息

### 6.2 调试技巧

**后端调试**
```python
# 打印用户权限
logger.debug(f"User {user_id} permissions: {user['permissions']}")

# 打印权限检查结果
logger.debug(f"Permission check: {required_permission} in {user['permissions']}")
```

**前端调试**
```javascript
// 打印用户信息
console.log('User Info:', userStore.userInfo)
console.log('User Role:', userStore.userInfo.role)
console.log('User Permissions:', userStore.userInfo.permissions)

// 测试权限检查
console.log('Has delete permission:', userStore.hasPermission('delete'))
console.log('Is admin:', userStore.isAdmin)
```

## 7. 总结

Autograph.ai 的授权机制具有以下特点：

**安全性**
- 基于 RBAC 的权限模型
- 后端强制权限验证
- 资源所有权验证
- 完整的审计日志

**灵活性**
- 支持角色和权限两级控制
- 可扩展的权限系统
- 细粒度权限控制
- 动态权限配置

**易用性**
- 前端路由守卫自动检查
- 组件级权限指令
- 便捷的权限检查方法
- 友好的错误提示

通过遵循本文档的最佳实践，可以确保系统的授权安全性和灵活性。
