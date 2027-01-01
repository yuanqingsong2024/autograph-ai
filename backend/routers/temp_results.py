"""
临时结果与采集偏好路由 - 从 data_collection.py 拆分

管理采集会话的临时结果保留/丢弃，用户采集偏好设置，数据列表查询
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import logging
import json
from datetime import datetime

try:
    from backend.services.collector_manager import CollectorManager
    from middleware.auth_middleware import get_current_user
    from repositories.temp_result_repository import TempResultRepository
    from backend.core.database_config import db_manager
except ImportError:
    from backend.services.collector_manager import CollectorManager
    from backend.middleware.auth_middleware import get_current_user
    from backend.repositories.temp_result_repository import TempResultRepository
    from backend.core.database_config import db_manager

logger = logging.getLogger(__name__)

router = APIRouter()


# 依赖注入：复用 data_collection 的全局实例获取函数
try:
    from routers import data_collection
except ImportError:
    from backend.routers import data_collection

get_collector_manager = data_collection.get_collector_manager
get_temp_result_repository = data_collection.get_temp_result_repository

# ============================================================================
# 用户采集偏好相关模型和接口
# ============================================================================

class CollectionPreferenceRequest(BaseModel):
    """采集偏好请求模型"""
    default_method: str = Field(default="auto", description="默认采集方式: api/crawler/ai/auto")
    remember_choice: bool = Field(default=True, description="是否记住选择")
    cost_warning_threshold: float = Field(default=10.0, ge=0, description="成本警告阈值（元）")


class CollectionPreferenceResponse(BaseModel):
    """采集偏好响应模型"""
    default_method: str
    remember_choice: bool
    cost_warning_threshold: float


# 导入数据库管理器
try:
    from backend.core.database_config import db_manager
except ImportError:
    from backend.core.database_config import db_manager




@router.get("/preferences")
async def get_collection_preferences(
    current_user: dict = Depends(get_current_user)
):
    """
    获取用户采集偏好设置
    
    返回用户保存的采集方式偏好设置，包括：
    - default_method: 默认采集方式
    - remember_choice: 是否记住选择
    - cost_warning_threshold: 成本警告阈值
    
    如果用户未设置偏好，返回默认配置
    
    需求: 15.3, 15.4
    """
    try:
        user_id = current_user.get("id", 1)
        
        # 查询用户偏好
        query = """
            SELECT default_method, remember_choice, cost_warning_threshold, updated_at
            FROM user_collection_preferences
            WHERE user_id = ?
        """
        
        result = db_manager.execute_query(query, (user_id,))
        
        if result and len(result) > 0:
            preference = result[0]
            return {
                "status": "success",
                "data": {
                    "defaultMethod": preference.get("default_method", "auto"),
                    "rememberChoice": bool(preference.get("remember_choice", True)),
                    "costWarningThreshold": float(preference.get("cost_warning_threshold", 10.0)),
                    "updatedAt": preference.get("updated_at")
                }
            }
        else:
            # 返回默认配置
            return {
                "status": "success",
                "data": {
                    "defaultMethod": "auto",
                    "rememberChoice": True,
                    "costWarningThreshold": 10.0,
                    "updatedAt": None
                }
            }
            
    except Exception as e:
        logger.error(f"获取采集偏好失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取采集偏好失败: {str(e)}")


@router.post("/preferences")
async def save_collection_preferences(
    request: CollectionPreferenceRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    保存用户采集偏好设置
    
    保存用户的采集方式偏好设置到数据库，包括：
    - default_method: 默认采集方式 (api/crawler/ai/auto)
    - remember_choice: 是否记住选择
    - cost_warning_threshold: 成本警告阈值（元）
    
    需求: 15.1, 15.3
    """
    try:
        user_id = current_user.get("id", 1)
        
        # 验证 default_method 参数
        valid_methods = ["api", "crawler", "ai", "auto"]
        if request.default_method not in valid_methods:
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "INVALID_METHOD",
                    "message": f"无效的采集方式: {request.default_method}",
                    "valid_methods": valid_methods
                }
            )
        
        # 检查是否已存在偏好记录
        check_query = """
            SELECT id FROM user_collection_preferences WHERE user_id = ?
        """
        existing = db_manager.execute_query(check_query, (user_id,))
        
        if existing and len(existing) > 0:
            # 更新现有记录
            update_query = """
                UPDATE user_collection_preferences
                SET default_method = ?,
                    remember_choice = ?,
                    cost_warning_threshold = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """
            db_manager.execute_update(
                update_query,
                (request.default_method, request.remember_choice, request.cost_warning_threshold, user_id)
            )
            logger.info(f"用户 {user_id} 采集偏好已更新")
        else:
            # 插入新记录
            insert_query = """
                INSERT INTO user_collection_preferences 
                (user_id, default_method, remember_choice, cost_warning_threshold)
                VALUES (?, ?, ?, ?)
            """
            db_manager.execute_update(
                insert_query,
                (user_id, request.default_method, request.remember_choice, request.cost_warning_threshold)
            )
            logger.info(f"用户 {user_id} 采集偏好已创建")
        
        return {
            "status": "success",
            "message": "采集偏好保存成功",
            "data": {
                "defaultMethod": request.default_method,
                "rememberChoice": request.remember_choice,
                "costWarningThreshold": request.cost_warning_threshold
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保存采集偏好失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"保存采集偏好失败: {str(e)}")


@router.delete("/preferences")
async def delete_collection_preferences(
    current_user: dict = Depends(get_current_user)
):
    """
    删除用户采集偏好设置（重置为默认）
    
    删除用户保存的偏好设置，使其恢复为默认配置
    
    需求: 5.4 (提供"重新选择"按钮清除保存的偏好)
    """
    try:
        user_id = current_user.get("id", 1)
        
        # 删除偏好记录
        delete_query = """
            DELETE FROM user_collection_preferences WHERE user_id = ?
        """
        rows_affected = db_manager.execute_update(delete_query, (user_id,))
        
        if rows_affected > 0:
            logger.info(f"用户 {user_id} 采集偏好已删除")
            return {
                "status": "success",
                "message": "采集偏好已重置为默认设置"
            }
        else:
            return {
                "status": "success",
                "message": "用户未设置偏好，无需重置"
            }
            
    except Exception as e:
        logger.error(f"删除采集偏好失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除采集偏好失败: {str(e)}")


# ============================================================================
# 数据列表接口
# ============================================================================

@router.get("/list")
async def get_data_collection_list(
    current_user: dict = Depends(get_current_user),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query("", description="搜索关键词"),
    source: Optional[str] = Query(None, description="数据来源平台"),
    status: Optional[str] = Query(None, description="状态筛选"),
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期")
):
    """
    获取数据采集列表
    
    支持分页、关键词搜索、平台筛选、状态筛选和日期范围筛选
    
    - **page**: 页码，从1开始
    - **size**: 每页数量，1-100
    - **keyword**: 搜索关键词（可选）
    - **source**: 数据来源平台（可选）
    - **status**: 状态筛选（可选）
    - **start_date**: 开始日期（可选）
    - **end_date**: 结束日期（可选）
    """
    try:
        # 只查询当前用户的实际采集数据，避免依赖已移除的进程内全局存储。
        user_id = current_user.get("id")
        repository = get_temp_result_repository()
        all_items = repository.get_by_user(user_id, include_expired=True)

        # 应用筛选条件
        filtered_items = all_items
        
        # 关键词搜索
        if keyword:
            keyword_lower = keyword.lower()
            filtered_items = [
                item for item in filtered_items
                if keyword_lower in item.get("title", "").lower() 
                or keyword_lower in item.get("content", "").lower()
            ]
        
        # 平台筛选
        if source:
            filtered_items = [
                item for item in filtered_items
                if item.get("source") == source
            ]
        
        # 状态筛选
        if status:
            filtered_items = [
                item for item in filtered_items
                if item.get("status") == status
            ]
        
        # 日期范围筛选
        if start_date:
            filtered_items = [
                item for item in filtered_items
                if item.get("created_at", "") >= start_date
            ]
        
        if end_date:
            filtered_items = [
                item for item in filtered_items
                if item.get("created_at", "") <= end_date
            ]
        
        # 按创建时间倒序排序
        filtered_items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        
        # 计算分页
        total = len(filtered_items)
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        page_items = filtered_items[start_idx:end_idx]
        
        return {
            "status": "success",
            "data": {
                "items": page_items,
                "total": total,
                "page": page,
                "size": size,
                "pages": (total + size - 1) // size if total > 0 else 1
            }
        }
        
    except Exception as e:
        logger.error(f"获取数据采集列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取数据采集列表失败: {str(e)}")


@router.post("/reinitialize")
async def reinitialize_adapters(
    current_user: dict = Depends(get_current_user)
):
    """
    重新初始化API适配器
    
    当API配置发生变更后调用此接口，重新加载配置并初始化适配器
    
    需求: 1.5 - 当API密钥配置发生变更时，下次采集使用更新后的配置
    """
    try:
        user_id = current_user.get("id") if current_user else None
        
        if data_collection._collector_manager is None:
            # 如果管理器不存在，创建新的
            return await get_collector_manager(current_user)
        
        # 重新初始化适配器
        await data_collection._collector_manager.reinitialize_adapters(user_id=user_id)
        data_collection._collector_manager_user_id = user_id
        
        # 获取配置状态
        configured_services = data_collection._collector_manager.get_configured_services()
        
        return {
            "status": "success",
            "message": "API适配器已重新初始化",
            "data": {
                "user_id": user_id,
                "configured_services": configured_services
            }
        }
        
    except Exception as e:
        logger.error(f"重新初始化适配器失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"重新初始化失败: {str(e)}")


@router.get("/check-config")
async def check_api_configuration(
    collector: CollectorManager = Depends(get_collector_manager),
    current_user: dict = Depends(get_current_user),
):
    """
    检查API配置状态
    
    返回各服务的配置状态，用于前端判断是否需要显示配置引导
    
    需求: 1.4 - 未配置任何API密钥时显示配置引导提示
    """
    try:
        configured_services = collector.get_configured_services()
        has_any_configured = collector.has_any_api_configured()
        
        return {
            "status": "success",
            "data": {
                "has_any_configured": has_any_configured,
                "services": configured_services,
                "message": None if has_any_configured else "请先配置至少一个采集服务的API密钥"
            }
        }
        
    except Exception as e:
        logger.error(f"检查API配置状态失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"检查配置状态失败: {str(e)}")


# ============================================================================
# 数据存储和删除相关
# ============================================================================

class BatchDeleteRequest(BaseModel):
    """批量删除请求"""
    ids: List[int] = Field(..., description="要删除的数据项ID列表")


class TemporarySelection(BaseModel):
    ids: List[int] = Field(min_length=1, max_length=100)


@router.delete("/temp/items/batch-delete")
def discard_selected_temp_results(
    request: TemporarySelection,
    current_user: dict = Depends(get_current_user),
):
    """Discard only the temporary rows returned by /list, never saved collected_data."""
    owner = current_user["id"]
    if not owner:
        raise HTTPException(status_code=401, detail="请重新登录")
    count = get_temp_result_repository().delete_by_ids(list(set(request.ids)), owner)
    return {"success": True, "data": {"deleted_count": count}}


@router.delete("/batch-delete")
async def batch_delete_data_items(
    request: BatchDeleteRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    批量删除数据项
    
    - **ids**: 要删除的数据项ID列表
    """
    try:
        user_id = current_user.get("id", 1)
        if not request.ids:
            return {
                "status": "success",
                "message": "已删除 0 条数据",
                "deleted_count": 0
            }
            
        # 生成对应的参数位
        placeholders = ",".join(["?"] * len(request.ids))
        query = f"DELETE FROM collected_data WHERE id IN ({placeholders}) AND user_id = ?"
        
        params = list(request.ids)
        params.append(user_id)
        
        rows_affected = db_manager.execute_update(query, tuple(params))
        
        logger.info(f"批量删除 {rows_affected} 个数据项: {request.ids}")
        return {
            "status": "success",
            "message": f"已删除 {rows_affected} 条数据",
            "deleted_count": rows_affected
        }
    except Exception as e:
        logger.error(f"批量删除数据项失败: {str(e)}")
        raise HTTPException(status_code=500, detail="批量删除数据项失败")


@router.delete("/{item_id}")
async def delete_data_item(
    item_id: int,
    current_user: dict = Depends(get_current_user)
):
    """删除数据项。"""
    try:
        user_id = current_user.get("id", 1)
        query = "DELETE FROM collected_data WHERE id = ? AND user_id = ?"
        rows_affected = db_manager.execute_update(query, (item_id, user_id))
        if rows_affected > 0:
            logger.info(f"数据项 {item_id} 已从数据库删除")
            return {"status": "success", "message": f"数据项 {item_id} 已删除"}
        raise HTTPException(status_code=404, detail="数据项未找到或无权限删除")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除数据项失败: {str(e)}")
        raise HTTPException(status_code=500, detail="删除数据项失败")


def is_item_deleted(item_id: int) -> bool:
    """旧兼容函数，现已废弃。直接依赖数据库持久化。"""
    return False


# ============================================================================
# 临时结果保留相关模型和接口
# ============================================================================

class RetainRequest(BaseModel):
    """保留采集结果请求模型"""
    session_id: str = Field(..., description="采集会话ID")
    item_ids: Optional[List[int]] = Field(default=None, description="要保留的项目ID列表，为空时需要设置retain_all=True")
    retain_all: bool = Field(default=False, description="是否保留全部")


class RetainResponse(BaseModel):
    """保留采集结果响应模型"""
    retained_count: int
    items: List[Dict[str, Any]]


@router.post("/retain")
async def retain_collection_results(
    request: RetainRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    保留采集结果到采集历史
    
    将临时采集结果转移到正式采集历史表（collected_contents）
    
    - **session_id**: 采集会话ID
    - **item_ids**: 要保留的项目ID列表（可选，与retain_all二选一）
    - **retain_all**: 是否保留全部（可选，与item_ids二选一）
    
    需求: 5.3, 5.4
    """
    try:
        user_id = current_user.get("id") if current_user else 1
        temp_repo = get_temp_result_repository()
        
        # 验证会话是否存在
        if not temp_repo.session_exists(request.session_id, user_id):
            raise HTTPException(
                status_code=404,
                detail={
                    "error_code": "SESSION_NOT_FOUND",
                    "message": f"会话 {request.session_id} 不存在或不属于当前用户"
                }
            )
        
        # 检查会话是否已过期
        if temp_repo.is_session_expired(request.session_id):
            raise HTTPException(
                status_code=410,
                detail={
                    "error_code": "SESSION_EXPIRED",
                    "message": f"会话 {request.session_id} 已过期"
                }
            )
        
        # 验证请求参数
        if not request.retain_all and (not request.item_ids or len(request.item_ids) == 0):
            raise HTTPException(
                status_code=400,
                detail={
                    "error_code": "INVALID_REQUEST",
                    "message": "必须指定要保留的项目ID列表或设置retain_all=True"
                }
            )
        
        # 获取要保留的临时结果
        if request.retain_all:
            temp_results = temp_repo.get_by_session(request.session_id, user_id)
        else:
            temp_results = temp_repo.get_by_ids(request.item_ids, user_id, request.session_id)
            
            # 验证所有请求的ID都存在
            found_ids = {r['id'] for r in temp_results}
            missing_ids = set(request.item_ids) - found_ids
            if missing_ids:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error_code": "INVALID_ITEM_IDS",
                        "message": f"以下项目ID不存在或不属于当前会话: {list(missing_ids)}"
                    }
                )
        
        if not temp_results:
            return {
                "status": "success",
                "message": "没有需要保留的结果",
                "data": {
                    "retained_count": 0,
                    "items": []
                }
            }
        
        # 将临时结果转移到正式采集历史表 collected_data
        retained_items = []
        retained_ids = []
        
        import uuid

        # P1a 决策 18：归属当前用户组织（无组织/无 users 表 → 留 NULL，不猜测）
        _org_id = None
        try:
            _org_rows = db_manager.execute_query(
                "SELECT organization_id FROM users WHERE id = ?",
                [user_id],
            )
            _org_id = _org_rows[0]["organization_id"] if _org_rows else None
        except Exception:
            _org_id = None

        for temp_result in temp_results:
            # 插入到 collected_data 表
            insert_query = """
            INSERT INTO collected_data (
                user_id, organization_id, code, title, content, platform, url,
                keywords, status, collected_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING id
            """
            
            # 准备数据
            keywords_json = None
            if temp_result.get('metadata'):
                keywords_json = json.dumps(temp_result['metadata'].get('keywords', []), ensure_ascii=False)
            
            # 生成唯一代码
            unique_code = f"COL-{int(datetime.now().timestamp())}-{uuid.uuid4().hex[:6]}"
            
            inserted_records = db_manager.execute_query(insert_query, (
                user_id,
                _org_id,
                unique_code,
                temp_result.get('title', ''),
                temp_result.get('content', ''),
                temp_result.get('source', ''),
                temp_result.get('source_url', ''),
                keywords_json,
                'success',
                datetime.now(),
                datetime.now()
            ))
            
            if inserted_records and len(inserted_records) > 0:
                new_id = inserted_records[0]['id']
                retained_ids.append(temp_result['id'])
                
                # 构建返回的保留项
                retained_item = dict(temp_result)
                retained_item['id'] = new_id
                retained_item['is_temp'] = False
                retained_items.append(retained_item)
            
        # 清理已保留的临时结果
        if retained_ids:
            try:
                temp_repo.delete_by_ids(retained_ids, user_id)
            except Exception as clean_err:
                logger.warning(f"清理已保留的临时结果或记录会话状态失败: {str(clean_err)}")
                
        logger.info(f"用户 {user_id} 保留了 {len(retained_items)} 条采集结果，会话: {request.session_id}")
        
        return {
            "status": "success",
            "message": f"成功保留 {len(retained_items)} 条采集结果",
            "data": {
                "retained_count": len(retained_items),
                "items": retained_items
            }
        }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"保留采集结果失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "DB_WRITE_ERROR",
                "message": f"保留采集结果失败: {str(e)}"
            }
        )

