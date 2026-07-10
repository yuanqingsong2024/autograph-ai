# SEO 内容工作室 SaaS — MVP 技术方案

> **目标**：在 2 周内，用最小成本搭出一个可用的 SEO 内容优化 SaaS MVP  
> **复用策略**：能复用的绝不重写，新写代码严格控制在核心差异化功能上

**版本**：v1.0  
**日期**：2026-07-09  
**预计工期**：2 周  
**技术栈**：FastAPI + Vue 3 + Element Plus + autograph_content_sdk + SQLite/PostgreSQL

---

## 一、整体架构

```
┌──────────────────────────────────────────────────────────────────┐
│                        用户浏览器                                 │
│                                                                  │
│   ┌──────────────────────────────────────────────────────────┐   │
│   │  Vue 3 SPA (复用原项目前端，扩展 2 个新页面)               │   │
│   │                                                          │   │
│   │  /analyze  文章分析页                                     │   │
│   │  /optimize  AI优化页                                      │   │
│   │  /history   历史记录页（改造现有页面）                     │   │
│   │  /settings  设置页（改造现有页面）                         │   │
│   └──────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP/REST
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                      FastAPI 后端 (复用原项目)                    │
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────┐│
│  │ 原项目路由    │  │ 新增 SEO 路由 │  │ SDK 桥接层              ││
│  │ (不变复用)    │  │seo_analyze.py│  │sdk_bridge.py           ││
│  │              │  │seo_optimize  │  │(已存在，包装 AIAdapter)  ││
│  │ auth.py      │  │seo_history   │  │                        ││
│  │ config.py    │  │seo_quota.py  │  │                        ││
│  │ monitoring   │  │seo_payment   │  │                        ││
│  └──────────────┘  └──────────────┘  └────────────────────────┘│
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │          autograph_content_sdk (新增依赖)                 │   │
│  │                                                          │   │
│  │  ContentOptimizer(ai_adapter=ModelManagerAIAdapter)      │   │
│  │  SEOAnalyzer / ReadabilityAnalyzer / SensitiveWordDetector│   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────┐
│                         数据库层                                  │
│                                                                  │
│  ┌────────────────────┐    ┌────────────────────┐               │
│  │ 原项目表（复用）     │    │ 新增 SEO 表         │               │
│  │ users              │    │ seo_quotas         │               │
│  │ api_keys           │    │ seo_optimization   │               │
│  │ optimization_history│    │ seo_keywords      │               │
│  │ ai_model_configs   │    │ seo_payments      │               │
│  └────────────────────┘    └────────────────────┘               │
└──────────────────────────────────────────────────────────────────┘
```

---

## 二、代码复用分析

### 2.1 后端 — 可直接复用

| 原项目模块 | 用途 | 复用方式 |
|-----------|------|---------|
| `backend/routers/auth.py` | JWT 认证 | 直接 import |
| `backend/services/sdk_bridge.py` | 包装 AIModelManager 为 SDK AIAdapter | 直接 import（已存在 ✅） |
| `backend/services/content_optimizer.py` | 原版优化器（SQLAlchemy 绑定） | **不复用**，用 SDK 解耦版 |
| `backend/services/ai_model_manager.py` | AI 模型管理 | 通过 sdk_bridge 间接复用 |
| `backend/services/config_manager.py` | 配置管理 | 直接 import |
| `backend/middleware/` | 限流、JWT 认证 | 直接复用 |
| `backend/core/database_config.py` | 数据库连接 | 直接复用 |
| `alembic/migrations/` | 数据库迁移 | 扩展新表迁移 |

### 2.2 前端 — 可直接复用

| 原项目模块 | 用途 | 复用方式 |
|-----------|------|---------|
| `frontend/src/api/client.ts` | Axios 实例 + 拦截器 | 直接 import |
| `frontend/src/api/index.ts` | API 聚合层 | **扩展**新增 `seo` 模块 |
| `frontend/src/stores/auth.ts` | Pinia 认证状态 | 直接 import |
| `frontend/src/views/Dashboard/` | 首页组件 | **改造**复用骨架，卡片重新组织 |
| `frontend/src/views/Settings/` | 设置页 | **改造**新增套餐选择区 |
| `frontend/src/components/Skeleton*` | 骨架屏组件 | 直接 import |
| `frontend/src/composables/useStaggerAnimation.ts` | Stagger 动画 | 直接 import |
| `frontend/src/styles/` | 全局样式 + 主题变量 | 直接复用 |

