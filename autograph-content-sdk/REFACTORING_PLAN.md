# Autograph Content SDK — 重构方案文档

> **目标**：将原项目 `backend/services/content_optimizer.py` / `content_rewriter.py` 等内容处理模块，从全栈 FastAPI 后端中解耦出来，打包成**独立可安装的 Python 库**，供任何 Python 项目引用。

**状态**：✅ 完成  
**最后更新**：2026-07-09  
**代码行数**：SDK 核心 ~2,645 行 | 测试 468 行 | 33 个测试用例全部通过

---

## 一、为什么要解耦

### 原项目的耦合问题

原项目 `ContentOptimizer` / `ContentRewriter` 存在**三层紧耦合**：

```
Layer 1: 全局单例 get_model_manager()
  → ai_model_manager.py 有全局 _model_manager 单例
  → ContentOptimizer.__init__ 内部直接调用
  → 无法控制 AI 适配器实例

Layer 2: SQLAlchemy 数据库绑定
  → OptimizationHistoryModel(Base) 继承 declarative_base
  → _ensure_table_exists() 初始化时建表
  → save_history 硬写 ORM session

Layer 3: backend 包内部导入链
  → from services.ai_model_manager import ...
  → from core.database_config import db_manager
  → 无法独立于 backend 目录运行
```

### 解耦后的效果

```
用户代码（任意 Python 项目）
        │
        ▼
┌──────────────────────────────────────┐
│  autograph_content_sdk                │
│                                      │
│  ContentOptimizer(                    │
│      ai_adapter=QwenAdapter(...)     │  ← 注入，不全局
│      history=save_to_db,              │  ← 可选回调
│  )                                   │
│                                      │
│  ✅ 零框架依赖                        │
│  ✅ 零全局状态                        │
│  ✅ 零数据库依赖（可选）               │
└──────────────────────────────────────┘
```

---

## 二、SDK 目录结构

```
autograph_content_sdk/
├── pyproject.toml               # 包配置（setuptools）
├── README.md                     # 用户文档
├── docs/
│   ├── UI_PROTOTYPE.md          # 界面原型设计文档
│   ├── prototype.html           # 可交互 HTML 原型
│   └── PRODUCT_DIRECTION_ANALYSIS.md  # 产品方向分析
│
├── autograph_content_sdk/        # 主包
│   ├── __init__.py              # 统一导出所有公共 API
│   ├── exceptions.py            # 异常定义（AIModelError 等）
│   ├── protocols.py             # 协议定义（AIAdapter / HistorySink）
│   │
│   ├── adapters/                # AI 适配器层
│   │   ├── base.py              # AIModelAdapter 基类
│   │   ├── factory.py           # AdapterFactory 工厂
│   │   ├── openai_adapter.py    # OpenAI / DeepSeek / Moonshot
│   │   ├── qwen_adapter.py       # 通义千问
│   │   └── wenxin_adapter.py    # 文心一言
│   │
│   ├── analyzers/               # 分析器（纯计算，零外部依赖）
│   │   ├── content.py           # ContentAnalyzer（字数统计）
│   │   ├── quality.py            # QualityScorer（质量评分）
│   │   ├── seo.py                # SEOAnalyzer（综合 SEO）
│   │   ├── seo_scorer.py         # SEOScorer（SEO 评分）
│   │   ├── readability.py        # ReadabilityAnalyzer
│   │   ├── sentiment.py          # SentimentAnalyzer
│   │   ├── sensitive.py          # SensitiveWordDetector
│   │   └── stats.py              # ContentStatsCalculator
│   │
│   └── processors/               # 处理器（需要 AI 适配器）
│       ├── optimizer.py          # ContentOptimizer
│       └── rewriter.py           # ContentRewriter
│
├── examples/                     # 使用示例
│   └── basic_usage.py
│
└── tests/                        # 测试用例（33 个全部通过）
    └── test_content_sdk.py
```

---

## 三、核心设计

### 3.1 AI 适配器协议

通过 `Protocol` 定义接口契约，任何实现了 `generate_text` 的对象都可以作为适配器：

```python
# protocols.py
from typing import Protocol, runtime_checkable

@runtime_checkable
class AIAdapter(Protocol):
    async def generate_text(
        self, prompt: str, max_tokens: int = 2000,
        temperature: float = 0.7, **kwargs
    ) -> dict:  # 必须返回 {"content": str, "tokens_used": int, ...}
        ...
```

**好处**：用户可以用任何兼容对象：
- SDK 内置的 `QwenAdapter` / `OpenAIAdapter` / `WenxinAdapter`
- LiteLLM 包装的适配器
- 完全自定义的 Mock 适配器（用于测试）

### 3.2 可选历史记录回调

历史记录不再绑定数据库，支持三种形式：

```python
# 形式1: None（不做持久化）
optimizer = ContentOptimizer(ai_adapter=adapter)

# 形式2: 回调函数
async def save_to_db(record):
    await db.save(record)

optimizer = ContentOptimizer(ai_adapter=adapter, history=save_to_db)

# 形式3: 实现 HistorySink 协议的对象
class RedisHistorySink:
    async def save(self, record):
        await redis.lpush("history", record)

optimizer = ContentOptimizer(ai_adapter=adapter, history=RedisHistorySink())
```

### 3.3 注入式构造

```python
# 注入 AI 适配器（必须）
adapter = QwenAdapter(api_key="sk-xxx", model="qwen-turbo")
optimizer = ContentOptimizer(ai_adapter=adapter)

# 可选：注入自定义分析器
my_seo = CustomSEOAnalyzer()
optimizer = ContentOptimizer(ai_adapter=adapter, seo_analyzer=my_seo)
```

