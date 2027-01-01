#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Autograph AI 后端服务入口

微信公众号自动发文系统 API
"""

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from backend.middleware.auth_middleware import get_current_user
import uvicorn
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from pathlib import Path
import os
import sys
import logging
import asyncio
from datetime import datetime
from typing import Any
import json
import uuid

# =============================================================================
# 环境初始化
# =============================================================================

# 加载环境变量
load_dotenv()

# 统一路径处理：确保 backend 目录在 sys.path 中
BACKEND_DIR = Path(__file__).parent.resolve()
PROJECT_ROOT = BACKEND_DIR.parent

# 添加路径以支持从项目根目录或 backend 目录运行
for path in [str(BACKEND_DIR), str(PROJECT_ROOT)]:
    if path not in sys.path:
        sys.path.insert(0, path)

# =============================================================================
# 日志和监控初始化
# =============================================================================

from backend.core.logging_config import setup_logging
from backend.core.monitoring import get_monitoring_service
from backend.core.sentry_config import init_sentry

setup_logging(
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    log_file_path=os.getenv("LOG_FILE_PATH", "./logs/autograph.log"),
    log_file_enabled=os.getenv("LOG_FILE_ENABLED", "true").lower() == "true",
    log_json_format=os.getenv("LOG_JSON_FORMAT", "false").lower() == "true",
    max_file_size=int(os.getenv("LOG_FILE_MAX_SIZE", "100")),
    backup_count=int(os.getenv("LOG_FILE_BACKUP_COUNT", "10"))
)

logger = logging.getLogger(__name__)

sentry = init_sentry()
if sentry:
    logger.info("Sentry 监控已初始化")
else:
    logger.info("Sentry 监控未启用（未配置 SENTRY_DSN）")

monitoring_service = get_monitoring_service()

# =============================================================================
# 路由导入
# =============================================================================

logger = logging.getLogger(__name__)
from backend.routers import (
    config,
    publishing,
    ai_generation,
    data_collection,
    statistics,
    notification,
    auth,
    templates,
    versions,
    ai_models,
    ai_providers,   # 新：供应商分层配置
    api_keys,
    usage_and_cost,
    content_optimization,
    content_rewriting,
    content,  # 内容管理路由
    dashboard,  # Dashboard 聚合接口
    brand,  # 品牌档案 CRUD
    batch_operations,
    api_config,
    monitoring,
    crawler_monitoring,
    trending,
    file_storage,
    sort_order,
    crawler_management,
    temp_results,
    workflows,
    rank_tracking,
    recommendations,  # 推荐系统（空实现，保持前端兼容）
)
from backend.routers.seo_api_config import router as seo_api_config_router
# 未注册路由（按需启用）
from backend.routers import (
    geo,
    geo_promotion,
    keyword_research,
    technical_seo,
    citation_tracker,
    website_audit,
    brand_profiles,
    marketing,
    seo_keywords,
    seo_competitors,
    seo_dashboard,
    workspace,
    workspace_import,
    geo_dashboard,
    geo_eeat,
    geo_brief,
    admin,
    billing,
    diagnosis_bookings,
    report_export,
    storage,
    gsc_auth,
    geo_audit,
    team_collaboration,
    competitor_analysis,
    share_link,
)
# user_profile 路由（router 内部已有 prefix="/api/v1/user"，注册时不加额外 prefix）
from backend.routers.user_profile import router as user_profile_router
from backend.core.database_config import db_manager

logger.info("✅ 路由模块加载完成")


class MigrationStartupError(RuntimeError):
    """Raised when production starts with an invalid Alembic schema state."""


def _migration_validation_environment():
    from backend.core.settings import settings
    return settings.environment


def _read_alembic_state():
    """Read database and migration-script revisions without running migrations."""
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from alembic.script import ScriptDirectory

    alembic_config = Config(str(BACKEND_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(alembic_config)
    with db_manager.engine.connect() as connection:
        context = MigrationContext.configure(connection)
        return set(context.get_current_heads()), set(script.get_heads())


def validate_production_migrations():
    """Fail production startup unless the database is exactly at one Alembic head."""
    if _migration_validation_environment() in {"development", "testing"}:
        return

    try:
        current_heads, migration_heads = _read_alembic_state()
    except Exception as exc:
        raise MigrationStartupError(
            f"unable to read Alembic migration state: {exc}"
        ) from exc

    if len(migration_heads) > 1:
        raise MigrationStartupError(
            f"multiple Alembic heads detected: {sorted(migration_heads)}"
        )
    if not current_heads:
        raise MigrationStartupError("current revision is missing from the database")
    if current_heads != migration_heads:
        raise MigrationStartupError(
            f"database is not at Alembic head (current={sorted(current_heads)}, "
            f"head={sorted(migration_heads)})"
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    
    启动时：
    - 测试数据库连接
    - 初始化并启动热门话题后台调度器
    
    关闭时：
    - 停止后台调度器
    
    Requirements: 1.1, 2.1
    """
    # 获取日志记录器
    startup_logger = logging.getLogger(__name__)
    
    # 启动时测试数据库连接
    if db_manager.test_connection():
        logger.info("✅ 数据库连接正常")
        startup_logger.info("数据库连接正常")
    else:
        logger.error("❌ 数据库连接失败")
        startup_logger.error("数据库连接失败")

    # 启动时加载定价配置（fail-fast）
    # pricing.json 缺失或解析失败时直接抛错终止启动，
    # 绝不允许静默回退到硬编码旧价造成口径分裂。
    from backend.services.billing.pricing_service import get_pricing_service
    pricing = get_pricing_service()
    startup_logger.info(
        "定价配置加载完成：%d 档套餐（来源 pricing.json）", len(pricing.get_plans())
    )

    # P2 批次 2 丙（架构 §17.4.1-b）：历史库缺列自愈（无条件执行，先于 create_all）
    #  必须在 create_all 之前：否则 create_all 按当前模型建出带新列的表 →
    #    ensure_schema 永远判「列已存在」→ 自愈形同虚设；
    #  必须在 rebuild_cache_from_db 之前：缓存重建读 quota_usage / saved_keywords，
    #    历史库缺列会导致重建失败；
    #  生产环境也必须生效（历史库 = 生产库）→ 不放 development/testing 分支。
    # db_manager 来自模块级 :135（同一份，勿重复局部 import 造成遮蔽）
    from backend.core.schema_bootstrap import ensure_schema

    try:
        with db_manager.engine.begin() as conn:  # begin() 自动提交，方言中立
            _applied_schema_ddl = ensure_schema(conn)
        if _applied_schema_ddl:
            startup_logger.info("schema 自愈执行 DDL: %s", _applied_schema_ddl)
        else:
            startup_logger.info("schema 自愈检查通过（无缺列）")
    except Exception as exc:
        # 自愈失败必须 fail-fast（继续跑 = 带着缺陷跑，额度静默失效）
        startup_logger.error("schema 自愈失败: %s", exc, exc_info=True)
        raise

    # PM 决策 32 选乙（AC-40）：启动重建 quota 缓存（memory/redis 通用）——
    # 从 quota_usage 聚合月度累计回填缓存，进程重启不丢额度、不白拿满额。
    # 在事件循环内 await（不能在 get_quota_engine 里 asyncio.run，会崩循环）。
    try:
        from backend.services.quota_engine import get_quota_engine
        engine = get_quota_engine()
        n = await engine.rebuild_cache_from_db()
        startup_logger.info("quota 缓存启动重建完成（回填 %d 个 key）", n)
    except Exception as exc:
        startup_logger.warning("quota 缓存启动重建失败（回退空缓存）: %s", exc)

    # 仅在开发/测试环境允许自动建表；生产环境必须在部署阶段执行 Alembic。
    from backend.core.settings import settings
    if settings.environment in {"development", "testing"}:
        try:
            from backend.core.database import init_database
            init_database()
        except Exception as exc:
            startup_logger.error(f"数据库表初始化失败: {exc}", exc_info=True)
    else:
        startup_logger.info("生产环境跳过 create_all，请先执行 alembic upgrade head")
        validate_production_migrations()
    
    # 启动采样队列后台运行器（BE-3/C-S4 根因修复）
    # 必须无条件启动（放在热门话题调度器的 SKIP_SCHEDULER / early-return 之前）：
    # 此前 run_sampling_worker 只在 __main__ 调用，应用启动从不拾取 queued 运行，
    # 导致采样/追踪器运行永久「排队中」（幽灵运行）。
    _sampling_queue_task = None
    _sampling_queue_stop = None
    try:
        from backend.workers.sampling_queue_runner import is_worker_enabled, sampling_queue_loop

        if is_worker_enabled():
            _sampling_queue_stop = asyncio.Event()
            _sampling_queue_task = asyncio.create_task(sampling_queue_loop(_sampling_queue_stop))
            startup_logger.info("✅ 采样队列后台运行器已启动（拾取 queued 运行 + 幽灵回收）")
        else:
            startup_logger.info("采样队列后台运行器未启用（SAMPLING_WORKER_ENABLED 关闭）")
    except Exception as e:
        startup_logger.error("⚠️ 采样队列后台运行器启动失败: %s", e, exc_info=True)

    async def _stop_sampling_queue() -> None:
        """停止采样队列运行器（early-return 与最终清理共用）。"""
        if _sampling_queue_stop is not None:
            _sampling_queue_stop.set()
        if _sampling_queue_task is not None:
            _sampling_queue_task.cancel()
            try:
                await _sampling_queue_task
            except asyncio.CancelledError:
                pass
            startup_logger.info("采样队列后台运行器已停止")

    # 初始化热门话题后台调度器
    scheduler = None
    unified_adapter = None
    try:
        # 导入调度器和服务
        try:
            from backend.services.background_scheduler import init_scheduler, shutdown_scheduler
            from backend.services.collectors.unified_trending_adapter import init_unified_adapter
            from repositories.trending_repository import init_trending_repository
        except ImportError:
            from backend.services.background_scheduler import init_scheduler, shutdown_scheduler
            from backend.services.collectors.unified_trending_adapter import init_unified_adapter
            from backend.repositories.trending_repository import init_trending_repository

        if os.getenv("SKIP_SCHEDULER"):
            startup_logger.info("Skipping scheduler initialization (SKIP_SCHEDULER is set)")
            # ⛔ 不停止采样队列运行器：SKIP_SCHEDULER 的语义是「不启动会主动打外部 API
            # 的定时任务」（热门话题/趋势刷新）。采样队列 worker 只处理**用户主动发起**的
            # 采样/追踪器运行，不主动访问外部站点；若在此处把它停掉，测试版
            # （SKIP_SCHEDULER=true）会重新出现 C-S4「运行永久排队中」。
            # 若确需关闭采样 worker，请用独立的 SAMPLING_WORKER_ENABLED=0。
            yield
            return

        # QA R2: 启动时默认不访问外部站点（Reddit/Google Trends 等）。
        # 需要后台定时刷新时显式设置 TRENDING_SCHEDULER_ENABLED=1。
        if os.getenv("TRENDING_SCHEDULER_ENABLED", "").strip().lower() not in ("1", "true", "yes", "on"):
            startup_logger.info("热门话题后台调度器未启用（设置 TRENDING_SCHEDULER_ENABLED=1 开启），启动不访问外部数据源")
            # 同上：热门话题调度器关闭 ≠ 采样队列 worker 关闭（见 SKIP_SCHEDULER 分支注释）
            yield
            return

        # 初始化 TrendingRepository（数据库访问层）
        trending_repository = init_trending_repository()
        startup_logger.info("TrendingRepository 初始化完成")

        # 初始化统一数据源适配器
        unified_adapter = await init_unified_adapter()
        startup_logger.info("统一热点话题适配器初始化完成")

        # 定义刷新回调函数（使用新的统一适配器）
        async def refresh_callback():
            """
            后台刷新回调函数

            从多个数据源获取数据并更新数据库
            """
            startup_logger.info("后台调度器：开始刷新热门话题数据到数据库")
            try:
                topics = await unified_adapter.get_mixed_trending(limit=50)
                # 保存到数据库（QA R2: 仓储无 save_topic，使用批量 upsert_topics）
                await trending_repository.upsert_topics([t.to_dict() for t in topics])
                startup_logger.info(
                    f"后台调度器：刷新完成，获取 {len(topics)} 个话题"
                )
                return {"topics_count": len(topics)}
            except Exception as e:
                startup_logger.error(f"刷新话题失败: {e}")
                return {"error": str(e)}

        # 获取刷新间隔配置（默认 30 分钟）
        refresh_interval = int(os.getenv('TRENDING_REFRESH_INTERVAL', '1800'))

        # 初始化并启动调度器
        scheduler = await init_scheduler(
            refresh_callback=refresh_callback,
            interval=refresh_interval,
            auto_start=True,
            repository=trending_repository
        )

        logger.info(f"✅ 热门话题后台调度器已启动（刷新间隔: {refresh_interval}秒）")
        startup_logger.info(f"热门话题后台调度器已启动，刷新间隔: {refresh_interval}秒")

    except Exception as e:
        logger.error(f"⚠️ 热门话题后台调度器启动失败: {str(e)}")
        startup_logger.warning(f"热门话题后台调度器启动失败: {str(e)}", exc_info=True)

    yield

    # 关闭时的清理工作
    startup_logger.info("应用正在关闭，开始清理资源...")

    # 停止采样队列后台运行器
    await _stop_sampling_queue()

    # 停止后台调度器
    if scheduler:
        try:
            await shutdown_scheduler()
            logger.info("✅ 热门话题后台调度器已停止")
            startup_logger.info("热门话题后台调度器已停止")
        except Exception as e:
            logger.warning(f"⚠️ 停止调度器时出错: {str(e)}")
            startup_logger.error(f"停止调度器时出错: {str(e)}")
    
    startup_logger.info("应用清理完成")

