"""
批量操作路由
提供统一的批量操作API,支持批量删除、批量发布等功能
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from enum import Enum
import logging
from datetime import datetime
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from backend.core.database import (
    get_db, CollectedData, GeneratedContent, PublishRecord
)
from backend.middleware.auth_middleware import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/batch", tags=["批量操作"])


# ==================== 数据模型 ====================

class OperationType(str, Enum):
    """操作类型"""
    DELETE = "delete"
    PUBLISH = "publish"
    UPDATE = "update"
    ARCHIVE = "archive"


class ContentType(str, Enum):
    """内容类型"""
    DATA_COLLECTION = "data_collection"
    AI_GENERATION = "ai_generation"
    PUBLISHING = "publishing"
    TEMPLATE = "template"


class BatchDeleteRequest(BaseModel):
    """批量删除请求"""
    ids: List[int] = Field(..., description="要删除的ID列表", min_items=1)
    content_type: ContentType = Field(..., description="内容类型")
    force: bool = Field(default=False, description="是否强制删除")


class BatchPublishRequest(BaseModel):
    """批量发布请求"""
    ids: List[int] = Field(..., description="要发布的内容ID列表", min_items=1)
    platforms: List[str] = Field(..., description="目标平台列表", min_items=1)
    schedule_time: Optional[datetime] = Field(None, description="定时发布时间")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="发布选项")


class BatchUpdateRequest(BaseModel):
    """批量更新请求"""
    ids: List[int] = Field(..., description="要更新的ID列表", min_items=1)
    content_type: ContentType = Field(..., description="内容类型")
    updates: Dict[str, Any] = Field(..., description="更新字段")


class BatchOperationResult(BaseModel):
    """批量操作结果"""
    success_count: int = Field(..., description="成功数量")
    failed_count: int = Field(..., description="失败数量")
    total_count: int = Field(..., description="总数量")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="错误列表")
    details: Optional[Dict[str, Any]] = Field(None, description="详细信息")


class BatchOperationResponse(BaseModel):
    """批量操作响应"""
    success: bool
    message: str
    result: BatchOperationResult
    timestamp: datetime = Field(default_factory=datetime.now)


# ==================== 内容类型到数据库模型的映射 ====================

def get_model_for_content_type(content_type: ContentType):
    """根据内容类型获取对应的数据库模型"""
    model_map = {
        ContentType.DATA_COLLECTION: CollectedData,
        ContentType.AI_GENERATION: GeneratedContent,
        ContentType.PUBLISHING: PublishRecord,
    }
    return model_map.get(content_type)


# ==================== 辅助函数 ====================

def validate_ids_sync(
    db: Session,
    ids: List[int],
    content_type: ContentType,
    user_id: Optional[int] = None,
    org_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    验证ID列表的有效性（同步版本）

    Args:
        db: 数据库会话
        ids: ID列表
        content_type: 内容类型
        user_id: 当前登录用户（保留兼容；决策 18 后不再作为主过滤条件）
        org_id: 当前登录用户所属组织（决策 18：组织级 ownership 主过滤条件）

    Returns:
        验证结果
    """
    model = get_model_for_content_type(content_type)
    if not model:
        return {
            "valid_ids": [],
            "invalid_ids": ids,
            "valid_count": 0,
            "invalid_count": len(ids)
        }

    # 决策 18：组织必须存在，且模型必须支持组织过滤（三表均有 organization_id）
    if org_id is None or not hasattr(model, "organization_id"):
        return {
            "valid_ids": [],
            "invalid_ids": ids,
            "valid_count": 0,
            "invalid_count": len(ids)
        }

    # 查询数据库中存在的ID（组织级：同组织任意成员可操作，跨组织严格隔离）
    query = db.query(model.id)
    query = query.filter(model.organization_id == org_id)
    existing_ids = query.filter(model.id.in_(ids)).all()
    existing_id_set = {row[0] for row in existing_ids}

    valid_ids = [id for id in ids if id in existing_id_set]
    invalid_ids = [id for id in ids if id not in existing_id_set]

    return {
        "valid_ids": valid_ids,
        "invalid_ids": invalid_ids,
        "valid_count": len(valid_ids),
        "invalid_count": len(invalid_ids)
    }