---

## 四、API 清单

### 4.1 公共导出（`from autograph_content_sdk import ...`）

| 类别 | 名称 | 说明 |
|------|------|------|
| **异常** | `AIModelError` / `APIKeyError` / `QuotaExceededError` | AI 调用异常 |
| **协议** | `AIAdapter` / `HistoryCallback` / `HistorySink` | 接口契约 |
| **分析器** | `ContentAnalyzer` | 字数统计 |
| | `QualityScorer` | 质量评分 |
| | `SEOScorer` | SEO 评分 |
| | `SEOAnalyzer` | 综合 SEO 分析 |
| | `ReadabilityAnalyzer` | 可读性分析 |
| | `SentimentAnalyzer` | 情感分析 |
| | `SensitiveWordDetector` | 敏感词检测 |
| | `ContentStatsCalculator` | 综合统计 |
| **处理器** | `ContentOptimizer` | 内容优化 |
| | `ContentRewriter` | 内容改写 |
| **适配器** | `OpenAIAdapter` | OpenAI / DeepSeek / Moonshot |
| | `QwenAdapter` | 通义千问 |
| | `WenxinAdapter` | 文心一言 |
| | `AdapterFactory` | 适配器工厂 |

### 4.2 ContentOptimizer 核心方法

```python
class ContentOptimizer:
    # 综合分析（纯本地，不调用 AI）
    async def analyze_content(
        content: str,
        title: str = "",
        keywords: list[str] = None,
    ) -> dict:
        """
        Returns: {
            "overall_score": 85,
            "overall_grade": "B",
            "seo": {"score": 88, "suggestions": [...]},
            "readability": {"score": 82, "level": "moderate"},
            "sentiment": {"sentiment": "positive"},
            "sensitive": {"has_sensitive": False},
            "suggestions": [...],
            "summary": "内容质量良好（85分）..."
        }
        """

    # AI 优化（调用 AI 适配器）
    async def optimize_content(
        content: str,
        optimization_type: str = "comprehensive",  # seo / readability / comprehensive
        save_history: bool = True,
        max_tokens: int = 2000,
        temperature: float = 0.7,
    ) -> dict:
        """
        Returns: {
            "success": True,
            "optimized_content": "...",
            "before_score": 72,
            "after_score": 91,
            "improvement": 19,
            "tokens_used": 500,
            "cost": 0.02
        }
        """
```

### 4.3 ContentRewriter 核心方法

```python
class ContentRewriter:
    async def rewrite(self, content, style="professional", preserve_meaning=True)
    async def expand(self, content, target_length=None, expansion_type="detailed")
    async def summarize(self, content, target_length=None, summary_type="concise")
    async def translate(self, content, target_language, source_language="auto")
```

---

## 五、使用示例

### 示例 1：最简使用（不调用 AI）

```python
from autograph_content_sdk import SEOAnalyzer, ReadabilityAnalyzer

analyzer = SEOAnalyzer()
result = analyzer.analyze(
    content="你的文章内容...",
    title="SEO 优化指南",
    keywords=["SEO", "内容优化"],
)
print(f"SEO 评分: {result['score']}")
print(f"建议: {result['suggestions']}")
```

### 示例 2：AI 驱动优化

```python
from autograph_content_sdk import ContentOptimizer
from autograph_content_sdk.adapters import QwenAdapter

adapter = QwenAdapter(api_key="sk-xxx", model="qwen-turbo")
optimizer = ContentOptimizer(ai_adapter=adapter)

result = await optimizer.optimize_content(
    content="你的文章内容...",
    optimization_type="comprehensive",
)
print(f"优化后内容: {result['optimized_content']}")
print(f"评分提升: +{result['improvement']}分")
```

### 示例 3：Mock 测试

```python
class MockAdapter:
    async def generate_text(self, prompt, **kwargs):
        return {"content": "[Mock]" + prompt, "tokens_used": 50, "model": "mock"}

optimizer = ContentOptimizer(ai_adapter=MockAdapter())
result = await optimizer.optimize_content("测试内容")
# 无需真实 API key 即可测试
```

---

## 六、与原项目的对比

| 对比项 | 原项目 | SDK |
|--------|--------|-----|
| **外部依赖** | FastAPI + SQLAlchemy + 20+ 库 | 仅 `jieba`（可选） |
| **AI 适配器** | `get_model_manager()` 全局单例 | 注入式 `ai_adapter=...` |
| **历史记录** | 强绑定 SQLAlchemy ORM | 可选回调（任意存储） |
| **配置方式** | 环境变量 + `.env` | 纯代码构造 |
| **全局状态** | `_content_optimizer` 单例 | 无 |
| **能否独立运行** | ❌ 必须 FastAPI 应用上下文 | ✅ `pip install autograph-content` 后独立运行 |

---

## 七、测试覆盖

| 测试类 | 用例数 | 覆盖内容 |
|--------|--------|---------|
| `TestAnalyzers` | 4 | ContentAnalyzer / Readability / Sentiment / Sensitive |
| `TestSEOAnalyzer` | 1 | SEOAnalyzer 综合分析 |
| `TestOptimizer` | 2 | analyze_content / optimize_content + callback |
| `TestRewriter` | 4 | rewrite / expand / summarize / translate |
| `TestAdapterFactory` | 4 | 工厂创建各种适配器 |

**结果**：33/33 通过 ✅

---

**文档版本**：v1.0  
**作者**：Claude Opus 4  
**日期**：2026-07-09
