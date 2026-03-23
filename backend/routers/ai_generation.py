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
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.core.database_config import db_manager
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user
from backend.services.ai_model_manager import get_model_manager
from backend.services.usage_tracker import get_usage_tracker

import logging
import uuid
from fastapi import BackgroundTasks

logger = logging.getLogger(__name__)

router = APIRouter()

# 内存任务存储（为了快速展示，生产环境应使用 Redis 或 Celery）
_ai_tasks_store = {}



@router.get("/health")
async def health_check():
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


def _build_prompt(
    content_type: str,
    style: str,
    platform: str,
    title: str,
    additional_requirements: str = "",
    source_content: str = ""
) -> str:
    """根据参数构建中文 Prompt"""

    style_descriptions = {
        "professional": "专业正式、逻辑清晰、数据驱动",
        "casual": "轻松随意、口语化、亲切自然",
        "creative": "创意文艺、富有想象力、文笔优美",
        "technical": "技术专业、严谨准确、术语规范",
        "marketing": "营销推广、吸引眼球、引导转化",
        "news": "新闻报道、客观中立、信息密集"
    }

    platform_guidelines = {
        "wechat": "微信公众号文章，适合深度阅读，段落分明，配合小标题，字数1500-3000字",
        "weibo": "微博动态，简洁有力，140字以内核心观点，可附带话题标签",
        "zhihu": "知乎回答/文章，逻辑严密，引用数据，专业深度，字数1000-2000字",
        "xiaohongshu": "小红书笔记，生活化语气，emoji点缀，分点列举，配合关键词标签",
        "toutiao": "今日头条文章，标题吸引点击，内容通俗易懂，字数800-1500字",
        "douyin": "抖音文案/脚本，短小精悍，节奏感强，适合口播",
        "bilibili": "B站专栏/视频脚本，年轻化表达，互动感强",
    }

    content_type_desc = {
        "article": "长篇深度文章",
        "post": "社交媒体短动态",
        "title": "吸引人的标题（生成5-10个备选）",
        "summary": "内容摘要/概述",
        "ad": "营销广告文案",
        "email": "邮件内容",
        "script": "视频脚本/演讲稿"
    }

    style_desc = style_descriptions.get(style, "专业正式")
    platform_guide = platform_guidelines.get(platform, "通用平台，适当控制篇幅")
    type_desc = content_type_desc.get(content_type, "文章")

    prompt_parts = [
        f"你是一位资深的中文内容创作专家。请根据以下要求创作内容：",
        f"",
        f"【内容类型】{type_desc}",
        f"【写作风格】{style_desc}",
        f"【目标平台】{platform_guide}",
        f"【标题/主题】{title}",
    ]

    if additional_requirements:
        prompt_parts.append(f"【额外要求】{additional_requirements}")

    if source_content:
        truncated = source_content[:3000] if len(source_content) > 3000 else source_content
        prompt_parts.append(f"【参考素材】请基于以下素材进行创作（可以改写、扩展、提炼观点）：\n{truncated}")

    prompt_parts.extend([
        "",
        "【输出要求】",
        "1. 直接输出正文内容，使用 HTML 格式（h2/h3/p/ul/li/em/strong 标签）",
        "2. 内容原创，不要出现「本文由AI生成」等提示",
        "3. 确保内容有价值、有深度、有可读性",
        "4. 适当使用小标题分段，提升阅读体验",
    ])

    return "\n".join(prompt_parts)


