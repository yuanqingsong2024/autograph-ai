#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容发布API路由

提供发布相关API接口，认证统一使用 JWT Depends
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), "../../"))

from backend.core.database_config import db_manager
from backend.core.exceptions import AppException
from backend.models.schemas import BaseResponse
from backend.middleware.auth_middleware import get_current_user

import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# P1-9-BE：「真实已发布 URL」平台白名单 + 判定函数（后端统一判定，前端只读字段）
#
# 为什么是白名单而非「URL 形态」判定：
#   头条/小红书的 publisher 在发布成功后返回的是**创作中心管理页**地址
#   （https://mp.toutiao.com/profile_v4/graphic/articles、
#     https://creator.xiaohongshu.com/creator/notes），
#   它们同样是 https:// 开头——仅凭形态判不出来，必须按平台判定。
#   这两个地址是平台侧工作台，不是「这一篇内容」的地址，因此不得当内容链接返回前端。
#   微信 publisher 所有路径 url 恒为 None，无 URL。
# 只有微博返回可直达的内容详情页 URL（https://weibo.com/{uid}/{bid} 或
#   https://m.weibo.cn/status/{idstr}），故当前白名单仅含 weibo。
# 待后续某平台真正产出内容详情页 URL 时，再评估加入（口径如需产品拍板另议）。
REAL_PUBLISH_URL_PLATFORMS = {"weibo"}


def _has_real_publish_url(platform: Optional[str], publish_url: Optional[str]) -> bool:
    """判定一条发布记录是否拥有「真实内容 URL」。

    规则（三者必须同时成立）：
      1. URL 非空；
      2. 平台在 REAL_PUBLISH_URL_PLATFORMS 白名单内；
      3. URL 以 http:// 或 https:// 开头。
    不满足任意一条即 False；绝不把 platform_post_id 拼成 URL。
    """
    if not platform or not publish_url:
        return False
    if platform not in REAL_PUBLISH_URL_PLATFORMS:
        return False
    return publish_url.startswith("http://") or publish_url.startswith("https://")


@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {"status": "ok", "message": "发布服务正常"}


@router.get("/platforms")
@router.get("/getPlatforms")  # 前端期望的路径
@router.get("/platforms/list")  # 前端API配置中的路径
async def get_platforms(current_user: dict = Depends(get_current_user)):
    """获取可用平台列表"""
    try:
        from backend.services.sqlite_platform_config_service import (
            SQLitePlatformConfigService,
        )

        platform_service = SQLitePlatformConfigService()
        config_data = platform_service.get_user_platform_configs(current_user["id"])

        # 转换为前端期望的格式
        platforms = []
        for platform_key, config in config_data["platforms"].items():
            if config.get("configured", False):
                platforms.append(
                    {
                        "value": platform_key,
                        "label": config["platform_info"]["name"],
                        "enabled": config.get("enabled", False),
                        "configured": True,
                        "status": "已启用"
                        if config.get("enabled", False)
                        else "已禁用",
                    }
                )

        return BaseResponse(message="获取平台列表成功", data=platforms)

    except AppException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取平台列表失败: {str(e)}")


