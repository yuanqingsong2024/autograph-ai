"""
Schema 结构化数据生成 API 路由

提供 FAQPage、Article、HowTo 等 Schema 生成接口。
"""
import json
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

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

    @field_validator('question', 'answer')
    @classmethod
    def strip_non_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError('不能为空')
        return stripped


class HowToStep(BaseModel):
    """HowTo 步骤"""
    name: str = Field(..., description="步骤名称")
    text: str = Field(..., description="步骤描述")

    @field_validator('name', 'text')
    @classmethod
    def strip_non_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError('不能为空')
        return stripped


class GenerateSchemaRequest(BaseModel):
    """生成 Schema 请求"""
    type: str = Field(..., description="Schema 类型: FAQPage, Article, HowTo, BlogPosting")
    title: Optional[str] = Field(None, description="文章标题")
    faqs: Optional[List[FAQItem]] = Field(None, description="FAQ 列表")
    steps: Optional[List[HowToStep]] = Field(None, description="HowTo 步骤列表")
    author_name: Optional[str] = Field(None, description="作者名（缺省时不填虚假作者）")
    date_published: Optional[str] = Field(None, description="发布日期 YYYY-MM-DD")
    date_modified: Optional[str] = Field(None, description="修改日期 YYYY-MM-DD")
    url: Optional[str] = Field(None, description="文章 URL")
    source: Optional[str] = Field(None, description="来源标识")

    @field_validator('type')
    @classmethod
    def validate_type(cls, v: str) -> str:
        valid_types = {"FAQPage", "Article", "HowTo", "BlogPosting"}
        if v not in valid_types:
            raise ValueError(f'不支持的 Schema 类型: {v}，支持的类型: {", ".join(valid_types)}')
        return v


class ValidateSchemaRequest(BaseModel):
    """校验 Schema 请求"""
    jsonld: dict | str = Field(..., description="JSON-LD 对象或字符串")
    expected_type: Optional[str] = Field(None, description="期望的 Schema 类型")


class ExtractFaqRequest(BaseModel):
    """抽取 FAQ 请求"""
    content: str = Field(..., description="正文内容", max_length=50000)


class ExtractedFaqItem(BaseModel):
    """抽取的 FAQ 项"""
    question: str
    answer: str


class ExtractedFaqResponse(BaseModel):
    """抽取 FAQ 响应"""
    faqs: List[ExtractedFaqItem]
    method: str = "heading_question_heuristic"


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

        if request.type == "FAQPage":
            if not request.faqs:
                raise HTTPException(
                    status_code=422,
                    detail={"faqs": "FAQPage 类型需要至少 1 条完整的 FAQ（问题和答案）"}
                )

            faqs = [{"question": f.question, "answer": f.answer} for f in request.faqs]
            jsonld = generator.generate_faq_schema(faqs)
            # 用 json.dumps() 确保合法 JSON，不使用 Python repr
            jsonld_string = generator.to_jsonld_string(jsonld)
            html_script_tag = generator.to_script_tag(jsonld)
            result = {
                "type": "FAQPage",
                "jsonld": jsonld,
                "jsonld_string": jsonld_string,
                "html_script_tag": html_script_tag,
                "validation": generator.validate_schema(jsonld, "FAQPage")
            }

        elif request.type == "Article":
            if not request.title:
                raise HTTPException(
                    status_code=422,
                    detail={"title": "Article 类型需要 title 参数"}
                )

            # author_name 缺省时不填虚假作者
            author = request.author_name if request.author_name else None
            jsonld = generator.generate_article_schema(
                title=request.title,
                author=author,
                date_published=request.date_published,
                date_modified=request.date_modified,
                url=request.url
            )
            jsonld_string = generator.to_jsonld_string(jsonld)
            html_script_tag = generator.to_script_tag(jsonld)
            result = {
                "type": "Article",
                "jsonld": jsonld,
                "jsonld_string": jsonld_string,
                "html_script_tag": html_script_tag,
                "validation": generator.validate_schema(jsonld, "Article")
            }

        elif request.type == "HowTo":
            if not request.title:
                raise HTTPException(
                    status_code=422,
                    detail={"title": "HowTo 类型需要 title 参数"}
                )
            if not request.steps:
                raise HTTPException(
                    status_code=422,
                    detail={"steps": "HowTo 类型需要至少 1 个步骤（steps）"}
                )

            # author_name 缺省时不填虚假作者
            author = request.author_name if request.author_name else None
            howto_steps = [{"name": s.name, "text": s.text} for s in request.steps]
            jsonld = generator.generate_howto_schema(
                title=request.title,
                author=author,
                date_published=request.date_published,
                steps=howto_steps
            )
            jsonld_string = generator.to_jsonld_string(jsonld)
            html_script_tag = generator.to_script_tag(jsonld)
            result = {
                "type": "HowTo",
                "jsonld": jsonld,
                "jsonld_string": jsonld_string,
                "html_script_tag": html_script_tag,
                "validation": generator.validate_schema(jsonld, "HowTo")
            }

        elif request.type == "BlogPosting":
            if not request.title:
                raise HTTPException(
                    status_code=422,
                    detail={"title": "BlogPosting 类型需要 title 参数"}
                )

            # author_name 缺省时不填虚假作者
            author = request.author_name if request.author_name else None
            jsonld = generator.generate_blog_posting_schema(
                title=request.title,
                author=author,
                date_published=request.date_published,
                date_modified=request.date_modified,
                url=request.url
            )
            jsonld_string = generator.to_jsonld_string(jsonld)
            html_script_tag = generator.to_script_tag(jsonld)
            result = {
                "type": "BlogPosting",
                "jsonld": jsonld,
                "jsonld_string": jsonld_string,
                "html_script_tag": html_script_tag,
                "validation": generator.validate_schema(jsonld, "BlogPosting")
            }

        return {"success": True, "data": result}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Schema 生成失败: {str(e)}")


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
                    "required_fields": ["title", "steps"]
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