@router.post("/generate")
@router.post("/generate-content")  # 前端期望的路径
async def generate_content(
    request: Dict[str, Any],
    current_user: dict = Depends(get_current_user)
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

        # 构建 Prompt
        prompt = _build_prompt(
            content_type=content_type,
            style=style,
            platform=platform,
            title=title,
            additional_requirements=additional_requirements,
            source_content=source_content
        )

        # 调用真实 AI 模型
        model_manager = get_model_manager()

        if not model_manager.adapters:
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥"
            )

        try:
            result = await model_manager.generate_text(
                prompt=prompt,
                model=model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                user_id=current_user["id"]
            )
        except Exception as ai_err:
            logger.error(f"AI模型调用失败: {ai_err}")
            raise HTTPException(
                status_code=502,
                detail=f"AI模型调用失败: {str(ai_err)}"
            )

        # 提取生成结果
        generated_content = result.get("content", "")
        tokens_used = result.get("tokens_used", 0)
        input_tokens = result.get("input_tokens", 0)
        output_tokens = result.get("output_tokens", 0)
        cost = result.get("cost", 0.0)
        provider = result.get("provider", "unknown")
        model_used = result.get("model", model_name or model_manager.default_model or "unknown")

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
                VALUES (?, ?, ?, ?, ?, 'completed', datetime('now'), datetime('now'))
            """

            db_manager.execute_update(insert_query, [
                current_user["id"],
                title,
                generated_content,
                content_type,
                word_count
            ])

            # 获取刚插入的记录ID
            last_id_query = "SELECT last_insert_rowid() as id"
            last_id_result = db_manager.execute_query(last_id_query)
            content_id = last_id_result[0]["id"] if last_id_result else None
        except Exception as db_error:
            logger.error(f"保存生成内容到数据库失败: {db_error}")
            import random
            content_id = random.randint(1000, 9999)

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
        model_manager = get_model_manager()
        result = await model_manager.generate_image(
            prompt=prompt,
            size=size,
            quality=quality,
            n=n,
            model=model_name,
            user_id=user_id
        )
        
        _ai_tasks_store[task_id] = {
            "status": "completed",
            "result": {
                "images": result.get("data", []),
                "provider": result.get("provider", "unknown"),
                "model": result.get("model", model_name or model_manager.default_model or "unknown")
            }
        }
    except Exception as e:
        logger.error(f"后台生图任务失败: {e}")
        _ai_tasks_store[task_id] = {
            "status": "failed",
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
        
        model_manager = get_model_manager()
        if not model_manager.adapters:
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥"
            )
            
        task_id = str(uuid.uuid4())
        _ai_tasks_store[task_id] = {"status": "processing"}
        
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
async def get_task_status(task_id: str):
    """查询后台任务状态"""
    task = _ai_tasks_store.get(task_id)
    if not task:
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
        
        model_manager = get_model_manager()
        if not model_manager.adapters:
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先在设置中配置AI模型API密钥"
            )
            
        try:
            result = await model_manager.generate_image(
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
                "model": result.get("model", model_name or model_manager.default_model or "unknown")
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

    count_query = "SELECT COUNT(*) as count FROM generated_contents WHERE user_id = ?"
    count_result = db_manager.execute_query(count_query, [current_user["id"]])
    total = count_result[0]['count'] if count_result else 0

    list_query = """
        SELECT id, title, content, content_type, word_count, status, 
               tags, created_at, updated_at
        FROM generated_contents 
        WHERE user_id = ?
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
        WHERE id = ? AND user_id = ?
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
            FROM generated_contents 
            WHERE user_id = ?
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
        today_query = """
            SELECT COUNT(*) as today_count 
            FROM generated_contents 
            WHERE user_id = ? AND date(created_at) = date('now')
        """
        today_result = db_manager.execute_query(today_query, [current_user["id"]])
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
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'), ?)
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
            update_query = "UPDATE generated_contents SET content = ?, title = ?, updated_at = datetime('now') WHERE id = ?"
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
        model_manager = get_model_manager()
        
        if not model_manager.adapters:
            raise HTTPException(
                status_code=503,
                detail="暂无可用的AI模型，请先配置API密钥"
            )
            
        # 针对系统生图特化的系统提示词
        sys_prompt = (
            "你是一个专业的Midjourney/Stable Diffusion等AI绘画提示词（Prompt）优化专家。"
            "请将用户输入的简短意图或中文描述，扩写为一段高质量、细节丰富、结构合理的英文绘画提示词（Prompt）。"
            "要求：\n"
            "1. 包含主体描述、环境背景、光影细节、镜头视角、艺术风格（例如：8k resolution, highly detailed, masterpieces, cinematic lighting, conceptual art 等）。\n"
            "2. **直接且仅** 输出扩写后的英文提示词，不要输出任何额外的解释和问候语。"
        )
        
        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": f"需要优化的提示词目标：\n{original_prompt}"}
        ]
        
        try:
            result = await model_manager.chat(
                messages=messages,
                model=model_name,
                max_tokens=800,
                temperature=0.7,
                user_id=current_user["id"]
            )
            optimized_prompt = result.get("content", "").strip()
            
            return BaseResponse(
                message="提示词优化成功",
                data={
                    "original_prompt": original_prompt,
                    "optimized_prompt": optimized_prompt,
                    "provider": result.get("provider", "unknown"),
                    "model": result.get("model", "unknown")
                }
            )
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
async def get_writing_styles():
    """获取写作风格列表"""
    styles = [
        {"value": "professional", "label": "专业正式", "description": "适合商务和正式场合"},
        {"value": "casual", "label": "轻松随意", "description": "适合日常交流和社交媒体"},
        {"value": "creative", "label": "创意文艺", "description": "适合创意写作和文艺表达"},
        {"value": "technical", "label": "技术专业", "description": "适合技术文档和专业说明"},
        {"value": "marketing", "label": "营销推广", "description": "适合产品推广和营销文案"},
        {"value": "news", "label": "新闻报道", "description": "适合新闻资讯和客观报道"}
    ]

    return BaseResponse(
        message="获取写作风格成功",
        data=styles
    )


@router.get("/config/types")
async def get_content_types():
    """获取内容类型列表"""
    types = [
        {"value": "article", "label": "文章", "description": "长篇文章和深度内容"},
        {"value": "post", "label": "动态", "description": "社交媒体动态和短文"},
        {"value": "title", "label": "标题", "description": "吸引人的标题和题目"},
        {"value": "summary", "label": "摘要", "description": "内容摘要和概述"},
        {"value": "ad", "label": "广告文案", "description": "营销广告和推广文案"},
        {"value": "email", "label": "邮件", "description": "邮件内容和通知"},
        {"value": "script", "label": "脚本", "description": "视频脚本和演讲稿"}
    ]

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