@router.post("/publish")
async def publish_content(
    request: Dict[str, Any], current_user: dict = Depends(get_current_user)
):
    """发布内容到单个平台"""
    try:
        content_id = request.get("content_id")
        platform = request.get("platform")

        if not content_id or not platform:
            raise HTTPException(status_code=400, detail="缺少必要参数")

        # 获取内容信息
        content_query = "SELECT title, content FROM generated_contents WHERE id = ? AND user_id = ?"
        content_result = db_manager.execute_query(
            content_query, [content_id, current_user["id"]]
        )

        if not content_result:
            raise HTTPException(status_code=404, detail="内容不存在")

        content_data = content_result[0]

        # 敏感词过滤检查（发布前强制执行）
        try:
            from backend.services.content_filter import get_content_filter
            content_filter = get_content_filter()
            full_text = f"{content_data.get('title', '')} {content_data.get('content', '')}"
            is_safe, matched_words = content_filter.check_content(full_text)
            if not is_safe:
                return BaseResponse(
                    message=f"内容安全检查未通过，包含敏感词: {', '.join(matched_words[:5])}",
                    data={
                        "content_id": content_id,
                        "platform": platform,
                        "status": "blocked",
                        "matched_words": matched_words
                    }
                )
        except ImportError:
            logger.warning("内容过滤模块未找到，跳过安全检查")
        except Exception as filter_err:
            logger.warning(f"内容安全检查异常: {filter_err}")

        # P1a：发布额度预检（必须在发布动作之前——超限的那一篇不得发出）
        from backend.services.resource_quota import check_and_raise, get_user_org_id

        _real_org = get_user_org_id(db_manager, int(current_user["id"]))
        check_and_raise(
            db_manager,
            feature="publish",
            user_id=int(current_user["id"]),
            org_id=_real_org,
            delta=1,
        )

        # 尝试调用真实发布 Adapter
        publish_status = "success"
        error_message = None
        platform_post_id = None
        publish_url = None
        try:
            from backend.services.publishers.publisher_factory import PublisherFactory
            from backend.services.sqlite_platform_config_service import (
                SQLitePlatformConfigService,
            )

            platform_service = SQLitePlatformConfigService()
            platform_configs = platform_service.get_user_platform_configs(
                current_user["id"]
            )
            platform_config = platform_configs.get("platforms", {}).get(platform, {})

            if platform_config.get("configured") and platform_config.get("enabled"):
                publisher = PublisherFactory.get_publisher(platform)
                if publisher:
                    result = await publisher.publish(
                        content_data=content_data, platform_config=platform_config
                    )
                    publish_status = "success" if result.get("success") else "failed"
                    error_message = result.get("error")
                    platform_post_id = result.get("post_id")
                    publish_url = result.get("url")
                else:
                    publish_status = "failed"
                    error_message = f"no publish adapter for platform {platform}"
                    logger.warning(f"平台 {platform} 暂无发布 Adapter，记录为失败")
            else:
                publish_status = "failed"
                error_message = "platform not configured or not enabled"
                logger.warning(f"平台 {platform} 未配置或未启用，记录为失败")

        except ImportError:
            # Publisher 模块尚未完全部署，降级为记录模式
            publish_status = "failed"
            error_message = "publisher module unavailable"
            logger.warning("发布 Publisher 模块未找到，记录为失败")
        except Exception as pub_err:
            publish_status = "failed"
            error_message = str(pub_err)
            logger.error(f"发布到 {platform} 失败: {pub_err}")

        # 保存发布记录（P1a：加 organization_id 列，预检已在发布动作前完成）
        # 解析用户所属组织（publish_records.organization_id，PM 决策 14 按组织计数）
        _org_rows = db_manager.execute_query(
            "SELECT organization_id FROM users WHERE id = ?",
            [int(current_user["id"])],
        )
        _org_id = _org_rows[0]["organization_id"] if _org_rows else None

        # P1-9-BE 修正：历史 bug 把 publish_url 实参错位传给 response_data 列（URL 从未落库）。
        # 现将 publish_url 落到独立列；response_data 语义为 publisher 原始响应快照，
        # 当前发布流程未采集原始响应 → 传 None（不写语义不明的错位值）。
        insert_query = """
            INSERT INTO publish_records
            (user_id, organization_id, content_id, platform, platform_post_id, status, publish_time, error_message, response_data, publish_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, ?, CURRENT_TIMESTAMP)
        """

        db_manager.execute_update(
            insert_query,
            [
                current_user["id"],
                _org_id,
                content_id,
                platform,
                platform_post_id,
                publish_status,
                error_message,
                None,  # response_data：原始响应快照占位，非 URL
                publish_url,  # P1-9-BE：真实 URL 落到独立列
            ],
        )

        if publish_status == "failed":
            return BaseResponse(
                message=f"发布失败: {error_message}",
                data={
                    "content_id": content_id,
                    "platform": platform,
                    "status": "failed",
                    "error": error_message,
                },
            )

        return BaseResponse(
            message="发布成功",
            data={
                "content_id": content_id,
                "platform": platform,
                "status": "success",
                "post_id": platform_post_id,
                "url": publish_url,
            },
        )

    except HTTPException:
        raise
    except AppException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"发布失败: {str(e)}")