### 2.3 需要新写的代码

| 模块 | 文件 | 原因 |
|------|------|------|
| **后端** | `backend/routers/seo_analyze.py` | 新 SEO 分析路由（轻量，纯调用 SDK） |
| **后端** | `backend/routers/seo_history.py` | 新历史记录路由（扩展原 content_optimization） |
| **后端** | `backend/routers/seo_quota.py` | 配额管理路由（新增） |
| **后端** | `backend/routers/seo_payment.py` | 支付/套餐路由（新增，简化版） |
| **后端** | `backend/models/seo_models.py` | SQLAlchemy 模型（配额、套餐、支付） |
| **后端** | `backend/alembic/versions/xxx_add_seo_tables.py` | 数据库迁移 |
| **前端** | `frontend/src/views/SEOAnalyze/` | 新文章分析页面 |
| **前端** | `frontend/src/views/SEOOptimize/` | 新 AI 优化页面 |
| **前端** | `frontend/src/api/modules/seo.ts` | 新 SEO API 模块 |
| **前端** | `frontend/src/stores/seo.ts` | 新 Pinia SEO 状态管理 |
| **前端** | `frontend/src/router/index.ts` | 新增路由配置 |

---

## 三、后端详细设计

### 3.1 路由结构

```
backend/routers/
├── seo_analyze.py       # POST /api/seo/analyze         → SEO 分析（纯本地计算）
├── seo_optimize.py      # POST /api/seo/optimize        → AI 优化（调用 SDK）
├── seo_history.py       # GET  /api/seo/history         → 历史列表
│                        # GET  /api/seo/history/{id}    → 历史详情
│                        # DELETE /api/seo/history/{id}  → 删除记录
├── seo_quota.py         # GET  /api/seo/quota           → 查询配额
│                        # POST /api/seo/quota/deduct    → 扣减配额
├── seo_payment.py       # GET  /api/seo/plans           → 套餐列表
│                        # POST /api/seo/payment/create  → 创建订单
│                        # POST /api/seo/payment/callback → 支付回调
└── seo_keyword.py       # GET  /api/seo/keywords        → 关键词库
                          # POST /api/seo/keywords        → 添加关键词
```

### 3.2 SEO 分析路由（`seo_analyze.py`）

```python
"""
POST /api/seo/analyze

输入：{ content: str, title: str, keywords: list[str] }
输出：{
    "overall_score": 78,
    "overall_grade": "B",
    "seo": { "score": 88, "suggestions": [...] },
    "readability": { "score": 82, "level": "moderate" },
    "sentiment": { "sentiment": "positive" },
    "sensitive": { "has_sensitive": False },
    "suggestions": [...],
    "summary": "..."
}
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List, Optional

from autograph_content_sdk import SEOAnalyzer, ReadabilityAnalyzer, SentimentAnalyzer, SensitiveWordDetector

router = APIRouter(prefix="/api/seo", tags=["seo"])

# 注入式，无全局状态
seo_analyzer = SEOAnalyzer()
readability_analyzer = ReadabilityAnalyzer()
sentiment_analyzer = SentimentAnalyzer()
sensitive_detector = SensitiveWordDetector()

class AnalyzeRequest(BaseModel):
    content: str
    title: str = ""
    keywords: List[str] = []

class AnalyzeResponse(BaseModel):
    overall_score: int
    overall_grade: str
    seo: dict
    readability: dict
    sentiment: dict
    sensitive: dict
    suggestions: List[dict]
    summary: str

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    request: AnalyzeRequest,
    user_id: int = Depends(get_current_user_id)  # 复用原项目认证
):
    # SEO 分析（纯本地计算，不扣配额）
    seo_result = seo_analyzer.analyze(request.content, request.title, request.keywords)
    readability = readability_analyzer.analyze(request.content)
    sentiment = sentiment_analyzer.analyze(request.content)
    sensitive = sensitive_detector.detect(request.content)

    overall_score = _calculate_overall(seo_result, readability, sensitive)
    suggestions = _merge_suggestions(seo_result, readability, sentiment, sensitive)

    return {
        "overall_score": overall_score,
        "overall_grade": _get_grade(overall_score),
        "seo": seo_result,
        "readability": readability,
        "sentiment": sentiment,
        "sensitive": sensitive,
        "suggestions": suggestions,
        "summary": _generate_summary(overall_score, suggestions),
    }
```

