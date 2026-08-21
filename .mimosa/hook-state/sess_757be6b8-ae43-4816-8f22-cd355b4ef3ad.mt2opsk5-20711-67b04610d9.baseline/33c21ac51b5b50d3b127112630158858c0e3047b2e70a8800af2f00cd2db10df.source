"""
Schema 结构化数据生成器

自动生成符合 schema.org 规范的 JSON-LD 结构化数据，
帮助搜索引擎和 AI 更好地理解和索引内容。

支持的 Schema 类型：
- Article: 文章
- NewsArticle: 新闻文章
- BlogPosting: 博客文章
- FAQPage: 常见问题
- HowTo: 操作指南
- BreadcrumbList: 面包屑导航
- Organization: 组织
- Person: 个人
- Product: 产品

Reference:
- https://schema.org
- https://developers.google.com/search/docs/structured-data/intro-structured-data
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

__all__ = ["SchemaGenerator"]


class SchemaGenerator:
    """
    Schema 结构化数据生成器

    用于生成符合 schema.org 规范的 JSON-LD 结构化数据。

    用法示例：
    ```python
    generator = SchemaGenerator()

    # 生成文章 Schema
    article_schema = generator.generate_article_schema(
        title="2024年AI搜索引擎优化完全指南",
        author="张三",
        date_published="2024-01-15",
    )

    # 生成 FAQ Schema
    faq_schema = generator.generate_faq_schema([
        {"question": "什么是GEO?", "answer": "GEO是生成式引擎优化..."},
    ])

    # 嵌入 HTML
    html_with_schema = generator.embed_in_html(
        html_content="<html><head>...</head><body>...</body></html>",
        schemas=[article_schema, faq_schema]
    )
    ```

    特性：
    - 支持 8 种主要 Schema 类型
    - 自动处理中文内容
    - 支持 JSON-LD 和 HTML 嵌入两种输出格式
    - 可选的 Schema 验证功能
    """

    # Schema.org 上下文
    SCHEMA_CONTEXT = "https://schema.org"

    # 支持的 Schema 类型
    SUPPORTED_TYPES = [
        "Article",
        "NewsArticle",
        "BlogPosting",
        "FAQPage",
        "HowTo",
        "BreadcrumbList",
        "Organization",
        "Person",
        "Product",
        "Review",
        "VideoObject",
    ]

    # 默认语言
    DEFAULT_LANGUAGE = "zh-CN"

    def __init__(self, context: Optional[str] = None):
        """
        初始化 Schema 生成器

        Args:
            context: Schema 上下文 URL，默认使用 schema.org
        """
        self.schema_context = context or self.SCHEMA_CONTEXT

    # =========================================================================
    # Article Schema
    # =========================================================================

    def generate_article_schema(
        self,
        title: str,
        author: Optional[str] = None,
        date_published: Optional[str] = None,
        date_modified: Optional[str] = None,
        content: Optional[str] = None,
        url: Optional[str] = None,
        image: Optional[Union[str, Dict]] = None,
        publisher: Optional[Dict[str, str]] = None,
        keywords: Optional[List[str]] = None,
        word_count: Optional[int] = None,
        article_section: Optional[str] = None,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        生成文章 Schema

        Args:
            title: 文章标题（必填）
            author: 作者姓名
            date_published: 发布日期 (YYYY-MM-DD)
            date_modified: 修改日期 (YYYY-MM-DD)
            content: 文章内容（用于计算字数）
            url: 文章 URL
            image: 封面图片 URL 或图片对象
            publisher: 出版商信息 {"name": str, "logo": str}
            keywords: 关键词列表
            word_count: 字数（如果传入 content 会自动计算）
            article_section: 文章所属板块
            language: 语言代码，默认 zh-CN

        Returns:
            Article Schema 对象

        Example:
            >>> schema = generator.generate_article_schema(
            ...     title="AI搜索引擎优化指南",
            ...     author="张三",
            ...     date_published="2024-01-15",
            ...     publisher={"name": "科技日报"}
            ... )
        """
        # 自动计算字数
        if word_count is None and content:
            word_count = len(content)

        schema = {
            "@context": self.schema_context,
            "@type": "Article",
            "headline": title,
            "inLanguage": language or self.DEFAULT_LANGUAGE,
        }

        # 作者信息
        if author:
            schema["author"] = self._build_person_schema(author)

        # 发布日期
        if date_published:
            schema["datePublished"] = self._format_date(date_published)

        # 修改日期
        if date_modified:
            schema["dateModified"] = self._format_date(date_modified)

        # 文章 URL
        if url:
            schema["url"] = url

        # 图片
        if image:
            schema["image"] = self._build_image_object(image)

        # 出版商
        if publisher:
            schema["publisher"] = self._build_organization_schema(
                name=publisher.get("name"),
                logo=publisher.get("logo"),
            )
        elif author:
            # 如果有作者但没有出版商，添加默认出版商
            schema["publisher"] = {
                "@type": "Organization",
                "name": "Autograph",
            }

        # 关键词
        if keywords:
            schema["keywords"] = ", ".join(keywords)

        # 字数统计
        if word_count:
            schema["wordCount"] = word_count

        # 文章板块
        if article_section:
            schema["articleSection"] = article_section

        return schema

    def generate_news_article_schema(
        self,
        title: str,
        author: Optional[str] = None,
        date_published: Optional[str] = None,
        date_modified: Optional[str] = None,
        content: Optional[str] = None,
        url: Optional[str] = None,
        image: Optional[Union[str, Dict]] = None,
        publisher: Optional[Dict[str, str]] = None,
        keywords: Optional[List[str]] = None,
        word_count: Optional[int] = None,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        生成新闻文章 Schema

        继承 Article Schema，适用于新闻报道类内容。
        """
        schema = self.generate_article_schema(
            title=title,
            author=author,
            date_published=date_published,
            date_modified=date_modified,
            content=content,
            url=url,
            image=image,
            publisher=publisher,
            keywords=keywords,
            word_count=word_count,
            language=language,
        )

        # 将类型改为 NewsArticle
        schema["@type"] = "NewsArticle"

        # 添加新闻特有字段
        if date_published:
            schema["dateCreated"] = self._format_date(date_published)

        return schema

    def generate_blog_posting_schema(
        self,
        title: str,
        author: Optional[str] = None,
        date_published: Optional[str] = None,
        date_modified: Optional[str] = None,
        content: Optional[str] = None,
        url: Optional[str] = None,
        image: Optional[Union[str, Dict]] = None,
        publisher: Optional[Dict[str, str]] = None,
        keywords: Optional[List[str]] = None,
        word_count: Optional[int] = None,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        生成博客文章 Schema

        继承 Article Schema，适用于博客类内容。
        """
        schema = self.generate_article_schema(
            title=title,
            author=author,
            date_published=date_published,
            date_modified=date_modified,
            content=content,
            url=url,
            image=image,
            publisher=publisher,
            keywords=keywords,
            word_count=word_count,
            language=language,
        )

        # 将类型改为 BlogPosting
        schema["@type"] = "BlogPosting"

        return schema

    # =========================================================================
    # FAQ Schema
    # =========================================================================

    def generate_faq_schema(
        self,
        faqs: List[Dict[str, str]],
        include_images: bool = False,
    ) -> Dict[str, Any]:
        """
        生成 FAQ Schema

        FAQ 是 AI 最喜欢的引用格式之一，添加 FAQ Schema 能显著提升内容的 AI 引用率。

        Args:
            faqs: FAQ 列表，每项包含 question 和 answer
                例如：[{"question": "什么是GEO?", "answer": "GEO是..."}]
            include_images: 是否在答案中包含图片

        Returns:
            FAQPage Schema 对象

        Example:
            >>> schema = generator.generate_faq_schema([
            ...     {"question": "什么是GEO?", "answer": "GEO是生成式引擎优化..."},
            ...     {"question": "GEO和SEO有什么区别?", "answer": "SEO针对传统搜索引擎..."},
            ... ])
        """
        if not faqs:
            raise ValueError("FAQ 列表不能为空")

        main_entity = []
        for i, faq in enumerate(faqs):
            if "question" not in faq or "answer" not in faq:
                raise ValueError(f"FAQ 第 {i + 1} 项必须包含 question 和 answer 字段")

            question = {
                "@type": "Question",
                "name": faq["question"],
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": faq["answer"],
                },
            }

            # 添加答案图片（可选）
            if include_images and faq.get("image"):
                question["acceptedAnswer"]["image"] = self._build_image_object(faq["image"])

            main_entity.append(question)

        return {
            "@context": self.schema_context,
            "@type": "FAQPage",
            "mainEntity": main_entity,
        }

    # =========================================================================
    # HowTo Schema
    # =========================================================================

    def generate_howto_schema(
        self,
        title: str,
        steps: List[Dict[str, Any]],
        total_time: Optional[str] = None,
        supplies: Optional[List[str]] = None,
        tools: Optional[List[str]] = None,
        description: Optional[str] = None,
        image: Optional[Union[str, Dict]] = None,
        yield_field: Optional[str] = None,
        author: Optional[str] = None,
        date_published: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        生成操作指南 Schema

        HowTo 是搜索引擎和 AI 非常喜欢的内容格式，
        特别适合教程、指南类内容。

        Args:
            title: 指南标题（必填）
            steps: 步骤列表（必填）
                每项可以是：
                - str: 直接的步骤文本
                - dict: {"name": str, "text": str, "image": str, "url": str}
            total_time: 总耗时（ISO 8601 格式，如 "PT1H30M"）
            supplies: 材料/原料列表
            tools: 工具列表
            description: 指南描述
            image: 封面图片
            yield_field: 产出结果（如"8人份"）
            author: 作者
            date_published: 发布日期

        Returns:
            HowTo Schema 对象

        Example:
            >>> schema = generator.generate_howto_schema(
            ...     title="如何泡一杯好咖啡",
            ...     steps=[
            ...         {"name": "研磨咖啡豆", "text": "取20g咖啡豆..."},
            ...         {"name": "加热水", "text": "将水加热到92度..."},
            ...         {"name": "冲泡", "text": "先注入30ml水..."},
            ...     ],
            ...     total_time="PT5M",
            ...     tools=["咖啡机", "磨豆机", "量勺"],
            ... )
        """
        if not steps:
            raise ValueError("步骤列表不能为空")

        if not title:
            raise ValueError("标题不能为空")

        # 构建步骤
        howto_steps = []
        for i, step in enumerate(steps, 1):
            if isinstance(step, str):
                step_obj = {
                    "@type": "HowToStep",
                    "position": i,
                    "name": f"步骤 {i}",
                    "text": step,
                }
            else:
                step_obj = {
                    "@type": "HowToStep",
                    "position": i,
                    "name": step.get("name", f"步骤 {i}"),
                    "text": step.get("text", ""),
                }

                # 添加步骤图片（可选）
                if step.get("image"):
                    step_obj["image"] = self._build_image_object(step["image"])

                # 添加步骤链接（可选）
                if step.get("url"):
                    step_obj["url"] = step["url"]

            howto_steps.append(step_obj)

        schema = {
            "@context": self.schema_context,
            "@type": "HowTo",
            "name": title,
            "step": howto_steps,
        }

        # 描述
        if description:
            schema["description"] = description

        # 总耗时
        if total_time:
            schema["totalTime"] = total_time

        # 材料
        if supplies:
            schema["supply"] = [
                {"@type": "HowToSupply", "name": supply}
                for supply in supplies
            ]

        # 工具
        if tools:
            schema["tool"] = [
                {"@type": "HowToTool", "name": tool}
                for tool in tools
            ]

        # 图片
        if image:
            schema["image"] = self._build_image_object(image)

        # 产出
        if yield_field:
            schema["yield"] = yield_field

        # 作者
        if author:
            schema["author"] = self._build_person_schema(author)

        # 发布日期
        if date_published:
            schema["datePublished"] = self._format_date(date_published)

        return schema

    # =========================================================================
    # Breadcrumb Schema
    # =========================================================================

    def generate_breadcrumb_schema(
        self,
        items: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        生成面包屑导航 Schema

        Args:
            items: 面包屑项目列表，每项包含：
                - name: 名称
                - url: 链接（可选，最后一项可以省略）
                - position: 位置（可选，默认为 1 开始）

        Returns:
            BreadcrumbList Schema 对象

        Example:
            >>> schema = generator.generate_breadcrumb_schema([
            ...     {"name": "首页", "url": "https://example.com/"},
            ...     {"name": "科技", "url": "https://example.com/tech/"},
            ...     {"name": "AI", "url": "https://example.com/tech/ai/"},
            ...     {"name": "GEO优化"},
            ... ])
        """
        if not items:
            raise ValueError("面包屑项目列表不能为空")

        item_list_element = []
        for i, item in enumerate(items, 1):
            position = item.get("position", i)

            element = {
                "@type": "ListItem",
                "position": position,
                "name": item["name"],
            }

            # 只有非最后一项才添加 URL
            if item.get("url") and i < len(items):
                element["item"] = item["url"]

            item_list_element.append(element)

        return {
            "@context": self.schema_context,
            "@type": "BreadcrumbList",
            "itemListElement": item_list_element,
        }

    # =========================================================================
    # Organization Schema
    # =========================================================================

    def generate_organization_schema(
        self,
        name: str,
        url: Optional[str] = None,
        logo: Optional[str] = None,
        description: Optional[str] = None,
        same_as: Optional[List[str]] = None,
        contact_point: Optional[Dict[str, Any]] = None,
        founder: Optional[str] = None,
        founding_date: Optional[str] = None,
        address: Optional[Dict[str, str]] = None,
        telephone: Optional[str] = None,
        email: Optional[str] = None,
        social_media: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        生成组织 Schema

        Args:
            name: 组织名称（必填）
            url: 组织官网
            logo: Logo 图片 URL
            description: 组织描述
            same_as: 社交媒体链接列表
            contact_point: 联系信息
            founder: 创始人
            founding_date: 成立日期
            address: 地址信息
            telephone: 电话
            email: 邮箱
            social_media: 社交媒体 {"微博": url, "微信": url}

        Returns:
            Organization Schema 对象
        """
        schema: Dict[str, Any] = {
            "@context": self.schema_context,
            "@type": "Organization",
            "name": name,
        }

        if url:
            schema["url"] = url

        if logo:
            schema["logo"] = self._build_image_object(logo)

        if description:
            schema["description"] = description

        # 社交媒体链接
        if same_as:
            schema["sameAs"] = same_as
        elif social_media:
            schema["sameAs"] = list(social_media.values())

        if contact_point:
            schema["contactPoint"] = contact_point

        if founder:
            schema["founder"] = self._build_person_schema(founder)

        if founding_date:
            schema["foundingDate"] = founding_date

        if address:
            schema["address"] = {
                "@type": "PostalAddress",
                **address,
            }

        if telephone:
            schema["telephone"] = telephone

        if email:
            schema["email"] = email

        return schema

    # =========================================================================
    # Person Schema
    # =========================================================================

    def generate_person_schema(
        self,
        name: str,
        url: Optional[str] = None,
        image: Optional[Union[str, Dict]] = None,
        description: Optional[str] = None,
        job_title: Optional[str] = None,
        works_for: Optional[str] = None,
        email: Optional[str] = None,
        same_as: Optional[List[str]] = None,
        birth_date: Optional[str] = None,
        gender: Optional[str] = None,
        nationality: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        生成个人 Schema

        Args:
            name: 姓名（必填）
            url: 个人网站
            image: 头像/照片
            description: 个人简介
            job_title: 职位
            works_for: 所属公司
            email: 邮箱
            same_as: 社交媒体链接
            birth_date: 出生日期
            gender: 性别
            nationality: 国籍

        Returns:
            Person Schema 对象
        """
        schema: Dict[str, Any] = {
            "@context": self.schema_context,
            "@type": "Person",
            "name": name,
        }

        if url:
            schema["url"] = url

        if image:
            schema["image"] = self._build_image_object(image)

        if description:
            schema["description"] = description

        if job_title:
            schema["jobTitle"] = job_title

        if works_for:
            schema["worksFor"] = {
                "@type": "Organization",
                "name": works_for,
            }

        if email:
            schema["email"] = email

        if same_as:
            schema["sameAs"] = same_as

        if birth_date:
            schema["birthDate"] = birth_date

        if gender:
            schema["gender"] = gender

        if nationality:
            schema["nationality"] = nationality

        return schema

    # =========================================================================
    # Product Schema
    # =========================================================================

    def generate_product_schema(
        self,
        name: str,
        description: Optional[str] = None,
        image: Optional[Union[str, List[str]]] = None,
        url: Optional[str] = None,
        brand: Optional[str] = None,
        sku: Optional[str] = None,
        gtin: Optional[str] = None,
        mpn: Optional[str] = None,
        price: Optional[Dict[str, Any]] = None,
        aggregate_rating: Optional[Dict[str, Any]] = None,
        review: Optional[Dict[str, Any]] = None,
        offers: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        生成产品 Schema

        Args:
            name: 产品名称（必填）
            description: 产品描述
            image: 产品图片
            url: 产品页面链接
            brand: 品牌
            sku: 库存单位
            gtin: 全球贸易项目代码
            mpn: 制造商零件号
            price: 价格信息
            aggregate_rating: 评分
            review: 评价
            offers: 报价列表

        Returns:
            Product Schema 对象
        """
        schema: Dict[str, Any] = {
            "@context": self.schema_context,
            "@type": "Product",
            "name": name,
        }

        if description:
            schema["description"] = description

        if image:
            schema["image"] = image if isinstance(image, list) else self._build_image_object(image)

        if url:
            schema["url"] = url

        if brand:
            schema["brand"] = {
                "@type": "Brand",
                "name": brand,
            }

        if sku:
            schema["sku"] = sku

        if gtin:
            schema["gtin"] = gtin

        if mpn:
            schema["mpn"] = mpn

        if price:
            schema["price"] = price.get("value")
            if price.get("currency"):
                schema["priceCurrency"] = price["currency"]

        if aggregate_rating:
            schema["aggregateRating"] = {
                "@type": "AggregateRating",
                **aggregate_rating,
            }

        if review:
            schema["review"] = {
                "@type": "Review",
                **review,
            }

        if offers:
            schema["offers"] = [
                {
                    "@type": "Offer",
                    "price": offer.get("price"),
                    "priceCurrency": offer.get("currency", "CNY"),
                    "availability": offer.get("availability", "https://schema.org/InStock"),
                }
                for offer in offers
            ]

        return schema

    # =========================================================================
    # Video Schema
    # =========================================================================

    def generate_video_schema(
        self,
        name: str,
        description: Optional[str] = None,
        content_url: Optional[str] = None,
        embed_url: Optional[str] = None,
        duration: Optional[str] = None,
        upload_date: Optional[str] = None,
        thumbnail_url: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        author: Optional[str] = None,
        publisher: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        生成视频 Schema

        Args:
            name: 视频标题（必填）
            description: 视频描述
            content_url: 视频文件 URL
            embed_url: 嵌入播放 URL
            duration: 时长（ISO 8601 格式，如 "PT1H30M"）
            upload_date: 上传日期
            thumbnail_url: 缩略图 URL
            width: 视频宽度
            height: 视频高度
            author: 作者
            publisher: 出版商

        Returns:
            VideoObject Schema 对象
        """
        schema: Dict[str, Any] = {
            "@context": self.schema_context,
            "@type": "VideoObject",
            "name": name,
        }

        if description:
            schema["description"] = description

        if content_url:
            schema["contentUrl"] = content_url

        if embed_url:
            schema["embedUrl"] = embed_url

        if duration:
            schema["duration"] = duration

        if upload_date:
            schema["uploadDate"] = self._format_date(upload_date)

        if thumbnail_url:
            schema["thumbnailUrl"] = thumbnail_url
            schema["thumbnail"] = self._build_image_object(thumbnail_url)

        if width:
            schema["width"] = width

        if height:
            schema["height"] = height

        if author:
            schema["author"] = self._build_person_schema(author)

        if publisher:
            schema["publisher"] = self._build_organization_schema(**publisher)

        return schema

    # =========================================================================
    # Review Schema
    # =========================================================================

    def generate_review_schema(
        self,
        name: str,
        review_body: str,
        author: Optional[str] = None,
        date_published: Optional[str] = None,
        review_rating: Optional[Dict[str, Any]] = None,
        item_reviewed: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        生成评价 Schema

        Args:
            name: 评价标题（必填）
            review_body: 评价内容（必填）
            author: 评价者
            date_published: 评价日期
            review_rating: 评分 {"rating_value": 5, "best_rating": 5}
            item_reviewed: 被评价对象

        Returns:
            Review Schema 对象
        """
        schema: Dict[str, Any] = {
            "@context": self.schema_context,
            "@type": "Review",
            "name": name,
            "reviewBody": review_body,
        }

        if author:
            schema["author"] = self._build_person_schema(author)

        if date_published:
            schema["datePublished"] = self._format_date(date_published)

        if review_rating:
            schema["reviewRating"] = {
                "@type": "Rating",
                **review_rating,
            }

        if item_reviewed:
            schema["itemReviewed"] = {
                "@type": "Thing",
                "name": item_reviewed,
            }

        return schema

    # =========================================================================
    # 工具方法
    # =========================================================================

    def to_jsonld_string(
        self,
        schema: Dict[str, Any],
        indent: int = 2,
        minify: bool = False,
    ) -> str:
        """
        将 Schema 转换为 JSON-LD 字符串

        Args:
            schema: Schema 对象
            indent: 缩进空格数（默认 2）
            minify: 是否压缩输出

        Returns:
            JSON-LD 格式字符串
        """
        if minify:
            return json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
        return json.dumps(schema, ensure_ascii=False, indent=indent)

    def to_script_tag(
        self,
        schema: Dict[str, Any],
        indent: int = 2,
        minify: bool = False,
    ) -> str:
        """
        将 Schema 转换为 HTML script 标签

        Args:
            schema: Schema 对象
            indent: 缩进空格数
            minify: 是否压缩

        Returns:
            HTML script 标签字符串
        """
        jsonld = self.to_jsonld_string(schema, indent=indent, minify=minify)
        return f'<script type="application/ld+json">{jsonld}</script>'

    def embed_in_html(
        self,
        html_content: str,
        schemas: List[Dict[str, Any]],
        position: str = "head_end",
        indent: int = 2,
        minify: bool = False,
    ) -> str:
        """
        将 Schema 嵌入 HTML 内容

        Args:
            html_content: HTML 内容（必填）
            schemas: Schema 对象列表（必填）
            position: 嵌入位置
                - "head_end": </head> 之前（推荐）
                - "body_start": <body> 之后
                - "body_end": </body> 之前
            indent: JSON 缩进
            minify: 是否压缩

        Returns:
            包含 Schema 的 HTML 内容

        Example:
            >>> html = generator.embed_in_html(
            ...     html_content="<html><head></head><body>内容</body></html>",
            ...     schemas=[article_schema, faq_schema]
            ... )
        """
        if not schemas:
            return html_content

        # 生成所有 script 标签
        script_tags = []
        for schema in schemas:
            script_tags.append(self.to_script_tag(schema, indent=indent, minify=minify))

        combined_scripts = "\n".join(script_tags)

        # 根据位置插入
        if position == "head_end":
            # 默认插入到 </head> 之前
            head_end = "</head>"
            if head_end.lower() in html_content.lower():
                pattern = re.compile(r"</head>", re.IGNORECASE)
                return pattern.sub(f"{combined_scripts}\n{head_end}", html_content, count=1)

        elif position == "body_start":
            body_start = "<body>"
            if body_start.lower() in html_content.lower():
                pattern = re.compile(r"<body>", re.IGNORECASE)
                return pattern.sub(f"{body_start}\n{combined_scripts}", html_content, count=1)

        elif position == "body_end":
            body_end = "</body>"
            if body_end.lower() in html_content.lower():
                pattern = re.compile(r"</body>", re.IGNORECASE)
                return pattern.sub(f"{combined_scripts}\n{body_end}", html_content, count=1)

        # 如果没有找到标签，直接在末尾添加
        return html_content + f"\n{combined_scripts}"

    def validate_schema(
        self,
        schema: Dict[str, Any],
        schema_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        验证 Schema 的基本有效性

        Args:
            schema: Schema 对象
            schema_type: 预期的 Schema 类型

        Returns:
            验证结果 {
                "valid": bool,
                "errors": List[str],
                "warnings": List[str],
            }
        """
        errors: List[str] = []
        warnings: List[str] = []

        # 检查 @context
        if "@context" not in schema:
            errors.append("缺少 @context 字段")
        elif schema["@context"] != self.schema_context:
            warnings.append(f"@context 应为 {self.schema_context}，当前为 {schema['@context']}")

        # 检查 @type
        if "@type" not in schema:
            errors.append("缺少 @type 字段")
        elif schema_type and schema["@type"] != schema_type:
            errors.append(f"@type 应为 {schema_type}，当前为 {schema['@type']}")

        # 根据类型检查必填字段
        schema_type_validator = {
            "Article": self._validate_article_schema,
            "FAQPage": self._validate_faq_schema,
            "HowTo": self._validate_howto_schema,
            "BreadcrumbList": self._validate_breadcrumb_schema,
        }

        validator = schema_type_validator.get(schema.get("@type"))
        if validator:
            type_errors, type_warnings = validator(schema)
            errors.extend(type_errors)
            warnings.extend(type_warnings)

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
        }

    def _validate_article_schema(
        self,
        schema: Dict[str, Any],
    ) -> tuple:
        """验证 Article Schema"""
        errors: List[str] = []
        warnings: List[str] = []

        if "headline" not in schema:
            errors.append("Article Schema 缺少 headline 字段")

        if "author" not in schema:
            warnings.append("Article Schema 建议添加 author 字段")

        if "datePublished" not in schema:
            warnings.append("Article Schema 建议添加 datePublished 字段")

        return errors, warnings

    def _validate_faq_schema(
        self,
        schema: Dict[str, Any],
    ) -> tuple:
        """验证 FAQ Schema"""
        errors: List[str] = []
        warnings: List[str] = []

        if "mainEntity" not in schema:
            errors.append("FAQPage Schema 缺少 mainEntity 字段")
        else:
            if not schema["mainEntity"]:
                errors.append("FAQPage Schema 的 mainEntity 不能为空")
            else:
                for i, entity in enumerate(schema["mainEntity"]):
                    if entity.get("@type") != "Question":
                        errors.append(f"mainEntity[{i}] 的 @type 应为 Question")
                    if "name" not in entity:
                        errors.append(f"mainEntity[{i}] 缺少 name 字段")
                    if "acceptedAnswer" not in entity:
                        errors.append(f"mainEntity[{i}] 缺少 acceptedAnswer 字段")

        return errors, warnings

    def _validate_howto_schema(
        self,
        schema: Dict[str, Any],
    ) -> tuple:
        """验证 HowTo Schema"""
        errors: List[str] = []
        warnings: List[str] = []

        if "name" not in schema:
            errors.append("HowTo Schema 缺少 name 字段")

        if "step" not in schema:
            errors.append("HowTo Schema 缺少 step 字段")
        else:
            if not schema["step"]:
                errors.append("HowTo Schema 的 step 不能为空")

        return errors, warnings

    def _validate_breadcrumb_schema(
        self,
        schema: Dict[str, Any],
    ) -> tuple:
        """验证 Breadcrumb Schema"""
        errors: List[str] = []
        warnings: List[str] = []

        if "itemListElement" not in schema:
            errors.append("BreadcrumbList Schema 缺少 itemListElement 字段")
        else:
            if not schema["itemListElement"]:
                errors.append("BreadcrumbList Schema 的 itemListElement 不能为空")

        return errors, warnings

    # =========================================================================
    # 内部辅助方法
    # =========================================================================

    @staticmethod
    def _build_person_schema(name: str) -> Dict[str, Any]:
        """构建 Person Schema 对象"""
        return {
            "@type": "Person",
            "name": name,
        }

    @staticmethod
    def _build_organization_schema(
        name: str,
        logo: Optional[str] = None,
    ) -> Dict[str, Any]:
        """构建 Organization Schema 对象"""
        org: Dict[str, Any] = {
            "@type": "Organization",
            "name": name,
        }
        if logo:
            org["logo"] = {
                "@type": "ImageObject",
                "url": logo,
            }
        return org

    @staticmethod
    def _build_image_object(image: Union[str, Dict]) -> Union[Dict, str]:
        """构建 ImageObject Schema"""
        if isinstance(image, dict):
            return image
        return {
            "@type": "ImageObject",
            "url": image,
        }

    @staticmethod
    def _format_date(date_str: str) -> str:
        """
        格式化日期为 ISO 8601 格式

        支持的输入格式：
        - YYYY-MM-DD
        - YYYY/MM/DD
        - YYYY年MM月DD日
        - YYYY.MM.DD
        """
        # 如果已经是 ISO 格式，直接返回
        if re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return date_str

        # 尝试其他格式
        patterns = [
            (r"(\d{4})/(\d{1,2})/(\d{1,2})", r"\1-\2-\3"),
            (r"(\d{4})\u5e74(\d{1,2})\u6700(\d{1,2})?", r"\1-\2-\3"),
            (r"(\d{4})\.(\d{1,2})\.(\d{1,2})", r"\1-\2-\3"),
        ]

        for pattern, replacement in patterns:
            date_str = re.sub(pattern, replacement, date_str)

        return date_str

    @staticmethod
    def parse_iso_duration(duration_str: str) -> Dict[str, int]:
        """
        解析 ISO 8601 时长格式

        例如 "PT1H30M" -> {"hours": 1, "minutes": 30}
        """
        pattern = r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?"
        match = re.match(pattern, duration_str, re.IGNORECASE)

        if not match:
            return {}

        return {
            key: int(value)
            for key, value in zip(["hours", "minutes", "seconds"], match.groups())
            if value
        }


# ============================================================================
# 模块级便捷函数
# ============================================================================

_schema_generator: Optional[SchemaGenerator] = None


def get_schema_generator() -> SchemaGenerator:
    """获取 Schema 生成器单例"""
    global _schema_generator
    if _schema_generator is None:
        _schema_generator = SchemaGenerator()
    return _schema_generator


def generate_article_schema(**kwargs) -> Dict[str, Any]:
    """便捷函数：生成文章 Schema"""
    return get_schema_generator().generate_article_schema(**kwargs)


def generate_faq_schema(**kwargs) -> Dict[str, Any]:
    """便捷函数：生成 FAQ Schema"""
    return get_schema_generator().generate_faq_schema(**kwargs)


def generate_howto_schema(**kwargs) -> Dict[str, Any]:
    """便捷函数：生成 HowTo Schema"""
    return get_schema_generator().generate_howto_schema(**kwargs)


def embed_schema_in_html(**kwargs) -> str:
    """便捷函数：将 Schema 嵌入 HTML"""
    return get_schema_generator().embed_in_html(**kwargs)