# 创建FastAPI应用
app = FastAPI(
    title="Autograph AI API",
    description="微信公众号自动发文系统 API",
    version="1.0.0",
    lifespan=lifespan
)

# 获取日志记录器
error_logger = logging.getLogger(__name__)

# ==================== 全局异常处理器 ====================
# Validates: Requirements 4.2, 6.4

# 导入自定义异常类
try:
    from models.api_response import (
        ConfigError, 
        ConfigValidationError, 
        ServiceError, 
        DatabaseError,
        ErrorCode,
        APIResponse
    )
except ImportError:
    from backend.models.api_response import (
        ConfigError, 
        ConfigValidationError, 
        ServiceError, 
        DatabaseError,
        ErrorCode,
        APIResponse
    )


@app.exception_handler(ConfigError)
async def config_error_handler(request: Request, exc: ConfigError):
    """
    配置错误全局处理器
    
    处理所有ConfigError异常，返回统一格式的错误响应
    Validates: Requirements 4.2, 6.4
    """
    error_logger.error(
        f"ConfigError: {exc.code.value} - {exc.message}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "error_code": exc.code.value,
            "details": exc.details
        }
    )
    
    return JSONResponse(
        status_code=exc.get_http_status(),
        content=exc.to_dict()
    )


@app.exception_handler(ConfigValidationError)
async def config_validation_error_handler(request: Request, exc: ConfigValidationError):
    """
    配置验证错误全局处理器
    
    处理所有ConfigValidationError异常，返回统一格式的错误响应
    Validates: Requirements 4.2, 6.4
    """
    error_logger.warning(
        f"ConfigValidationError: {exc.error_code.value} - {exc.message}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "error_code": exc.error_code.value,
            "field": exc.field
        }
    )
    
    response_data = {
        "status": "error",
        "error_code": exc.error_code.value,
        "message": exc.message,
        "timestamp": datetime.now().isoformat()
    }
    
    if exc.field:
        response_data["data"] = {"field": exc.field}
    
    return JSONResponse(
        status_code=exc.get_http_status(),
        content=response_data
    )