### 3.3 AI 优化路由（`seo_optimize.py`）

```python
"""
POST /api/seo/optimize

输入：{ content: str, optimization_type: str, title: str, keywords: list[str] }
输出：{
    "success": True,
    "optimized_content": "...",
    "before_score": 72,
    "after_score": 91,
    "improvement": 19,
    "tokens_used": 500,
    "cost": 0.02
}
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List

from autograph_content_sdk import ContentOptimizer
from backend.services.sdk_bridge import ModelManagerAIAdapter  # 复用桥接层
from backend.services.seo_quota import QuotaManager

router = APIRouter(prefix="/api/seo", tags=["seo"])

ai_adapter = ModelManagerAIAdapter()  # 惰性单例，已存在
optimizer = ContentOptimizer(ai_adapter=ai_adapter)

class OptimizeRequest(BaseModel):
    content: str
    title: str = ""
    keywords: List[str] = []
    optimization_type: str = "comprehensive"  # seo / readability / comprehensive

@router.post("/optimize")
async def optimize(
    request: OptimizeRequest,
    user_id: int = Depends(get_current_user_id)
):
    # 1. 扣减配额
    quota_mgr = QuotaManager()
    allowed, remaining = await quota_mgr.try_deduct(user_id, "optimize")
    if not allowed:
        raise HTTPException(status_code=403, detail="配额不足，请升级套餐")

    # 2. AI 优化
    result = await optimizer.optimize_content(
        content=request.content,
        optimization_type=request.optimization_type,
        save_history=True,
    )

    # 3. 保存历史记录（通过 history 回调）
    if result["success"]:
        await _save_optimization_history(user_id, request, result)

    return {
        "success": result["success"],
        "optimized_content": result.get("optimized_content"),
        "before_score": result.get("before_score"),
        "after_score": result.get("after_score"),
        "improvement": result.get("improvement"),
        "tokens_used": result.get("tokens_used"),
        "cost": result.get("cost"),
        "remaining_quota": remaining,
    }
```

### 3.4 配额管理（`seo_quota.py`）

```python
"""
配额管理 — 简单版（无支付接入时用内存/文件存储）
"""
from dataclasses import dataclass
from typing import Dict, Tuple
import json
from pathlib import Path

@dataclass
class QuotaPlan:
    name: str
    daily_analyze: int   # -1 表示不限
    monthly_optimize: int

PLANS = {
    "free":      QuotaPlan("免费版", daily_analyze=5, monthly_optimize=1),
    "personal":  QuotaPlan("个人版", daily_analyze=-1, monthly_optimize=30),
    "team":      QuotaPlan("团队版", daily_analyze=-1, monthly_optimize=-1),
}

class QuotaManager:
    """配额管理器"""

    def __init__(self):
        self.quota_file = Path("./data/seo_quotas.json")
        self.quotas = self._load()

    def _load(self) -> Dict:
        if self.quota_file.exists():
            return json.loads(self.quota_file.read_text())
        return {}

    def _save(self):
        self.quota_file.parent.mkdir(parents=True, exist_ok=True)
        self.quota_file.write_text(json.dumps(self.quotas, indent=2))

    def get_plan(self, user_id: int) -> str:
        return self.quotas.get(str(user_id), {}).get("plan", "free")

    def get_remaining(self, user_id: int, action: str) -> Tuple[bool, int]:
        """检查配额，返回 (是否允许, 剩余次数)"""
        user_key = str(user_id)
        plan_name = self.get_plan(user_id)
        plan = PLANS.get(plan_name, PLANS["free"])

        user_data = self.quotas.setdefault(user_key, {
            "plan": plan_name,
            "daily_analyze_count": 0,
            "monthly_optimize_count": 0,
            "last_reset_date": "",
        })

        # 检查是否需要重置日配额
        today = "2026-07-09"  # 实际用 date.today()
        if user_data.get("last_reset_date") != today:
            user_data["daily_analyze_count"] = 0
            user_data["last_reset_date"] = today

        if action == "analyze":
            if plan.daily_analyze != -1 and user_data["daily_analyze_count"] >= plan.daily_analyze:
                return False, 0
            user_data["daily_analyze_count"] += 1
            remaining = plan.daily_analyze - user_data["daily_analyze_count"] if plan.daily_analyze != -1 else -1

        elif action == "optimize":
            if plan.monthly_optimize != -1 and user_data["monthly_optimize_count"] >= plan.monthly_optimize:
                return False, 0
            user_data["monthly_optimize_count"] += 1
            remaining = plan.monthly_optimize - user_data["monthly_optimize_count"] if plan.monthly_optimize != -1 else -1

        self._save()
        return True, remaining

    def try_deduct(self, user_id: int, action: str) -> Tuple[bool, int]:
        return self.get_remaining(user_id, action)

    def set_plan(self, user_id: int, plan_name: str):
        user_key = str(user_id)
        self.quotas[user_key] = {
            "plan": plan_name,
            "daily_analyze_count": 0,
            "monthly_optimize_count": 0,
            "last_reset_date": "",
        }
        self._save()
```