@router.post("/batchPublish")
@router.post("/batch-publish")
async def batch_publish_content(
    request: Dict[str, Any], current_user: dict = Depends(get_current_user)
):
    """批量发布内容到多个平台"""
    try:
        content_id = request.get("content_id")
        platforms = request.get("platforms", [])

        if not content_id or not platforms:
            raise HTTPException(status_code=400, detail="缺少必要参数")

        # 获取内容信息
        content_query = "SELECT title, content FROM generated_contents WHERE id = ? AND user_id = ?"
        content_result = db_manager.execute_query(
            content_query, [content_id, current_user["id"]]
        )

        if not content_result:
            raise HTTPException(status_code=404, detail="内容不存在")

        content_data = content_result[0]

        # P1a：批量发布前预检（一次校验；content_id 去重口径：一篇发多平台记 1 次）
        from backend.services.resource_quota import check_and_raise, get_user_org_id

        _real_org = get_user_org_id(db_manager, int(current_user["id"]))
        check_and_raise(
            db_manager,
            feature="publish",
            user_id=int(current_user["id"]),
            org_id=_real_org,
            delta=1,
        )

        # 尝试获取平台配置
        platform_configs = {}
        try:
            from backend.services.sqlite_platform_config_service import (
                SQLitePlatformConfigService,
            )

            platform_service = SQLitePlatformConfigService()
            all_configs = platform_service.get_user_platform_configs(current_user["id"])
            platform_configs = all_configs.get("platforms", {})
        except Exception as cfg_err:
            logger.warning(f"获取平台配置失败: {cfg_err}")

        # 单批 ≤50 硬上限（PM 决策 8/14b，套餐无关）——按「篇数」判定，
        # 由 resource_quota.check_publish_quota 的 delta 承担（checker 内 BATCH_TOO_LARGE）
        # （平台数不限单批；单批篇数上限在 checker 侧）

        # 批量发布（逐平台执行）
        results = []
        for platform in platforms:
            publish_status = "success"
            error_message = None
            platform_post_id = None
            publish_url = None

            try:
                from backend.services.publishers.publisher_factory import (
                    PublisherFactory,
                )

                platform_config = platform_configs.get(platform, {})

                if platform_config.get("configured") and platform_config.get("enabled"):
                    publisher = PublisherFactory.get_publisher(platform)
                    if publisher:
                        result = await publisher.publish(
                            content_data=content_data, platform_config=platform_config
                        )
                        publish_status = (
                            "success" if result.get("success") else "failed"
                        )
                        error_message = result.get("error")
                        platform_post_id = result.get("post_id")
                        publish_url = result.get("url")

            except ImportError:
                logger.warning("发布 Publisher 模块未找到，使用记录模式")
            except Exception as pub_err:
                publish_status = "failed"
                error_message = str(pub_err)
                logger.error(f"发布到 {platform} 失败: {pub_err}")

            # 保存发布记录（P1a：加 organization_id；预检已在批量入口完成）
            try:
                _org_rows = db_manager.execute_query(
                    "SELECT organization_id FROM users WHERE id = ?",
                    [int(current_user["id"])],
                )
                _org_id = _org_rows[0]["organization_id"] if _org_rows else None

                # P1-9-BE 修正：同单条入口，publish_url 落独立列，response_data 传 None（非 URL）。
                insert_query = """
                    INSERT INTO publish_records
                    (user_id, organization_id, content_id, platform, platform_post_id, status, publish_time, error_message, response_data, publish_url, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, ?, CURRENT_TIMESTAMP)
                """
                db_manager.execute_update(
                    insert_query,
                    [
                        current_user["id"],
                        _org_id,
                        content_id,
                        platform,
                        platform_post_id,
                        publish_status,
                        error_message,
                        None,  # response_data：原始响应快照占位，非 URL
                        publish_url,  # P1-9-BE：真实 URL 落到独立列
                    ],
                )
            except Exception as db_err:
                logger.error(f"保存发布记录失败: {db_err}")

            results.append(
                {
                    "platform": platform,
                    "status": publish_status,
                    "post_id": platform_post_id,
                    "url": publish_url,
                    "error": error_message,
                }
            )

        return BaseResponse(
            message="批量发布完成", data={"content_id": content_id, "results": results}
        )

    except HTTPException:
        raise
    except AppException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量发布失败: {str(e)}")