@app.exception_handler(ServiceError)
async def service_error_handler(request: Request, exc: ServiceError):
    """
    服务调用错误全局处理器
    
    处理所有ServiceError异常，返回统一格式的错误响应
    Validates: Requirements 4.2, 6.4
    """
    error_logger.error(
        f"ServiceError: {exc.service} - {exc.code.value} - {exc.message}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "service": exc.service,
            "error_code": exc.code.value,
            "details": exc.details
        }
    )
    
    return JSONResponse(
        status_code=exc.get_http_status(),
        content={
            "status": "error",
            "error_code": exc.code.value,
            "message": exc.message,
            "data": {"service": exc.service},
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(DatabaseError)
async def database_error_handler(request: Request, exc: DatabaseError):
    """
    数据库错误全局处理器
    
    处理所有DatabaseError异常，返回统一格式的错误响应
    注意：不向用户暴露数据库操作细节
    Validates: Requirements 4.2, 6.4
    """
    error_logger.error(
        f"DatabaseError: {exc.operation} - {exc.message}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "operation": exc.operation,
            "details": exc.details
        }
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error_code": ErrorCode.DATABASE_ERROR.value,
            "message": "数据库操作失败，请稍后重试",
            "timestamp": datetime.now().isoformat()
        }
    )


# BE-2（走查 A-S2/C-S1/C-S2）统一错误契约：
# FastAPI 默认 RequestValidationError 处理器会把 errors() 的 dict 列表原样塞进
# detail 字段（422 → {"detail":[{"type":...,"loc":[...],"msg":...}, ...]}），
# 前端 error-handler.ts 读 data.detail（list/dict）插值 → String() 得到
# "[object Object],[object Object]"。这里拦截它，转成可读中文，且不再回传 dict/list。
from fastapi.exceptions import RequestValidationError