### 3.5 数据库模型（`seo_models.py`）

```python
"""
SEO SaaS 新增数据库表
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class SEOQuota(Base):
    """用户配额表"""
    __tablename__ = "seo_quotas"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, unique=True, nullable=False, index=True)
    plan = Column(String(20), default="free")          # free / personal / team
    daily_analyze_count = Column(Integer, default=0)
    monthly_optimize_count = Column(Integer, default=0)
    last_reset_date = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class SEOOptimizationRecord(Base):
    """SEO 优化记录（替代原项目 ORM 版本，使用 SDK 解耦）"""
    __tablename__ = "seo_optimization_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)

    # 内容信息
    original_content = Column(Text, nullable=False)
    optimized_content = Column(Text, nullable=True)
    title = Column(String(200), default="")
    keywords = Column(JSON, default=[])

    # 评分
    optimization_type = Column(String(20), default="comprehensive")
    before_score = Column(Integer, default=0)
    after_score = Column(Integer, default=0)
    improvement = Column(Integer, default=0)

    # 成本
    model_used = Column(String(100))
    tokens_used = Column(Integer, default=0)
    cost = Column(Float, default=0.0)

    # 元数据
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class SEOKeyword(Base):
    """用户关键词库"""
    __tablename__ = "seo_keywords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    keyword = Column(String(100), nullable=False)
    search_volume = Column(Integer, default=0)        # 搜索量（可选）
    competition = Column(String(20), default="medium")  # low / medium / high
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
```

---

## 四、前端详细设计

### 4.1 新增路由

```typescript
// frontend/src/router/index.ts

const seoRoutes = [
  {
    path: '/seo',
    component: () => import('@/layout/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: 'analyze',
        name: 'SEOAnalyze',
        component: () => import('@/views/SEOAnalyze/index.vue'),
        meta: { title: '文章 SEO 分析' }
      },
      {
        path: 'optimize',
        name: 'SEOOptimize',
        component: () => import('@/views/SEOOptimize/index.vue'),
        meta: { title: 'AI 内容优化' }
      },
      {
        path: 'history',
        name: 'SEOHistory',
        component: () => import('@/views/SEOHistory/index.vue'),
        meta: { title: '优化历史' }
      },
    ]
  }
]
```

### 4.2 API 模块（`frontend/src/api/modules/seo.ts`）

```typescript
import { service } from "../client";

export const seo = {
  // 分析
  analyze: (params: {
    content: string;
    title?: string;
    keywords?: string[];
  }) => service.post("/api/seo/analyze", params),

  // 优化
  optimize: (params: {
    content: string;
    title?: string;
    keywords?: string[];
    optimization_type?: "seo" | "readability" | "comprehensive";
  }) => service.post("/api/seo/optimize", params),

  // 历史
  getHistory: (params: { limit?: number; offset?: number }) =>
    service.get("/api/seo/history", { params }),
  getHistoryDetail: (id: number) =>
    service.get(`/api/seo/history/${id}`),
  deleteHistory: (id: number) =>
    service.delete(`/api/seo/history/${id}`),

  // 配额
  getQuota: () => service.get("/api/seo/quota"),

  // 套餐
  getPlans: () => service.get("/api/seo/plans"),

  // 关键词
  getKeywords: () => service.get("/api/seo/keywords"),
  addKeyword: (keyword: string) =>
    service.post("/api/seo/keywords", { keyword }),
  deleteKeyword: (id: number) =>
    service.delete(`/api/seo/keywords/${id}`),
};
```

### 4.3 Pinia Store（`frontend/src/stores/seo.ts`）

