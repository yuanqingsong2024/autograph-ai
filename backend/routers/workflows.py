"""
工作流管理 API 路由

提供工作流的 CRUD 和执行管理接口
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import json
import logging
from datetime import datetime

try:
    from backend.core.database_config import db_manager
    from backend.services.workflow_engine import WorkflowEngine, DAGParser
except ImportError:
    from backend.core.database_config import db_manager
    from backend.services.workflow_engine import WorkflowEngine, DAGParser

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workflows", tags=["工作流管理"])


@router.get("/meta/node-types")
async def get_node_types(current_user: dict = Depends(get_current_user)):
    """获取可用的节点类型列表"""
    return {
        "status": "success",
        "data": WorkflowEngine.get_available_node_types()
    }


# =============================================================================
# 请求/响应模型
# =============================================================================

class CreateWorkflowRequest(BaseModel):
    """创建工作流请求"""
    name: str = Field(..., min_length=1, max_length=200, description="工作流名称")
    description: str = Field("", description="描述")
    dag_config: Dict[str, Any] = Field(..., description="DAG 配置 {nodes, edges}")


class UpdateWorkflowRequest(BaseModel):
    """更新工作流请求"""
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    dag_config: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class RunWorkflowRequest(BaseModel):
    """执行工作流请求"""
    params_override: Optional[Dict[str, Any]] = Field(None, description="运行时参数覆盖")


# =============================================================================
# 辅助函数
# =============================================================================

def _user_id(current_user: dict) -> int:
    """Return the authenticated user's numeric ID."""
    return int(current_user["id"])


def _safe_error(error: Exception | str, limit: int = 500) -> str:
    """Persist only a bounded, non-sensitive error representation."""
    text = str(error).replace("\r", " ").replace("\n", " ").strip()
    return text[:limit]


_GENERIC_ERROR = "操作失败，请稍后重试"


# =============================================================================
# 工作流 CRUD
# =============================================================================