def _serialize_error_detail(detail: Any) -> str:
    """把任意类型的错误详情序列化成可读单行文字（绝不返回 dict/list）。

    dict/list 统一转成 "k=v; k2=v2" 形态的字符串，避免前端 String() 出
    "[object Object]"。用于 HTTPException.detail、AppException.details 等
    所有会被前端渲染的字段。
    """
    if detail is None:
        return ""
    if isinstance(detail, str):
        return detail
    if isinstance(detail, (dict, list)):
        try:
            parts = []
            if isinstance(detail, dict):
                for key, value in detail.items():
                    # 嵌套 dict/list 继续递归展开成文字
                    parts.append(f"{key}={_serialize_error_detail(value)}")
            else:
                for item in detail:
                    parts.append(_serialize_error_detail(item))
            return "; ".join(p for p in parts if p)
        except Exception:
            return json.dumps(detail, ensure_ascii=False, default=str)
    return str(detail)


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(request: Request, exc: RequestValidationError):
    """把请求体/查询参数校验失败（422）转成可读中文，不回传 errors() 的 dict 列表。

    根因（A-S2/C-S2 表面现象）：FastAPI 默认该异常返回
    {"detail": [ {...}, {...} ]}，前端把它渲染成 [object Object]。
    真实字段级原因由 _format_validation_errors 拼成中文可读文案。
    """
    errors = exc.errors()
    field_msgs = []
    field_to_cn = {
        "missing": "缺失",
        "list_type": "应为列表",
        "string_type": "应为字符串",
        "int_type": "应为整数",
        "bool_type": "应为布尔值",
        "json_invalid": "JSON 格式无效",
    }
    for err in errors:
        loc = [str(seg) for seg in err.get("loc", []) if str(seg) not in ("body", "query")]
        field = ".".join(loc) if loc else "请求"
        reason = field_to_cn.get(err.get("type", ""), err.get("msg", "格式错误"))
        field_msgs.append(f"{field} {reason}")
    readable = "数据验证失败：" + ("；".join(field_msgs) if field_msgs else "请求参数不符合要求")

    error_logger.warning(
        f"RequestValidationError: {request.url.path} - {errors}",
        extra={"path": request.url.path, "method": request.method, "status_code": 422},
    )
    return JSONResponse(
        status_code=422,
        content={
            "status": "error",
            "error_code": ErrorCode.VALIDATION_FAILED.value,
            "message": readable,
            "timestamp": datetime.now().isoformat(),
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    HTTP异常全局处理器

    处理所有HTTPException，返回统一格式的错误响应
    Validates: Requirements 4.2, 6.4
    """
    # 根据状态码映射错误码
    error_code_map = {
        400: ErrorCode.INVALID_REQUEST,
        401: ErrorCode.UNAUTHORIZED,
        403: ErrorCode.FORBIDDEN,
        404: ErrorCode.CONFIG_NOT_FOUND,
        422: ErrorCode.VALIDATION_FAILED,  # QA-1016 BUG-011: 业务校验 422 不再报 INTERNAL_ERROR
        429: ErrorCode.RATE_LIMIT_EXCEEDED,
        500: ErrorCode.INTERNAL_ERROR,
        501: ErrorCode.FEATURE_NOT_AVAILABLE if hasattr(ErrorCode, "FEATURE_NOT_AVAILABLE") else ErrorCode.INTERNAL_ERROR,
        502: ErrorCode.SERVICE_CONNECTION_FAILED,
        503: ErrorCode.SERVICE_UNAVAILABLE,
        504: ErrorCode.SERVICE_TIMEOUT,
    }

    error_code = error_code_map.get(exc.status_code, ErrorCode.INTERNAL_ERROR)
    error_code_value = error_code.value

    # BE-2（A-S2/C-S1/C-S2）统一错误契约：
    # 顶层 message 必须是可读文字（前端 error-handler.ts 主渲染字段，
    # 避免把对象 String() 成 [object Object]）。
    # 结构化 detail（citation_tracker 等路由的 {error_code, message} 契约，
    # 前端按 error_code 分支处理）原样保留 —— 其 message 本身已是可读中文，
    # 不是会被渲染成 [object Object] 的裸对象。
    structured_detail = None
    if isinstance(exc.detail, dict) and exc.detail.get("error_code"):
        error_code_value = exc.detail["error_code"]
        message = exc.detail.get("message") or ErrorCode.get_user_message(error_code)
        structured_detail = exc.detail
    else:
        message = _serialize_error_detail(exc.detail) or ErrorCode.get_user_message(error_code)

    # 非结构化 detail 一律序列化成可读字符串；结构化 detail 保留原样
    if structured_detail is not None:
        detail_out: Any = structured_detail
    else:
        detail_out = _serialize_error_detail(exc.detail) if isinstance(exc.detail, (dict, list)) else exc.detail

    error_logger.warning(
        f"HTTPException: {exc.status_code} - {exc.detail}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "status_code": exc.status_code
        }
    )

    content = {
        "status": "error",
        "error_code": error_code_value,
        "message": message,
        "timestamp": datetime.now().isoformat(),
    }
    if detail_out:
        # 结构化 detail（{error_code,message}）原样输出；其余为可读字符串
        content["detail"] = detail_out
    return JSONResponse(
        status_code=exc.status_code,
        # §233 泄露缓解②：转发路由显式携带的 headers（如 Referrer-Policy），
        # 仅当存在时生效——其他 HTTPException 未传 headers 则行为不变。
        headers=exc.headers or None,
        content=content,
    )


# QA R7 BUG-042: 原 general_exception_handler 被下方同类型处理器覆盖从未生效，已删除；
# 堆栈日志并入 rfc7807_exception_handler。


@app.exception_handler(Exception)
async def rfc7807_exception_handler(request: Request, exc: Exception):
    """
    RFC 7807 Problem Details 全局异常处理器

    为所有未捕获异常提供符合 RFC 7807 标准的响应格式
    """
    correlation_id = str(uuid.uuid4())

    from models.api_response import RFC7807ProblemDetails

    problem = RFC7807ProblemDetails.from_error(
        error=exc,
        instance=str(request.url.path),
        correlation_id=correlation_id
    )

    # QA R7 BUG-042: 用 exception 记录完整 Traceback（处理器在 except 之外被调用，显式传 exc_info）
    error_logger.exception(
        f"RFC7807 Error: {problem.error_code} - {problem.title}: {type(exc).__name__}: {exc}",
        exc_info=(type(exc), exc, exc.__traceback__),
        extra={
            "correlation_id": correlation_id,
            "path": request.url.path,
            "method": request.method
        }
    )

    return JSONResponse(
        status_code=problem.status,
        content=problem.to_dict(),
        headers={"X-Correlation-ID": correlation_id}
    )

# 配置 CORS：统一使用 core.settings，避免入口和业务配置来源不一致。
from backend.core.settings import settings

origins = settings.cors_origins_list
if settings.is_production and "*" in origins:
    raise ValueError("生产环境禁止使用通配符 CORS 来源")

# 仅允许应用实际使用的跨域方法和请求头；生产环境不使用通配符。
allowed_cors_methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
allowed_cors_headers = ["Authorization", "Content-Type", "Accept", "Origin", "X-Requested-With"]
allow_credentials = bool(origins) and origins != ["*"]

# QA R7 BUG-038：未处理异常在此转为 500 响应且不再外抛，避免 uvicorn 关闭 keep-alive 连接。
# 先于 CORS 注册 => 位于 CORS 内侧，500 响应同样带 CORS 头。
try:
    from middleware.catch_all_exceptions import CatchAllExceptionMiddleware  # noqa: E402
except ImportError:  # pragma: no cover
    from backend.middleware.catch_all_exceptions import CatchAllExceptionMiddleware  # noqa: E402

app.add_middleware(CatchAllExceptionMiddleware, handler_lookup=lambda: app.exception_handlers.get(Exception))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_credentials,
    allow_methods=allowed_cors_methods,
    allow_headers=allowed_cors_headers,
)

# =============================================================================
# API 限流中间件
# =============================================================================

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

try:
    from backend.core.limiter import limiter
except ImportError:  # pragma: no cover - 兼容 core.* 导入路径（双导入兜底，backend 优先）
    from core.limiter import limiter

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# F6: 配额异常处理器
# 统一使用 backend.core.exceptions 这份（双导入路径下的唯一身份基准）：
# 运行时抛 QuotaExceededError 的调用点（quota_middleware/resource_quota/
# quota_engine）全部 import backend 份；core.exceptions 是另一个模块对象，
# 从它 import 并抛出会因 isinstance 失配落 Exception 兜底 → 500（§74）。
from backend.core.exceptions import QuotaExceededError

# =============================================================================
# 配额异常全局处理器（F6）
# =============================================================================

from fastapi.responses import JSONResponse

# P1b AC-46 / §74：QuotaExceededError 429 handler（backend.core 份注册一次，
# :723 app.add_exception_handler 接住；core.exceptions 是另一模块对象，勿从
# 它导入并抛出 —— isinstance 失配会落 Exception 兜底 → 500）
async def quota_exceeded_handler(request: Request, exc) -> JSONResponse:
    """
    统一处理配额超额异常（429 QUOTA_EXCEEDED）。

    F6: 修复 B9——429 不再被 HTTPException 处理器改写为 RATE_LIMIT_EXCEEDED。
    P1a: 扩展 data——plan 填套餐中文名、新增 plan_id（PM 决策 14d）；
         message 生成用户可读中文文案（**不含任何英文 feature 标识符**）。
    """
    details = exc.details or {}
    plan = details.get("plan", "") or ""
    plan_id = details.get("plan_id", "") or ""
    # 兜底：异常未携带 plan/plan_id 时（如临时路由/旧调用），默认免费版
    # （后端真实调用点会传 plan/plan_id；兜底保证响应形态不破）
    if not plan_id:
        plan_id = "free"
    # P1b T2：details.plan 是英文机器码（free/pro/... 供 exc 层/校验用），
    # HTTP 用户可见层必须转中文套餐名（P1a 契约：data.plan 为中文名）。
    from backend.services.resource_quota_service import PLAN_NAMES_CN
    plan_cn = PLAN_NAMES_CN.get(plan, plan) if plan else PLAN_NAMES_CN.get(plan_id, plan_id)
    plan = plan_cn

    # 用户可读 message：中文模板 + 套餐名 + 当前用量 + 上限 + 升级提示
    # 绝不拼接 quota_type（quota_type 是英文 feature 名，不得出现在用户可见文案）
    quota_type = details.get("quota_type", "")
    limit = details.get("limit", 0)
    current = details.get("current", 0)
    try:
        from backend.services.resource_quota_service import FEATURE_NAMES_CN
        feature_cn = FEATURE_NAMES_CN.get(str(quota_type), "额度")
    except Exception:
        feature_cn = "额度"

    if limit == 0:
        message = (
            f"您的{plan}套餐不包含{feature_cn}。"
            f"升级到更高套餐即可使用 {feature_cn}。"
        )
    elif limit == -1:
        message = f"您的{plan}套餐对{feature_cn}不设上限，当前已用 {current} 次。"
    else:
        # BE-R2b / B-S5：把重置时间明示进用户可见文案（此前只说「等待下月重置」，
        # 没有具体日期；reset_at 由配额引擎给出，与 quota_usage 权威源同源）。
        _reset_at = details.get("reset_at") or ""
        _reset_hint = f"{_reset_at} 重置" if _reset_at else "下月 1 日重置"
        message = (
            f"您的{plan}套餐的{feature_cn}额度已用尽（当前 {current}，"
            f"上限 {limit}）。额度将于 {_reset_hint}，升级套餐可立即提升额度。"
        )

    return JSONResponse(
        status_code=exc.status_code if hasattr(exc, "status_code") else 429,
        content={
            "success": False,
            "status": "error",
            "error_code": exc.code if hasattr(exc, "code") else "QUOTA_EXCEEDED",
            "message": exc.message if not _message_contains_feature(exc.message, quota_type) else message,
            "data": {
                "quota_type": quota_type,
                "limit": limit,
                "current": current,
                "reset_at": details.get("reset_at", ""),
                "plan": plan,
                "plan_id": plan_id,
                "upgrade_url": "/pricing",
            },
            "timestamp": datetime.now().isoformat(),
        },
    )


def _message_contains_feature(message: str, quota_type: Any) -> bool:
    """判断既有 message 是否含英文 feature 标识符（若是则替换为中文模板）。"""
    if not message:
        return True
    m = str(message).lower()
    forbidden = (
        "website", "websites", "publish", "publishes",
        "seat", "seats", "ai_generation", "website_audit", "keyword",
        "quota_type", "max_",
    )
    return any(f in m for f in forbidden) or (quota_type and str(quota_type).lower() in m)


# P1b AC-46 / §74：QuotaExceededError（429）注册一次（backend.core 份），
# 由 quota_exceeded_handler 接住 —— 不得掉进 Exception 兜底（那会打红 P1a 契约）。
app.add_exception_handler(QuotaExceededError, quota_exceeded_handler)

# P1b AC-46：契约异常统一 handler（可复用、测试与生产同源）——
# ⛔ 禁止测试自建 app —— 契约测试必须走 backend.main:app（自建 app 的
# handler 集合与生产不同，测的不是生产行为 = 假绿路径，§46.8 禁止）。
# @qa 端到端用例用 TestClient(backend.main.app) 复用同一注册表。
# 复用 from_error 产出 RFC7807 完整形态（与 Exception 兜底同形态，合法正确）。
from backend.core.contract_handlers import register_contract_handlers
register_contract_handlers(app)


# 启动自检（所有 QuotaFeature × plan 均有限额键）
from backend.services.quota_engine import run_quota_self_check
run_quota_self_check()

# =============================================================================
# 路由注册
# =============================================================================

API_PREFIX = "/api/v1"

# 兼容中间件：将旧版 /api/* 请求重定向到 /api/v1/*
# 当前端更新 baseURL 后可移除
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import RedirectResponse


class APIVersionCompatMiddleware(BaseHTTPMiddleware):
    """
    向后兼容中间件 — 将 /api/xxx 请求 307 重定向到 /api/v1/xxx

    前端完成 baseURL 迁移后可安全移除此中间件
    """
    async def dispatch(self, request, call_next):
        path = request.url.path
        passthrough_paths = {"/api/health", "/api/system/info"}

        if path in passthrough_paths:
            return await call_next(request)

        # 匹配旧路径 /api/xxx（排除 /api/v1/*）
        if path.startswith("/api/") and not path.startswith("/api/v1/"):
            new_path = "/api/v1/" + path[5:]  # 去掉 /api/ 加上 /api/v1/
            query = str(request.url.query)
            new_url = new_path + ("?" + query if query else "")
            return RedirectResponse(url=new_url, status_code=307)
        return await call_next(request)


app.add_middleware(APIVersionCompatMiddleware)

# 核心业务路由
app.include_router(config.router, prefix=f"{API_PREFIX}/configs", tags=["系统配置"])
app.include_router(publishing.router, prefix=f"{API_PREFIX}/publishing", tags=["内容发布"])
app.include_router(ai_generation.router, prefix=f"{API_PREFIX}/ai-generation", tags=["AI生成"])
app.include_router(data_collection.router, prefix=f"{API_PREFIX}/data-collection", tags=["数据采集"])
app.include_router(crawler_management.router, prefix=f"{API_PREFIX}/data-collection", tags=["爬虫管理"])
app.include_router(temp_results.router, prefix=f"{API_PREFIX}/data-collection", tags=["临时结果"])
app.include_router(statistics.router, prefix=f"{API_PREFIX}/statistics", tags=["用户统计"])
app.include_router(notification.router, prefix=f"{API_PREFIX}/notification", tags=["通知消息"])
app.include_router(auth.router, prefix=f"{API_PREFIX}/auth", tags=["用户认证"])
# user_profile 路由内部已有 prefix="/api/v1/user"，注册时不加额外 prefix
app.include_router(user_profile_router)

# 内容管理路由（路由内部已有 /api 前缀）
app.include_router(templates.router, tags=["内容模板"])
app.include_router(versions.router, tags=["版本控制"])
app.include_router(content_optimization.router, tags=["内容优化"])
app.include_router(content_rewriting.router, tags=["内容改写"])
app.include_router(content.router, tags=["内容管理"])
app.include_router(dashboard.router, tags=["Dashboard"])

# 推荐系统（空实现，保持前端兼容）
app.include_router(recommendations.router, tags=["推荐系统"])

# AI模型和API配置路由（路由内部已有 /api 前缀）
app.include_router(ai_models.router, tags=["AI模型"])
app.include_router(ai_providers.router, tags=["AI供应商配置"])  # 新：供应商分层配置
app.include_router(api_keys.router, tags=["API密钥"])
app.include_router(api_config.router, prefix=f"{API_PREFIX}/api-config", tags=["API配置"])

# 统计和监控路由
app.include_router(usage_and_cost.router, prefix=f"{API_PREFIX}/cost-stats", tags=["成本统计"])
app.include_router(monitoring.router, tags=["系统监控"])
app.include_router(crawler_monitoring.router, tags=["爬虫监控"])

# 数据和存储路由
app.include_router(trending.router, prefix=API_PREFIX, tags=["热门话题"])
app.include_router(file_storage.router, prefix=API_PREFIX, tags=["文件存储"])
app.include_router(batch_operations.router, prefix=API_PREFIX, tags=["批量操作"])
app.include_router(sort_order.router, tags=["排序管理"])

# 工作流引擎路由
app.include_router(workflows.router, prefix=API_PREFIX, tags=["工作流管理"])

# 内容工作台路由
app.include_router(workspace.router, prefix=f"{API_PREFIX}/workspace", tags=["内容工作台"])
app.include_router(workspace_import.router, tags=["工作台导入"])

# 补注册此前遗漏的路由（router 内部均已有完整 prefix）
app.include_router(admin.router, tags=["管理后台"])
app.include_router(diagnosis_bookings.router)
app.include_router(billing.router, tags=["计费管理"])
app.include_router(report_export.router, tags=["报表导出"])
app.include_router(storage.router, tags=["存储管理"])
app.include_router(gsc_auth.router, tags=["Google Search Console"])
app.include_router(geo_audit.router, tags=["GEO 审计"])
app.include_router(team_collaboration.router, tags=["团队协作"])
app.include_router(competitor_analysis.router, tags=["竞品分析"])
app.include_router(share_link.router, tags=["报告分享"])

# GEO 仪表盘路由（router 内部已有 prefix="/api/v1/geo/dashboard"）
app.include_router(geo_dashboard.router, tags=["GEO 仪表盘"])

# 排名追踪与 AI 搜索模拟路由（路由内部自带 /api/v1 前缀）
app.include_router(rank_tracking.router, tags=["排名追踪"])

# SEO/GEO 相关路由（之前未注册）
app.include_router(keyword_research.router, tags=["关键词研究"])
app.include_router(technical_seo.router, tags=["Technical SEO"])
app.include_router(citation_tracker.router, tags=["AI 引用追踪"])
app.include_router(geo.router, tags=["GEO"])
app.include_router(geo_promotion.router, tags=["GEO Promotion"])
from backend.routers.product_feedback import router as feedback_router
app.include_router(feedback_router, tags=["产品反馈"])
from backend.routers.geo_operations import router as operations_router
app.include_router(operations_router, tags=["交付运营"])
app.include_router(website_audit.router, tags=["Website Audit"])
app.include_router(seo_api_config_router, prefix=f"{API_PREFIX}/seo/apis", tags=["SEO API 配置"])
app.include_router(seo_keywords.router, tags=["关键词研究"])
app.include_router(seo_competitors.router, tags=["竞品分析"])
app.include_router(seo_dashboard.router, tags=["SEO 仪表盘"])

# 新增：GEO 评分和 SEO 增长功能（逐个 try/except，避免单点失败）
# G0-4: google.auth 可选，路由逐个注册
def _safe_include_router(router, tag: str):
    """安全注册路由，失败不影响其他路由"""
    try:
        app.include_router(router, tags=[tag])
        logger.info(f"✅ 路由注册成功: {tag}")
    except ImportError as e:
        logger.warning(f"⚠️ 路由注册失败 [{tag}]: {e}")

try:
    from backend.routers import organizations
    _safe_include_router(organizations.router, "组织管理")
except ImportError as e:
    logger.warning(f"⚠️ organizations 路由导入失败: {e}")

try:
    from backend.routers import geo_score
    _safe_include_router(geo_score.router, "GEO 评分")
except ImportError as e:
    logger.warning(f"⚠️ geo_score 路由导入失败: {e}")

try:
    from backend.routers import geo_schema
    _safe_include_router(geo_schema.router, "Schema 生成")
except ImportError as e:
    logger.warning(f"⚠️ geo_schema 路由导入失败: {e}")

try:
    _safe_include_router(geo_eeat.router, "E-E-A-T 清单")
except ImportError as e:
    logger.warning(f"⚠️ geo_eeat 路由导入失败: {e}")

try:
    _safe_include_router(geo_brief.router, "GEO Brief")
except ImportError as e:
    logger.warning(f"⚠️ geo_brief 路由导入失败: {e}")

try:
    from backend.routers import keyword_quick_wins
    _safe_include_router(keyword_quick_wins.router, "Quick-Win 关键词")
except ImportError as e:
    logger.error(f"❌ keyword_quick_wins 路由导入失败: {e} — 该路由未被注册，端点 /api/v1/keywords/quick-wins 将不可用")

try:
    from backend.routers import traffic_alerts
    _safe_include_router(traffic_alerts.router, "流量预警")
except ImportError as e:
    logger.error(f"❌ traffic_alerts 路由导入失败: {e} — 该路由未被注册，端点 /api/v1/traffic 将不可用")

try:
    from backend.routers import seo_chat
    _safe_include_router(seo_chat.router, "SEO 聊天")
except ImportError as e:
    logger.error(f"❌ seo_chat 路由导入失败: {e} — 该路由未被注册，端点 /api/v1/chat 将不可用")

try:
    from backend.routers import quota
    _safe_include_router(quota.router, "配额管理")
except ImportError as e:
    logger.warning(f"⚠️ quota 路由导入失败: {e}")

# Agent 智能助手路由（router 内部已有 prefix="/api/v1/agent"）
try:
    from backend.routers import agent
    _safe_include_router(agent.router, "Agent 智能助手")
except ImportError as e:
    logger.warning(f"⚠️ agent 路由导入失败: {e}")

# GEO 搜索采样路由
try:
    from backend.routers import geo_sampling
    app.include_router(geo_sampling.router, tags=["GEO 采样"])
except ImportError as e:
    logger.warning(f"⚠️ GEO 采样路由导入失败: {e}")

# GEO 发布路由
try:
    from backend.routers import geo_publish
    app.include_router(geo_publish.router, tags=["GEO 发布"])
except ImportError as e:
    logger.warning(f"⚠️ GEO 发布路由导入失败: {e}")

# GEO 工作流路由
try:
    from backend.routers import geo_workflow
    app.include_router(geo_workflow.router, tags=["GEO 工作流"])
except ImportError as e:
    logger.warning(f"⚠️ GEO 工作流路由导入失败: {e}")

# 批量发布路由
try:
    from backend.routers import batch_publish
    app.include_router(batch_publish.router, tags=["批量发布"])
except ImportError as e:
    logger.warning(f"⚠️ 批量发布路由导入失败: {e}")

# 品牌档案（营销内容上下文）
app.include_router(brand_profiles.router, tags=["品牌档案"])
app.include_router(brand.router, tags=["品牌管理"])

# 营销生成（标题/Hook/三拍叙事文章）
app.include_router(marketing.router, tags=["营销生成"])

# 健康检查（轻量级，用于负载均衡器探针）
_app_start_time = datetime.now()

@app.get("/api/health")
async def health_check():
    """轻量级健康检查 — 供负载均衡器/K8s 探针使用"""
    # DB 连通性快速检测
    db_ok = False
    try:
        db_ok = db_manager.test_connection()
    except Exception:
        pass

    uptime_seconds = (datetime.now() - _app_start_time).total_seconds()
    status = "ok" if db_ok else "degraded"

    return {
        "status": status,
        "version": "1.0.0",
        "uptime_seconds": round(uptime_seconds),
        "database": "connected" if db_ok else "disconnected",
        "message": "Autograph AI API is running",
    }

# 系统信息
@app.get("/api/system/info")
async def get_system_info(current_user: dict = Depends(get_current_user)):
    """获取系统信息"""
    import platform
    from datetime import datetime, timedelta
    
    # 获取数据库类型
    try:
        db_type = db_manager.db_type if hasattr(db_manager, 'db_type') else 'SQLite'
    except Exception:
        db_type = 'SQLite'
    
    # 获取运行环境
    environment = os.getenv('ENVIRONMENT', 'Production')
    
    # 计算启动时间和运行时长（简化版本）
    start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    uptime = '运行中'
    
    return {
        "success": True,
        "data": {
            "backend_version": "1.0.0",
            "database_type": db_type,
            "environment": environment,
            "start_time": start_time,
            "uptime": uptime,
            "python_version": platform.python_version(),
            "platform": platform.system()
        }
    }

# 根路径
@app.get("/")
async def root(current_user: dict = Depends(get_current_user)):
    return {"message": "Welcome to Autograph AI API"}

if __name__ == "__main__":
    import logging
    from datetime import datetime
    
    # 配置日志格式，添加时间戳
    log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "()": "uvicorn.logging.DefaultFormatter",
                "fmt": "%(asctime)s - %(levelprefix)s %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
            "access": {
                "()": "uvicorn.logging.AccessFormatter",
                "fmt": '%(asctime)s - %(levelprefix)s %(client_addr)s - "%(request_line)s" %(status_code)s',
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "default": {
                "formatter": "default",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stderr",
            },
            "access": {
                "formatter": "access",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
            },
        },
        "loggers": {
            "uvicorn": {"handlers": ["default"], "level": "INFO", "propagate": False},
            "uvicorn.error": {"level": "INFO"},
            "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
        },
    }
    
    from backend.core.settings import settings
    logger.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting {settings.app_name} Backend Server on {settings.host}:{settings.port}...")
    # Railway 从 repo root 部署（工作目录 = repo root），本地从 backend/ 部署。
    # 检测是否在 backend/ 子目录中，自动选择正确的导入路径。
    import os as _os
    _is_railway = _os.path.exists("../backend")  # repo root 有 backend/ 子目录说明是 Railway
    _app_path = "main:app" if _is_railway else "backend.main:app"
    uvicorn.run(
        _app_path,
        host=settings.host,
        port=settings.port,
        reload=(
            settings.environment in {"development", "testing"}
            and (settings.debug or os.getenv("RELOAD", "false").lower() == "true")
        ),
        log_level=settings.log_level.lower(),
        log_config=log_config
    )
