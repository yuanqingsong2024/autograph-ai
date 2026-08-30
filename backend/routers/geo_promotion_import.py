"""可信 GEO 人工导入路由（真实 DB）。

CSV 契约：首行表头 `question_text,answer,brand_mentioned,rank`；
question_text 精确匹配问题集内问题；无法匹配的行标记 rejected。
幂等：同 user + file_hash + question_set 返回原 Run。
"""

import csv
import hashlib
import io
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import JSONResponse

from backend.core.database import get_db
from backend.middleware.auth_middleware import get_current_user
from backend.routers.geo_promotion_support import error, not_found, response, user_id
from backend.schemas.geo_trusted import (
    BaseResponse,
    GEOErrorCode,
    ManualImportDetail,
    ManualImportResponse,
    SamplingResultCreate,
)
from backend.services.geo_sampling_service import (
    GEOSamplingService,
    GEOStateError,
    InvalidRunTransitionError,
    get_geo_sampling_service,
)
from backend.services.sampling.adapters.manual_import import ManualImportAdapter


router = APIRouter()


@router.post("/sampling/manual-imports", response_model=BaseResponse, status_code=202)
async def manual_import(
    question_set_id: int = Form(...),
    file: UploadFile = File(...),
    declared_platform: str | None = Form(default=None),
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | JSONResponse:
    """持久化人工导入批次并逐行解析。"""
    owner_id = user_id(current_user)
    question_set = service.question_sets.get(owner_id, question_set_id)
    if question_set is None:
        return not_found("问题集不存在")
    if question_set.status != "frozen":
        return error(409, "只有冻结问题集可以人工导入", GEOErrorCode.SAMPLING_INVALID_STATE)

    contents = await file.read()
    if not contents:
        return error(422, "导入文件不能为空", GEOErrorCode.IMPORT_SCHEMA_INVALID)
    file_hash = hashlib.sha256(contents).hexdigest()
    batch_id = hashlib.sha256(f"{owner_id}:{file_hash}:{question_set_id}".encode("utf-8")).hexdigest()[:32]

    # 幂等：同批次已存在则返回原 Run
    existing = service.repository.get_run_by_import_batch(owner_id, batch_id)
    if existing is not None:
        return response(
            "人工导入批次已存在",
            ManualImportResponse(
                run_id=existing.id,
                import_batch_id=batch_id,
                accepted=existing.succeeded_count,
                rejected=existing.failed_count,
            ).model_dump(mode="json"),
        )

    # 解析 CSV 行
    rows = ManualImportAdapter.parse_csv(contents)
    if not rows:
        return error(422, "CSV 无数据行", GEOErrorCode.IMPORT_SCHEMA_INVALID)
    question_text_to_id = {q.question_text: q.id for q in question_set.questions}
    accepted = 0
    rejected = 0
    row_errors: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, start=2):
        q_text = str(row.get("question_text", "")).strip()
        if not q_text or q_text not in question_text_to_id:
            rejected += 1
            row_errors.append({"row": idx, "reason": "问题不存在或不匹配"})
            continue
        answer = str(row.get("answer", "")).strip()
        if not answer:
            rejected += 1
            row_errors.append({"row": idx, "reason": "回答为空"})
            continue
        accepted += 1

    # 创建 Run（真实 DB）
    now = datetime.now(timezone.utc)
    from backend.models.geo_trusted_models import GEOSamplingRun

    run = GEOSamplingRun(
        user_id=owner_id,
        campaign_id=question_set.campaign_id,
        question_set_id=question_set_id,
        question_set_version=question_set.version,
        set_hash=question_set.set_hash or "",
        source_type="manual_import",
        provider=None,
        platform=declared_platform,
        model=None,
        sample_label="人工导入样本",
        purpose="ad_hoc",
        status="running",
        window_start=now,
        window_end=now + timedelta(hours=1),
        config_hash=hashlib.sha256(b"manual-import").hexdigest(),
        request_hash=batch_id,
        config_snapshot={"schema_version": 1, "file_hash": file_hash, "row_count": len(rows)},
        import_batch_id=batch_id,
        operator_user_id=owner_id,
        total_count=0,
        succeeded_count=0,
        failed_count=0,
        error_code=None,
        error_summary=None,
        started_at=now,
        completed_at=None,
        created_at=now,
        updated_at=now,
    )
    service.repository.create_run(run)

    # 逐行写入结果（不可变；create_result 要求 Run 处于 running）
    accepted = 0
    rejected = 0
    for idx, row in enumerate(rows, start=2):
        q_text = str(row.get("question_text", "")).strip()
        if not q_text or q_text not in question_text_to_id:
            rejected += 1
            continue
        answer = str(row.get("answer", "")).strip()
        if not answer:
            rejected += 1
            continue
        brand_mentioned = str(row.get("brand_mentioned", "")).lower() in {"true", "1", "yes"}
        rank_raw = str(row.get("rank", "")).strip()
        rank = int(rank_raw) if rank_raw.isdigit() and int(rank_raw) > 0 else None
        try:
            service.add_result(
                owner_id,
                run.id,
                SamplingResultCreate(
                    question_id=question_text_to_id[q_text],
                    status="succeeded",
                    answer_text=answer,
                    brand_mentioned=brand_mentioned,
                    brand_rank=rank,
                    has_parseable_citation=False,
                    verified_fact_correct=0,
                    verified_fact_total=0,
                    parser_version="manual-import-v1",
                    raw_metadata={"schema_version": 1, "import_row": idx, "declared_platform": declared_platform},
                    sampled_at=now,
                ),
            )
            accepted += 1
        except GEOStateError:
            rejected += 1

    # 写入完成后置为 succeeded
    service.update_run_status(owner_id, run.id, "succeeded", now=now)

    data = ManualImportResponse(
        run_id=run.id,
        import_batch_id=batch_id,
        accepted=accepted,
        rejected=rejected,
    ).model_dump(mode="json")
    if row_errors:
        data["row_errors"] = row_errors
    return response("人工导入任务已创建", data)


@router.get("/sampling/manual-imports/{run_id}", response_model=BaseResponse)
async def get_manual_import(
    run_id: int,
    current_user: dict[str, Any] = Depends(get_current_user),
    service: GEOSamplingService = Depends(get_geo_sampling_service),
) -> BaseResponse | Any:
    """获取人工导入批次详情。"""
    owner_id = user_id(current_user)
    run = service.repository.get_run(owner_id, run_id)
    if run is None or run.source_type != "manual_import":
        return not_found("人工导入批次不存在")
    results, _ = service.repository.list_results(owner_id, run_id, limit=1000, offset=0)
    data = ManualImportDetail(
        run_id=run.id,
        import_batch_id=run.import_batch_id or "",
        question_set_id=run.question_set_id,
        declared_platform=run.platform,
        accepted=run.succeeded_count,
        rejected=run.failed_count,
        results=[
            {
                "id": r.id,
                "question_id": r.question_id,
                "status": r.status,
                "answer_text": r.answer_text,
                "brand_mentioned": r.brand_mentioned,
                "brand_rank": r.brand_rank,
            }
            for r in results
        ],
    ).model_dump(mode="json")
    return response("人工导入详情获取成功", data)