```typescript
import { defineStore } from "pinia";
import { ref } from "vue";
import { seo } from "@/api/modules/seo";

export const useSEOStore = defineStore("seo", () => {
  // 状态
  const quota = ref({ plan: "free", remaining: 5 });
  const history = ref<any[]>([]);
  const isAnalyzing = ref(false);
  const isOptimizing = ref(false);

  // 分析
  async function analyze(params: any) {
    isAnalyzing.value = true;
    try {
      const res = await seo.analyze(params);
      return res.data;
    } finally {
      isAnalyzing.value = false;
    }
  }

  // 优化
  async function optimize(params: any) {
    isOptimizing.value = true;
    try {
      const res = await seo.optimize(params);
      if (res.data.success) {
        await loadHistory();  // 刷新历史
        await loadQuota();    // 刷新配额
      }
      return res.data;
    } finally {
      isOptimizing.value = false;
    }
  }

  // 加载历史
  async function loadHistory() {
    const res = await seo.getHistory({ limit: 20 });
    history.value = res.data.histories || [];
  }

  // 加载配额
  async function loadQuota() {
    const res = await seo.getQuota();
    quota.value = res.data;
  }

  return {
    quota, history, isAnalyzing, isOptimizing,
    analyze, optimize, loadHistory, loadQuota,
  };
});
```

### 4.4 文章分析页面（`frontend/src/views/SEOAnalyze/index.vue`）

