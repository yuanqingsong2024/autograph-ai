# Autograph Content SDK

一个**轻量、解耦**的内容处理工具集，专注于 SEO 分析、内容质量评估、改写优化等垂直能力。

> **不是**一个通用 AI 网关（那是 LiteLLM 的领域），而是专注在"内容处理"这一层的 know-how。

## ✨ 特点

- **零框架依赖**：纯 Python 实现，不绑定 FastAPI/SQLAlchemy
- **注入式设计**：AIAdapter 可插拔，不依赖全局单例
- **可选持久化**：优化历史记录通过回调实现，可选 Redis/数据库
- **开箱即用**：无需复杂配置，5 行代码即可开始使用

## 📦 安装

```bash
pip install autograph-content
```

## 🚀 快速开始

### 基本使用（最简）

```python
from autograph_content import ContentOptimizer, ReadabilityAnalyzer, ContentAnalyzer
from autograph_content.adapters import QwenAdapter  # 或 OpenAIAdapter

# 1. 创建 AI 适配器（纯代码配置，不依赖环境变量）
adapter = QwenAdapter(
    api_key="sk-xxx",
    model="qwen-turbo"
)

# 2. 创建优化器（注入适配器）
optimizer = ContentOptimizer(ai_adapter=adapter)

# 3. 分析内容
result = await optimizer.analyze_content(
    content="你的文章内容...",
    title="文章标题",
    keywords=["关键词1", "关键词2"]
)

print(result['overall_score'])  # 85
print(result['suggestions'])     # [{'type': 'seo', 'message': '...', ...}]

# 4. AI 优化
optimized = await optimizer.optimize_content(
    content="你的文章内容...",
    optimization_type="comprehensive"  # seo/readability/comprehensive
)
print(optimized['optimized_content'])
```

### 仅用分析器（不调用 AI）

```python
from autograph_content import (
    ContentAnalyzer,
    ReadabilityAnalyzer,
    SentimentAnalyzer,
    SensitiveWordDetector,
    SEOScorer
)

# 基础统计
analyzer = ContentAnalyzer()
stats = analyzer.count_words("你好世界")
# → {'total_chars': 6, 'chinese_chars': 4, 'english_words': 0, ...}

# 可读性分析
readability = ReadabilityAnalyzer()
result = readability.analyze("你的内容...")
# → {'score': 85, 'level': 'moderate', 'issues': [...]}

# 情感分析
sentiment = SentimentAnalyzer()
result = sentiment.analyze("今天天气真好！")
# → {'sentiment': 'positive', 'score': 0.8, ...}

# 敏感词检测
detector = SensitiveWordDetector()
result = detector.detect("这是一段测试内容")
# → {'has_sensitive': False, 'count': 0, ...}

# SEO 评分
scorer = SEOScorer()
result = scorer.calculate_seo_score("内容", "标题", ["关键词"])
# → {'overall_score': 78, 'keyword_density': 85.0, ...}
```

### 使用内容改写器（ContentRewriter）

```python
from autograph_content import ContentRewriter
from autograph_content.adapters import OpenAIAdapter

adapter = OpenAIAdapter(api_key="sk-xxx", model="gpt-4o")
rewriter = ContentRewriter(ai_adapter=adapter)

# 改写风格
result = await rewriter.rewrite(
    content="专业、正式的表达方式",
    style="casual"  # professional/casual/formal/creative
)

# 扩写
result = await rewriter.expand(
    content="简短内容",
    target_length=500,
    expansion_type="detailed"  # detailed/examples/explanation
)

# 缩写/摘要
result = await rewriter.summarize(
    content="长篇大论...",
    target_length=200,
    summary_type="concise"  # concise/key_points/abstract
)

# 翻译
result = await rewriter.translate(
    content="Hello World",
    target_language="zh"
)
```

## 🔌 可选回调（保存优化历史）

如果需要保存优化历史，提供一个回调函数：

