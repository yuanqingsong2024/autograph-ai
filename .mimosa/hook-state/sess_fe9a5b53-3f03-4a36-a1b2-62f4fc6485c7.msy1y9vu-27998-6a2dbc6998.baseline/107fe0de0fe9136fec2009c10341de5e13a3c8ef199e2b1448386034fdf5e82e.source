"""可信 GEO 人工导入路由。"""

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Header, UploadFile
from fastapi.responses import JSONResponse

from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_support import error, not_found, payload_hash, remember_response, replay_or_conflict, response, user_id
from backend.schemas.geo_trusted import BaseResponse, GEOErrorCode, ManualImportDetail, ManualImportResponse
from backend.services.geo_promotion_stub import store


router = APIRouter()


@router.post("/sampling/manual-imports", response_model=BaseResponse, status_code=202)
async def manual_import(
    question_set_id: int = Form(...),
    file: UploadFile = File(...),
    declared_platform: str | None = Form(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> BaseResponse | JSONResponse:
    """持久化人工导入批次并返回待处理运行。"""
    owner_id = user_id(current_user)
    question_set = store.get("question_set", question_set_id, owner_id)
    if question_set is None:
        return not_found("问题集不存在")
    contents = await file.read()
    if not contents:
        return error(422, "导入文件不能为空", GEOErrorCode.IMPORT_SCHEMA_INVALID)
    file_hash = hashlib.sha256(contents).hexdigest()
    request_hash = payload_hash({"question_set_id": question_set_id, "declared_platform": declared_platform, "file_hash": file_hash})
    replay = replay_or_conflict(owner_id, idempotency_key, request_hash)
    if replay is not None:
        return replay
    batch_id = hashlib.sha256(f"{owner_id}:{file_hash}:{question_set_id}".encode("utf-8")).hexdigest()[:32]
    existing, _ = store.list("import", owner_id, limit=1, offset=0, import_batch_id=batch_id)
    if existing:
        body = response("人工导入批次已存在", ManualImportResponse(**existing[0]).model_dump(mode="json"))
        remember_response(owner_id, idempotency_key, request_hash, 202, body)
        return body
    questions, _ = store.list("question", owner_id, limit=10000, offset=0, question_set_id=question_set_id, is_active=True)
    run = store.create(
        "run",
        owner_id,
        campaign_id=question_set["campaign_id"],
        question_set_id=question_set_id,
        question_set_version=question_set["set_version"],
        set_hash=question_set.get("set_hash") or "",
        source_type="manual_import",
        provider=None,
        platform=declared_platform,
        model=None,
        sample_label="manual_import",
        purpose="ad_hoc",
        status="queued",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc) + timedelta(hours=1),
        adapter_config_ref="manual-import",
        total_count=len(questions),
        succeeded_count=0,
        failed_count=0,
        error_code=None,
        error_summary=None,
        started_at=None,
        completed_at=None,
    )
    import_record = store.create(
        "import",
        owner_id,
        run_id=run["id"],
        import_batch_id=batch_id,
        question_set_id=question_set_id,
        declared_platform=declared_platform,
        accepted=0,
        rejected=0,
        results=[],
    )
    body = response("人工导入任务已创建", ManualImportResponse(**import_record).model_dump(mode="json"))
    remember_response(owner_id, idempotency_key, request_hash, 202, body)
    return body


@router.get("/sampling/manual-imports/{run_id}", response_model=BaseResponse)
async def get_manual_import(run_id: int, current_user: dict[str, Any] = Depends(get_current_user)) -> BaseResponse | Any:
    """获取人工导入批次详情。"""
    owner_id = user_id(current_user)
    run = store.get("run", run_id, owner_id)
    if run is None:
        return not_found("采样运行不存在")
    imports, _ = store.list("import", owner_id, limit=1, offset=0, run_id=run_id)
    if not imports:
        return not_found("人工导入批次不存在")
    return response("人工导入详情获取成功", ManualImportDetail(**imports[0]).model_dump(mode="json"))