```vue
<template>
  <div class="seo-analyze-page">
    <el-row :gutter="24">
      <!-- 输入区域 -->
      <el-col :span="12">
        <el-card class="input-card">
          <template #header>
            <span class="card-title">
              <el-icon class="mr-1 text-blue-500"><EditPen /></el-icon>
              文章信息
            </span>
          </template>

          <el-form label-position="top">
            <el-form-item label="文章标题">
              <el-input
                v-model="form.title"
                placeholder="例如：Python 编程入门完全指南（2026最新）"
                size="large"
              />
            </el-form-item>

            <el-form-item label="SEO 关键词（用逗号分隔）">
              <el-input
                v-model="form.keywords"
                placeholder="例如：Python教程, 编程入门"
                size="large"
              />
            </el-form-item>

            <el-form-item :label="`文章内容（${form.content.length} 字）`">
              <el-input
                v-model="form.content"
                type="textarea"
                :rows="12"
                placeholder="粘贴或输入文章内容..."
                resize="none"
              />
            </el-form-item>

            <el-button
              type="primary"
              size="large"
              class="w-full"
              :loading="seoStore.isAnalyzing"
              @click="handleAnalyze"
            >
              <el-icon class="mr-1"><Search /></el-icon>
              {{ seoStore.isAnalyzing ? '分析中...' : '开始 SEO 分析' }}
            </el-button>
          </el-form>
        </el-card>
      </el-col>

      <!-- 结果区域 -->
      <el-col :span="12">
        <!-- 骨架屏 -->
        <div v-if="seoStore.isAnalyzing">
          <el-card v-for="i in 2" :key="i" class="mb-4">
            <el-skeleton :rows="3" animated />
          </el-card>
        </div>

        <!-- 分析结果 -->
        <div v-else-if="result" class="stagger-list">
          <!-- 评分卡片 -->
          <el-card class="mb-4 score-card">
            <el-row :gutter="12">
              <el-col :span="6" v-for="(item, i) in scoreCards" :key="i">
                <div class="text-center">
                  <div class="text-xs text-gray-400 mb-1">{{ item.label }}</div>
                  <div
                    class="text-2xl font-bold"
                    :class="item.isMain ? 'text-blue-600' : 'text-gray-700'"
                  >{{ item.value }}</div>
                  <div
                    v-if="item.isMain"
                    class="grade-tag mt-1 inline-block px-2 py-0.5 rounded text-white text-xs"
                    :class="`grade-${result.overall_grade.toLowerCase()}`"
                  >
                    {{ result.overall_grade }} 级
                  </div>
                  <div v-else class="mt-1">
                    <el-progress
                      :percentage="item.value"
                      :show-text="false"
                      :color="getScoreColor(item.value)"
                      :stroke-width="4"
                    />
                  </div>
                </div>
              </el-col>
            </el-row>
          </el-card>

          <!-- 建议列表 -->
          <el-card>
            <template #header>
              <span class="card-title">优化建议</span>
            </template>
            <div class="space-y-2">
              <div
                v-for="(s, i) in result.suggestions"
                :key="i"
                class="flex items-start p-3 rounded-lg text-sm"
                :style="`background: ${getPriorityColor(s.priority)}11`"
              >
                <span class="mr-2 shrink-0">{{ getPriorityIcon(s.priority) }}</span>
                <div>
                  <div class="text-gray-700">{{ s.message }}</div>
                  <div v-if="s.action" class="text-xs text-gray-400 mt-0.5">
                    {{ s.action }}
                  </div>
                </div>
              </div>
            </div>

            <div class="mt-4 flex gap-3">
              <el-button type="primary" @click="goToOptimize">
                <el-icon class="mr-1"><MagicStick /></el-icon>
                AI 一键优化
              </el-button>
              <el-button>
                <el-icon class="mr-1"><CopyDocument /></el-icon>
                复制报告
              </el-button>
            </div>
          </el-card>
        </div>

        <!-- 空状态 -->
        <el-card v-else class="text-center py-12">
          <el-icon class="text-4xl text-gray-300 mb-3"><DataAnalysis /></el-icon>
          <div class="text-sm text-gray-500">输入文章信息，点击"开始 SEO 分析"</div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed } from "vue";
import { useRouter } from "vue-router";
import { useSEOStore } from "@/stores/seo";
import { storeToRefs } from "pinia";
import { useStaggerAnimation } from "@/composables/useStaggerAnimation";

const router = useRouter();
const seoStore = useSEOStore();
const { isAnalyzing } = storeToRefs(seoStore);

const form = ref({
  title: "",
  keywords: "",
  content: "",
});

const result = ref(null);

const scoreCards = computed(() => [
  { label: "综合评分", value: result.value?.overall_score || 0, isMain: true },
  { label: "标题优化", value: result.value?.seo?.title?.score || 0, isMain: false },
  { label: "关键词密度", value: result.value?.seo?.keywords?.score || 0, isMain: false },
  { label: "内容结构", value: result.value?.seo?.structure?.score || 0, isMain: false },
]);

const handleAnalyze = async () => {
  const keywords = form.value.keywords
    .split(",")
    .map((k) => k.trim())
    .filter(Boolean);

  result.value = await seoStore.analyze({
    content: form.value.content,
    title: form.value.title,
    keywords,
  });

  // 触发 Stagger 动画
  nextTick(() => {
    useStaggerAnimation(".stagger-list .el-card", { delay: 0.05 });
  });
};

const goToOptimize = () => {
  router.push({
    path: "/seo/optimize",
    query: {
      content: form.value.content,
      title: form.value.title,
      keywords: form.value.keywords,
    },
  });
};

const getScoreColor = (score) => {
  if (score >= 90) return "#67C23A";
  if (score >= 80) return "#409EFF";
  if (score >= 70) return "#E6A23C";
  if (score >= 60) return "#F56C6C";
  return "#909399";
};

const getPriorityIcon = (p) => ({ critical: "🔴", high: "🟡", medium: "🟢", low: "🔵" }[p] || "🔵");
const getPriorityColor = (p) => ({ critical: "#F56C6C", high: "#E6A23C", medium: "#67C23A", low: "#909399" }[p] || "#909399");
</script>

<style scoped>
.grade-a { background: #67C23A; }
.grade-b { background: #409EFF; }
.grade-c { background: #E6A23C; }
.grade-d { background: #F56C6C; }
.grade-f { background: #909399; }
</style>
```

### 4.5 AI 优化页面（`frontend/src/views/SEOOptimize/index.vue`）