```python
from autograph_content import ContentOptimizer
from autograph_content.adapters import QwenAdapter

# 回调函数：接收优化结果，保存到数据库/文件/Redis
async def save_history_callback(result: dict):
    # result 包含：
    # {
    #     'optimized_content': "...",
    #     'original_content': "...",
    #     'before_score': 72,
    #     'after_score': 91,
    #     'improvement': 19,
    #     'tokens_used': 500,
    #     'cost': 0.02
    # }
    print(f"✅ 优化完成: {result['improvement']}分改进")
    # 这里可以保存到数据库...

adapter = QwenAdapter(api_key="sk-xxx", model="qwen-turbo")
optimizer = ContentOptimizer(
    ai_adapter=adapter,
    history_callback=save_history_callback  # 可选
)

# 使用时会自动调用回调
result = await optimizer.optimize_content("内容...")
```

如果不需要持久化，直接不传 `history_callback` 即可。

## 📊 输出示例

### 分析结果示例

```json
{
  "overall_score": 85,
  "overall_grade": "B",
  "seo": {
    "score": 88,
    "suggestions": [...]
  },
  "readability": {
    "score": 82,
    "level": "moderate",
    "issues": ["平均句长过长（26词）"]
  },
  "sentiment": {
    "sentiment": "positive",
    "score": 0.8,
    "confidence": 0.7
  },
  "sensitive": {
    "has_sensitive": false,
    "count": 0
  },
  "suggestions": [
    {
      "type": "readability",
      "priority": "medium",
      "message": "平均句长过长（26词），建议控制在20词以内",
      "action": "优化可读性"
    }
  ],
  "summary": "内容质量良好（85分），有1个重要问题建议优化"
}
```

### 优化结果示例

```json
{
  "success": true,
  "optimized_content": "优化后的内容...",
  "original_content": "原始内容...",
  "optimization_type": "comprehensive",
  "before_score": 72,
  "after_score": 91,
  "improvement": 19,
  "tokens_used": 500,
  "cost": 0.02
}
```

## 🏗️ 架构说明

```
autograph_content/
├── adapters/          # AI 适配器层（注入式，可替换）
│   ├── base.py        # 基类定义
│   ├── qwen.py        # 通义千问
│   ├── openai.py      # OpenAI / DeepSeek / Moonshot
│   └── wenxin.py      # 文心一言
│
├── analyzers/         # 分析器（纯计算，零依赖）
│   ├── content.py     # ContentAnalyzer
│   ├── readability.py # ReadabilityAnalyzer
│   ├── sentiment.py   # SentimentAnalyzer
│   ├── sensitive.py   # SensitiveWordDetector
│   └── seo.py         # SEOScorer
│
├── optimizers/        # 优化器
│   ├── content.py     # ContentOptimizer
│   └── rewriter.py    # ContentRewriter
│
├── models/            # 数据模型
│   ├── result.py      # 响应模型
│   └── history.py     # 优化历史模型
│
└── __init__.py
```

## 🎯 使用场景

| 场景 | 推荐工具 | 说明 |
|------|---------|------|
| **SEO 内容优化** | `ContentOptimizer` | 分析 + AI 优化 SEO |
| **自媒体内容改写** | `ContentRewriter` | 改写/扩写/缩写/翻译 |
| **敏感词初筛** | `SensitiveWordDetector` | 内容发布前的安全检查 |
| **内容质量预览** | `ReadabilityAnalyzer` | 评估可读性等级 |
| **纯本地分析** | `SEOScorer` + `ContentAnalyzer` | 不调用 AI，只做统计分析 |

## 🤝 和原项目的对比

| 对比项 | 原项目 (`backend/services/`) | SDK (`autograph_content_sdk/`) |
|--------|---------------------------|------------------------------|
| **依赖** | FastAPI + SQLAlchemy + 数据库 | 纯 Python，零框架依赖 |
| **配置方式** | 环境变量 + 数据库 | 纯代码注入 |
| **全局状态** | `get_model_manager()` 单例 | 无全局状态 |
| **历史记录** | 强绑定数据库 | 可选回调 |
| **AI 适配器** | 耦合在 `services/ai_adapters/` | 独立 `adapters/` 包 |
| **部署方式** | 作为后端服务 | 作为 Python 库引用 |
| **适用范围** | 仅本项目内部 | 任何 Python 项目 |

## 📝 更新日志

### v0.1.0 (2026-07-06)
- ✅ 从原项目解耦 `ContentOptimizer` / `ContentRewriter`
- ✅ AIAdapter 注入式设计
- ✅ 可选历史记录回调
- ✅ 完整示例代码

---

**License**: MIT  
**Issues**: 提交到原项目 issues
