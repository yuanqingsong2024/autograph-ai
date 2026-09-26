"""
Schema 结构化数据生成 API 路由

提供 FAQPage、Article、HowTo 等 Schema 生成接口。
"""
from typing import Optional, List
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

try:
    from backend.middleware.auth_middleware import get_current_user
except ImportError:
    from middleware.auth_middleware import get_current_user

try:
    from autograph_content_sdk.analyzers.schema_generator import SchemaGenerator
except ImportError:
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent.parent
    sdk_path = project_root / "autograph-content-sdk"
    if str(sdk_path) not in sys.path:
        sys.path.insert(0, str(sdk_path))
    from autograph_content_sdk.analyzers.schema_generator import SchemaGenerator

router = APIRouter(prefix="/api/v1/geo/schema", tags=["Schema 生成"])


class FAQItem(BaseModel):
    """FAQ 项"""
    question: str = Field(..., description="问题")
    answer: str = Field(..., description="回答")


class GenerateSchemaRequest(BaseModel):
    """生成 Schema 请求"""
    type: str = Field(..., description="Schema 类型: FAQPage, Article, HowTo, BlogPosting")
    title: Optional[str] = Field(None, description="文章标题")
    faqs: Optional[List[FAQItem]] = Field(None, description="FAQ 列表")
    article_meta: Optional[dict] = Field(None, description="文章元信息")
    author_name: Optional[str] = Field(None, description="作者名")
    date_published: Optional[str] = Field(None, description="发布日期 YYYY-MM-DD")
    date_modified: Optional[str] = Field(None, description="修改日期 YYYY-MM-DD")
    url: Optional[str] = Field(None, description="文章 URL")


class SchemaResponse(BaseModel):
    """Schema 响应"""
    jsonld: dict = Field(..., description="JSON-LD 对象")
    html_script_tag: str = Field(..., description="可嵌入 HTML 的 script 标签")
    type: str


@router.post("/generate", response_model=dict)
async def generate_schema(
    request: GenerateSchemaRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    生成 Schema 结构化数据

    支持类型：
    - FAQPage: 常见问题页
    - Article: 文章
    - HowTo: 操作指南
    - BlogPosting: 博客文章
    """
    try:
        generator = SchemaGenerator()
        result = {}

        if request.type == "FAQPage":
            if not request.faqs:
                return {"error": "FAQPage 需要 faqs 参数"}

            faqs = [{"question": f.question, "answer": f.answer} for f in request.faqs]
            jsonld = generator.generate_faq_schema(faqs)
            result = {
                "jsonld": jsonld,
                "html_script_tag": f'<script type="application/ld+json">{jsonld}</script>',
                "type": "FAQPage"
            }

        elif request.type == "Article":
            if not request.title:
                return {"error": "Article 需要 title 参数"}

            jsonld = generator.generate_article_schema(
                title=request.title,
                author=request.author_name or "Anonymous",
                date_published=request.date_published,
                date_modified=request.date_modified,
                url=request.url
            )
            result = {
                "jsonld": jsonld,
                "html_script_tag": f'<script type="application/ld+json">{jsonld}</script>',
                "type": "Article"
            }

        elif request.type == "HowTo":
            if not request.title:
                return {"error": "HowTo 需要 title 参数"}

            jsonld = generator.generate_howto_schema(
                title=request.title,
                author=request.author_name or "Anonymous",
                date_published=request.date_published
            )
            result = {
                "jsonld": jsonld,
                "html_script_tag": f'<script type="application/ld+json">{jsonld}</script>',
                "type": "HowTo"
            }

        elif request.type == "BlogPosting":
            if not request.title:
                return {"error": "BlogPosting 需要 title 参数"}

            jsonld = generator.generate_blog_posting_schema(
                title=request.title,
                author=request.author_name or "Anonymous",
                date_published=request.date_published,
                date_modified=request.date_modified,
                url=request.url
            )
            result = {
                "jsonld": jsonld,
                "html_script_tag": f'<script type="application/ld+json">{jsonld}</script>',
                "type": "BlogPosting"
            }

        else:
            return {"error": f"不支持的 Schema 类型: {request.type}"}

        return {"success": True, "data": result}

    except Exception as e:
        return {"success": False, "error": str(e)}


@router.get("/types")
async def get_schema_types(
    current_user: dict = Depends(get_current_user)
):
    """获取支持的 Schema 类型列表"""
    return {
        "success": True,
        "data": {
            "types": [
                {
                    "type": "FAQPage",
                    "name": "常见问题",
                    "description": "生成 FAQ 页面的结构化数据",
                    "required_fields": ["faqs"]
                },
                {
                    "type": "Article",
                    "name": "文章",
                    "description": "生成文章的结构化数据",
                    "required_fields": ["title"]
                },
                {
                    "type": "HowTo",
                    "name": "操作指南",
                    "description": "生成 HowTo 类型的结构化数据",
                    "required_fields": ["title"]
                },
                {
                    "type": "BlogPosting",
                    "name": "博客文章",
                    "description": "生成博客文章的结构化数据",
                    "required_fields": ["title"]
                }
            ]
        }
    }
