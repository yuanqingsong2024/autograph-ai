"""
内容改写 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional

from backend.middleware.auth_middleware import get_current_user
from backend.services.content_rewriter import get_content_rewriter

router = APIRouter(prefix="/api/v1/content-rewriting", tags=["content-rewriting"])


# Pydantic 模型
class RewriteRequest(BaseModel):
    content: str
    style: str = 'professional'
    preserve_meaning: bool = True


class ExpandRequest(BaseModel):
    content: str
    target_length: Optional[int] = None
    expansion_type: str = 'detailed'


class SummarizeRequest(BaseModel):
    content: str
    target_length: Optional[int] = None
    summary_type: str = 'concise'


class TranslateRequest(BaseModel):
    content: str
    target_language: str
    source_language: str = 'auto'


@router.post("/rewrite")
async def rewrite_content(request: RewriteRequest, current_user: dict = Depends(get_current_user)):
    """
    改写内容
    
    - **content**: 原始内容
    - **style**: 风格（professional, casual, formal, creative）
    - **preserve_meaning**: 是否保持原意
    """
    try:
        rewriter = get_content_rewriter()
        result = await rewriter.rewrite(
            content=request.content,
            style=request.style,
            preserve_meaning=request.preserve_meaning
        )
        return {"success": result['success'], "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"改写失败: {str(e)}")


@router.post("/expand")
async def expand_content(request: ExpandRequest, current_user: dict = Depends(get_current_user)):
    """
    扩写内容
    
    - **content**: 原始内容
    - **target_length**: 目标字数
    - **expansion_type**: 扩写类型（detailed, examples, explanation）
    """
    try:
        rewriter = get_content_rewriter()
        result = await rewriter.expand(
            content=request.content,
            target_length=request.target_length,
            expansion_type=request.expansion_type
        )
        return {"success": result['success'], "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"扩写失败: {str(e)}")


@router.post("/summarize")
async def summarize_content(request: SummarizeRequest, current_user: dict = Depends(get_current_user)):
    """
    缩写/摘要内容
    
    - **content**: 原始内容
    - **target_length**: 目标字数
    - **summary_type**: 摘要类型（concise, key_points, abstract）
    """
    try:
        rewriter = get_content_rewriter()
        result = await rewriter.summarize(
            content=request.content,
            target_length=request.target_length,
            summary_type=request.summary_type
        )
        return {"success": result['success'], "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"缩写失败: {str(e)}")


@router.post("/translate")
async def translate_content(request: TranslateRequest, current_user: dict = Depends(get_current_user)):
    """
    翻译内容
    
    - **content**: 原始内容
    - **target_language**: 目标语言（zh, en, ja, ko, fr, de, es, ru）
    - **source_language**: 源语言（auto为自动检测）
    """
    try:
        rewriter = get_content_rewriter()
        result = await rewriter.translate(
            content=request.content,
            target_language=request.target_language,
            source_language=request.source_language
        )
        return {"success": result['success'], "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"翻译失败: {str(e)}")


@router.get("/styles")
async def get_writing_styles(current_user: dict = Depends(get_current_user)):
    """获取可用的写作风格"""
    styles = [
        {"value": "professional", "label": "专业风格", "description": "正式、专业的表达"},
        {"value": "casual", "label": "轻松风格", "description": "随意、亲切的表达"},
        {"value": "formal", "label": "正式风格", "description": "严谨、正式的表达"},
        {"value": "creative", "label": "创意风格", "description": "生动、有创意的表达"}
    ]
    return {"success": True, "data": {"styles": styles}}


@router.get("/languages")
async def get_supported_languages(current_user: dict = Depends(get_current_user)):
    """获取支持的语言"""
    languages = [
        {"code": "zh", "name": "中文", "native_name": "中文"},
        {"code": "en", "name": "英文", "native_name": "English"},
        {"code": "ja", "name": "日文", "native_name": "日本語"},
        {"code": "ko", "name": "韩文", "native_name": "한국어"},
        {"code": "fr", "name": "法文", "native_name": "Français"},
        {"code": "de", "name": "德文", "native_name": "Deutsch"},
        {"code": "es", "name": "西班牙文", "native_name": "Español"},
        {"code": "ru", "name": "俄文", "native_name": "Русский"}
    ]
    return {"success": True, "data": {"languages": languages}}