@router.get("")
async def list_workflows(current_user: dict = Depends(get_current_user)):
    """获取当前用户的工作流列表"""
    try:
        user_id = _user_id(current_user)
        query = """
        SELECT id, name, description, is_active, created_at, updated_at
        FROM workflows
        WHERE user_id = ?
        ORDER BY updated_at DESC
        """
        rows = db_manager.execute_query(query, (user_id,))

        workflows = []
        for row in rows or []:
            workflows.append({
                "id": row["id"],
                "name": row["name"],
                "description": row.get("description", ""),
                "is_active": bool(row.get("is_active", True)),
                "created_at": str(row.get("created_at", "")),
                "updated_at": str(row.get("updated_at", "")),
            })

        return {"status": "success", "data": workflows, "total": len(workflows)}
    except Exception as e:
        logger.error(f"获取工作流列表失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: int, current_user: dict = Depends(get_current_user)):
    """获取单个工作流详情（含 DAG 配置）"""
    try:
        user_id = _user_id(current_user)
        query = "SELECT * FROM workflows WHERE id = ? AND user_id = ?"
        rows = db_manager.execute_query(query, (workflow_id, user_id))

        if not rows:
            raise HTTPException(status_code=404, detail="工作流不存在")

        row = rows[0]
        dag_config = None
        if row.get("dag_config"):
            try:
                dag_config = json.loads(row["dag_config"])
            except json.JSONDecodeError:
                dag_config = None

        return {
            "status": "success",
            "data": {
                "id": row["id"],
                "name": row["name"],
                "description": row.get("description", ""),
                "dag_config": dag_config,
                "is_active": bool(row.get("is_active", True)),
                "created_at": str(row.get("created_at", "")),
                "updated_at": str(row.get("updated_at", "")),
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取工作流详情失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)


@router.post("")
async def create_workflow(request: CreateWorkflowRequest, current_user: dict = Depends(get_current_user)):
    """创建新工作流"""
    try:
        user_id = _user_id(current_user)

        # 验证 DAG 配置合法性
        config_json = json.dumps(request.dag_config, ensure_ascii=False)
        try:
            dag = DAGParser.parse(config_json)
            DAGParser.topological_sort(dag)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"DAG 配置无效: {e}")

        query = """
        INSERT INTO workflows (user_id, name, description, dag_config, is_active, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        RETURNING id
        """
        result = db_manager.execute_query(query, (
            user_id,
            request.name,
            request.description,
            config_json,
            True,
            datetime.now(),
            datetime.now()
        ))

        new_id = result[0]["id"] if result else None

        return {
            "status": "success",
            "message": "工作流创建成功",
            "data": {"id": new_id, "name": request.name}
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建工作流失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)


@router.put("/{workflow_id}")
async def update_workflow(workflow_id: int, request: UpdateWorkflowRequest, current_user: dict = Depends(get_current_user)):
    """更新工作流"""
    try:
        user_id = _user_id(current_user)

        # 构建动态 UPDATE 语句
        updates = []
        values = []

        if request.name is not None:
            updates.append("name = ?")
            values.append(request.name)
        if request.description is not None:
            updates.append("description = ?")
            values.append(request.description)
        if request.dag_config is not None:
            config_json = json.dumps(request.dag_config, ensure_ascii=False)
            # 验证新配置
            try:
                dag = DAGParser.parse(config_json)
                DAGParser.topological_sort(dag)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=f"DAG 配置无效: {e}")
            updates.append("dag_config = ?")
            values.append(config_json)
        if request.is_active is not None:
            updates.append("is_active = ?")
            values.append(request.is_active)

        if not updates:
            raise HTTPException(status_code=400, detail="没有需要更新的字段")

        updates.append("updated_at = ?")
        values.append(datetime.now())
        values.extend([workflow_id, user_id])

        query = f"UPDATE workflows SET {', '.join(updates)} WHERE id = ? AND user_id = ?"
        affected = db_manager.execute_update(query, tuple(values))

        if affected == 0:
            raise HTTPException(status_code=404, detail="工作流不存在")

        return {"status": "success", "message": "工作流更新成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新工作流失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)


@router.delete("/{workflow_id}")
async def delete_workflow(workflow_id: int, current_user: dict = Depends(get_current_user)):
    """删除工作流（级联删除执行记录）"""
    try:
        user_id = _user_id(current_user)

        # 先删执行记录
        db_manager.execute_update(
            "DELETE FROM workflow_runs WHERE workflow_id = ? AND user_id = ?",
            (workflow_id, user_id)
        )
        affected = db_manager.execute_update(
            "DELETE FROM workflows WHERE id = ? AND user_id = ?",
            (workflow_id, user_id)
        )

        if affected == 0:
            raise HTTPException(status_code=404, detail="工作流不存在")

        return {"status": "success", "message": "工作流已删除"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除工作流失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)


# =============================================================================
# 工作流执行
# =============================================================================

async def _run_workflow_task(workflow_id: int, run_id: int, dag_config_json: str, user_id: int):
    """后台执行工作流任务"""
    engine = WorkflowEngine()

    # 节点开始回调 — 更新 current_node
    async def on_node_start(node_id: str, node_type: str):
        try:
            db_manager.execute_update(
                "UPDATE workflow_runs SET current_node = ?, status = 'running' WHERE id = ?",
                (node_id, run_id)
            )
        except Exception as e:
            logger.warning(f"更新节点状态失败: {e}")

    # 节点完成回调
    async def on_node_complete(node_id: str, result):
        logger.info(f"节点 {node_id} 完成: {result.status}")

    try:
        # 标记开始
        db_manager.execute_update(
            "UPDATE workflow_runs SET status = 'running', started_at = ? WHERE id = ?",
            (datetime.now(), run_id)
        )

        results = await engine.run(
            dag_config_json, user_id, run_id,
            on_node_start=on_node_start,
            on_node_complete=on_node_complete
        )

        # 序列化结果
        serializable_results = {}
        for node_id, result in results.items():
            serializable_results[node_id] = {
                "status": result.status,
                "output": result.output,
                "error": result.error,
                "duration_ms": result.duration_ms
            }

        # 判断整体状态
        has_failed = any(r.status == "failed" for r in results.values())
        final_status = "failed" if has_failed else "success"
        error_msg = None
        if has_failed:
            failed_nodes = [r for r in results.values() if r.status == "failed"]
            error_msg = _safe_error("; ".join([f"节点 {r.node_id}: {r.error}" for r in failed_nodes]))

        db_manager.execute_update(
            """UPDATE workflow_runs
               SET status = ?, results = ?, error = ?, completed_at = ?, current_node = NULL
               WHERE id = ?""",
            (final_status, json.dumps(serializable_results, ensure_ascii=False, default=str), error_msg, datetime.now(), run_id)
        )

    except Exception as e:
        logger.error(f"工作流执行异常: {e}")
        db_manager.execute_update(
            "UPDATE workflow_runs SET status = 'failed', error = ?, completed_at = ? WHERE id = ?",
            (_safe_error(e), datetime.now(), run_id)
        )


@router.post("/{workflow_id}/run")
async def run_workflow(workflow_id: int, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    """手动触发工作流执行"""
    try:
        user_id = _user_id(current_user)

        # 获取工作流配置
        rows = db_manager.execute_query(
            "SELECT dag_config FROM workflows WHERE id = ? AND user_id = ?",
            (workflow_id, user_id)
        )
        if not rows:
            raise HTTPException(status_code=404, detail="工作流不存在")

        dag_config_json = rows[0]["dag_config"]
        if not dag_config_json:
            raise HTTPException(status_code=400, detail="工作流尚未配置 DAG")

        # 创建执行记录
        run_result = db_manager.execute_query(
            """INSERT INTO workflow_runs (workflow_id, user_id, status, created_at)
               VALUES (?, ?, 'pending', ?) RETURNING id""",
            (workflow_id, user_id, datetime.now())
        )
        run_id = run_result[0]["id"]

        # 后台执行
        background_tasks.add_task(_run_workflow_task, workflow_id, run_id, dag_config_json, user_id)

        return {
            "status": "success",
            "message": "工作流已启动",
            "data": {"run_id": run_id, "workflow_id": workflow_id}
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"启动工作流失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)


@router.get("/{workflow_id}/runs")
async def get_workflow_runs(workflow_id: int, limit: int = 20, current_user: dict = Depends(get_current_user)):
    """获取工作流执行历史"""
    try:
        user_id = _user_id(current_user)
        query = """
        SELECT id, status, current_node, error, started_at, completed_at, created_at
        FROM workflow_runs
        WHERE workflow_id = ? AND user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
        """
        rows = db_manager.execute_query(query, (workflow_id, user_id, limit))

        runs = []
        for row in rows or []:
            runs.append({
                "id": row["id"],
                "status": row["status"],
                "current_node": row.get("current_node"),
                "error": row.get("error"),
                "started_at": str(row.get("started_at", "")),
                "completed_at": str(row.get("completed_at", "")),
                "created_at": str(row.get("created_at", "")),
            })

        return {"status": "success", "data": runs}
    except Exception as e:
        logger.error(f"获取执行历史失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)


@router.get("/runs/{run_id}")
async def get_run_detail(run_id: int, current_user: dict = Depends(get_current_user)):
    """获取单次执行详情"""
    try:
        user_id = _user_id(current_user)
        query = "SELECT * FROM workflow_runs WHERE id = ? AND user_id = ?"
        rows = db_manager.execute_query(query, (run_id, user_id))

        if not rows:
            raise HTTPException(status_code=404, detail="执行记录不存在")

        row = rows[0]
        results = None
        if row.get("results"):
            try:
                results = json.loads(row["results"])
            except json.JSONDecodeError:
                results = None

        return {
            "status": "success",
            "data": {
                "id": row["id"],
                "workflow_id": row["workflow_id"],
                "status": row["status"],
                "current_node": row.get("current_node"),
                "results": results,
                "error": row.get("error"),
                "started_at": str(row.get("started_at", "")),
                "completed_at": str(row.get("completed_at", "")),
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取执行详情失败: {e}")
        raise HTTPException(status_code=500, detail=_GENERIC_ERROR)
