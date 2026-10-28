#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI生成API路由

提供AI生成相关API接口，接入真实 AIModelManager
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user
from backend.services.ai_model_manager import get_model_manager
from backend.services.usage_tracker import get_usage_tracker
from backend.services.content_generator import get_content_generator

# F6: 配额闸
from backend.middleware.quota_middleware import require_quota, QuotaInfo
from backend.services.quota_engine import QuotaFeature

import logging
import uuid
from fastapi import BackgroundTasks

logger = logging.getLogger(__name__)

router = APIRouter()

# 内存任务存储（为了快速展示，生产环境应使用 Redis 或 Celery）
_ai_tasks_store = {}



@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    model_manager = get_model_manager()
    models_count = len(model_manager.adapters)
    default_model = model_manager.default_model
    return {
        "status": "ok",
        "message": "AI生成服务正常",
        "models_loaded": models_count,
        "default_model": default_model
    }


@router.post("/generate")
@router.post("/generate-content")  # 前端期望的路径
async def generate_content(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user),
    # F6: 配额闸
    quota: QuotaInfo = Depends(require_quota(QuotaFeature.AI_GENERATION)),
):
    """生成内容 - 调用真实 AI 模型

    请求参数：
    - source_data_ids: 源数据ID列表（可选）
    - content_type: 内容类型，默认 "article"
    - style: 写作风格，默认 "professional"
    - platform: 目标平台，默认 "wechat"
    - title: 标题（可选）
    - additional_requirements: 额外要求（可选）
    - model: 指定AI模型（可选，使用默认模型）
    - max_tokens: 最大生成token数（可选，默认2000）
    - temperature: 温度参数（可选，默认0.7）
    """
    try:
        # 解析请求参数
        source_data_ids = request.get("source_data_ids", [])
        content_type = request.get("content_type", "article")
        style = request.get("style", "professional")
        platform = request.get("platform", "wechat")
        title = request.get("title", "AI生成的内容")
        additional_requirements = request.get("additional_requirements", "")
        model_name = request.get("model", None)
        max_tokens = request.get("max_tokens", 2000)
        temperature = request.get("temperature", 0.7)

        # 获取源数据内容（如果指定了 source_data_ids）
        source_content = ""
        if source_data_ids:
            try:
                placeholders = ",".join(["?" for _ in source_data_ids])
                source_query = f"""
                    SELECT title, content FROM collected_data 
                    WHERE id IN ({placeholders}) AND user_id = ?
                """
                params = list(source_data_ids) + [current_user["id"]]
                source_results = db_manager.execute_query(source_query, params)
                if source_results:
                    source_parts = []
                    for src in source_results:
                        src_title = src.get("title", "")
                        src_content = src.get("content", "")
                        if src_title:
                            source_parts.append(f"标题: {src_title}")
                        if src_content:
                            source_parts.append(f"内容: {src_content[:1000]}")
                    source_content = "\n---\n".join(source_parts)
            except Exception as src_err:
                logger.warning(f"获取源数据失败: {src_err}")

        # 调用内容生成服务（薄壳：prompt 构建与 AI 调用委托 SDK）
        generator = get_content_generator()

        if not generator.has_available_model():
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥"
            )

        # 注入品牌上下文（用户存在 active 品牌档案时优先引用，无档案则为空串）
        brand_context = ""
        try:
            from backend.services import brand_profile_service
            brand_context = brand_profile_service.get_active_context(current_user["id"])
        except Exception as ctx_err:  # noqa: BLE001 — 品牌上下文注入失败不应阻断生成
            logger.warning(f"获取品牌上下文失败: {ctx_err}")

        try:
            result = await generator.generate(
                content_type=content_type,
                style=style,
                platform=platform,
                title=title,
                additional_requirements=additional_requirements,
                source_content=source_content,
                brand_context=brand_context,
                model=model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                user_id=current_user["id"],
            )
        except Exception as ai_err:
            logger.error(f"AI模型调用失败: {ai_err}")
            raise HTTPException(
                status_code=502,
                detail=f"AI模型调用失败: {str(ai_err)}"
            )

        if not result.get("success"):
            raise HTTPException(
                status_code=502,
                detail=f"AI模型调用失败: {result.get('error', '未知错误')}"
            )

        # 提取生成结果
        generated_content = result.get("content", "")
        tokens_used = result.get("tokens_used", 0)
        input_tokens = result.get("input_tokens", 0)
        output_tokens = result.get("output_tokens", 0)
        cost = result.get("cost", 0.0)
        provider = result.get("provider", "unknown")
        model_used = result.get("model") or model_name or "unknown"

        # 计算字数（去除HTML标签）
        import re
        plain_text = re.sub(r'<[^>]+>', '', generated_content)
        word_count = len(plain_text.strip())

        # 生成标签
        tags = [content_type, platform, style]

        # 保存生成的内容到数据库
        content_id = None
        try:
            insert_query = """
                INSERT INTO generated_contents 
                (user_id, title, content, content_type, word_count, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'completed', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """

            content_id = db_manager.execute_insert(insert_query, [
                current_user["id"],
                title,
                generated_content,
                content_type,
                word_count
            ])
            # QA R5 BUG-027: 同一事务 RETURNING id，替代 last_insert_rowid()
        except Exception as db_error:
            logger.error(f"保存生成内容到数据库失败: {db_error}")
            content_id = None  # QA R5: 不再返回随机伪造的 ID

        return BaseResponse(
            message="内容生成成功",
            data={
                "id": content_id,
                "title": title,
                "content": generated_content,
                "content_type": content_type,
                "word_count": word_count,
                "tokens_used": tokens_used,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost,
                "provider": provider,
                "model": model_used,
                "tags": tags,
                "status": "completed"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"内容生成异常: {e}")
        raise


async def process_generate_image_task(task_id: str, prompt: str, size: str, quality: str, n: int, model_name: str, user_id: int):
    """后台执行图片生成任务"""
    try:
        generator = get_content_generator()
        result = await generator.generate_image(
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
            model=model_name,
            user_id=user_id
        )

        _ai_tasks_store[task_id] = {
            "status": "completed",
            "user_id": user_id,
            "result": {
                "images": result.get("data", []),
                "provider": result.get("provider", "unknown"),
                "model": result.get("model", model_name or generator.default_model or "unknown")
            }
        }
    except Exception as e:
        logger.error(f"后台生图任务失败: {e}")
        _ai_tasks_store[task_id] = {
            "status": "failed",
            "user_id": user_id,
            "error": str(e)
        }


@router.post("/generate-image/async")
async def generate_image_async_endpoint(
    request: Dict[str, Any],
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """
    异步生成图片
    
    请求参数与同步生图一致，返回 task_id
    """
    try:
        prompt = request.get("prompt")
        if not prompt:
            raise HTTPException(status_code=400, detail="提示词不能为空")
            
        size = request.get("size", "1024x1024")
        quality = request.get("quality", "standard")
        n = request.get("n", 1)
        model_name = request.get("model", None)
        
        generator = get_content_generator()
        if not generator.has_available_model():
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥"
            )
            
        task_id = str(uuid.uuid4())
        _ai_tasks_store[task_id] = {
            "status": "processing",
            "user_id": current_user["id"],
        }
        
        background_tasks.add_task(
            process_generate_image_task,
            task_id, prompt, size, quality, n, model_name, current_user["id"]
        )
            
        return BaseResponse(
            message="任务已提交",
            data={
                "task_id": task_id,
                "status": "processing"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"异步生图任务创建异常: {e}")
        raise HTTPException(status_code=500, detail=f"任务创建失败: {str(e)}")


@router.get("/task/{task_id}")
async def get_task_status(task_id: str, current_user: dict = Depends(get_current_user)):
    """查询当前用户提交的后台任务状态"""
    task = _ai_tasks_store.get(task_id)
    if not task or task.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=404, detail="任务不存在或已过期")
        
    return BaseResponse(
        message="查询成功",
        data=task
    )


@router.post("/generate-image")
async def generate_image_endpoint(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """
    生成图片 - 调用真实 AI 模型
    
    请求参数：
    - prompt: 提示词（必填）
    - size: 尺寸，默认 "1024x1024"
    - quality: 质量，默认 "standard"
    - n: 数量，默认 1
    - model: 模型（可选）
    """
    try:
        prompt = request.get("prompt")
        if not prompt:
            raise HTTPException(status_code=400, detail="提示词不能为空")
            
        size = request.get("size", "1024x1024")
        quality = request.get("quality", "standard")
        n = request.get("n", 1)
        model_name = request.get("model", None)
        
        generator = get_content_generator()
        if not generator.has_available_model():
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥"
            )
            
        try:
            result = await generator.generate_image(
                prompt=prompt,
                size=size,
                quality=quality,
                n=n,
                model=model_name,
                user_id=current_user["id"]
            )
        except Exception as ai_err:
            logger.error(f"生图模型调用失败: {ai_err}")
            raise HTTPException(
                status_code=502,
                detail=f"生图调用失败: {str(ai_err)}"
            )
            
        # Optional: Save the image records to DB here if needed.
            
        return BaseResponse(
            message="图片生成成功",
            data={
                "images": result.get("data", []),
                "provider": result.get("provider", "unknown"),
                "model": result.get("model", model_name or generator.default_model or "unknown")
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"图片生成异常: {e}")
        raise HTTPException(status_code=500, detail=f"图片生成失败: {str(e)}")


@router.get("/list")
@router.get("/getList")  # 前端期望的路径
async def get_content_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """获取生成内容列表"""
    offset = (page - 1) * page_size

    count_query = "SELECT COUNT(*) as count FROM generated_contents WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)"  # BUG-040
    count_result = db_manager.execute_query(count_query, [current_user["id"]])
    total = count_result[0]['count'] if count_result else 0

    list_query = """
        SELECT id, title, content, content_type, word_count, status, 
               tags, created_at, updated_at
        FROM generated_contents 
        WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
        ORDER BY created_at DESC 
        LIMIT ? OFFSET ?
    """

    contents = db_manager.execute_query(list_query, [current_user["id"], page_size, offset])

    items = []
    for content in contents:
        content_preview = content["content"][:200] + "..." if len(content["content"]) > 200 else content["content"]
        items.append({
            "id": content["id"],
            "title": content["title"],
            "content": content_preview,
            "full_content": content["content"],
            "content_type": content["content_type"],
            "word_count": content["word_count"],
            "status": content["status"],
            "tags": content["tags"],
            "created_at": content["created_at"],
            "updated_at": content["updated_at"]
        })

    return BaseResponse(
        message="获取内容列表成功",
        data={
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    )


@router.get("/content/{content_id}")
async def get_content_detail(
    content_id: int,
    current_user: dict = Depends(get_current_user)
):
    """获取内容详情"""
    query = """
        SELECT id, title, content, content_type, word_count, status, 
               tags, created_at, updated_at
        FROM generated_contents 
        WHERE id = ? AND user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
    """

    result = db_manager.execute_query(query, [content_id, current_user["id"]])

    if not result:
        raise HTTPException(status_code=404, detail="内容不存在")

    content = result[0]

    return BaseResponse(
        message="获取内容详情成功",
        data={
            "id": content["id"],
            "title": content["title"],
            "content": content["content"],
            "content_type": content["content_type"],
            "word_count": content["word_count"],
            "status": content["status"],
            "tags": content["tags"],
            "created_at": content["created_at"],
            "updated_at": content["updated_at"]
        }
    )


@router.get("/stats")
@router.get("/getStats")  # 前端期望的路径
async def get_generation_stats(
    current_user: dict = Depends(get_current_user)
):
    """获取AI生成统计（真实数据）"""
    try:
        stats_query = """
            SELECT 
                COUNT(*) as total_generated,
                COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                COUNT(CASE WHEN status = 'draft' THEN 1 END) as drafts,
                SUM(word_count) as total_words
            FROM generated_contents  -- QA R7 BUG-045 / BUG-040 统一表
            WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
        """

        stats_result = db_manager.execute_query(stats_query, [current_user["id"]])
        stats = stats_result[0] if stats_result else {
            "total_generated": 0,
            "completed": 0,
            "drafts": 0,
            "total_words": 0
        }

        total = stats["total_generated"] or 0
        completed = stats["completed"] or 0
        success_rate = round(completed / total * 100, 1) if total > 0 else 0

        # 今日生成数
        # QA R7 BUG-045: 不用 SQLite 专有的 date('now')；按 UTC 当日 [00:00, 次日 00:00) 区间比较（两种方言通用）
        from datetime import timezone as _tz
        _today = datetime.now(_tz.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        today_query = """
            SELECT COUNT(*) as today_count 
            FROM generated_contents 
            WHERE user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)
              AND created_at >= ? AND created_at < ?
        """
        today_result = db_manager.execute_query(today_query, [
            current_user["id"],
            _today.strftime("%Y-%m-%d %H:%M:%S"),
            (_today + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
        ])
        today_count = today_result[0]["today_count"] if today_result else 0

        # 获取可用模型信息
        model_manager = get_model_manager()
        models = []
        for name, adapter in model_manager.adapters.items():
            try:
                info = adapter.get_model_info()
                models.append({
                    "name": info.get("display_name", name),
                    "model_name": name,
                    "provider": info.get("provider", "unknown"),
                    "is_default": name == model_manager.default_model
                })
            except Exception:
                models.append({"name": name, "model_name": name})

        return BaseResponse(
            message="获取生成统计成功",
            data={
                "total": total,
                "totalGenerated": total,
                "completed": completed,
                "drafts": stats["drafts"] or 0,
                "totalWords": stats["total_words"] or 0,
                "today": today_count,
                "success_rate": success_rate,
                "models": models
            }
        )

    except Exception as e:
        logger.error(f"获取AI生成统计失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取AI生成统计失败: {str(e)}")


@router.delete("/content/{content_id}")
async def delete_content(
    content_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除生成内容"""
    check_query = "SELECT id FROM generated_contents WHERE id = ? AND user_id = ?"
    check_result = db_manager.execute_query(check_query, [content_id, current_user["id"]])

    if not check_result:
        raise HTTPException(status_code=404, detail="内容不存在")

    delete_query = "DELETE FROM generated_contents WHERE id = ? AND user_id = ?"
    db_manager.execute_update(delete_query, [content_id, current_user["id"]])

    return BaseResponse(
        message="删除成功",
        data={"id": content_id}
    )


# ================== 版本控制与草稿 ==================

@router.post("/content/{content_id}/versions")
async def save_content_version(
    content_id: int,
    request: dict,
    current_user: dict = Depends(get_current_user)
):
    """保存内容的草稿版本"""
    content = request.get("content")
    if not content:
        raise HTTPException(status_code=400, detail="保存的内容不能为空")
        
    version_name = request.get("version_name", f"手动保存 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    is_auto_save = request.get("is_auto_save", False)
    title = request.get("title", "")
    summary = request.get("summary", "")

    # Check if content belongs to user
    check_query = "SELECT id FROM generated_contents WHERE id = ? AND user_id = ?"
    check_result = db_manager.execute_query(check_query, [content_id, current_user["id"]])
    if not check_result:
        raise HTTPException(status_code=404, detail="主内容不存在或没有权限")

    try:
        insert_query = """
            INSERT INTO document_versions 
            (content_id, user_id, version_name, content, title, summary, saved_at, is_auto_save)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
        """
        
        db_manager.execute_update(insert_query, [
            content_id,
            current_user["id"],
            version_name,
            content,
            title,
            summary,
            is_auto_save
        ])
        
        # 可选：如果不是自动保存，更新主表内容
        if not is_auto_save:
            update_query = "UPDATE generated_contents SET content = ?, title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
            db_manager.execute_update(update_query, [content, title, content_id])

        return BaseResponse(
            message="保存版本成功",
            data={"version_name": version_name}
        )
    except Exception as e:
        logger.error(f"保存版本失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存版本失败: {str(e)}")


@router.get("/content/{content_id}/versions")
async def get_content_versions(
    content_id: int,
    current_user: dict = Depends(get_current_user)
):
    """获取内容的历史版本记录"""
    # Check permission
    check_query = "SELECT id FROM generated_contents WHERE id = ? AND user_id = ?"
    check_result = db_manager.execute_query(check_query, [content_id, current_user["id"]])
    if not check_result:
        raise HTTPException(status_code=404, detail="内容不存在或没有权限")

    try:
        versions_query = """
            SELECT id, version_name, content, title, summary, saved_at, is_auto_save
            FROM document_versions
            WHERE content_id = ? AND user_id = ?
            ORDER BY saved_at DESC
        """
        versions = db_manager.execute_query(versions_query, [content_id, current_user["id"]])
        
        items = []
        for ver in versions:
            items.append({
                "id": ver["id"],
                "version_name": ver["version_name"],
                "content_preview": ver["content"][:100] + "..." if ver["content"] and len(ver["content"]) > 100 else ver["content"],
                "title": ver["title"],
                "summary": ver["summary"],
                "saved_at": ver["saved_at"],
                "is_auto_save": bool(ver["is_auto_save"])
            })

        return BaseResponse(
            message="获取历史记录成功",
            data=items
        )
    except Exception as e:
        logger.error(f"获取版本记录失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取版本记录失败: {str(e)}")



@router.post("/prompt/optimize")
async def optimize_image_prompt(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
):
    """
    一键优化生图提示词
    
    请求参数：
    - original_prompt: 用户的简短原始提示词（必填）
    - model: (可选) 使用的模型，默认走默认文本模型
    """
    try:
        original_prompt = request.get("original_prompt")
        if not original_prompt:
            raise HTTPException(status_code=400, detail="原始提示词不能为空")
            
        model_name = request.get("model", None)
        generator = get_content_generator()
        
        if not generator.has_available_model():
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先配置API密钥"
            )
            
        try:
            result = await generator.optimize_image_prompt(
                original_prompt,
                model=model_name,
                user_id=current_user["id"]
            )
            if not result["success"]:
                raise HTTPException(
                    status_code=502,
                    detail=f"优化失败: {result.get('error', 'unknown error')}"
                )
            
            return BaseResponse(
                message="提示词优化成功",
                data={
                    "original_prompt": original_prompt,
                    "optimized_prompt": result["optimized_prompt"],
                    "provider": result.get("provider", "unknown"),
                    "model": result.get("model", "unknown")
                }
            )
        except HTTPException:
            raise
        except Exception as ai_err:
            logger.error(f"优化提示词调用失败: {ai_err}")
            raise HTTPException(
                status_code=502,
                detail=f"优化失败: {str(ai_err)}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"提示词优化异常: {e}")
        raise HTTPException(status_code=500, detail=f"提示词优化失败: {str(e)}")


@router.get("/config/styles")
async def get_writing_styles(current_user: dict = Depends(get_current_user)):
    """获取写作风格列表（单一来源：SDK ContentGenerator）"""
    styles = get_content_generator().get_styles()

    return BaseResponse(
        message="获取写作风格成功",
        data=styles
    )


@router.get("/config/types")
async def get_content_types(current_user: dict = Depends(get_current_user)):
    """获取内容类型列表（单一来源：SDK ContentGenerator）"""
    types = get_content_generator().get_content_types()

    return BaseResponse(
        message="获取内容类型成功",
        data=types
    )


@router.get("/models")
async def get_available_models(
    current_user: dict = Depends(get_current_user)
):
    """获取可用的AI模型列表"""
    try:
        model_manager = get_model_manager()
        models = model_manager.get_available_models()

        return BaseResponse(
            message="获取模型列表成功",
            data={
                "models": models,
                "default_model": model_manager.default_model,
                "total": len(models)
            }
        )
    except Exception as e:
        logger.error(f"获取模型列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")
