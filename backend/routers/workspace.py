"""
内容审核和变形 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel
from typing import Optional
import logging

logger = logging.getLogger(__name__)

from backend.middleware.auth_middleware import get_current_user
from backend.services.content_audit import (
    audit_content,
    AuditMode,
    ContentAuditRequest,
    get_mode_description,
)
from backend.services.content_adaptation import (
    adapt_for_platform,
    AdaptationMode,
)


router = APIRouter(tags=["内容工作台"])


# 请求/响应模型
class AuditRequest(BaseModel):
    content: str
    mode: str = "standard"  # strict, standard, lenient
    brand_id: Optional[int] = None
    forbidden_words: Optional[list[str]] = None


class AdaptationRequest(BaseModel):
    content: str
    platforms: list[str]  # ["weibo", "zhihu", "xiaohongshu"]
    brand_id: Optional[int] = None


class ProcessRequest(BaseModel):
    content: str
    title: Optional[str] = None
    brand_id: Optional[int] = None
    platforms: list[str] = []
    audit_mode: str = "standard"
    forbidden_words: Optional[list[str]] = None


class AuditResponse(BaseModel):
    mode: str
    score: int
    issues: list[dict]
    keywords: list[str]
    statistics: dict


class AdaptationResponse(BaseModel):
    adapted: dict[str, str]
    fingerprints: dict[str, str]


class ProcessResponse(BaseModel):
    audit: AuditResponse
    adapted: Optional[dict[str, str]] = None


@router.get("/audit-modes")
async def get_audit_modes(current_user: dict = Depends(get_current_user)):
    """获取审核模式列表"""
    return {
        "modes": [
            {"value": "strict", "label": "严格模式", "description": get_mode_description(AuditMode.STRICT)},
            {"value": "standard", "label": "标准模式", "description": get_mode_description(AuditMode.STANDARD)},
            {"value": "lenient", "label": "宽松模式", "description": get_mode_description(AuditMode.LENIENT)},
        ]
    }


@router.get("/platforms")
async def get_platforms(current_user: dict = Depends(get_current_user)):
    """获取支持的平台列表"""
    return {
        "platforms": [
            {"value": "weibo", "label": "微博", "max_length": 2000, "emoji_allowed": True},
            {"value": "zhihu", "label": "知乎", "max_length": 5000, "emoji_allowed": False},
            {"value": "xiaohongshu", "label": "小红书", "max_length": 1000, "emoji_allowed": True},
            {"value": "douyin", "label": "抖音", "max_length": 150, "emoji_allowed": True},
            {"value": "wechat", "label": "微信公众号", "max_length": 60000, "emoji_allowed": True},
        ]
    }


@router.post("/audit", response_model=AuditResponse)
async def audit_content_api(request: AuditRequest, current_user: dict = Depends(get_current_user)):
    """审核内容"""
    try:
        mode = AuditMode(request.mode)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"无效的审核模式: {request.mode}")
    
    audit_request = ContentAuditRequest(
        content=request.content,
        mode=mode,
        brand_id=request.brand_id,
        forbidden_words=request.forbidden_words,
    )
    
    result = audit_content(audit_request)
    
    return AuditResponse(
        mode=result.mode.value,
        score=result.score,
        issues=[issue.model_dump() for issue in result.issues],
        keywords=result.keywords,
        statistics=result.statistics,
    )


@router.post("/adapt", response_model=AdaptationResponse)
async def adapt_content_api(request: AdaptationRequest, current_user: dict = Depends(get_current_user)):
    """适配内容到多个平台"""
    # 验证平台
    valid_platforms = set(p.value for p in AdaptationMode)
    for p in request.platforms:
        if p not in valid_platforms:
            raise HTTPException(status_code=400, detail=f"不支持的平台: {p}")
    
    adapted = adapt_for_platform(request.content, AdaptationMode.WEIBO)
    
    # 只返回请求的平台
    filtered = {k: v for k, v in adapted.items() if k in request.platforms}
    
    return AdaptationResponse(
        adapted=filtered,
        fingerprints={p: adapted[p][:32] for p in filtered},
    )


@router.post("/process", response_model=ProcessResponse)
async def process_content(request: ProcessRequest, current_user: dict = Depends(get_current_user)):
    """一键处理：审核 + 适配"""
    # 1. 审核内容
    try:
        mode = AuditMode(request.audit_mode)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"无效的审核模式")
    
    audit_request = ContentAuditRequest(
        content=request.content,
        mode=mode,
        brand_id=request.brand_id,
        forbidden_words=request.forbidden_words,
    )
    audit_result = audit_content(audit_request)
    
    # 2. 适配内容
    adapted = None
    if request.platforms:
        valid_platforms = set(p.value for p in AdaptationMode)
        platforms = [p for p in request.platforms if p in valid_platforms]
        if platforms:
            all_adapted = adapt_for_platform(request.content, AdaptationMode.WEIBO)
            adapted = {k: v for k, v in all_adapted.items() if k in platforms}
    
    return ProcessResponse(
        audit=AuditResponse(
            mode=audit_result.mode.value,
            score=audit_result.score,
            issues=[issue.model_dump() for issue in audit_result.issues],
            keywords=audit_result.keywords,
            statistics=audit_result.statistics,
        ),
        adapted=adapted,
    )


@router.post("/upload")
async def upload_content_file(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    """
    上传内容文件并提取文本

    支持 txt/md 等纯文本格式直接读取；其他文本格式尝试按 UTF-8 解码。
    前端工作台通过 el-upload 上传，返回正文文本供正文框回显。

    Returns:
        BaseResponse 形态（success/message/data）。data 含：
        - content: str         提取到的正文文本（前端回显到正文框）
        - filename: str        原始文件名
        - size: int            字节数
        - content_type: str    MIME 类型
        - char_count: int      正文字符数（中文按字符计）

    契约（FE-2 卡使用）：
        POST /api/v1/workspace/upload  (multipart/form-data, field=file)
        → 200 { "success": true, "message": "文件上传成功",
                "data": { "content": "...", "filename": "a.txt",
                          "size": 1234, "content_type": "text/plain",
                          "char_count": 56 } }
        → 400 文件名为空 / 内容为空 / 编码无法解析
        → 413 超过 10MB
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="未提供文件名")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="文件内容为空")

    # 限制上传大小（10MB），避免大文件拖垮内存
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件过大，最大支持 10MB")

    try:
        content = data.decode("utf-8")
    except UnicodeDecodeError:
        # 非 UTF-8 文本格式（如带 BOM 的 GBK）尝试常见编码
        try:
            content = data.decode("gbk")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=400,
                detail="无法解析文件编码，请上传 txt/md 文本文件",
            )

    if not content.strip():
        raise HTTPException(status_code=400, detail="文件内容为空")

    logger.info(
        f"用户 {current_user['id']} 上传文件 {file.filename}（{len(content)} 字符）"
    )
    return {
        "success": True,
        "message": "文件上传成功",
        "data": {
            "content": content,
            "filename": file.filename,
            "size": len(data),
            "content_type": file.content_type or "text/plain",
            # A-S5：中文字数按字符计数（全站口径统一），供前端直接展示
            "char_count": len(content),
        },
    }