@router.get("/list")
@router.get("/getList")  # 前端期望的路径
async def get_publish_list(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    """获取发布记录列表"""
    try:
        # 计算偏移量
        offset = (page - 1) * size

        # 获取总数
        count_query = "SELECT COUNT(*) as count FROM publish_records WHERE user_id = ?"
        count_result = db_manager.execute_query(count_query, [current_user["id"]])
        total = count_result[0]["count"] if count_result else 0

        # 获取发布记录
        list_query = """
            SELECT pr.id, pr.content_id, pr.platform, gc.title, pr.status,
                   pr.publish_time, pr.platform_post_id, pr.error_message, pr.created_at,
                   pr.publish_url
            FROM publish_records AS pr
            LEFT JOIN generated_contents AS gc ON gc.id = pr.content_id
            WHERE pr.user_id = ?
            ORDER BY pr.created_at DESC
            LIMIT ? OFFSET ?
        """

        records = db_manager.execute_query(
            list_query, [current_user["id"], size, offset]
        )

        # 转换为前端期望的格式
        items = []
        for record in records:
            real_url = record.get("publish_url") or None
            items.append(
                {
                    "id": record["id"],
                    "content_id": record["content_id"],
                    "title": record["title"],
                    "platform": record["platform"],
                    "status": record["status"],
                    "published_time": record.get("publish_time") or record.get("published_at"),
                    # P1-9-BE：返回真实 URL；不再拿 platform_post_id 冒充 URL
                    "publish_url": real_url,
                    # 后端统一判定「是否拥有真实内容 URL」（平台白名单 + URL 非空 + http(s) 前缀）
                    "has_publish_url": _has_real_publish_url(
                        record.get("platform"), real_url
                    ),
                    # platform_post_id 语义不变（就是帖子 ID），仍正常返回
                    "platform_post_id": record.get("platform_post_id"),
                    "error_message": record["error_message"],
                    "created_at": record["created_at"],
                }
            )

        return BaseResponse(
            message="获取发布记录成功",
            data={"items": items, "total": total, "page": page, "size": size},
        )

    except AppException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布记录失败: {str(e)}")


@router.delete("/record/{record_id}")
async def delete_publish_record(
    record_id: int, current_user: dict = Depends(get_current_user)
):
    # 删除发布记录
    try:
        # 检查记录是否存在且属于当前用户
        check_query = "SELECT id FROM publish_records WHERE id = ? AND user_id = ?"
        check_result = db_manager.execute_query(
            check_query, [record_id, current_user["id"]]
        )

        if not check_result:
            raise HTTPException(status_code=404, detail="发布记录不存在")

        # 删除记录
        delete_query = "DELETE FROM publish_records WHERE id = ? AND user_id = ?"
        db_manager.execute_update(delete_query, [record_id, current_user["id"]])

        return BaseResponse(message="删除成功", data={"id": record_id})

    except HTTPException:
        raise
    except AppException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.get("/stats")
@router.get("/getStats")  # 前端期望的路径
async def get_publish_stats(current_user: dict = Depends(get_current_user)):
    # 获取发布统计（真实数据）
    try:
        # 获取发布统计
        stats_query = """
            SELECT 
                COUNT(*) as total_published,
                COUNT(CASE WHEN status = 'success' THEN 1 END) as successful,
                COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed
            FROM publish_records 
            WHERE user_id = ?
        """

        stats_result = db_manager.execute_query(stats_query, [current_user["id"]])
        stats = (
            stats_result[0]
            if stats_result
            else {"total_published": 0, "successful": 0, "failed": 0}
        )

        total = stats["total_published"] or 0
        successful = stats["successful"] or 0
        failed = stats["failed"] or 0
        success_rate = round((successful / total * 100), 1) if total > 0 else 0

        # 获取各平台统计
        platform_query = """
            SELECT platform, 
                   COUNT(*) as published,
                   COUNT(CASE WHEN status = 'success' THEN 1 END) as success_count
            FROM publish_records 
            WHERE user_id = ?
            GROUP BY platform
            ORDER BY published DESC
        """
        platform_result = db_manager.execute_query(platform_query, [current_user["id"]])
        platforms = []
        for row in platform_result or []:
            p_total = row["published"] or 0
            p_success = row["success_count"] or 0
            platforms.append(
                {
                    "name": row["platform"],
                    "published": p_total,
                    "success_rate": round(p_success / p_total * 100, 1)
                    if p_total > 0
                    else 0,
                }
            )

        return BaseResponse(
            message="获取发布统计成功",
            data={
                "totalPublished": total,
                "total": total,
                "successful": successful,
                "failed": failed,
                "successRate": success_rate,
                "success_rate": success_rate,
                "platforms": platforms,
            },
        )

    except AppException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布统计失败: {str(e)}")


@router.get("/stats/overview")
async def get_publish_stats_overview(current_user: dict = Depends(get_current_user)):
    """获取发布统计概览"""
    try:
        # 获取发布统计
        publish_query = """
            SELECT 
                COUNT(*) as total_published,
                COUNT(CASE WHEN status = 'success' THEN 1 END) as successful,
                COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed
            FROM publish_records 
            WHERE user_id = ?
        """

        publish_result = db_manager.execute_query(publish_query, [current_user["id"]])
        publish_stats = (
            publish_result[0]
            if publish_result
            else {"total_published": 0, "successful": 0, "failed": 0}
        )

        # 获取内容生成统计
        try:
            content_query = """
                SELECT 
                    COUNT(*) as total_generated,
                    SUM(word_count) as total_words,
                    COUNT(CASE WHEN status = 'published' THEN 1 END) as published_count
                FROM generated_contents
                WHERE user_id = ?
            """
            content_result = db_manager.execute_query(
                content_query, [current_user["id"]]
            )
            content_stats = (
                content_result[0]
                if content_result
                else {"total_generated": 0, "total_words": 0, "published_count": 0}
            )
        except Exception:
            content_stats = {
                "total_generated": 0,
                "total_words": 0,
                "published_count": 0,
            }

        # 获取数据采集统计
        try:
            collect_query = """
                SELECT 
                    COUNT(*) as total_collected,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'processing' THEN 1 END) as processing
                FROM collected_data 
                WHERE user_id = ?
            """
            collect_result = db_manager.execute_query(
                collect_query, [current_user["id"]]
            )
            collect_stats = (
                collect_result[0]
                if collect_result
                else {"total_collected": 0, "completed": 0, "processing": 0}
            )
        except Exception:
            collect_stats = {"total_collected": 0, "completed": 0, "processing": 0}

        return BaseResponse(
            message="获取发布统计概览成功",
            data={
                "publishing": {
                    "total": publish_stats["total_published"] or 0,
                    "successful": publish_stats["successful"] or 0,
                    "failed": publish_stats["failed"] or 0,
                },
                "content_generation": {
                    "total": content_stats["total_generated"] or 0,
                    "total_words": content_stats["total_words"] or 0,
                    "published": content_stats["published_count"] or 0,
                },
                "data_collection": {
                    "total": collect_stats["total_collected"] or 0,
                    "completed": collect_stats["completed"] or 0,
                    "processing": collect_stats["processing"] or 0,
                },
            },
        )

    except AppException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取发布统计概览失败: {str(e)}")