async def validate_ids(
    ids: List[int],
    content_type: ContentType,
    user_id: Optional[int] = None,
    org_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    验证ID列表的有效性（异步包装）

    Args:
        ids: ID列表
        content_type: 内容类型
        user_id: 当前登录用户（保留兼容；决策 18 后不作主过滤）
        org_id: 当前登录用户所属组织（决策 18：组织级 ownership）

    Returns:
        验证结果
    """
    # 使用同步方式获取数据库会话
    db_gen = get_db()
    db = next(db_gen)
    try:
        return validate_ids_sync(db, ids, content_type, user_id, org_id)
    finally:
        db.close()


async def delete_items_by_type(
    ids: List[int],
    content_type: ContentType,
    force: bool = False,
    user_id: Optional[int] = None,
    org_id: Optional[int] = None,
) -> BatchOperationResult:
    """
    根据类型删除项目
    
    Args:
        ids: ID列表
        content_type: 内容类型
        force: 是否强制删除
        user_id: 当前登录用户（保留兼容；决策 18 后不作主过滤）
        org_id: 当前登录用户所属组织（决策 18：组织级 ownership）

    Returns:
        操作结果
    """
    model = get_model_for_content_type(content_type)
    if not model:
        return BatchOperationResult(
            success_count=0,
            failed_count=len(ids),
            total_count=len(ids),
            errors=[{"error": f"不支持的内容类型: {content_type}"}]
        )
    
    success_count = 0
    failed_count = 0
    errors = []
    
    # 使用同步方式获取数据库会话
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        for item_id in ids:
            try:
                # 查找记录（组织级：同组织任意成员可删，跨组织严格隔离）
                query = db.query(model)
                if org_id is not None and hasattr(model, "organization_id"):
                    query = query.filter(model.organization_id == org_id)
                elif org_id is None:
                    # 无组织归属 → 一律无权（不回退用户级、不看全部数据）
                    raise PermissionError("无组织归属，无权删除")
                item = query.filter(model.id == item_id).first()
                if item:
                    db.delete(item)
                    success_count += 1
                    logger.info(f"删除 {content_type} 项目: {item_id}")
                else:
                    failed_count += 1
                    errors.append({
                        "id": item_id,
                        "error": "记录不存在或无权访问"
                    })
            except Exception as e:
                failed_count += 1
                errors.append({
                    "id": item_id,
                    "error": str(e)
                })
                logger.error(f"删除项目 {item_id} 失败: {str(e)}")
        
        # 提交事务
        db.commit()
        
    except Exception as e:
        db.rollback()
        logger.error(f"批量删除事务失败: {str(e)}")
        return BatchOperationResult(
            success_count=0,
            failed_count=len(ids),
            total_count=len(ids),
            errors=[{"error": f"事务失败: {str(e)}"}]
        )
    finally:
        db.close()
    
    return BatchOperationResult(
        success_count=success_count,
        failed_count=failed_count,
        total_count=len(ids),
        errors=errors
    )


async def publish_items(
    ids: List[int],
    platforms: List[str],
    options: Dict[str, Any],
    user_id: Optional[int] = None,
    org_id: Optional[int] = None,
) -> BatchOperationResult:
    """
    批量发布项目

    Args:
        ids: 内容ID列表（GeneratedContent 的 ID）
        platforms: 平台列表
        options: 发布选项
        user_id: 当前登录用户（P1a 额度预检与沉淀记录使用；优先于 options 传入值）
        org_id: 当前登录用户所属组织（决策 18：组织级 ownership；无组织 → 拒绝）

    Returns:
        操作结果
    """
    # P1a：发布额度预检（多篇 × 多平台 → 消耗 len(ids) 篇，content_id 去重口径，
    # 一篇发多平台只计 1 篇；须在发布动作之前，超限整批拒绝）
    # user_id 偏好：显式实参 > options 透传（options 来自客户端，不可信，仅作兼容）
    _uid = user_id if user_id is not None else (
        int(options.get("user_id", 0)) if isinstance(options, dict) else 0
    )
    if ids and _uid:
        from backend.core.database_config import db_manager
        from backend.services.resource_quota import check_and_raise, get_user_org_id

        _real_org = org_id if org_id is not None else get_user_org_id(db_manager, _uid)
        check_and_raise(
            db_manager,
            feature="publish",
            user_id=_uid,
            org_id=_real_org,
            delta=len(ids),
        )
        org_id = _real_org

    success_count = 0
    failed_count = 0
    errors = []
    
    # 使用同步方式获取数据库会话
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        for item_id in ids:
            try:
                # 检查内容是否存在（组织级：同组织任意成员可发布本组织内容，跨组织隔离）
                query = db.query(GeneratedContent)
                if org_id is not None:
                    query = query.filter(GeneratedContent.organization_id == org_id)
                else:
                    # 无组织归属 → 一律无权（不回退用户级）
                    failed_count += 1
                    errors.append({
                        "id": item_id,
                        "error": "当前账号未归属任何组织，无权发布",
                        "platforms": platforms
                    })
                    continue
                content = query.filter(GeneratedContent.id == item_id).first()
                if not content:
                    failed_count += 1
                    errors.append({
                        "id": item_id,
                        "error": "内容不存在或无权访问",
                        "platforms": platforms
                    })
                    continue
                
                # P1a：发布记录按组织计数（PM 决策 14 方案 A）——解析用户所属组织
                from backend.core.database_config import db_manager
                _org_rows = db_manager.execute_query(
                    "SELECT organization_id FROM users WHERE id = ?",
                    [content.user_id],
                )
                _org_id = _org_rows[0]["organization_id"] if _org_rows else None

                # 为每个平台创建发布记录
                for platform in platforms:
                    publish_record = PublishRecord(
                        user_id=content.user_id,
                        organization_id=_org_id,
                        content_id=item_id,
                        platform=platform,
                        status="pending",
                        created_at=datetime.now()
                    )
                    db.add(publish_record)
                
                # 更新内容状态为已发布
                content.status = "published"
                
                success_count += 1
                logger.info(f"发布内容 {item_id} 到平台: {platforms}")
                
            except Exception as e:
                failed_count += 1
                errors.append({
                    "id": item_id,
                    "error": str(e),
                    "platforms": platforms
                })
                logger.error(f"发布内容 {item_id} 失败: {str(e)}")
        
        # 提交事务
        db.commit()
        
    except Exception as e:
        db.rollback()
        logger.error(f"批量发布事务失败: {str(e)}")
        return BatchOperationResult(
            success_count=0,
            failed_count=len(ids),
            total_count=len(ids),
            errors=[{"error": f"事务失败: {str(e)}"}]
        )
    finally:
        db.close()
    
    return BatchOperationResult(
        success_count=success_count,
        failed_count=failed_count,
        total_count=len(ids),
        errors=errors,
        details={
            "platforms": platforms,
            "options": options
        }
    )


async def update_items(
    ids: List[int],
    content_type: ContentType,
    updates: Dict[str, Any],
    user_id: Optional[int] = None,
    org_id: Optional[int] = None,
) -> BatchOperationResult:
    """
    批量更新项目
    
    Args:
        ids: ID列表
        content_type: 内容类型
        updates: 更新字段
        user_id: 当前登录用户（保留兼容；决策 18 后不作主过滤）
        org_id: 当前登录用户所属组织（决策 18：组织级 ownership）

    Returns:
        操作结果
    """
    model = get_model_for_content_type(content_type)
    if not model:
        return BatchOperationResult(
            success_count=0,
            failed_count=len(ids),
            total_count=len(ids),
            errors=[{"error": f"不支持的内容类型: {content_type}"}]
        )
    
    # 定义允许更新的字段（安全白名单）
    allowed_fields = {
        ContentType.DATA_COLLECTION: ['title', 'content', 'keywords', 'status'],
        ContentType.AI_GENERATION: ['title', 'content', 'summary', 'tags', 'status', 'style'],
        ContentType.PUBLISHING: ['status', 'platform', 'error_message'],
    }
    
    allowed = allowed_fields.get(content_type, [])
    safe_updates = {k: v for k, v in updates.items() if k in allowed}
    
    if not safe_updates:
        return BatchOperationResult(
            success_count=0,
            failed_count=len(ids),
            total_count=len(ids),
            errors=[{"error": "没有有效的更新字段"}]
        )
    
    success_count = 0
    failed_count = 0
    errors = []
    
    # 使用同步方式获取数据库会话
    db_gen = get_db()
    db = next(db_gen)
    
    try:
        for item_id in ids:
            try:
                # 查找记录（组织级：同组织任意成员可更新，跨组织严格隔离）
                query = db.query(model)
                if org_id is not None and hasattr(model, "organization_id"):
                    query = query.filter(model.organization_id == org_id)
                elif org_id is None:
                    raise PermissionError("无组织归属，无权更新")
                item = query.filter(model.id == item_id).first()
                if item:
                    for key, value in safe_updates.items():
                        if hasattr(item, key):
                            setattr(item, key, value)
                    success_count += 1
                    logger.info(f"更新 {content_type} 项目 {item_id}: {safe_updates}")
                else:
                    failed_count += 1
                    errors.append({
                        "id": item_id,
                        "error": "记录不存在或无权访问"
                    })
            except Exception as e:
                failed_count += 1
                errors.append({
                    "id": item_id,
                    "error": str(e)
                })
                logger.error(f"更新项目 {item_id} 失败: {str(e)}")
        
        # 提交事务
        db.commit()
        
    except Exception as e:
        db.rollback()
        logger.error(f"批量更新事务失败: {str(e)}")
        return BatchOperationResult(
            success_count=0,
            failed_count=len(ids),
            total_count=len(ids),
            errors=[{"error": f"事务失败: {str(e)}"}]
        )
    finally:
        db.close()
    
    return BatchOperationResult(
        success_count=success_count,
        failed_count=failed_count,
        total_count=len(ids),
        errors=errors
    )


# ==================== API 端点 ====================

@router.get("/health")
async def health_check(current_user: dict = Depends(get_current_user)):
    """健康检查"""
    return {"status": "ok", "service": "batch_operations"}


@router.post("/delete", response_model=BatchOperationResponse)
async def batch_delete(
    request: BatchDeleteRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    批量删除
    
    支持删除多种类型的内容:
    - data_collection: 数据采集内容
    - ai_generation: AI生成内容
    - publishing: 发布记录
    - template: 模板
    
    Args:
        request: 批量删除请求
        
    Returns:
        操作结果
        
    Raises:
        HTTPException: 操作失败时抛出
    """
    try:
        start_time = datetime.now()
        
        # 决策 18：组织级 ownership——解析当前用户所属组织（一次），
        # 无组织归属 → 403 PLAN_NO_ORG（走 REASON_NO_ORG 语义，不看全部数据）
        from backend.core.database_config import db_manager
        from backend.services.resource_quota import get_user_org_id, PlanNoOrgError
        _org_id = get_user_org_id(db_manager, int(current_user["id"]))
        if _org_id is None:
            raise PlanNoOrgError(quota_type="publish", action="发布")

        # 执行删除（组织级：同组织成员可删，跨组织由 delete_items_by_type
        # 内部过滤并逐个计入 failed + errors）
        result = await delete_items_by_type(
            request.ids,
            request.content_type,
            request.force,
            int(current_user["id"]),
            _org_id,
        )
        
        # 计算耗时
        duration = (datetime.now() - start_time).total_seconds()
        
        # 检查性能(需求: 100项在3秒内完成)
        if len(request.ids) <= 100 and duration > 3.0:
            logger.warning(f"批量删除性能警告: {len(request.ids)}项耗时{duration:.2f}秒")
        
        message = f"成功删除 {result.success_count} 项"
        if result.failed_count > 0:
            message += f", 失败 {result.failed_count} 项"
        
        return BatchOperationResponse(
            success=result.failed_count == 0,
            message=message,
            result=result
        )
        
    except Exception as e:
        logger.error(f"批量删除失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"批量删除失败: {str(e)}")


@router.post("/publish", response_model=BatchOperationResponse)
async def batch_publish(
    request: BatchPublishRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    批量发布
    
    将多个内容批量发布到指定平台
    
    Args:
        request: 批量发布请求
        
    Returns:
        操作结果
        
    Raises:
        HTTPException: 操作失败时抛出
    """
    try:
        start_time = datetime.now()
        
        # 决策 18：组织级 ownership——解析当前用户所属组织（一次）；
        # 无组织归属 → 403（publish_items 内预检也会因 org_id=None 拒绝）
        from backend.core.database_config import db_manager
        from backend.services.resource_quota import get_user_org_id, PlanNoOrgError
        _org_id = get_user_org_id(db_manager, int(current_user["id"]))
        if _org_id is None:
            raise PlanNoOrgError(quota_type="publish", action="发布")

        # 执行发布（current_user 为鉴权后身份，额度预检不再信任客户端 options）
        result = await publish_items(
            request.ids,
            request.platforms,
            request.options or {},
            int(current_user["id"]),
            _org_id,
        )
        
        # 计算耗时
        duration = (datetime.now() - start_time).total_seconds()
        
        # 检查性能(需求: 100项在5秒内完成)
        if len(request.ids) <= 100 and duration > 5.0:
            logger.warning(f"批量发布性能警告: {len(request.ids)}项耗时{duration:.2f}秒")
        
        message = f"成功发布 {result.success_count} 项到 {len(request.platforms)} 个平台"
        if result.failed_count > 0:
            message += f", 失败 {result.failed_count} 项"
        
        return BatchOperationResponse(
            success=result.failed_count == 0,
            message=message,
            result=result
        )
        
    except Exception as e:
        logger.error(f"批量发布失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"批量发布失败: {str(e)}")


@router.post("/update", response_model=BatchOperationResponse)
async def batch_update(
    request: BatchUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    批量更新
    
    批量更新多个项目的字段
    
    Args:
        request: 批量更新请求
        
    Returns:
        操作结果
        
    Raises:
        HTTPException: 操作失败时抛出
    """
    try:
        start_time = datetime.now()
        
        # 决策 18：组织级 ownership——解析当前用户所属组织（一次）
        from backend.core.database_config import db_manager
        from backend.services.resource_quota import get_user_org_id, PlanNoOrgError
        _org_id = get_user_org_id(db_manager, int(current_user["id"]))
        if _org_id is None:
            raise PlanNoOrgError(quota_type="publish", action="发布")

        # 执行更新（组织级：同组织成员可更新，跨组织由 update_items
        # 内部过滤并逐个计入 failed + errors）
        result = await update_items(
            request.ids,
            request.content_type,
            request.updates,
            int(current_user["id"]),
            _org_id,
        )
        
        # 计算耗时
        duration = (datetime.now() - start_time).total_seconds()
        
        message = f"成功更新 {result.success_count} 项"
        if result.failed_count > 0:
            message += f", 失败 {result.failed_count} 项"
        
        return BatchOperationResponse(
            success=result.failed_count == 0,
            message=message,
            result=result
        )
        
    except Exception as e:
        logger.error(f"批量更新失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"批量更新失败: {str(e)}")


@router.post("/validate")
async def validate_batch_operation(
    ids: List[int],
    content_type: ContentType,
    operation: OperationType,
    current_user: dict = Depends(get_current_user),
):
    """
    验证批量操作
    
    在执行批量操作前验证ID的有效性和操作的可行性
    
    Args:
        ids: ID列表
        content_type: 内容类型
        operation: 操作类型
        
    Returns:
        验证结果
    """
    try:
        # 决策 18：组织级 ownership
        from backend.core.database_config import db_manager
        from backend.services.resource_quota import get_user_org_id, PlanNoOrgError
        _org_id = get_user_org_id(db_manager, int(current_user["id"]))
        if _org_id is None:
            raise PlanNoOrgError(quota_type="publish", action="发布")
        validation = await validate_ids(ids, content_type, int(current_user["id"]), _org_id)
        
        return {
            "valid": validation["invalid_count"] == 0,
            "valid_count": validation["valid_count"],
            "invalid_count": validation["invalid_count"],
            "invalid_ids": validation["invalid_ids"],
            "can_proceed": validation["valid_count"] > 0,
            "warnings": []
        }
        
    except Exception as e:
        logger.error(f"验证批量操作失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"验证失败: {str(e)}")


@router.get("/operations")
async def get_supported_operations(current_user: dict = Depends(get_current_user)):
    """
    获取支持的批量操作列表
    
    Returns:
        支持的操作类型和内容类型
    """
    return {
        "operations": [op.value for op in OperationType],
        "content_types": [ct.value for ct in ContentType],
        "limits": {
            "max_items_per_batch": 1000,
            "delete_timeout": 3,  # 秒
            "publish_timeout": 5,  # 秒
            "update_timeout": 3   # 秒
        }
    }