```vue
<template>
  <div class="seo-optimize-page">
    <el-row :gutter="24">
      <!-- 输入 -->
      <el-col :span="12">
        <el-card>
          <template #header>
            <span class="card-title">
              <el-icon class="mr-1 text-blue-500"><EditPen /></el-icon>
              内容输入
            </span>
          </template>

          <el-form label-position="top">
            <el-form-item label="文章内容">
              <el-input v-model="form.content" type="textarea" :rows="10" resize="none" />
            </el-form-item>

            <el-form-item label="优化类型">
              <el-radio-group v-model="form.optimization_type" size="large">
                <el-radio-button value="seo">SEO 优化</el-radio-button>
                <el-radio-button value="readability">可读性优化</el-radio-button>
                <el-radio-button value="comprehensive">综合优化</el-radio-button>
              </el-radio-group>
            </el-form-item>

            <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg mb-4">
              <div>
                <div class="text-xs text-gray-400">AI 模型</div>
                <div class="text-sm font-medium">通义千问 Turbo</div>
              </div>
              <div class="text-right">
                <div class="text-xs text-gray-400">预计消耗</div>
                <div class="text-xs text-green-600">~500 tokens (约 ¥0.001)</div>
              </div>
            </div>

            <el-button
              type="primary"
              size="large"
              class="w-full"
              :loading="seoStore.isOptimizing"
              :disabled="!quotaStore.canOptimize"
              @click="handleOptimize"
            >
              <el-icon class="mr-1"><MagicStick /></el-icon>
              {{ seoStore.isOptimizing ? 'AI 优化中...' : '开始 AI 优化' }}
            </el-button>
          </el-form>
        </el-card>
      </el-col>

      <!-- 结果 -->
      <el-col :span="12">
        <!-- 优化中状态 -->
        <el-card v-if="seoStore.isOptimizing" class="text-center py-12">
          <el-icon class="text-4xl text-blue-400 animate-spin mb-4"><Loading /></el-icon>
          <div class="text-sm font-medium text-gray-600">AI 正在优化中...</div>
          <div class="text-xs text-gray-400 mt-1">预计 5-10 秒，请稍候</div>
        </el-card>

        <!-- 优化结果 -->
        <div v-else-if="optimizationResult" class="space-y-4">
          <!-- 分数对比 -->
          <el-card>
            <div class="text-sm font-medium mb-4">优化效果对比</div>
            <el-row :gutter="12">
              <el-col :span="12" class="text-center p-4 rounded-lg bg-gray-50">
                <div class="text-xs text-gray-400 mb-2">优化前</div>
                <div class="text-3xl font-bold text-gray-400">
                  {{ optimizationResult.before_score }}
                </div>
                <div class="text-xs text-gray-400 mt-1">
                  {{ getGrade(optResult.before_score) }} 级
                </div>
              </el-col>
              <el-col :span="12" class="text-center p-4 rounded-lg bg-blue-50 border border-blue-200">
                <div class="text-xs text-gray-400 mb-2">优化后</div>
                <div class="text-3xl font-bold text-blue-600 score-animate">
                  {{ optimizationResult.after_score }}
                </div>
                <div class="text-xs text-green-600 mt-1">
                  ↑ {{ optimizationResult.improvement }} 分
                </div>
              </el-col>
            </el-row>
          </el-card>

          <!-- 优化后内容 -->
          <el-card>
            <template #header>优化后内容</template>
            <div class="bg-gray-50 rounded-lg p-4 text-sm whitespace-pre-wrap max-h-80 overflow-y-auto">
              {{ optimizationResult.optimized_content }}
            </div>
          </el-card>

          <!-- 改进说明 -->
          <el-card>
            <template #header>改进说明</template>
            <div v-for="(imp, i) in optimizationResult.improvements" :key="i"
                 class="flex items-center text-sm text-gray-600 mb-2">
              <el-icon class="text-green-500 mr-2"><SuccessFilled /></el-icon>
              {{ imp }}
            </div>
          </el-card>

          <!-- 操作 -->
          <div class="flex gap-3">
            <el-button type="primary">
              <el-icon class="mr-1"><FolderOpened /></el-icon>保存到历史
            </el-button>
            <el-button><el-icon class="mr-1"><CopyDocument /></el-icon>复制内容</el-button>
            <el-button @click="handleOptimize">
              <el-icon class="mr-1"><RefreshRight /></el-icon>重新优化
            </el-button>
          </div>
        </div>

        <!-- 空状态 -->
        <el-card v-else class="text-center py-12">
          <el-icon class="text-4xl text-gray-300 mb-3"><MagicStick /></el-icon>
          <div class="text-sm text-gray-500">输入内容，选择优化类型，点击"开始 AI 优化"</div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import { useSEOStore } from "@/stores/seo";
import { storeToRefs } from "pinia";

const route = useRoute();
const seoStore = useSEOStore();
const { isOptimizing } = storeToRefs(seoStore);

const form = ref({
  content: route.query.content || "",
  title: route.query.title || "",
  keywords: route.query.keywords || "",
  optimization_type: "comprehensive",
});

const optimizationResult = ref(null);

const handleOptimize = async () => {
  const keywords = form.value.keywords
    .split(",")
    .map((k) => k.trim())
    .filter(Boolean);

  optimizationResult.value = await seoStore.optimize({
    content: form.value.content,
    title: form.value.title,
    keywords,
    optimization_type: form.value.optimization_type,
  });
};

const getGrade = (score) => {
  if (score >= 90) return "A";
  if (score >= 80) return "B";
  if (score >= 70) return "C";
  if (score >= 60) return "D";
  return "F";
};
</script>
```