@router.post("/validate")
async def validate_schema(
    request: ValidateSchemaRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    校验 JSON-LD Schema 是否合法

    支持传入 JSON 字符串或对象，自动解析。
    """
    try:
        generator = SchemaGenerator()

        # 解析 JSON 字符串
        if isinstance(request.jsonld, str):
            try:
                jsonld = json.loads(request.jsonld)
            except json.JSONDecodeError as e:
                return {
                    "success": True,
                    "data": {
                        "valid": False,
                        "errors": [f"JSON 解析失败: {str(e)}"],
                        "warnings": []
                    }
                }
        else:
            jsonld = request.jsonld

        # 提取 @type 用于校验
        schema_type = request.expected_type or jsonld.get("@type")

        # 调用 SDK 校验
        validation = generator.validate_schema(jsonld, schema_type)

        return {
            "success": True,
            "data": validation
        }

    except Exception as e:
        return {
            "success": True,
            "data": {
                "valid": False,
                "errors": [f"校验异常: {str(e)}"],
                "warnings": []
            }
        }


import re


@router.post("/extract-faq")
async def extract_faq(
    request: ExtractFaqRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    启发式抽取 FAQ

    规则：
    - 以 `？/?` 结尾的标题（Markdown # 或 HTML h2-h4）或以「Q：/问：」开头的行 → 问题
    - 问题后的第一个非空段落 → 答案
    """
    content = request.content
    faqs: List[ExtractedFaqItem] = []

    # 按行分割，处理 Markdown 和 HTML
    lines = content.split('\n')

    current_question = None
    current_answer_lines: List[str] = []

    def flush_faq():
        nonlocal current_question, current_answer_lines, faqs
        if current_question and current_answer_lines:
            answer = '\n'.join(current_answer_lines).strip()
            # 答案截断到 500 字
            if len(answer) > 500:
                answer = answer[:500] + '...'
            if answer:
                faqs.append(ExtractedFaqItem(question=current_question, answer=answer))
        current_question = None
        current_answer_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # 检测问题标记
        is_question = False
        # 1. Markdown 标题格式
        md_match = re.match(r'^#{1,4}\s+(.+?)[？?]$', stripped)
        if md_match:
            is_question = True
            stripped = md_match.group(1)
        # 2. HTML h2-h4 标签
        html_match = re.match(r'<h[2-4][^>]*>(.+?)</h[2-4]>', stripped, re.IGNORECASE)
        if html_match:
            inner = html_match.group(1).strip()
            if inner.endswith('？') or inner.endswith('?'):
                is_question = True
                stripped = inner[:-1].strip()
        # 3. Q：/问： 格式
        if stripped.startswith('Q：') or stripped.startswith('Q:') or stripped.startswith('问：') or stripped.startswith('问:'):
            is_question = True
            # 去掉前缀
            for prefix in ['Q：', 'Q:', '问：', '问:']:
                if stripped.startswith(prefix):
                    stripped = stripped[len(prefix):].strip()
                    break

        if is_question and stripped:
            # 先 flush 之前的 FAQ
            flush_faq()
            current_question = stripped
            current_answer_lines = []
        elif current_question:
            # 累积答案行
            # 跳过可能的回答前缀
            answer_text = stripped
            for prefix in ['A：', 'A:', '答：', '答:']:
                if answer_text.startswith(prefix):
                    answer_text = answer_text[len(prefix):].strip()
                    break
            # 遇到下一个标题或列表项时停止累积
            if re.match(r'^#{1,4}\s+', stripped) or re.match(r'^<h[2-4]', stripped, re.IGNORECASE):
                flush_faq()
            else:
                current_answer_lines.append(answer_text)

    # flush 最后一条
    flush_faq()

    return {
        "success": True,
        "data": {
            "faqs": [{"question": f.question, "answer": f.answer} for f in faqs],
            "method": "heading_question_heuristic"
        }
    }
