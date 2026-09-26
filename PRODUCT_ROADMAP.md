# Autograph.ai 产品发展路线图

> **版本**: v1.0  
> **更新日期**: 2026-09-11  
> **项目**: Autograph.ai - AI 内容创作 + SEO/GEO 优化 SaaS 平台  
> **当前位置**: SDK 已解耦，后端 368+ 测试通过，前端 Vue 3 + TypeScript 完成，Vercel + Railway 部署中

---

## 📋 目录

1. [现状分析](#现状分析)
2. [阶段一：质量筑基](#阶段一质量筑基1-2个月)
3. [阶段二：商业化冲刺](#阶段二商业化冲刺2-3个月)
4. [阶段三：差异化竞争](#阶段三差异化竞争3-4个月)
5. [阶段四：平台化生态](#阶段四平台化生态4-6个月)
6. [技术架构演进](#技术架构演进)
7. [风险评估与缓解](#风险评估与缓解)
8. [成功标准](#成功标准)

---

## 现状分析

### 当前能力
- ✅ SDK 已解耦（autograph-content-sdk，118 测试通过）
- ✅ 后端 368+ 单元测试通过
- ✅ 前端 Vue 3 + TypeScript + Pinia 完整
- ✅ 部署在 Vercel（前端）+ Railway（后端）
- ✅ GEO Citability Score / Answer Block / Quick-Win 等核心功能
- ✅ AI 内容生成（Claude/文心/智谱/OpenAI）
- ✅ 多平台发布（公众号/微博/知乎/小红书）

### 缺口识别
- ⚠️ 前端 E2E 测试严重不足（仅 5 个测试）
- ⚠️ 集成测试缺失
- ⚠️ 无生产监控（Sentry）
- ⚠️ 单一用户模式，无法商业化
- ⚠️ 无支付系统
- ⚠️ 无定时任务自动化
- ⚠️ 无实时数据流

---

## 阶段一：质量筑基（1-2个月）

### 核心目标
建立生产就绪的质量基础设施，包括全面测试、监控和错误处理。

### 任务依赖图
```
T1.1 E2E 测试管道集成 ──┬── T1.3 Sentry 监控集成
T1.2 后端集成测试 ─────┘         │
                                  ↓
                           T1.4 错误处理标准化
```

### T1.1：E2E 测试管道集成

**现状分析**：
- Playwright 已安装（`@playwright/test ^1.58.2`）
- 存在 4 个测试文件：`auth.spec.ts`, `geo-promotion.spec.ts`, `hot-topics-generation.spec.ts`, `seo-geo-publishing.spec.ts`
- 缺失：npm script 入口、CI job 集成、浏览器缓存

**实施方案**：

1. **package.json 添加测试脚本**：
```json
{
  "scripts": {
    "test:e2e": "playwright test",
    "test:e2e:ui": "playwright test --ui",
    "test:e2e:headed": "playwright test --headed"
  }
}
```

2. **GitHub Actions CI 配置**（`.github/workflows/ci.yml`）：
```yaml
e2e:
  name: Frontend · Playwright E2E
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    
    - uses: actions/setup-node@v4
      with:
        node-version: "22.12.0"
        cache: "npm"
        cache-dependency-path: frontend/package-lock.json
    
    - run: npm ci
      working-directory: frontend
    
    - name: Cache Playwright browsers
      uses: actions/cache@v4
      with:
        path: ~/.cache/ms-playwright
        key: playwright-${{ runner.os }}-${{ hashFiles('frontend/package-lock.json') }}
    
    - name: Install Playwright
      run: npx playwright install --with-deps chromium
      working-directory: frontend
    
    - name: Run E2E Tests
      run: npx playwright test
      working-directory: frontend
      env:
        BASE_URL: ${{ secrets.E2E_BASE_URL }}
    
    - uses: actions/upload-artifact@v4
      if: always()
      with:
        name: playwright-report
        path: frontend/playwright-report/
        retention-days: 7
```

3. **测试覆盖目标**：
| 用户旅程 | 覆盖状态 | 优先级 |
|---------|---------|--------|
| 登录 → 仪表盘 → 关键词研究 → AI 生成 → GEO 分析 → 发布 | 待补充 | P0 |
| 设置页面 | 待补充 | P1 |
| 管理面板 | 待补充 | P1 |
| 错误状态 | 待补充 | P2 |

### T1.2：后端集成测试

**现状分析**：
- 368+ 单元测试
- 缺少 API 路由链路测试

**实施方案**：

1. **新增测试目录结构**：
```
backend/tests/integration/
├── __init__.py
├── conftest.py              # 共享 fixture
├── test_auth.py             # 认证流程
├── test_quota.py            # 配额系统
├── test_seo.py              # SEO 分析链路
├── test_content.py          # 内容生成链路
└── test_publish.py          # 发布链路
```

2. **认证链路测试示例**（`test_auth.py`）：
```python
import pytest
from httpx import AsyncClient
from main import app

@pytest.mark.asyncio
class TestAuthIntegration:
    async def test_register_login_flow(self):
        """测试注册 → 登录 → JWT 获取完整流程"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            # 1. 注册
            register_resp = await client.post("/api/auth/register", json={
                "email": "test@example.com",
                "password": "SecurePass123!",
                "username": "testuser"
            })
            assert register_resp.status_code == 201
            
            # 2. 登录
            login_resp = await client.post("/api/auth/login", json={
                "email": "test@example.com",
                "password": "SecurePass123!"
            })
            assert login_resp.status_code == 200
            data = login_resp.json()
            assert "access_token" in data
            assert data["token_type"] == "bearer"
            
            # 3. 验证 token
            token = data["access_token"]
            me_resp = await client.get(
                "/api/auth/me",
                headers={"Authorization": f"Bearer {token}"}
            )
            assert me_resp.status_code == 200
            assert me_resp.json()["email"] == "test@example.com"
    
    async def test_invalid_credentials(self):
        """测试错误凭证被拒绝"""
        async with AsyncClient(app=app, base_url="http://test") as client:
            resp = await client.post("/api/auth/login", json={
                "email": "test@example.com",
                "password": "wrongpassword"
            })
            assert resp.status_code == 401
    
    async def test_expired_token(self):
        """测试过期 token 被拒绝"""
        # 使用过期 token 测试
        ...
```

3. **PostgreSQL 迁移测试**：
```yaml
# .github/workflows/ci.yml 新增 job
migration:
  name: Database Migration
  runs-on: ubuntu-latest
  services:
    postgres:
      image: postgres:16
      env:
        POSTGRES_DB: autograph_test
        POSTGRES_USER: test
        POSTGRES_PASSWORD: test
      options: >-
        --health-cmd pg_isready
        --health-interval 10s
        --health-timeout 5s
        --health-retries 5
      ports:
        - 5432:5432
  steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with:
        python-version: "3.12"
    - run: pip install -r backend/requirements.txt
    - name: Run Alembic Migration
      run: |
        cd backend
        alembic upgrade head
    - name: Verify Schema
      run: |
        psql ${{ secrets.TEST_DATABASE_URL }} -c "\dt"
```

### T1.3：Sentry 监控集成

**后端配置**（`backend/main.py`）：
```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlAlchemyIntegration
from sentry_sdk.integrations.redis import RedisIntegration

sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    integrations=[
        FastApiIntegration(),
        SqlAlchemyIntegration(),
        RedisIntegration(),
    ],
    traces_sample_rate=0.1,  # 生产环境降低到 0.01
    environment=os.getenv("ENVIRONMENT", "development"),
    # 性能监控
    _experiments={
        "enable_metrics": True,
    },
)

# FastAPI 应用启动时
app.add_exception_handler(Exception, handle_exception)
```

**前端配置**（`frontend/src/main.ts`）：
```typescript
import * as Sentry from '@sentry/vue'
import { BrowserTracing } from '@sentry/browser'

Sentry.init({
  app: app,
  dsn: import.meta.env.VITE_SENTRY_DSN,
  integrations: [
    new BrowserTracing({
      routingInstrumentation: Sentry.vueRouterInstrumentation(router),
    }),
  ],
  environment: import.meta.env.MODE,
  // 生产环境降低采样率
  tracesSampleFactor: import.meta.env.PROD ? 0.1 : 1.0,
  // 用户上下文（脱敏）
  beforeSend: (event) => {
    if (event.user) {
      delete event.user.email
      delete event.user.username
      event.user.id = hash(event.user.id) // 脱敏
    }
    return event
  },
})
```

**Vercel 构建配置**（`frontend/vercel.json`）：
```json
{
  "buildCommand": "npm run build",
  "installCommand": "npm ci",
  "environmentVariables": {
    "VITE_SENTRY_DSN": "@sentry-dsn"
  },
  "headers": [
    {
      "source": "/assets/(.*)",
      "headers": [
        {
          "key": "SourceMap",
          "value": "headersnoop"
        }
      ]
    }
  ]
}
```

### T1.4：错误处理标准化

**错误代码体系**（`backend/core/exceptions.py`）：
```python
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from enum import Enum

class ErrorCode(str, Enum):
    """错误代码体系 - 按模块分组"""
    # 认证错误 (E1000-E1999)
    AUTH_INVALID_CREDENTIALS = "E1001"
    AUTH_TOKEN_EXPIRED = "E1002"
    AUTH_TOKEN_INVALID = "E1003"
    AUTH_USER_NOT_FOUND = "E1004"
    
    # 配额错误 (E2000-E2999)
    QUOTA_EXCEEDED = "E2001"
    QUOTA_NOT_FOUND = "E2002"
    
    # 内容错误 (E3000-E3999)
    CONTENT_NOT_FOUND = "E3001"
    CONTENT_TOO_LONG = "E3002"
    CONTENT_INVALID_FORMAT = "E3003"
    
    # SEO/GEO 错误 (E4000-E4999)
    SEO_ANALYSIS_FAILED = "E4001"
    GEO_SCORE_FAILED = "E4002"
    
    # 系统错误 (E9000-E9999)
    SYSTEM_ERROR = "E9001"
    DATABASE_ERROR = "E9002"
    EXTERNAL_API_ERROR = "E9003"

class AppException(HTTPException):
    """统一应用异常基类"""
    def __init__(
        self,
        code: ErrorCode,
        detail: str = None,
        status_code: int = 400,
        extra: dict = None
    ):
        self.error_code = code.value
        self.detail = detail or code.name
        self.extra = extra or {}
        super().__init__(status_code=status_code, detail=self.detail)

# 异常工厂函数
def auth_error(code: ErrorCode, detail: str = None):
    return AppException(code=code, detail=detail, status_code=401)

def quota_error(code: ErrorCode, detail: str = None):
    return AppException(code=code, detail=detail, status_code=429)

def not_found(code: ErrorCode, detail: str = None):
    return AppException(code=code, detail=detail, status_code=404)
```

**全局异常处理器**（`backend/core/handlers.py`）：
```python
from fastapi import Request
from fastapi.responses import JSONResponse
from sentry_sdk import capture_exception
import uuid
import structlog

logger = structlog.get_logger()

async def problem_details_handler(request: Request, exc: AppException):
    """RFC 7807 Problem Details 标准响应"""
    correlation_id = str(uuid.uuid4())
    
    # Sentry 上报
    capture_exception(exc)
    
    # 日志记录
    logger.error(
        "api_error",
        error_code=exc.error_code,
        correlation_id=correlation_id,
        path=str(request.url),
        method=request.method,
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "type": f"https://autograph.ai/errors/{exc.error_code}",
            "title": exc.error_code,
            "status": exc.status_code,
            "detail": exc.detail,
            "instance": str(request.url),
            "error_code": exc.error_code,
            "correlation_id": correlation_id,
            **(exc.extra if hasattr(exc, 'extra') else {})
        },
        headers={"X-Correlation-ID": correlation_id}
    )

async def unexpected_error_handler(request: Request, exc: Exception):
    """未捕获异常处理"""
    correlation_id = str(uuid.uuid4())
    
    capture_exception(exc)
    logger.exception(
        "unexpected_error",
        correlation_id=correlation_id,
        path=str(request.url),
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "type": "about:blank",
            "title": "Internal Server Error",
            "status": 500,
            "detail": "An unexpected error occurred. Please try again later.",
            "instance": str(request.url),
            "error_code": ErrorCode.SYSTEM_ERROR.value,
            "correlation_id": correlation_id,
        },
        headers={"X-Correlation-ID": correlation_id}
    )
```

### 里程碑验收标准

| 标准 | 状态 |
|------|------|
| Playwright E2E 测试在 CI 上运行 | ⬜ |
| 后端集成测试覆盖所有 API 路由 | ⬜ |
| Sentry 捕获前后端错误 | ⬜ |
| 所有 API 错误返回 Problem Details 格式 | ⬜ |
| E2E 测试覆盖 ≥80% 关键用户旅程 | ⬜ |
| CI 管道完成时间 <15 分钟 | ⬜ |

### 风险评估

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| E2E 测试在 CI 上不稳定 | 中 | 高 | 并行执行 + 重试机制，Page Object 模式 |
| Sentry 配额耗尽 | 低 | 中 | 设置采样率，配额告警 |
| 测试维护负担 | 高 | 中 | 共享 fixture，测试数据工厂 |

---

## 阶段二：商业化冲刺（2-3个月）

### 核心目标
实现多用户访问、订阅计费和后台管理能力。

### 任务依赖图
```
T1.4 错误处理标准化
        ↓
T2.1 多用户支持（组织）
    ↓    ↓    ↓
T2.2 支付  T2.3 配额  T2.4 管理后台
集成      增强
    ↓    ↓    ↓
    └────┴────┘
         ↓
     完成商业化
```

### T2.1：多用户支持（组织）

**数据库变更**：
```sql
-- 组织表
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    plan VARCHAR(50) DEFAULT 'free',
    stripe_customer_id VARCHAR(255),
    stripe_subscription_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 组织成员表
CREATE TABLE organization_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL DEFAULT 'member',  -- owner/admin/member/viewer
    invited_by UUID REFERENCES users(id),
    joined_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(organization_id, user_id)
);

-- 用户表添加组织关联
ALTER TABLE users ADD COLUMN organization_id UUID REFERENCES organizations(id);

-- 内容表添加组织关联
ALTER TABLE content_items ADD COLUMN organization_id UUID REFERENCES organizations(id);
ALTER TABLE seo_keywords ADD COLUMN organization_id UUID REFERENCES organizations(id);
ALTER TABLE ai_quotas ADD COLUMN organization_id UUID REFERENCES organizations(id);

-- 索引
CREATE INDEX idx_org_members_org_id ON organization_members(organization_id);
CREATE INDEX idx_org_members_user_id ON organization_members(user_id);
CREATE INDEX idx_users_org_id ON users(organization_id);
```

**Alembic 迁移脚本**：
```python
# backend/alembic/versions/xxx_add_organizations.py
def upgrade():
    # 创建 organizations 表
    op.create_table(
        'organizations',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('plan', sa.String(50), nullable=False, server_default='free'),
        sa.Column('stripe_customer_id', sa.String(255), nullable=True),
        sa.Column('stripe_subscription_id', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # 创建 organization_members 表
    op.create_table(
        'organization_members',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('organization_id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('role', sa.String(50), nullable=False, server_default='member'),
        sa.Column('invited_by', sa.UUID(), nullable=True),
        sa.Column('joined_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'user_id')
    )
    
    # 添加外键到现有表
    op.add_column('users', sa.Column('organization_id', sa.UUID(), nullable=True))
    op.add_column('content_items', sa.Column('organization_id', sa.UUID(), nullable=True))
    # ... 其他表

def downgrade():
    op.drop_table('organization_members')
    op.drop_table('organizations')
    op.drop_column('users', 'organization_id')
    # ... 恢复其他表
```

**RBAC 中间件**（`backend/core/deps.py`）：
```python
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from enum import Enum
from typing import Optional

class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"

# 权限映射
ROLE_PERMISSIONS = {
    Role.OWNER: ["*"],  # 全部权限
    Role.ADMIN: ["read", "write", "manage_members"],
    Role.MEMBER: ["read", "write"],
    Role.VIEWER: ["read"],
}

async def get_current_org(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Organization:
    """获取当前用户所属组织"""
    if not current_user.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error_code": "E2201",
                "message": "用户未加入任何组织"
            }
        )
    org = db.query(Organization).get(current_user.organization_id)
    if not org:
        raise HTTPException(status_code=404, detail="组织不存在")
    return org

def require_role(*allowed_roles: Role):
    """角色权限检查装饰器"""
    async def dependency(
        org: Organization = Depends(get_current_org),
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
    ):
        member = db.query(OrganizationMember).filter(
            OrganizationMember.organization_id == org.id,
            OrganizationMember.user_id == current_user.id
        ).first()
        
        if not member:
            raise HTTPException(status_code=403, detail="您不是组织成员")
        
        if member.role not in [r.value for r in allowed_roles]:
            raise HTTPException(
                status_code=403,
                detail={
                    "error_code": "E2202",
                    "message": f"需要 {', '.join([r.value for r in allowed_roles])} 角色"
                }
            )
        
        return member
    
    return Depends(dependency)

def require_permission(*permissions: str):
    """细粒度权限检查"""
    async def dependency(
        member: OrganizationMember = Depends(require_role(Role.OWNER, Role.ADMIN)),
        org: Organization = Depends(get_current_org)
    ):
        if "*" in ROLE_PERMISSIONS.get(Role(member.role), []):
            return member
        
        for perm in permissions:
            if perm not in ROLE_PERMISSIONS.get(Role(member.role), []):
                raise HTTPException(
                    status_code=403,
                    detail={"error_code": "E2203", "message": f"缺少权限: {perm}"}
                )
        return member
    
    return Depends(dependency)
```

**前端组织切换器**（`frontend/src/components/OrganizationSwitcher.vue`）：
```vue
<template>
  <el-dropdown @command="handleCommand" trigger="click">
    <div class="org-switcher">
      <el-icon><OfficeBuilding /></el-icon>
      <span class="org-name">{{ currentOrg?.name || '选择工作空间' }}</span>
      <el-icon><ArrowDown /></el-icon>
    </div>
    <template #dropdown>
      <el-dropdown-menu>
        <el-dropdown-item 
          v-for="org in userOrgs" 
          :key="org.id"
          :command="org.id"
          :class="{ active: org.id === currentOrg?.id }"
        >
          <el-icon><Check v-if="org.id === currentOrg?.id" /></el-icon>
          {{ org.name }}
          <el-tag size="small" type="info">{{ org.plan }}</el-tag>
        </el-dropdown-item>
        <el-dropdown-divider />
        <el-dropdown-item command="create">
          <el-icon><Plus /></el-icon>
          创建新组织
        </el-dropdown-item>
        <el-dropdown-item command="settings">
          <el-icon><Setting /></el-icon>
          组织设置
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useUserStore } from '@/stores/user'
import { useOrganizationStore } from '@/stores/organization'
import { storeToRefs } from 'pinia'

const userStore = useUserStore()
const orgStore = useOrganizationStore()
const { currentOrg, userOrgs } = storeToRefs(orgStore)

const handleCommand = async (command: string) => {
  if (command === 'create') {
    // 打开创建对话框
    orgStore.openCreateDialog()
  } else if (command === 'settings') {
    // 跳转到组织设置
    router.push('/settings/organization')
  } else {
    // 切换组织
    await orgStore.switchOrganization(command)
  }
}
</script>
```

### T2.2：Stripe 支付集成

**Stripe 服务**（`backend/services/billing/stripe_service.py`）：
```python
import stripe
from typing import Optional
from datetime import datetime
import asyncio

class BillingService:
    def __init__(self):
        stripe.api_key = settings.STRIPE_SECRET_KEY
        self.webhook_secret = settings.STRIPE_WEBHOOK_SECRET
    
    # 价格映射
    PRICE_IDS = {
        "free": None,
        "pro": settings.STRIPE_PRICE_PRO,
        "agency": settings.STRIPE_PRICE_AGENCY,
        "enterprise": settings.STRIPE_PRICE_ENTERPRISE,
    }
    
    async def create_or_get_customer(self, org: Organization, user: User) -> str:
        """获取或创建 Stripe Customer"""
        if org.stripe_customer_id:
            return org.stripe_customer_id
        
        customer = stripe.Customer.create(
            email=user.email,
            name=org.name,
            metadata={
                "org_id": org.id,
                "user_id": user.id,
            }
        )
        return customer.id
    
    async def create_subscription(
        self, 
        org_id: str, 
        plan: str,
        payment_method_id: str = None
    ) -> dict:
        """创建订阅"""
        org = await self._get_org(org_id)
        user = await self._get_user(org)
        customer_id = await self.create_or_get_customer(org, user)
        price_id = self.PRICE_IDS.get(plan)
        
        if not price_id:
            raise ValueError(f"Invalid plan: {plan}")
        
        # 设置默认支付方式
        if payment_method_id:
            stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer_id
            )
            stripe.Customer.modify(
                customer_id,
                invoice_settings={"default_payment_method": payment_method_id}
            )
        
        # 创建订阅
        subscription = stripe.Subscription.create(
            customer=customer_id,
            items=[{"price": price_id}],
            payment_behavior="default_incomplete",
            expand=["latest_invoice.payment_intent"],
            metadata={
                "org_id": org_id,
                "plan": plan,
            }
        )
        
        # 更新组织
        await self._update_org(org_id, {
            "stripe_subscription_id": subscription.id,
            "plan": plan,
        })
        
        return {
            "subscription_id": subscription.id,
            "client_secret": subscription.latest_invoice.payment_intent.client_secret,
            "status": subscription.status,
        }
    
    async def handle_webhook(self, payload: bytes, signature: str) -> dict:
        """处理 Stripe Webhook"""
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, self.webhook_secret
            )
        except ValueError:
            raise InvalidSignatureError()
        
        # 事件处理（见下方详细实现）
        handlers = {
            "customer.subscription.created": self._handle_subscription_created,
            "customer.subscription.updated": self._handle_subscription_updated,
            "customer.subscription.deleted": self._handle_subscription_deleted,
            "invoice.payment_succeeded": self._handle_invoice_paid,
            "invoice.payment_failed": self._handle_invoice_failed,
        }
        
        handler = handlers.get(event["type"])
        if handler:
            await handler(event["data"]["object"])
        
        return {"received": True}
    
    async def _handle_subscription_created(self, subscription: dict):
        """订阅创建"""
        await self._update_org_by_customer(
            subscription["customer"],
            {
                "stripe_subscription_id": subscription["id"],
                "plan": subscription["metadata"].get("plan", "free"),
            }
        )
    
    async def _handle_invoice_failed(self, invoice: dict):
        """支付失败"""
        org = await self._get_org_by_customer(invoice["customer"])
        if org:
            # 发送通知邮件
            await self._send_payment_failed_email(org, invoice)
```

**Webhook 路由**（`backend/routers/billing.py`）：
```python
from fastapi import APIRouter, Request, Depends, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/billing", tags=["billing"])

class CreateCheckoutRequest(BaseModel):
    plan: str
    payment_method_id: str = None

@router.post("/checkout")
async def create_checkout_session(
    request: CreateCheckoutRequest,
    org: Organization = Depends(get_current_org),
    billing: BillingService = Depends(get_billing_service)
):
    """创建结账会话"""
    result = await billing.create_subscription(
        org_id=org.id,
        plan=request.plan,
        payment_method_id=request.payment_method_id
    )
    return result

@router.post("/portal")
async def create_customer_portal(
    org: Organization = Depends(get_current_org),
    billing: BillingService = Depends(get_billing_service)
):
    """创建客户门户会话（Stripe Billing Portal）"""
    session = stripe.billing_portal.Session.create(
        customer=org.stripe_customer_id,
        return_url=f"{settings.FRONTEND_URL}/settings/billing"
    )
    return {"url": session.url}

@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    billing: BillingService = Depends(get_billing_service)
):
    """Stripe Webhook 端点"""
    payload = await request.body()
    sig = request.headers.get("stripe-signature")
    
    try:
        result = await billing.handle_webhook(payload, sig)
        return result
    except InvalidSignatureError:
        raise HTTPException(status_code=400, detail="Invalid signature")
```

### T2.3：Redis 配额引擎

**配额服务**（`backend/services/quota_redis.py`）：
```python
import redis.asyncio as redis
from typing import Optional
from datetime import datetime, date
import json

class QuotaEngine:
    def __init__(self):
        self.redis = redis.from_url(settings.REDIS_URL)
    
    def _monthly_key(self, org_id: str, feature: str) -> str:
        """月度配额 key（35天 TTL，自动自然滚动）"""
        return f"quota:{org_id}:{feature}:{date.today().strftime('%Y-%m')}"
    
    async def check_and_decrement(
        self, 
        org_id: str, 
        feature: str, 
        amount: int = 1
    ) -> tuple[bool, int, dict]:
        """
        原子性检查并扣减配额
        返回: (是否成功, 剩余配额, 配额信息)
        """
        key = self._monthly_key(org_id, feature)
        limit = await self._get_quota_limit(org_id, feature)
        
        # Lua 脚本保证原子性
        lua_script = """
        local key = KEYS[1]
        local limit = tonumber(ARGV[1])
        local decrement = tonumber(ARGV[2])
        local ttl = tonumber(ARGV[3])
        
        local current = tonumber(redis.call('GET', key)) or 0
        
        if current + decrement > limit then
            return {0, limit - current, current}
        end
        
        local new_val = redis.call('INCRBY', key, decrement)
        if ttl > 0 then
            redis.call('EXPIRE', key, ttl)
        end
        
        return {1, limit - new_val, new_val}
        """
        
        # 35天 TTL（确保跨月数据有足够时间清理）
        ttl = 35 * 24 * 60 * 60
        
        result = await self.redis.eval(lua_script, 1, key, limit, amount, ttl)
        success = bool(result[0])
        remaining = int(result[1])
        current = int(result[2])
        
        return success, remaining, {
            "limit": limit,
            "used": current,
            "remaining": remaining,
            "reset_at": self._get_reset_date().isoformat()
        }
    
    async def _get_quota_limit(self, org_id: str, feature: str) -> int:
        """获取组织配额上限"""
        plan = await self._get_org_plan(org_id)
        
        limits = {
            "free": {
                "keyword_analysis": 5,      # 次/天
                "ai_generation": 1,        # 次/天
                "content_optimize": 10,    # 次/月
            },
            "pro": {
                "keyword_analysis": -1,    # 不限
                "ai_generation": 100,      # 次/月
                "content_optimize": -1,    # 不限
            },
            "agency": {
                "keyword_analysis": -1,
                "ai_generation": -1,
                "content_optimize": -1,
            },
            "enterprise": {
                "keyword_analysis": -1,
                "ai_generation": -1,
                "content_optimize": -1,
            }
        }
        
        feature_limit = limits.get(plan, {}).get(feature, 0)
        if feature_limit == -1:
            return 999999999  # 不限
        return feature_limit
    
    async def get_usage(self, org_id: str, feature: str) -> dict:
        """获取当前使用情况"""
        key = self._monthly_key(org_id, feature)
        current = await self.redis.get(key)
        limit = await self._get_quota_limit(org_id, feature)
        
        return {
            "feature": feature,
            "used": int(current) if current else 0,
            "limit": limit,
            "remaining": limit - (int(current) if current else 0),
            "reset_at": self._get_reset_date().isoformat(),
            "is_unlimited": limit == 999999999
        }
```

### T2.4：管理后台

**前端管理页面**（`frontend/src/views/Admin/`）：
```
Admin/
├── index.vue              # 管理后台入口
├── Users.vue              # 用户管理
├── Organizations.vue      # 组织管理
├── Billing.vue            # 账单管理
├── System.vue             # 系统健康
└── AuditLog.vue           # 审计日志
```

**用户管理 API**（`backend/routers/admin.py`）：
```python
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel

router = APIRouter(prefix="/api/admin", tags=["admin"])

class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    organization_id: Optional[str]
    plan: str
    created_at: datetime
    last_login: Optional[datetime]

@router.get("/users", response_model=List[UserResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    plan: Optional[str] = None,
    admin: Admin = Depends(require_admin),  # 需要管理员角色
    db: Session = Depends(get_db)
):
    """列出所有用户（分页、搜索）"""
    query = db.query(User)
    
    if search:
        query = query.filter(
            or_(
                User.email.ilike(f"%{search}%"),
                User.username.ilike(f"%{search}%")
            )
        )
    
    if plan:
        query = query.join(Organization).filter(Organization.plan == plan)
    
    users = query.offset(skip).limit(limit).all()
    return users

@router.patch("/users/{user_id}/suspend")
async def suspend_user(
    user_id: str,
    admin: Admin = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """暂停用户"""
    user = db.query(User).get(user_id)
    if not user:
        raise NotFoundError("USER_NOT_FOUND")
    
    user.is_active = False
    user.suspended_at = datetime.utcnow()
    user.suspended_by = admin.id
    db.commit()
    
    # 记录审计日志
    await audit_log(
        action="user.suspend",
        target_user_id=user_id,
        performed_by=admin.id,
        reason="Admin suspend"
    )
    
    return {"message": "User suspended successfully"}

@router.get("/analytics/overview")
async def get_analytics_overview(
    admin: Admin = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """获取分析概览"""
    total_users = db.query(User).count()
    total_orgs = db.query(Organization).count()
    active_subscriptions = db.query(Organization).filter(
        Organization.plan != "free"
    ).count()
    
    # MRR 计算（从 Stripe 获取）
    mrr = await calculate_mrr()
    
    return {
        "total_users": total_users,
        "total_organizations": total_orgs,
        "active_subscriptions": active_subscriptions,
        "mrr": mrr,
        "free_tier_conversion_rate": (
            (total_orgs - active_subscriptions) / total_orgs * 100
            if total_orgs > 0 else 0
        )
    }
```

### 里程碑验收标准

| 标准 | 状态 |
|------|------|
| 用户可以创建/加入组织 | ⬜ |
| RBAC 正确限制访问 | ⬜ |
| Stripe webhook 更新订阅状态 | ⬜ |
| Redis 配额强制执行 | ⬜ |
| 管理员可管理所有用户/组织 | ⬜ |
| 免费套餐限制生效 | ⬜ |

### 风险评估

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| Stripe webhook 竞态条件 | 中 | 高 | 幂等键，事件队列 |
| 现有数据数据库迁移 | 高 | 高 | 全面迁移脚本，回滚计划 |
| 中国支付（Stripe 不支持） | 中 | 中 | 双重支付轨道（Paddle for CN） |
| 配额竞态条件 | 中 | 高 | Redis Lua 原子操作 |

---

## 阶段三：差异化竞争（3-4个月）

### 核心目标
构建专有的 NLP 驱动的 GEO 分析能力，包括对话式 UI 和实时数据可视化。

### T3.1：NLP GEO 对话式分析

**对话引擎**（`backend/services/seo_chatbot.py`）：
```python
from autograph_content_sdk import SEOAnalyzer
from typing import Optional, Literal
import json
from datetime import datetime, timedelta

class IntentClassifier:
    """意图分类器 - 将自然语言映射到查询类型"""
    
    INTENTS = {
        "keyword_performance": [
            "最好的关键词", "top keywords", "best performing",
            "关键词表现", "哪些关键词表现好", "keyword ranking"
        ],
        "traffic_analysis": [
            "流量", "traffic", "访问量", "page views",
            "organic traffic", "搜索流量"
        ],
        "eeat_assessment": [
            "E-E-A-T", "权威性", "expertise", "authority",
            "trustworthiness", "专业性", "可信度"
        ],
        "content_recommendation": [
            "内容建议", "recommend", "improve", "优化建议",
            "如何改进", "content gap"
        ],
        "competitor_analysis": [
            "竞品", "竞争对手", "competitor", "compare",
            "对比", "ranking comparison"
        ],
        "geo_score": [
            "GEO 分数", "geo score", "citability", "可引用性"
        ]
    }
    
    def classify(self, message: str) -> str:
        message_lower = message.lower()
        for intent, keywords in self.INTENTS.items():
            if any(kw.lower() in message_lower for kw in keywords):
                return intent
        return "general_query"

class SEOConversationalEngine:
    def __init__(self, db: Session):
        self.seo_analyzer = SEOAnalyzer()
        self.intent_classifier = IntentClassifier()
        self.context: list[dict] = []
        self.max_context = 10
    
    async def chat(self, org_id: str, message: str) -> dict:
        """主对话入口"""
        # 1. 意图分类
        intent = self.intent_classifier.classify(message)
        
        # 2. 上下文增强
        context = self._get_relevant_context(message)
        
        # 3. 根据意图处理
        handlers = {
            "keyword_performance": self._keyword_performance,
            "traffic_analysis": self._traffic_analysis,
            "eeat_assessment": self._eeat_assessment,
            "content_recommendation": self._content_recommendations,
            "competitor_analysis": self._competitor_analysis,
            "geo_score": self._geo_score,
        }
        
        handler = handlers.get(intent, self._general_insight)
        result = await handler(org_id, message, context)
        
        # 4. 更新上下文
        self._update_context(message, result)
        
        return result
    
    async def _keyword_performance(self, org_id: str, message: str, context: dict) -> dict:
        """关键词表现分析"""
        # 提取时间范围
        time_range = self._extract_time_range(message)
        
        # 获取关键词数据
        keywords = await self._get_keywords(org_id, time_range)
        
        # 生成自然语言摘要
        top_keywords = keywords[:5]
        summary = self._generate_summary(
            f"在过去 {time_range['days']} 天，{top_keywords[0]['keyword']} "
            f"表现最佳，获得了 {top_keywords[0]['clicks']} 次点击。"
        )
        
        return {
            "type": "keyword_performance",
            "intent": "keyword_performance",
            "data": {
                "keywords": top_keywords,
                "total_clicks": sum(k["clicks"] for k in keywords),
                "total_impressions": sum(k["impressions"] for k in keywords),
                "avg_ctr": sum(k["ctr"] for k in keywords) / len(keywords) if keywords else 0
            },
            "summary": summary,
            "visualization": {
                "type": "bar_chart",
                "title": "Top 5 Keywords by Clicks",
                "data": [{"label": k["keyword"], "value": k["clicks"]} for k in top_keywords]
            },
            "suggestions": [
                "考虑为这些关键词创建更多相关内容",
                f"{top_keywords[0]['keyword']} 有很大的提升空间，可以优化其落地页"
            ]
        }
    
    def _extract_time_range(self, message: str) -> dict:
        """从消息中提取时间范围"""
        if "本周" in message or "this week" in message.lower():
            return {"days": 7, "start": datetime.now() - timedelta(days=7)}
        elif "本月" in message or "this month" in message.lower():
            return {"days": 30, "start": datetime.now() - timedelta(days=30)}
        elif "今年" in message or "this year" in message.lower():
            return {"days": 365, "start": datetime.now() - timedelta(days=365)}
        else:
            return {"days": 30, "start": datetime.now() - timedelta(days=30)}
```

**前端对话 UI**（`frontend/src/views/GEO/GEOChat.vue`）：
```vue
<template>
  <div class="geo-chat">
    <div class="chat-header">
      <h3>GEO 智能助手</h3>
      <span class="status" :class="{ online: isConnected }">
        {{ isConnected ? '在线' : '连接中...' }}
      </span>
    </div>
    
    <div class="messages" ref="messagesContainer">
      <div 
        v-for="msg in messages" 
        :key="msg.id"
        class="message"
        :class="msg.role"
      >
        <div class="message-content">
          <MarkdownRenderer :content="msg.content" />
          
          <!-- 数据可视化 -->
          <div v-if="msg.visualization" class="visualization">
            <component 
              :is="getChartComponent(msg.visualization.type)"
              :data="msg.visualization.data"
            />
          </div>
        </div>
        
        <div class="message-time">{{ formatTime(msg.createdAt) }}</div>
      </div>
      
      <div v-if="isTyping" class="message assistant typing">
        <div class="typing-indicator">
          <span></span><span></span><span></span>
        </div>
      </div>
    </div>
    
    <div class="quick-actions">
      <el-button 
        v-for="action in quickActions" 
        :key="action.label"
        size="small"
        @click="sendMessage(action.prompt)"
      >
        {{ action.label }}
      </el-button>
    </div>
    
    <div class="input-area">
      <el-input
        v-model="inputMessage"
        type="textarea"
        :rows="2"
        placeholder="问我任何关于 SEO/GEO 的问题..."
        @keydown.enter.ctrl="sendMessage"
      />
      <el-button type="primary" :loading="isLoading" @click="sendMessage">
        <el-icon><Send /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue'
import { useGEOChatStore } from '@/stores/geoChat'
import { storeToRefs } from 'pinia'
import MarkdownRenderer from '@/components/MarkdownRenderer.vue'
import BarChart from '@/components/charts/BarChart.vue'
import LineChart from '@/components/charts/LineChart.vue'
import RadarChart from '@/components/charts/RadarChart.vue'

const store = useGEOChatStore()
const { messages, isLoading, isTyping, isConnected } = storeToRefs(store)
const inputMessage = ref('')

const quickActions = [
  { label: '本周关键词表现', prompt: '本周表现最好的关键词是什么？' },
  { label: 'E-E-A-T 评估', prompt: '我的内容 E-E-A-T 评分如何？' },
  { label: 'GEO 分数', prompt: '我的 GEO 可引用性分数是多少？' },
  { label: '内容建议', prompt: '有哪些内容可以改进？' },
]

const chartComponents = {
  bar_chart: BarChart,
  line_chart: LineChart,
  radar_chart: RadarChart,
}

const getChartComponent = (type: string) => chartComponents[type]

const sendMessage = async (text?: string) => {
  const message = text || inputMessage.value.trim()
  if (!message) return
  
  inputMessage.value = ''
  await store.sendMessage(message)
  
  await nextTick()
  // 滚动到底部
  const container = document.querySelector('.messages')
  container.scrollTop = container.scrollHeight
}
</script>
```

### T3.2：Answer Block 深度优化

**Answer Block 优化器**（`backend/services/answer_block_optimizer.py`）：
```python
import re
from typing import List, Optional
from dataclasses import dataclass

@dataclass
class AnswerBlockOpportunity:
    """Answer Block 机会"""
    keyword: str
    type: str  # howto, faq, definition, steps
    content: str
    score: float  # 0-100
    suggested_schema: dict
    implementation_guide: str

class AnswerBlockOptimizer:
    """Answer Block 深度优化"""
    
    def __init__(self):
        self.schema_generator = SchemaGenerator()
    
    async def analyze_and_suggest(self, content: str, target_keyword: str) -> dict:
        """分析内容并提供 Answer Block 优化建议"""
        # 1. 识别现有机会
        opportunities = self._find_opportunities(content, target_keyword)
        
        # 2. 评分每个机会
        scored = []
        for opp in opportunities:
            score = self._calculate_ab_score(content, opp)
            scored.append({
                **opp,
                "score": score,
                "difficulty": "easy" if score > 70 else "medium" if score > 40 else "hard"
            })
        
        # 3. 生成优化模板
        templates = []
        for opp in scored:
            template = self._generate_template(opp)
            templates.append(template)
        
        # 4. 生成实施指南
        guide = self._generate_implementation_guide(templates)
        
        return {
            "opportunities": scored,
            "templates": templates,
            "implementation_guide": guide,
            "estimated_impact": self._estimate_impact(scored)
        }
    
    def _find_opportunities(self, content: str, keyword: str) -> List[dict]:
        """查找内容中的 Answer Block 机会"""
        opportunities = []
        
        # HowTo 检测
        howtos = self._find_howto_patterns(content, keyword)
        opportunities.extend(howtos)
        
        # FAQ 检测
        faqs = self._find_faq_patterns(content, keyword)
        opportunities.extend(faqs)
        
        # Definition 检测
        definitions = self._find_definition_patterns(content, keyword)
        opportunities.extend(definitions)
        
        # Steps 检测
        steps = self._find_steps_patterns(content, keyword)
        opportunities.extend(steps)
        
        return opportunities
    
    def _find_howto_patterns(self, content: str, keyword: str) -> List[dict]:
        """检测 HowTo 类型机会"""
        patterns = [
            r"如何(.+?)",
            r"how to (.+?)",
            r"怎么(.+?)",
            r"怎样(.+?)",
        ]
        
        opportunities = []
        for pattern in patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                opportunities.append({
                    "keyword": match.group(1),
                    "type": "howto",
                    "matched_text": match.group(0),
                    "position": match.start()
                })
        
        return opportunities
    
    def _calculate_ab_score(self, content: str, opportunity: dict) -> float:
        """计算 Answer Block 得分"""
        factors = {
            "keyword_density": self._calculate_keyword_density(content, opportunity["keyword"]),
            "content_length": min(len(content) / 1500, 1.0),  # 1500字为理想
            "structure_score": self._calculate_structure_score(content, opportunity["type"]),
            "answer_quality": self._calculate_answer_quality(content, opportunity),
        }
        
        weights = {
            "keyword_density": 0.25,
            "content_length": 0.15,
            "structure_score": 0.30,
            "answer_quality": 0.30,
        }
        
        return sum(factors[k] * weights[k] for k in factors) * 100
    
    def _generate_template(self, opportunity: dict) -> dict:
        """生成优化模板"""
        if opportunity["type"] == "howto":
            return {
                "type": "HowTo",
                "schema": self.schema_generator.howto({
                    "name": f"如何{opportunity['keyword']}",
                    "description": "逐步指南...",
                    "steps": [
                        {"name": "步骤 1", "text": "..."},
                        {"name": "步骤 2", "text": "..."},
                    ],
                    "totalTime": "PT15M"
                }),
                "markdown": self._generate_howto_markdown(opportunity)
            }
        elif opportunity["type"] == "faq":
            return {
                "type": "FAQPage",
                "schema": self.schema_generator.faq([
                    {"question": f"关于 {opportunity['keyword']} 的常见问题", "answer": "..."}
                ]),
                "markdown": self._generate_faq_markdown(opportunity)
            }
        # ...
```

### T3.3：实时数据流

> **现状 2026-09-26（AG-GAP-012）**：`realtime.py` 已改为 **HTTP 快照轮询**（`delivery=snapshot_polling`），**不是** SSE。下列伪代码为规划设计，勿当作已上线。

**SSE 路由**（`backend/routers/realtime.py`）：
```python
from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse
import asyncio
import json
from typing import AsyncGenerator

router = APIRouter(prefix="/api/realtime", tags=["realtime"])

@router.get("/stream")
async def stream_seo_updates(
    org: Organization = Depends(get_current_org)
) -> EventSourceResponse:
    """SSE 流 - SEO 实时更新"""
    
    async def event_generator() -> AsyncGenerator[dict, None]:
        pubsub = redis.pubsub()
        channel = f"org:{org.id}:seo_updates"
        await pubsub.subscribe(channel)
        
        try:
            while True:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0
                )
                
                if message and message["type"] == "message":
                    data = json.loads(message["data"])
                    yield {
                        "event": data.get("event", "update"),
                        "data": json.dumps({
                            "type": data.get("type"),
                            "payload": data.get("payload"),
                            "timestamp": data.get("timestamp")
                        })
                    }
                
                # 心跳保活
                yield {"event": "heartbeat", "data": "{}"}
                await asyncio.sleep(1)
                
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
    
    return EventSourceResponse(event_generator())

@router.get("/stream/keywords")
async def stream_keyword_updates(
    org: Organization = Depends(get_current_org)
) -> EventSourceResponse:
    """关键词排名实时更新"""
    
    async def event_generator() -> AsyncGenerator[dict, None]:
        # 轮询数据库变更或 Redis pub/sub
        while True:
            # 获取最新关键词数据
            keywords = await get_latest_keywords(org.id)
            
            for keyword in keywords:
                yield {
                    "event": "keyword_update",
                    "data": json.dumps(keyword)
                }
            
            await asyncio.sleep(30)  # 每 30 秒更新
    
    return EventSourceResponse(event_generator())
```

### T3.4：3D 可视化报告

**GEO 雷达图组件**（`frontend/src/components/visualization/GEO3DRadar.vue`）：
```vue
<template>
  <div ref="container" class="geo-radar-3d"></div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, watch, ref } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls'

const props = defineProps<{
  dimensions: {
    answerBlock: number      // Answer Block (30%)
    selfContainment: number  // 自包含性 (25%)
    structure: number        // 结构 (20%)
    statistics: number       // 统计 (15%)
    authority: number        // 权威性 (10%)
  }
}>()

const container = ref<HTMLElement>()
let scene: THREE.Scene
let camera: THREE.PerspectiveCamera
let renderer: THREE.WebGLRenderer
let controls: OrbitControls
let animationId: number

const initThree = () => {
  if (!container.value) return
  
  // Scene
  scene = new THREE.Scene()
  
  // Camera
  camera = new THREE.PerspectiveCamera(
    60,
    container.value.clientWidth / container.value.clientHeight,
    0.1,
    1000
  )
  camera.position.z = 5
  
  // Renderer
  renderer = new THREE.WebGLRenderer({ 
    antialias: true, 
    alpha: true 
  })
  renderer.setSize(
    container.value.clientWidth,
    container.value.clientHeight
  )
  container.value.appendChild(renderer.domElement)
  
  // Controls
  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.05
  
  // Grid helper
  const gridHelper = new THREE.GridHelper(10, 10)
  scene.add(gridHelper)
  
  // Axes
  createAxes()
  
  // Radar polygon
  createRadarPolygon()
  
  // Labels
  createLabels()
  
  // Lights
  const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
  scene.add(ambientLight)
  
  const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8)
  directionalLight.position.set(5, 5, 5)
  scene.add(directionalLight)
}

const createRadarPolygon = () => {
  const dimensions = [
    { name: 'Answer Block', value: props.dimensions.answerBlock, angle: 0 },
    { name: 'Self-Containment', value: props.dimensions.selfContainment, angle: 72 },
    { name: 'Structure', value: props.dimensions.structure, angle: 144 },
    { name: 'Statistics', value: props.dimensions.statistics, angle: 216 },
    { name: 'Authority', value: props.dimensions.authority, angle: 288 },
  ]
  
  const points: THREE.Vector3[] = []
  const radius = 2
  
  for (const dim of dimensions) {
    const rad = THREE.MathUtils.degToRad(dim.angle - 90)
    const r = (dim.value / 100) * radius
    points.push(new THREE.Vector3(
      Math.cos(rad) * r,
      Math.sin(rad) * r,
      0
    ))
  }
  
  // 封闭多边形
  points.push(points[0].clone())
  
  // 创建几何体
  const geometry = new THREE.BufferGeometry().setFromPoints(points)
  
  // 填充
  const fillMaterial = new THREE.MeshBasicMaterial({
    color: 0x4F46E5,
    transparent: true,
    opacity: 0.4,
    side: THREE.DoubleSide
  })
  
  const fillGeometry = new THREE.BufferGeometry()
  const center = new THREE.Vector3(0, 0, 0)
  const vertices: number[] = []
  
  for (const point of points) {
    vertices.push(point.x, point.y, point.z)
    vertices.push(center.x, center.y, center.z)
  }
  
  fillGeometry.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(vertices, 3)
  )
  
  const fillMesh = new THREE.Mesh(fillGeometry, fillMaterial)
  scene.add(fillMesh)
  
  // 边框线
  const lineMaterial = new THREE.LineBasicMaterial({ color: 0x4F46E5, linewidth: 2 })
  const line = new THREE.Line(geometry, lineMaterial)
  scene.add(line)
  
  // 数据点
  const dotGeometry = new THREE.SphereGeometry(0.08, 16, 16)
  const dotMaterial = new THREE.MeshBasicMaterial({ color: 0x818CF8 })
  
  for (const point of points.slice(0, -1)) {
    const dot = new THREE.Mesh(dotGeometry, dotMaterial)
    dot.position.copy(point)
    scene.add(dot)
  }
}

const createLabels = () => {
  // 使用 CSS2DRenderer 或 Sprite 创建标签
  // ...
}

const animate = () => {
  animationId = requestAnimationFrame(animate)
  controls.update()
  renderer.render(scene, camera)
}

watch(() => props.dimensions, () => {
  // 清除旧的多边形，重新创建
  scene.children = scene.children.filter(c => 
    c.type !== 'Line' && c.type !== 'Mesh' || c.type === 'GridHelper'
  )
  createRadarPolygon()
  createLabels()
}, { deep: true })

onMounted(() => {
  initThree()
  animate()
})

onUnmounted(() => {
  cancelAnimationFrame(animationId)
  renderer.dispose()
})
</script>
```

### 里程碑验收标准

| 标准 | 状态 |
|------|------|
| 对话界面处理 10+ 查询类型 | ⬜ |
| Answer Block 优化提升 GEO 分数 ≥15% | ⬜ |
| SSE 流延迟 <2 秒 | ⬜ |
| 3D 可视化 60fps 渲染 | ⬜ |
| NLP 意图分类准确率 >85% | ⬜ |

---

## 阶段四：平台化生态（4-6个月）

### 核心目标
构建插件市场、团队协作能力、国际化和企业部署能力。

### T4.1：插件市场

**插件系统架构**：
```
┌─────────────────────────────────────────────────────────┐
│                    插件市场前端                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │  频道插件 │  │  分析插件 │  │ MCP 工具 │              │
│  └──────────┘  └──────────┘  └──────────┘              │
└────────────────────────┬────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│                   插件管理系统后端                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   插件注册表  │  │   沙箱执行   │  │  签名验证    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└────────────────────────┬────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│                    插件沙箱隔离                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │              WebAssembly / Docker                  │   │
│  │  CPU限制 | 内存限制 | 网络隔离 | 文件系统隔离     │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### T4.2：团队协作

**协作文档结构**：
```typescript
interface CollaborationState {
  contentId: string
  version: number
  participants: Participant[]
  cursor: CursorPosition
  selection: SelectionRange
  comments: Comment[]
  suggestions: Suggestion[]
}

interface Comment {
  id: string
  userId: string
  content: string
  position: { start: number; end: number }
  replies: Reply[]
  resolved: boolean
  createdAt: Date
}
```

### T4.3：国际化

**支持语言**：
- English (en) - 默认
- 简体中文 (zh-CN)
- 繁体中文 (zh-TW)
- 日本語 (ja)

**URL 结构**：
```
/en/keywords
/zh-CN/keywords
/ja/keywords
```

### T4.4：企业版部署

**Docker Compose**（`docker-compose.enterprise.yml`）：
```yaml
version: '3.8'

services:
  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    environment:
      - VITE_API_URL=http://backend:8888
    depends_on:
      - backend

  backend:
    build: ./backend
    ports:
      - "8888:8888"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/autograph
      - REDIS_URL=redis://redis:6379
      - SENTRY_DSN=${SENTRY_DSN}
      - STRIPE_SECRET_KEY=${STRIPE_SECRET_KEY}
    depends_on:
      - db
      - redis

  db:
    image: postgres:16-alpine
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=autograph

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - frontend
      - backend

volumes:
  postgres_data:
  redis_data:
```

---

## 技术架构演进

### 当前架构
```
用户浏览器 → Vercel (Vue3) → Railway (FastAPI) → PostgreSQL
```

### 目标架构
```
CDN (Cloudflare) 
    ↓
用户浏览器 → Vercel (Vue3) 
    ↓
API Gateway (认证/限流)
    ↓
┌─────────────────────────────────────────────────────────┐
│              FastAPI 微服务集群                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │ Auth Svc │  │ SEO Svc  │  │ GEO Svc  │  │ Billing│ │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
└────────────────────────┬────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│                      数据层                             │
│  PostgreSQL (主) | Redis (缓存/队列) | S3 (文件)        │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│                      监控层                             │
│  Sentry (错误) | Prometheus (指标) | Grafana (仪表盘)  │
└─────────────────────────────────────────────────────────┘
```

---

## 风险评估与缓解

### 整体风险矩阵

| 阶段 | 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|------|----------|
| P1 | E2E 测试不稳定 | 中 | 高 | Page Object + 重试 |
| P1 | Sentry 配额耗尽 | 低 | 中 | 采样率 + 告警 |
| P2 | 数据库迁移失败 | 高 | 高 | 完整备份 + 回滚脚本 |
| P2 | Stripe webhook 问题 | 中 | 高 | 幂等处理 + 事件队列 |
| P3 | LLM 成本超支 | 高 | 中 | 缓存 + 限流 |
| P3 | 3D 性能问题 | 中 | 低 | WebGL 回退 |
| P4 | 插件安全漏洞 | 高 | 高 | 沙箱 + SAST |
| P4 | K8s 复杂度 | 高 | 中 | Docker Compose 替代 |

---

## 成功标准

### 阶段一：质量筑基
- [ ] E2E 测试自动运行
- [ ] Sentry 全链路监控
- [ ] CI <15 分钟

### 阶段二：商业化
- [ ] 多租户 RBAC
- [ ] Stripe 订阅完整
- [ ] 配额系统稳定

### 阶段三：差异化
- [ ] NLP 对话准确率 >85%
- [ ] GEO 分数提升 >15%
- [ ] SSE 延迟 <2s

### 阶段四：平台化
- [ ] 插件市场上线
- [ ] 4 语言支持
- [ ] 企业部署就绪

---

## 附录

### A. 定价模型

| 套餐 | 价格 | 功能 |
|------|------|------|
| Free | $0 | 5 关键词/天，1 AI 生成/天 |
| Pro | $19/月 | 不限关键词，100 AI 生成/月，GEO 追踪 |
| Agency | $99/月 | 不限，5 团队成员，白标 |
| Enterprise | $499/月 | 不限，SSO，SLA，私有部署 |

### B. 技术债务清单

- [ ] TypeScript strict mode 完全启用
- [ ] 前端懒加载策略优化
- [ ] 后端日志结构化
- [ ] API 版本管理

### C. 参考资源

- [Stripe API Documentation](https://stripe.com/docs)
- [Sentry FastAPI Integration](https://docs.sentry.io/platforms/python/fastapi/)
- [Playwright Best Practices](https://playwright.dev/docs/best-practices)
- [Three.js Performance](https://threejs.org/docs/#manual/en/introduction/Performance)

---

**文档版本**: v1.0  
**下次更新**: 每阶段结束时