---

## 五、部署方案

### 5.1 架构

```
                    ┌────────────────────┐
                    │    Vercel          │  ← 前端 SPA（免费）
                    │  (Vue 3 静态部署)   │
                    └─────────┬──────────┘
                              │ *.yourdomain.com
                              ▼
                    ┌────────────────────┐
                    │   Nginx 反向代理    │  ← SSL + 域名
                    │   (或 Cloudflare)  │
                    └─────────┬──────────┘
                              │
              ┌───────────────┴───────────────┐
              ▼                               ▼
    ┌─────────────────┐           ┌─────────────────┐
    │  Railway App    │           │  Railway DB     │
    │  (FastAPI 后端)  │           │  (PostgreSQL)   │
    │  ~$5/月          │           │  $5/月           │
    └─────────────────┘           └─────────────────┘
```

### 5.2 部署步骤

```bash
# 1. 后端部署（Railway）
git clone https://github.com/your-repo/Autograph.ai.git
cd Autograph.ai
# 在 Railway 导入，选择 PostgreSQL + 服务
railway init
railway up

# 2. 前端部署（Vercel）
cd frontend
vercel --prod

# 3. 环境变量配置
# 在 Railway 后台设置：
DATABASE_URL=postgresql://user:pass@host:5432/seo_saas
SECRET_KEY=随机字符串
DEFAULT_AI_MODEL=qwen
DASHSCOPE_API_KEY=你的key
```

### 5.3 成本估算

| 项目 | 服务 | 月成本 |
|------|------|--------|
| 前端部署 | Vercel（免费套餐） | ¥0 |
| 后端 | Railway（$5/月） | ¥35 |
| 数据库 | Railway PostgreSQL | ¥35 |
| 域名 | 阿里云/Cloudflare | ¥20 |
| **总计** | | **¥90/月** |

> 如果用户量增长，可迁移到更便宜的方案：前端 Vercel Pro（$20/月），后端 Railway Hobby（$4/月），数据库 Supabase Free。

---

## 六、开发计划（2 周）

### Week 1：核心功能

| 天 | 任务 | 交付物 |
|------|------|--------|
| Day 1-2 | 环境搭建 + 数据库迁移 | 新增 3 张表可用 |
| Day 3-4 | 后端 4 个路由（analyze/optimize/history/quota） | API 可调用 |
| Day 5-6 | 前端 SEOAnalyze 页面 + API 模块 | 页面可交互 |
| Day 7 | 前端 SEOOptimize 页面 | 完整优化流程 |

### Week 2：完善 + 上线

| 天 | 任务 | 交付物 |
|------|------|--------|
| Day 8-9 | 前端 SEOHistory 页面 + 设置页改造 | 历史+设置可用 |
| Day 10 | 支付/套餐流程（简化版：手动升级） | 套餐切换可用 |
| Day 11 | 部署上线 + 域名配置 | 线上可访问 |
| Day 12 | 配额系统完善 + 测试 | 系统稳定 |

### 里程碑

```
Day 1  → 数据库表创建完成
Day 4  → 后端 API 完成
Day 7  → 前端页面完成，可本地测试
Day 11 → 部署上线，公开访问
Day 14 → 收集用户反馈，准备迭代
```

---

## 七、技术风险与应对

| 风险 | 概率 | 影响 | 应对 |
|------|------|------|------|
| AI API 调用超时 | 🟡 中 | 🟡 中 | 加超时重试（3次）+ 错误提示 |
| 配额系统被绕过 | 🟡 中 | 🟡 中 | 后端严格校验，前端仅做展示 |
| 并发优化请求过多 | 🟡 中 | 🔴 高 | Railway Hobby 有连接限制，加请求队列 |
| SEO 分析规则需要持续更新 | 🟢 低 | 🟡 中 | 建立用户反馈机制，定期迭代 |
| 支付接入复杂 | 🟡 中 | 🟡 中 | MVP 阶段用手动升级（后台改 plan 字段） |

---

**文档版本**：v1.0  
**作者**：Claude Opus 4  
**日期**：2026-07-09
