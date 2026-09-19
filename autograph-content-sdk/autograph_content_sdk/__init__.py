"""
Autograph Content SDK

轻量、解耦的内容处理工具集。
专注 SEO 分析、内容质量评估、改写优化等垂直能力。
"""
from autograph_content_sdk.exceptions import (
    AIModelError,
    APIKeyError,
    QuotaExceededError,
    ModelNotFoundError,
    RateLimitError,
    AnalysisError,
)
from autograph_content_sdk.protocols import AIAdapter, ChatCapable, ImageCapable, HistoryCallback, HistorySink

# Analyzers (pure, zero external deps beyond jieba)
from autograph_content_sdk.analyzers.content import ContentAnalyzer
from autograph_content_sdk.analyzers.quality import QualityScorer
from autograph_content_sdk.analyzers.seo_scorer import SEOScorer
from autograph_content_sdk.analyzers.seo import SEOAnalyzer
from autograph_content_sdk.analyzers.readability import ReadabilityAnalyzer
from autograph_content_sdk.analyzers.sentiment import SentimentAnalyzer
from autograph_content_sdk.analyzers.sensitive import (
    DEFAULT_SENSITIVE_RULES,
    SensitiveWordDetector,
)
from autograph_content_sdk.analyzers.stats import ContentStatsCalculator
from autograph_content_sdk.analyzers.conversion_checker import ConversionChecker

# Processors (need AI adapter injection)
from autograph_content_sdk.processors.optimizer import ContentOptimizer
from autograph_content_sdk.processors.rewriter import ContentRewriter
from autograph_content_sdk.processors.generator import ContentGenerator
from autograph_content_sdk.processors.marketing_generator import MarketingGenerator

# Adapters
from autograph_content_sdk.adapters.base import AIModelAdapter
from autograph_content_sdk.adapters.factory import AdapterFactory
from autograph_content_sdk.adapters.openai_adapter import OpenAIAdapter
from autograph_content_sdk.adapters.qwen_adapter import QwenAdapter
from autograph_content_sdk.adapters.wenxin_adapter import WenxinAdapter

__version__ = "0.1.0"

__all__ = [
    # Version
    "__version__",

    # Exceptions
    "AIModelError",
    "APIKeyError",
    "QuotaExceededError",
    "ModelNotFoundError",
    "RateLimitError",
    "AnalysisError",

    # Protocols
    "AIAdapter",
    "ChatCapable",
    "ImageCapable",
    "HistoryCallback",
    "HistorySink",

    # Analyzers
    "ContentAnalyzer",
    "QualityScorer",
    "SEOScorer",
    "SEOAnalyzer",
    "ReadabilityAnalyzer",
    "SentimentAnalyzer",
    "SensitiveWordDetector",
    "DEFAULT_SENSITIVE_RULES",
    "ContentStatsCalculator",
    "ConversionChecker",

    # Processors
    "ContentOptimizer",
    "ContentRewriter",
    "ContentGenerator",
    "MarketingGenerator",

    # Adapters
    "AIModelAdapter",
    "AdapterFactory",
    "OpenAIAdapter",
    "QwenAdapter",
    "WenxinAdapter",
]