# ============================================================================
# 标签管理 (Tags) 相关接口
# ============================================================================

class UpdateTagsRequest(BaseModel):
    """更新采集结果标签的请求"""
    tags: List[str] = Field(..., description="标签列表", max_items=20)


@router.put("/{item_id}/tags")
async def update_data_item_tags(
    item_id: int,
    request: UpdateTagsRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    更新某条采集记录的标签
    
    - **item_id**: 数据项ID
    - **tags**: 更新后的标签数组
    """
    try:
        user_id = current_user.get("id", 1)
        
        # 将 list 保存为 JSON 字符串
        tags_json = json.dumps(request.tags, ensure_ascii=False)
        
        query = "UPDATE collected_data SET tags = ? WHERE id = ? AND user_id = ?"
        rows_affected = db_manager.execute_update(query, (tags_json, item_id, user_id))
        
        if rows_affected > 0:
            logger.info(f"数据项 {item_id} 标签已更新为: {request.tags}")
            return {
                "status": "success",
                "message": "标签更新成功",
                "data": {
                    "tags": request.tags
                }
            }
        else:
            raise HTTPException(status_code=404, detail="数据项未找到或无权限更新")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新数据项标签失败: {str(e)}")
        raise HTTPException(status_code=500, detail="更新数据项标签失败")


@router.delete("/temp/{session_id}")
async def discard_temp_results(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    丢弃临时采集结果
    
    清理指定会话的所有临时结果，不保存到采集历史
    
    - **session_id**: 采集会话ID
    
    需求: 5.5
    """
    try:
        user_id = current_user.get("id") if current_user else 1
        temp_repo = get_temp_result_repository()
        
        # 验证会话是否存在
        if not temp_repo.session_exists(session_id, user_id):
            raise HTTPException(
                status_code=404,
                detail={
                    "error_code": "SESSION_NOT_FOUND",
                    "message": f"会话 {session_id} 不存在或不属于当前用户"
                }
            )
        
        # 获取会话中的结果数量（用于返回信息）
        result_count = temp_repo.get_session_count(session_id, user_id)
        
        # 删除会话的所有临时结果
        deleted_count = temp_repo.delete_by_session(session_id, user_id)
        
        logger.info(f"用户 {user_id} 丢弃了会话 {session_id} 的 {deleted_count} 条临时结果")
        
        return {
            "status": "success",
            "message": f"成功丢弃 {deleted_count} 条临时采集结果",
            "data": {
                "session_id": session_id,
                "discarded_count": deleted_count
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"丢弃临时结果失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "DB_WRITE_ERROR",
                "message": f"丢弃临时结果失败: {str(e)}"
            }
        )
