"""
多媒体适配分析器

评估内容的多媒体元素对 AI 搜索引擎的友好程度。

功能：
- 分析 HTML 内容中的图片 Alt 文本
- 评估视频结构化数据
- 生成视频时间戳建议
- 提供多媒体优化建议

Reference:
- Google Multipart Content Guidelines
- AI Vision Model Alt Text Best Practices
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

__all__ = ["MultimediaAdapter"]


class MultimediaAdapter:
    """
    多媒体适AI配分析器

    用于评估内容的多媒体元素对 AI 搜索引擎的友好程度。

    用法示例：
    ```python
    adapter = MultimediaAdapter()
    result = adapter.analyze_html_multimedia("<html>...</html>")
    ```

    功能：
    - 图片 Alt 文本分析
    - 视频结构化数据评估
    - 视频时间戳建议
    - 多媒体优化建议
    """

    # Alt 文本质量评分标准
    ALT_QUALITY_CRITERIA = {
        "length": {
            "min": 10,      # 最少10个字符
            "ideal": 50,    # 理想125个字符（~20字）
            "max": 125,     # 最多125个字符
        },
        "descriptive": [
            "显示", "包含", "描述", "展示", "呈现",
        ],
        "good_patterns": [
            r".{10,}在.+(做|是|进行|发生).+",
            r".{10,}[的之].+[方法|过程|结果|内容]",
        ],
    }

    # 常见多媒体元素类型
    MEDIA_TYPES = [
        "img", "video", "audio", "iframe", "embed", "object", "canvas"
    ]

    def __init__(self):
        """初始化多媒体适配分析器"""
        self.alt_criteria = self.ALT_QUALITY_CRITERIA

    def analyze_html_multimedia(
        self,
        html_content: str
    ) -> Dict[str, Any]:
        """
        分析 HTML 内容中的多媒体元素

        Args:
            html_content: HTML 内容

        Returns:
            {
                "image_score": int,
                "video_score": int,
                "structure_score": int,
                "overall_score": int,
                "issues": [{
                    "type": str,
                    "element": str,
                    "issue": str,
                    "suggestion": str,
                }],
                "multimedia_elements": [{
                    "type": str,
                    "src": Optional[str],
                    "alt": Optional[str],
                    "title": Optional[str],
                    "position": int,
                    "ai_friendliness": str,  # excellent/good/poor/missing
                }],
                "recommendations": List[Dict],
            }
        """
        if not html_content or not html_content.strip():
            return self._empty_result()

        # 提取所有多媒体元素
        elements = self._extract_media_elements(html_content)

        # 分析图片
        image_analysis = self._analyze_images(elements)

        # 分析视频
        video_analysis = self._analyze_videos(elements)

        # 分析结构
        structure_analysis = self._analyze_structure(elements, html_content)

        # 计算综合得分
        overall_score = self._calculate_overall_score(
            image_analysis, video_analysis, structure_analysis
        )

        # 生成建议
        recommendations = self._generate_recommendations(
            image_analysis, video_analysis, structure_analysis
        )

        return {
            "image_score": image_analysis["score"],
            "video_score": video_analysis["score"],
            "structure_score": structure_analysis["score"],
            "overall_score": overall_score,
            "issues": self._collect_issues(
                image_analysis, video_analysis, structure_analysis
            ),
            "multimedia_elements": elements,
            "recommendations": recommendations,
            "summary": self._generate_summary(
                overall_score, image_analysis, video_analysis
            ),
        }

    def analyze_image_alt_text(
        self,
        html_content: str
    ) -> Dict[str, Any]:
        """
        分析图片替代文本的 AI 友好度

        Args:
            html_content: HTML 内容

        Returns:
            {
                "total_images": int,
                "images_with_alt": int,
                "images_without_alt": int,
                "alt_quality_scores": [{
                    "src": str,
                    "alt": str,
                    "quality_score": int,
                    "issues": List[str],
                }],
                "overall_quality": str,
                "suggestions": List[Dict],
            }
        """
        # 提取图片
        img_pattern = r'<img[^>]+>'
        images = re.findall(img_pattern, html_content, re.IGNORECASE)

        results = []
        images_with_alt = 0
        images_without_alt = 0

        for img in images:
            src = self._extract_attribute(img, "src") or "unknown"
            alt = self._extract_attribute(img, "alt") or ""

            if alt:
                images_with_alt += 1
                quality_result = self._evaluate_alt_quality(alt)
                results.append({
                    "src": src,
                    "alt": alt,
                    "length": len(alt),
                    **quality_result,
                })
            else:
                images_without_alt += 1
                results.append({
                    "src": src,
                    "alt": "",
                    "length": 0,
                    "quality_score": 0,
                    "issues": ["缺少 Alt 文本"],
                    "ai_friendliness": "missing",
                })

        # 评估整体质量
        if images_without_alt > 0:
            overall_quality = "poor"
        elif images_with_alt > 0 and all(r.get("quality_score", 0) >= 50 for r in results):
            overall_quality = "excellent"
        elif images_with_alt > 0 and any(r.get("quality_score", 0) >= 30 for r in results):
            overall_quality = "good"
        else:
            overall_quality = "poor"

        # 生成建议
        suggestions = self._generate_alt_suggestions(results, images_without_alt)

        return {
            "total_images": len(images),
            "images_with_alt": images_with_alt,
            "images_without_alt": images_without_alt,
            "alt_coverage": round(images_with_alt / max(len(images), 1), 2),
            "alt_quality_scores": results,
            "overall_quality": overall_quality,
            "suggestions": suggestions,
        }

    def analyze_video_structure(
        self,
        html_content: Optional[str] = None,
        video_schema: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        分析视频结构化数据

        Args:
            html_content: HTML 内容
            video_schema: 视频 Schema 对象

        Returns:
            {
                "has_video": bool,
                "schema_score": int,
                "missing_fields": List[str],
                "suggestions": List[Dict],
            }
        """
        has_video = False
        schema_score = 100
        missing_fields = []
        suggestions = []

        # 检查 HTML 中的视频
        if html_content:
            video_patterns = [
                r'<video[^>]*>',
                r'<iframe[^>]*youtube',
                r'<iframe[^>]*bilibili',
                r'<iframe[^>]*youku',
            ]
            for pattern in video_patterns:
                if re.search(pattern, html_content, re.IGNORECASE):
                    has_video = True
                    break

        # 检查 Schema
        if video_schema:
            required_fields = ["name", "description"]
            recommended_fields = ["duration", "thumbnailUrl", "uploadDate"]

            for field in required_fields:
                if field not in video_schema or not video_schema[field]:
                    missing_fields.append(field)
                    schema_score -= 30

            for field in recommended_fields:
                if field not in video_schema or not video_schema[field]:
                    schema_score -= 10

        elif has_video:
            # 有视频但没有 Schema
            missing_fields.extend(["VideoObject Schema"])
            schema_score = 30
            suggestions.append({
                "type": "schema",
                "priority": "high",
                "title": "添加视频 Schema",
                "action": "为视频添加 VideoObject Schema 标记",
                "impact": "帮助 AI 更好地理解视频内容",
            })

        return {
            "has_video": has_video,
            "schema_score": max(0, schema_score),
            "missing_fields": missing_fields,
            "suggestions": suggestions,
        }

    def suggest_video_timestamps(
        self,
        script: str,
        max_timestamps: int = 10
    ) -> List[Dict[str, Any]]:
        """
        建议视频时间戳

        基于视频脚本生成建议的时间戳标记，帮助 AI 和用户快速定位内容。

        Args:
            script: 视频脚本/字幕
            max_timestamps: 最大建议数量

        Returns:
            [{
                "timestamp": str,
                "topic": str,
                "keywords": List[str],
                "confidence": float,
            }]
        """
        if not script:
            return []

        timestamps = []

        # 识别章节标记
        chapter_patterns = [
            r"第[一二三四五六七八九十\d]+[章节部集]",
            r"(?:^|\n)(.{0,20})(?:：|:)(.{0,40})",
            r"(?:现在开始|首先|接下来|然后|最后)",
            r"(?:第一|第二|第三|首先|其次|最后)",
        ]

        # 识别时间码
        time_pattern = r"(\d{1,2}):(\d{2})(?::(\d{2}))?"
        time_matches = list(re.finditer(time_pattern, script))

        if time_matches:
            # 使用已有时间码
            for match in time_matches[:max_timestamps]:
                hour = int(match.group(1))
                minute = int(match.group(2))
                second = int(match.group(3)) if match.group(3) else 0

                # 格式化时间戳
                if hour > 0:
                    timestamp = f"{hour:02d}:{minute:02d}:{second:02d}"
                else:
                    timestamp = f"{minute:02d}:{second:02d}"

                # 提取周围主题
                start = max(0, match.start() - 20)
                end = min(len(script), match.end() + 40)
                context = script[start:end]

                # 提取关键词
                keywords = self._extract_topic_keywords(context)

                timestamps.append({
                    "timestamp": timestamp,
                    "topic": context.strip()[:50],
                    "keywords": keywords,
                    "confidence": 0.9,
                })
        else:
            # 智能生成时间戳
            timestamps = self._generate_smart_timestamps(script, max_timestamps)

        return timestamps

    def _extract_media_elements(
        self,
        html_content: str
    ) -> List[Dict[str, Any]]:
        """提取所有多媒体元素"""
        elements = []

        # 图片
        img_pattern = r'<img[^>]+>'
        for match in re.finditer(img_pattern, html_content, re.IGNORECASE):
            img = match.group(0)
            elements.append({
                "type": "image",
                "raw": img,
                "src": self._extract_attribute(img, "src"),
                "alt": self._extract_attribute(img, "alt"),
                "title": self._extract_attribute(img, "title"),
                "width": self._extract_attribute(img, "width"),
                "height": self._extract_attribute(img, "height"),
                "position": match.start(),
            })

        # 视频
        video_pattern = r'<video[^>]*>.*?</video>'
        for match in re.finditer(video_pattern, html_content, re.IGNORECASE | re.DOTALL):
            video = match.group(0)
            elements.append({
                "type": "video",
                "raw": video,
                "src": self._extract_attribute(video, "src"),
                "poster": self._extract_attribute(video, "poster"),
                "position": match.start(),
            })

        # Iframe（嵌入视频）
        iframe_pattern = r'<iframe[^>]+>'
        for match in re.finditer(iframe_pattern, html_content, re.IGNORECASE):
            iframe = match.group(0)
            if any(platform in iframe.lower() for platform in ["youtube", "bilibili", "youku", "vimeo"]):
                elements.append({
                    "type": "iframe_video",
                    "raw": iframe,
                    "src": self._extract_attribute(iframe, "src"),
                    "title": self._extract_attribute(iframe, "title"),
                    "position": match.start(),
                })

        return elements

    def _analyze_images(
        self,
        elements: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """分析图片"""
        images = [e for e in elements if e["type"] == "image"]

        if not images:
            return {
                "score": 0,
                "total": 0,
                "with_alt": 0,
                "without_alt": 0,
                "good_alt": 0,
            }

        with_alt = 0
        without_alt = 0
        good_alt = 0

        for img in images:
            alt = img.get("alt", "")
            if alt:
                with_alt += 1
                quality = self._evaluate_alt_quality(alt)
                if quality.get("ai_friendliness") == "excellent":
                    good_alt += 1
            else:
                without_alt += 1

        # 计算得分
        coverage_score = (with_alt / len(images)) * 50 if images else 0
        quality_score = (good_alt / max(with_alt, 1)) * 50

        return {
            "score": int(coverage_score + quality_score),
            "total": len(images),
            "with_alt": with_alt,
            "without_alt": without_alt,
            "good_alt": good_alt,
        }

    def _analyze_videos(
        self,
        elements: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """分析视频"""
        videos = [e for e in elements if e["type"] in ["video", "iframe_video"]]

        if not videos:
            return {"score": 0, "total": 0, "with_poster": 0}

        # 简化评分：有无视频 + 封面图
        with_poster = sum(1 for v in videos if v.get("poster"))

        base_score = 30 if len(videos) > 0 else 0
        poster_bonus = (with_poster / len(videos)) * 70

        return {
            "score": int(base_score + poster_bonus),
            "total": len(videos),
            "with_poster": with_poster,
        }

    def _analyze_structure(
        self,
        elements: List[Dict[str, Any]],
        html_content: str
    ) -> Dict[str, Any]:
        """分析多媒体结构"""
        score = 50

        # 图片数量
        image_count = sum(1 for e in elements if e["type"] == "image")

        # 推荐数量检查
        word_count = len(html_content)
        recommended_images = max(1, word_count // 1000)  # 每1000字推荐1张图

        if image_count == 0:
            score -= 30
        elif image_count < recommended_images:
            score -= 10
        elif image_count > recommended_images * 3:
            score -= 20  # 图片过多

        # 视频数量
        video_count = sum(1 for e in elements if e["type"] in ["video", "iframe_video"])
        if video_count > 0:
            score += 20  # 有视频加分

        return {
            "score": max(0, min(100, score)),
            "image_count": image_count,
            "video_count": video_count,
            "recommended_images": recommended_images,
        }

    def _evaluate_alt_quality(self, alt: str) -> Dict[str, Any]:
        """评估 Alt 文本质量"""
        issues = []
        ai_friendliness = "poor"

        length = len(alt)

        # 长度检查
        if length == 0:
            issues.append("Alt 文本为空")
        elif length < 10:
            issues.append(f"Alt 文本过短（{length}字符），建议至少10个字符")
        elif length > 125:
            issues.append("Alt 文本过长，建议控制在125字符以内")

        # 内容质量检查
        descriptive_words = self.alt_criteria["descriptive"]
        if not any(word in alt for word in descriptive_words):
            issues.append("建议增加描述性词语")

        # 评分
        if length == 0:
            quality_score = 0
        elif length < 10:
            quality_score = 20
        elif length < 30:
            quality_score = 50
        elif length <= 125:
            quality_score = 80 if len(issues) == 0 else 60
        else:
            quality_score = 50

        # AI 友好度
        if length >= 30 and len(issues) <= 1:
            ai_friendliness = "excellent"
        elif length >= 10 and len(issues) <= 2:
            ai_friendliness = "good"

        return {
            "quality_score": quality_score,
            "issues": issues,
            "ai_friendliness": ai_friendliness,
        }

    def _generate_recommendations(
        self,
        image_analysis: Dict,
        video_analysis: Dict,
        structure_analysis: Dict
    ) -> List[Dict[str, Any]]:
        """生成优化建议"""
        recommendations = []

        # 图片建议
        if image_analysis["without_alt"] > 0:
            recommendations.append({
                "type": "image_alt",
                "priority": "high",
                "title": f"为 {image_analysis['without_alt']} 张图片添加 Alt 文本",
                "action": "为所有图片添加描述性的 Alt 文本",
                "example": "alt=\"2024年AI搜索优化趋势图\"",
                "impact": "Alt 文本帮助 AI 理解图片内容，提升引用率",
            })

        if image_analysis.get("good_alt", 0) < image_analysis.get("with_alt", 0) * 0.5:
            recommendations.append({
                "type": "image_alt_quality",
                "priority": "medium",
                "title": "提升 Alt 文本质量",
                "action": "使用更具体的描述，避免模糊词汇",
                "example": "alt=\"展示SEO和GEO关系的流程图\"",
                "impact": "高质量 Alt 文本提升 AI 理解准确度",
            })

        # 视频建议
        if video_analysis["total"] == 0 and structure_analysis["image_count"] > 3:
            recommendations.append({
                "type": "video_recommendation",
                "priority": "low",
                "title": "考虑添加视频内容",
                "action": "对于长篇内容，添加视频版本可提升用户参与度",
                "impact": "视频内容在 AI 搜索中的表现越来越好",
            })

        # 结构建议
        if structure_analysis["image_count"] < structure_analysis.get("recommended_images", 1):
            recommendations.append({
                "type": "content_structure",
                "priority": "medium",
                "title": "增加配图",
                "action": f"建议添加 {structure_analysis.get('recommended_images', 1) - structure_analysis['image_count']} 张相关图片",
                "impact": "适当配图提升内容可读性和 AI 理解",
            })

        return recommendations

    def _generate_alt_suggestions(
        self,
        results: List[Dict],
        missing_count: int
    ) -> List[Dict[str, Any]]:
        """生成 Alt 文本优化建议"""
        suggestions = []

        if missing_count > 0:
            suggestions.append({
                "type": "missing_alt",
                "priority": "high",
                "title": f"补充 {missing_count} 个缺失的 Alt 文本",
                "action": "为所有装饰性和内容性图片添加 Alt 属性",
                "template": {
                    "decorative": "alt=\"\"（空 Alt 表示装饰性图片）",
                    "content": "alt=\"图片描述\"（描述性 Alt 文本）",
                },
            })

        # 低质量 Alt 文本
        low_quality = [r for r in results if r.get("quality_score", 100) < 50]
        if low_quality:
            examples = []
            for r in low_quality[:3]:
                current_alt = r["alt"][:30] + "..." if len(r["alt"]) > 30 else r["alt"]
                examples.append(f"当前: {current_alt}")
            suggestions.append({
                "type": "low_quality_alt",
                "priority": "medium",
                "title": "改进低质量 Alt 文本",
                "action": "使用更具体、描述性的语言",
                "examples": examples,
            })

        return suggestions

    def _generate_smart_timestamps(
        self,
        script: str,
        max_timestamps: int
    ) -> List[Dict[str, Any]]:
        """智能生成时间戳建议"""
        timestamps = []

        # 按段落分割
        paragraphs = [p.strip() for p in re.split(r'\n+', script) if p.strip()]

        if len(paragraphs) <= max_timestamps:
            # 段落数较少，每个段落一个时间戳
            segment_duration = 60  # 每段1分钟
            for i, para in enumerate(paragraphs):
                minutes = (i * segment_duration) // 60
                seconds = (i * segment_duration) % 60
                timestamp = f"{minutes:02d}:{seconds:02d}"

                keywords = self._extract_topic_keywords(para[:100])

                timestamps.append({
                    "timestamp": timestamp,
                    "topic": para[:50],
                    "keywords": keywords,
                    "confidence": 0.7,
                })
        else:
            # 段落数较多，均匀采样
            step = len(paragraphs) // max_timestamps
            for i in range(0, len(paragraphs), step)[:max_timestamps]:
                para = paragraphs[i]
                minutes = (i * 60) // max(1, len(paragraphs))
                seconds = 0
                timestamp = f"{minutes:02d}:{seconds:02d}"

                keywords = self._extract_topic_keywords(para[:100])

                timestamps.append({
                    "timestamp": timestamp,
                    "topic": para[:50],
                    "keywords": keywords,
                    "confidence": 0.5,
                })

        return timestamps

    def _extract_topic_keywords(self, text: str) -> List[str]:
        """提取主题关键词"""
        # 简单的关键词提取
        keywords = []

        # 提取括号内容
        brackets = re.findall(r'[（(]([^）)]+)[)）]', text)
        keywords.extend(brackets[:2])

        # 提取引号内容
        quotes = re.findall(r'["""]([^"""]+)["""]', text)
        keywords.extend(quotes[:2])

        # 提取常见主题词
        topic_patterns = [
            r'(?:是|指|为)[^，。]{5,20}',
            r'(?:如何|怎么|怎样)[^，。]{5,20}',
            r'(?:为什么|为何)[^，。]{5,20}',
        ]

        for pattern in topic_patterns:
            matches = re.findall(pattern, text)
            keywords.extend([m[:10] for m in matches[:2]])

        return list(set(keywords))[:5]

    def _extract_attribute(self, html: str, attr: str) -> Optional[str]:
        """提取 HTML 属性"""
        pattern = rf'{attr}=["""]([^""""]+)["""]'
        match = re.search(pattern, html, re.IGNORECASE)
        return match.group(1) if match else None

    def _calculate_overall_score(
        self,
        image_analysis: Dict,
        video_analysis: Dict,
        structure_analysis: Dict
    ) -> int:
        """计算综合得分"""
        image_score = image_analysis.get("score", 0)
        video_score = video_analysis.get("score", 0)
        structure_score = structure_analysis.get("score", 50)

        # 加权计算
        weights = {"image": 0.4, "video": 0.3, "structure": 0.3}

        return int(
            image_score * weights["image"] +
            video_score * weights["video"] +
            structure_score * weights["structure"]
        )

    def _collect_issues(
        self,
        image_analysis: Dict,
        video_analysis: Dict,
        structure_analysis: Dict
    ) -> List[Dict[str, Any]]:
        """收集所有问题"""
        issues = []

        # 图片问题
        if image_analysis.get("without_alt", 0) > 0:
            issues.append({
                "type": "image_alt_missing",
                "severity": "high",
                "message": f"{image_analysis['without_alt']} 张图片缺少 Alt 文本",
                "suggestion": "为所有图片添加描述性 Alt 文本",
            })

        # 视频问题
        if video_analysis["total"] == 0 and image_analysis["total"] == 0:
            issues.append({
                "type": "no_media",
                "severity": "medium",
                "message": "内容中没有任何多媒体元素",
                "suggestion": "考虑添加图片或视频增强内容表现力",
            })

        return issues

    def _generate_summary(
        self,
        overall_score: int,
        image_analysis: Dict,
        video_analysis: Dict
    ) -> str:
        """生成总结"""
        if overall_score >= 80:
            summary = "多媒体适配性优秀，内容包含丰富的多媒体元素。"
        elif overall_score >= 60:
            summary = "多媒体适配性良好，有优化空间。"
        elif overall_score >= 40:
            summary = "多媒体适配性一般，建议增加多媒体内容。"
        else:
            summary = "多媒体适配性较差，需要大幅增加多媒体元素。"

        if image_analysis.get("without_alt", 0) > 0:
            summary += f" {image_analysis['without_alt']} 张图片需要添加 Alt 文本。"

        return summary

    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            "image_score": 0,
            "video_score": 0,
            "structure_score": 0,
            "overall_score": 0,
            "issues": [],
            "multimedia_elements": [],
            "recommendations": [],
            "summary": "内容为空，无法分析多媒体适配性",
        }


# ============================================================================
# 模块级便捷函数
# ============================================================================

_adapter: Optional[MultimediaAdapter] = None


def get_multimedia_adapter() -> MultimediaAdapter:
    """获取多媒体适配分析器单例"""
    global _adapter
    if _adapter is None:
        _adapter = MultimediaAdapter()
    return _adapter


def analyze_multimedia(html_content: str) -> Dict[str, Any]:
    """便捷函数：分析 HTML 多媒体适配性"""
    return get_multimedia_adapter().analyze_html_multimedia(html_content)
