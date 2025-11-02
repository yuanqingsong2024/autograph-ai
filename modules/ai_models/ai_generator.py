#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI内容生成模块

提供基于OpenAI API的智能内容生成功能，包括：
- 文章标题生成
- 文章内容生成
- 内容优化和润色
- 多种写作风格支持
- 内容长度控制

支持多种内容类型：
- 新闻报道
- 科技分析
- 观点评论
- 教程指南
- 营销文案
"""

import openai
import os
import json
import time
import random
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import re
from dataclasses import dataclass
import hashlib
try:
    from ..core.database import cache_content, get_cached_content, REDIS_AVAILABLE
except ImportError:
    # 如果相对导入失败，尝试绝对导入或使用默认值
    try:
        from modules.core.database import cache_content, get_cached_content, REDIS_AVAILABLE
    except ImportError:
        # 如果都失败，定义默认函数
        def cache_content(*args, **kwargs):
            pass
        def get_cached_content(*args, **kwargs):
            return None
        REDIS_AVAILABLE = False

@dataclass
class GenerationConfig:
    """内容生成配置"""
    content_type: str = "文章"  # 文章、标题、摘要、评论
    writing_style: str = "专业"  # 专业、通俗、幽默、正式、创意
    target_length: int = 800  # 目标字数
    target_audience: str = "大众"  # 大众、专业人士、学生、企业
    tone: str = "中性"  # 中性、积极、批判、客观
    include_keywords: List[str] = None  # 必须包含的关键词
    language: str = "中文"  # 语言
    temperature: float = 0.7  # 创意度 (0-1)
    max_tokens: int = 2000  # 最大token数

class AIContentGenerator:
    """AI内容生成器"""
    
    def __init__(self, api_key: str = None, base_url: str = None, model_name: str = None):
        """
        初始化AI内容生成器
        
        Args:
            api_key: AI API密钥
            base_url: API基础URL（可选，用于使用其他兼容的API服务）
            model_name: 模型名称（用于选择具体模型）
        """
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name or 'gpt-3.5-turbo'
        
        # 🎯 关键修复：支持多种AI提供商
        # 根据模型名称或base_url判断AI提供商
        self.provider = self._detect_provider()
        
        # 如果没有提供API密钥，尝试从环境变量获取
        if not self.api_key:
            self.api_key = self._get_api_key_from_env()
        
        if not self.api_key:
            print(f"⚠️ 未设置{self.provider} API密钥，将使用模拟生成模式")
            self.mock_mode = True
            self.client = None
        else:
            print(f"✅ 使用{self.provider}模型: {self.model_name}")
            self.mock_mode = False
            # 配置API客户端
            self._configure_api_client()
    
    def _detect_provider(self) -> str:
        """检测AI提供商"""
        if self.base_url:
            if 'deepseek' in self.base_url.lower():
                return 'DeepSeek'
            elif 'anthropic' in self.base_url.lower() or 'claude' in self.base_url.lower():
                return 'Claude'
            elif 'openai' in self.base_url.lower():
                return 'OpenAI'
        
        if self.model_name:
            if 'deepseek' in self.model_name.lower():
                return 'DeepSeek'
            elif 'claude' in self.model_name.lower():
                return 'Claude'
            elif 'gpt' in self.model_name.lower():
                return 'OpenAI'
        
        return 'OpenAI'  # 默认
    
    def _get_api_key_from_env(self) -> str:
        """从环境变量获取API密钥"""
        if self.provider == 'DeepSeek':
            return os.getenv('DEEPSEEK_API_KEY')
        elif self.provider == 'Claude':
            return os.getenv('CLAUDE_API_KEY')
        else:
            return os.getenv('OPENAI_API_KEY')
    
    def _configure_api_client(self):
        """配置API客户端"""
        if self.provider in ['OpenAI', 'DeepSeek']:
            # 🎯 关键修复：使用新版OpenAI客户端
            from openai import OpenAI
            
            # 创建OpenAI客户端实例
            if self.base_url:
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
            else:
                self.client = OpenAI(api_key=self.api_key)
                
        elif self.provider == 'Claude':
            # Claude使用不同的客户端，这里暂时使用OpenAI兼容模式
            from openai import OpenAI
            
            if self.base_url:
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
            else:
                self.client = OpenAI(api_key=self.api_key)
        
        # 预定义的写作风格模板
        self.style_templates = {
            "专业": {
                "prefix": "请以专业、严谨的语调",
                "characteristics": "使用准确的术语，逻辑清晰，论证充分"
            },
            "通俗": {
                "prefix": "请以通俗易懂的方式",
                "characteristics": "避免专业术语，多用比喻和例子"
            },
            "幽默": {
                "prefix": "请以轻松幽默的语调",
                "characteristics": "适当使用幽默元素，但保持内容的准确性"
            },
            "正式": {
                "prefix": "请以正式、官方的语调",
                "characteristics": "用词正式，结构严谨，避免口语化表达"
            },
            "创意": {
                "prefix": "请以创新、有趣的角度",
                "characteristics": "思路新颖，表达方式独特，富有想象力"
            }
        }
        
        # 内容类型模板
        self.content_templates = {
            "新闻报道": "客观报道事实，包含时间、地点、人物、事件要素",
            "科技分析": "深入分析技术原理、发展趋势和应用前景",
            "观点评论": "表达明确观点，提供有力论证和分析",
            "教程指南": "提供详细步骤和实用建议",
            "营销文案": "突出产品优势，激发用户兴趣和购买欲望",
            "学术论文": "严谨的学术写作，包含文献引用和数据支撑"
        }
    
    def generate_title(self, source_content: str, config: GenerationConfig = None) -> str:
        """生成文章标题"""
        if config is None:
            config = GenerationConfig()
        
        print("🎯 开始生成文章标题...")
        
        if self.mock_mode:
            return self._generate_mock_title(source_content, config)
        
        try:
            # 构建标题生成提示
            prompt = self._build_title_prompt(source_content, config)
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你是一个专业的内容创作助手，擅长创作吸引人的标题。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=100,
                temperature=config.temperature,
                n=1
            )
            
            title = response.choices[0].message.content.strip()
            
            # 清理标题格式
            title = self._clean_title(title)
            
            print(f"✅ 标题生成完成: {title}")
            return title
            
        except Exception as e:
            print(f"❌ 标题生成失败: {e}")
            return self._generate_mock_title(source_content, config)
    
    def generate_content(self, source_data: List[Dict], config: GenerationConfig = None) -> Dict:
        """生成文章内容"""
        if config is None:
            config = GenerationConfig()
        
        print(f"📝 开始生成{config.content_type}内容...")
        
        # 生成缓存键
        cache_key = self._generate_cache_key(source_data, config)
        
        # 尝试从缓存获取
        if REDIS_AVAILABLE:
            cached_result = get_cached_content(cache_key)
            if cached_result:
                print("📋 从缓存获取内容")
                cached_result['from_cache'] = True
                return cached_result
        
        if self.mock_mode:
            result = self._generate_mock_content(source_data, config)
        else:
            try:
                # 构建内容生成提示
                prompt = self._build_content_prompt(source_data, config)
                
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": self._get_system_prompt(config)},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=config.max_tokens,
                    temperature=config.temperature,
                    n=1
                )
                
                content = response.choices[0].message.content.strip()
                
                # 生成标题
                title = self.generate_title(content, config)
                
                # 构建结果
                result = {
                    'title': title,
                    'content': content,
                    'word_count': len(content),
                    'config': config.__dict__,
                    'generated_at': datetime.now().isoformat(),
                    'source_count': len(source_data),
                    'model': self.model_name,
                    'from_cache': False
                }
                
                print(f"✅ 内容生成完成，字数: {len(content)}")
                
            except Exception as e:
                print(f"❌ 内容生成失败: {e}")
                result = self._generate_mock_content(source_data, config)
        
        # 缓存结果（1小时过期）
        if REDIS_AVAILABLE and result.get('title'):
            cache_content(cache_key, result, 3600)
        
        return result
    
    def optimize_content(self, content: str, optimization_type: str = "润色") -> str:
        """优化内容"""
        print(f"🔧 开始{optimization_type}内容...")
        
        if self.mock_mode:
            return self._mock_optimize_content(content, optimization_type)
        
        try:
            optimization_prompts = {
                "润色": "请对以下内容进行润色，使其更加流畅、生动，但保持原意不变：",
                "简化": "请简化以下内容，使其更加简洁明了，去除冗余信息：",
                "扩展": "请扩展以下内容，增加更多细节和例子，使其更加丰富：",
                "专业化": "请将以下内容改写得更加专业和正式：",
                "通俗化": "请将以下内容改写得更加通俗易懂："
            }
            
            prompt = optimization_prompts.get(optimization_type, optimization_prompts["润色"])
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你是一个专业的内容编辑，擅长优化和改进文本内容。"},
                    {"role": "user", "content": f"{prompt}\n\n{content}"}
                ],
                max_tokens=2000,
                temperature=0.3
            )
            
            optimized_content = response.choices[0].message.content.strip()
            
            print(f"✅ 内容{optimization_type}完成")
            return optimized_content
            
        except Exception as e:
            print(f"❌ 内容{optimization_type}失败: {e}")
            return self._mock_optimize_content(content, optimization_type)
    
    def generate_summary(self, content: str, max_length: int = 200) -> str:
        """生成内容摘要"""
        print("📋 开始生成内容摘要...")
        
        if self.mock_mode:
            return self._generate_mock_summary(content, max_length)
        
        try:
            prompt = f"请为以下内容生成一个{max_length}字以内的摘要，突出主要观点：\n\n{content}"
            
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你是一个专业的内容摘要专家。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300,
                temperature=0.3
            )
            
            summary = response.choices[0].message.content.strip()
            
            print(f"✅ 摘要生成完成，长度: {len(summary)}")
            return summary
            
        except Exception as e:
            print(f"❌ 摘要生成失败: {e}")
            return self._generate_mock_summary(content, max_length)
    
    def _build_title_prompt(self, content: str, config: GenerationConfig) -> str:
        """构建标题生成提示"""
        style_info = self.style_templates.get(config.writing_style, self.style_templates["专业"])
        
        prompt = f"""{style_info['prefix']}，为以下内容生成一个吸引人的标题：

内容摘要：{content[:500]}...

要求：
1. 标题长度控制在15-30字
2. 突出核心观点
3. 吸引目标读者：{config.target_audience}
4. 语调：{config.tone}
"""
        
        if config.include_keywords:
            prompt += f"\n5. 尽量包含关键词：{', '.join(config.include_keywords)}"
        
        return prompt
    
    def _build_content_prompt(self, source_data: List[Dict], config: GenerationConfig) -> str:
        """构建内容生成提示"""
        # 整理源数据
        source_summary = self._summarize_source_data(source_data)
        
        style_info = self.style_templates.get(config.writing_style, self.style_templates["专业"])
        content_template = self.content_templates.get(config.content_type, "综合性文章")
        
        prompt = f"""{style_info['prefix']}，基于以下信息创作一篇{config.content_type}：

信息来源：
{source_summary}

创作要求：
1. 内容类型：{config.content_type} - {content_template}
2. 目标字数：{config.target_length}字左右
3. 目标读者：{config.target_audience}
4. 写作风格：{config.writing_style} - {style_info['characteristics']}
5. 语调：{config.tone}
6. 语言：{config.language}
"""
        
        if config.include_keywords:
            prompt += f"\n7. 必须包含关键词：{', '.join(config.include_keywords)}"
        
        prompt += "\n\n请确保内容原创、准确、有价值，避免抄袭和虚假信息。"
        
        return prompt
    
    def _summarize_source_data(self, source_data: List[Dict]) -> str:
        """整理源数据摘要"""
        summary_parts = []
        
        for i, item in enumerate(source_data[:5], 1):  # 最多使用5个源
            title = item.get('title', '无标题')
            content = item.get('content', '')[:200]  # 限制长度
            platform = item.get('platform', '未知平台')
            
            summary_parts.append(f"{i}. 【{platform}】{title}\n   {content}...")
        
        return "\n\n".join(summary_parts)
    
    def _get_system_prompt(self, config: GenerationConfig) -> str:
        """获取系统提示"""
        return f"""你是一个专业的{config.language}内容创作专家，擅长创作各种类型的高质量内容。

你的特点：
- 内容原创且有价值
- 逻辑清晰，结构合理
- 语言流畅，表达准确
- 能够适应不同的写作风格和目标读者
- 严格遵循事实，避免虚假信息

请根据用户要求创作内容。"""
    
    def _clean_title(self, title: str) -> str:
        """清理标题格式"""
        # 移除引号
        title = re.sub(r'^[""'']|[""'']$', '', title)
        # 移除序号
        title = re.sub(r'^\d+[.、]\s*', '', title)
        # 移除多余空白
        title = re.sub(r'\s+', ' ', title).strip()
        
        return title
    
    # 模拟生成方法（当没有API密钥时使用）
    def _generate_mock_title(self, content: str, config: GenerationConfig) -> str:
        """生成模拟标题"""
        mock_titles = [
            "人工智能技术发展的新趋势与挑战",
            "深度解析：机器学习在现代社会的应用",
            "科技创新如何改变我们的生活方式",
            "数字化转型：企业发展的必由之路",
            "智能时代下的机遇与挑战并存",
            "技术革命推动社会进步的思考",
            "创新驱动发展的实践与探索",
            "未来科技发展的趋势预测",
            "数字经济时代的新机遇",
            "智能化发展的前景与展望"
        ]
        
        # 根据内容关键词选择相关标题
        if "人工智能" in content or "AI" in content:
            return "人工智能技术发展的新趋势与挑战"
        elif "机器学习" in content:
            return "深度解析：机器学习在现代社会的应用"
        else:
            return random.choice(mock_titles)
    
    def _generate_mock_content(self, source_data: List[Dict], config: GenerationConfig) -> Dict:
        """生成高质量模拟内容 - 性能优化版本"""
        # 🚀 性能优化：快速主题提取
        start_time = time.time()
        
        # 快速分析源数据，提取关键信息
        main_topics = []
        
        # 简化主题提取逻辑，提高速度
        combined_text = ""
        for item in source_data[:3]:  # 只分析前3个数据源，提高速度
            title = item.get('title', '')
            content = item.get('content', '')[:200]  # 只分析前200字符
            combined_text += title + " " + content
        
        # 快速关键词匹配
        if any(keyword in combined_text for keyword in ['AI', '人工智能', '智能']):
            main_topics.append('人工智能')
        elif any(keyword in combined_text for keyword in ['科技', '技术', '创新']):
            main_topics.append('科技发展')
        elif any(keyword in combined_text for keyword in ['数字化', '互联网']):
            main_topics.append('数字化转型')
        else:
            main_topics.append('科技发展')  # 默认主题
        
        # 🚀 快速内容生成 - 根据类型选择模板
        if config.content_type == "新闻报道":
            mock_content = self._generate_fast_news_content(main_topics[0], config)
        elif config.content_type == "科技分析":
            mock_content = self._generate_fast_analysis_content(main_topics[0], config)
        elif config.content_type == "观点评论":
            mock_content = self._generate_fast_opinion_content(main_topics[0], config)
        else:
            mock_content = self._generate_fast_article_content(main_topics[0], config)
        
        # 根据目标长度调整内容
        target_length = config.target_length
        current_length = len(mock_content)
        
        if current_length > target_length:
            # 内容过长，智能截取
            sentences = mock_content.split('。')
            truncated_content = ""
            for sentence in sentences:
                if len(truncated_content + sentence + '。') <= target_length:
                    truncated_content += sentence + '。'
                else:
                    break
            mock_content = truncated_content
        elif current_length < target_length * 0.8:
            # 内容过短，适当扩展
            expansion = self._generate_content_expansion(main_topics, target_length - current_length)
            mock_content += "\n\n" + expansion
        
        # 生成智能标题
        title = self._generate_smart_title(main_topics, config)
        
        # 🎯 修复字数统计：更准确的中文字数计算
        word_count = self._calculate_accurate_word_count(mock_content)
        
        print(f"📊 字数统计详情: 原始长度={len(mock_content)}, 净字数={word_count}")
        
        return {
            'title': title,
            'content': mock_content,
            'word_count': word_count,
            'config': config.__dict__,
            'generated_at': datetime.now().isoformat(),
            'source_count': len(source_data),
            'model': 'enhanced_mock_generator',
            'from_cache': False
        }
    
    def _generate_news_content(self, topics: List[str], points: List[str], config: GenerationConfig) -> str:
        """生成新闻报道风格内容"""
        main_topic = topics[0] if topics else "科技发展"
        
        content = f"""【最新报道】{main_topic}领域迎来重要进展

据最新消息，{main_topic}技术在多个应用场景中展现出强劲的发展势头。业内专家表示，这一趋势将对相关行业产生深远影响。

**核心发展动态**

近期，{main_topic}相关技术在以下几个方面取得突破性进展：

1. **技术创新**：核心算法和应用框架不断优化，性能显著提升
2. **应用拓展**：从传统领域向新兴场景快速扩展
3. **产业融合**：与传统行业深度结合，催生新的商业模式

**市场反响**

市场对{main_topic}技术的接受度持续提升。相关企业纷纷加大投入，推动技术商业化进程。分析师认为，这一领域将在未来几年内保持高速增长。

**专家观点**

行业专家指出，{main_topic}技术的发展不仅带来了效率提升，也为解决传统难题提供了新思路。同时，相关监管政策的完善也为行业健康发展提供了保障。

**未来展望**

展望未来，{main_topic}技术有望在更多领域发挥重要作用，为经济社会发展注入新动力。"""
        
        return content
    
    def _generate_analysis_content(self, topics: List[str], points: List[str], config: GenerationConfig) -> str:
        """生成科技分析风格内容"""
        main_topic = topics[0] if topics else "科技发展"
        
        content = f"""# {main_topic}深度分析：技术演进与未来趋势

## 技术现状分析

当前，{main_topic}技术正处于快速发展阶段。从技术架构来看，核心技术不断成熟，应用生态日趋完善。

### 技术特点

**1. 核心技术优势**
- 处理能力显著提升，能够应对复杂场景需求
- 算法优化程度不断提高，效率和准确性并重
- 技术标准化程度提升，便于大规模应用

**2. 应用场景拓展**
- 传统行业数字化转型的重要支撑
- 新兴业务模式的技术基础
- 跨领域融合应用的催化剂

## 发展趋势预测

### 短期趋势（1-2年）
- 技术成熟度进一步提升
- 应用成本持续下降
- 标准化程度不断提高

### 中长期趋势（3-5年）
- 技术生态更加完善
- 应用领域全面拓展
- 产业价值链重构

## 挑战与机遇

**主要挑战：**
- 技术复杂性带来的实施难度
- 人才培养与技术普及的平衡
- 安全性和可靠性要求不断提高

**发展机遇：**
- 政策支持力度持续加大
- 市场需求快速增长
- 技术创新空间广阔

## 结论与建议

{main_topic}技术的发展前景广阔，但需要在技术创新、应用推广、人才培养等方面协同发力，才能实现可持续发展。"""
        
        return content
    
    def _generate_opinion_content(self, topics: List[str], points: List[str], config: GenerationConfig) -> str:
        """生成观点评论风格内容"""
        main_topic = topics[0] if topics else "科技发展"
        
        content = f"""# 关于{main_topic}发展的思考

在当今快速变化的时代，{main_topic}无疑是最受关注的话题之一。作为一个深度观察者，我认为我们需要以更加理性和全面的视角来看待这一现象。

## 发展的必然性

{main_topic}的兴起并非偶然，而是技术进步、市场需求和社会发展共同作用的结果。从历史的角度来看，每一次技术革命都会带来生产方式的根本性变革，而{main_topic}正是这一历史进程的重要组成部分。

## 现实的复杂性

然而，我们也必须认识到，{main_topic}的发展并非一帆风顺。在技术快速迭代的同时，我们也面临着诸多挑战：

**技术层面的挑战**
- 核心技术的突破需要持续投入
- 技术标准化和规范化有待完善
- 跨领域技术融合存在壁垒

**应用层面的考量**
- 实际应用效果与理论预期存在差距
- 成本效益比需要进一步优化
- 用户接受度和适应性有待提升

## 未来的可能性

尽管面临挑战，但我对{main_topic}的未来发展保持乐观态度。关键在于我们如何平衡创新与稳定、效率与安全、发展与规范之间的关系。

我认为，成功的关键在于：
1. 保持技术创新的持续投入
2. 建立完善的应用生态系统
3. 培养相关领域的专业人才
4. 制定合理的监管政策框架

## 个人观点

总的来说，{main_topic}代表着未来发展的重要方向，但我们需要以更加务实的态度来推进相关工作。既要保持对新技术的开放心态，也要对可能的风险保持清醒认识。

只有这样，我们才能真正把握{main_topic}带来的机遇，为社会发展贡献更大价值。"""
        
        return content
    
    def _generate_article_content(self, topics: List[str], points: List[str], config: GenerationConfig) -> str:
        """生成通用文章风格内容"""
        main_topic = topics[0] if topics else "科技发展"
        
        content = f"""# {main_topic}：塑造未来的重要力量

在21世纪的今天，{main_topic}已经成为推动社会进步的重要引擎。从日常生活到商业运营，从科学研究到社会治理，{main_topic}的影响无处不在。

## 发展历程回顾

{main_topic}的发展经历了从概念提出到技术突破，再到广泛应用的完整过程。每一个阶段都标志着人类对技术理解的深化和应用能力的提升。

### 早期探索阶段
在发展初期，{main_topic}主要停留在理论研究和实验室阶段。研究者们致力于解决基础技术问题，为后续发展奠定了坚实基础。

### 技术突破阶段
随着关键技术的不断突破，{main_topic}开始从实验室走向实际应用。这一阶段的特点是技术快速迭代，应用场景不断拓展。

### 规模化应用阶段
目前，{main_topic}正处于规模化应用阶段。技术日趋成熟，成本持续下降，应用领域不断扩大。

## 当前发展状况

### 技术水平
当前{main_topic}技术已经达到了相当高的水平，在多个关键指标上实现了重要突破。技术的可靠性、稳定性和实用性都有了显著提升。

### 应用领域
{main_topic}的应用领域正在快速扩展，从传统的核心领域向更多新兴领域渗透。这种跨领域的应用为各行各业带来了新的发展机遇。

### 产业生态
围绕{main_topic}形成了完整的产业生态系统，包括技术研发、产品制造、应用服务等各个环节。这个生态系统的不断完善为技术的持续发展提供了有力支撑。

## 未来发展趋势

展望未来，{main_topic}的发展将呈现以下几个重要趋势：

**技术持续进步**：核心技术将继续优化升级，性能指标不断提升。

**应用深度融合**：与传统行业的融合将更加深入，催生更多创新应用。

**生态日趋完善**：产业生态系统将更加成熟，协同效应更加明显。

**标准逐步统一**：行业标准和规范将逐步建立和完善。

## 结语

{main_topic}作为当代最重要的技术发展方向之一，其影响将是深远而持久的。我们既要积极拥抱这一技术带来的机遇，也要理性面对发展过程中的挑战。

通过持续的技术创新、合理的应用推广和完善的制度保障，{main_topic}必将为人类社会的进步做出更大贡献。"""
        
        return content
    
    def _generate_smart_title(self, topics: List[str], config: GenerationConfig) -> str:
        """生成智能标题"""
        main_topic = topics[0] if topics else "科技发展"
        
        title_templates = {
            "新闻报道": [
                f"{main_topic}领域迎来重要突破",
                f"最新：{main_topic}技术取得新进展",
                f"{main_topic}应用前景广阔，市场反响热烈"
            ],
            "科技分析": [
                f"{main_topic}深度分析：现状与未来趋势",
                f"解读{main_topic}：技术演进与应用前景",
                f"{main_topic}技术发展全景分析"
            ],
            "观点评论": [
                f"关于{main_topic}发展的深度思考",
                f"{main_topic}：机遇与挑战并存",
                f"理性看待{main_topic}的发展前景"
            ],
            "文章": [
                f"{main_topic}：塑造未来的重要力量",
                f"探索{main_topic}的无限可能",
                f"{main_topic}时代的机遇与变革"
            ]
        }
        
        templates = title_templates.get(config.content_type, title_templates["文章"])
        return random.choice(templates)
    
    def _generate_content_expansion(self, topics: List[str], target_length: int) -> str:
        """生成内容扩展"""
        main_topic = topics[0] if topics else "科技发展"
        
        expansions = [
            f"从全球视角来看，{main_topic}的发展呈现出明显的区域差异和协同效应。发达国家在技术研发方面起步较早，而新兴市场则在应用创新方面展现出独特优势。",
            f"值得注意的是，{main_topic}的发展不仅仅是技术问题，更涉及到社会、经济、文化等多个层面的深刻变革。",
            f"在推进{main_topic}发展的过程中，我们需要特别关注技术伦理、数据安全、隐私保护等重要议题。",
            f"教育和人才培养是{main_topic}可持续发展的关键因素。只有培养出足够的专业人才，才能支撑技术的长期发展。"
        ]
        
        expansion_text = ""
        for expansion in expansions:
            if len(expansion_text + expansion) <= target_length:
                expansion_text += expansion + "\n\n"
            else:
                break
        
        return expansion_text.strip()
    
    def _mock_optimize_content(self, content: str, optimization_type: str) -> str:
        """模拟内容优化"""
        if optimization_type == "简化":
            # 简单的简化逻辑
            sentences = content.split('。')
            simplified = '。'.join(sentences[:len(sentences)//2]) + '。'
            return simplified
        elif optimization_type == "扩展":
            # 简单的扩展逻辑
            return content + "\n\n此外，我们还需要考虑更多相关因素和潜在影响，以确保全面理解这一主题的复杂性。"
        else:
            # 默认润色
            return content.replace("。", "。\n").replace("，", "，")
    
    def _generate_mock_summary(self, content: str, max_length: int) -> str:
        """生成模拟摘要"""
        # 简单的摘要生成逻辑
        sentences = content.split('。')
        summary = sentences[0] if sentences else content[:max_length]
        
        if len(summary) > max_length:
            summary = summary[:max_length-3] + "..."
        
        return summary
    
    # 🚀 快速生成方法 - 解决超时问题
    def _generate_fast_news_content(self, topic: str, config: GenerationConfig) -> str:
        """快速生成新闻内容"""
        content = f"""# {topic}领域迎来重要进展

据最新消息，{topic}技术在多个应用场景中展现出强劲的发展势头。业内专家表示，这一趋势将对相关行业产生深远影响。

## 核心发展动态

近期，{topic}相关技术在以下几个方面取得突破性进展：

- **技术创新**：核心算法和应用框架不断优化，性能显著提升
- **应用拓展**：从传统领域向新兴场景快速扩展  
- **产业融合**：与传统行业深度结合，催生新的商业模式

## 市场反响

市场对{topic}技术的接受度持续提升。相关企业纷纷加大投入，推动技术商业化进程。分析师认为，这一领域将在未来几年内保持高速增长。

## 专家观点

行业专家指出，{topic}技术的发展不仅带来了效率提升，也为解决传统难题提供了新思路。同时，相关监管政策的完善也为行业健康发展提供了保障。

展望未来，{topic}技术有望在更多领域发挥重要作用，为经济社会发展注入新动力。"""
        return content
    
    def _generate_fast_analysis_content(self, topic: str, config: GenerationConfig) -> str:
        """快速生成分析内容"""
        content = f"""# {topic}深度分析：技术演进与未来趋势

## 技术现状分析

当前，{topic}技术正处于快速发展阶段。从技术架构来看，核心技术不断成熟，应用生态日趋完善。

### 技术特点

**核心技术优势**
- 处理能力显著提升，能够应对复杂场景需求
- 算法优化程度不断提高，效率和准确性并重
- 技术标准化程度提升，便于大规模应用

**应用场景拓展**
- 传统行业数字化转型的重要支撑
- 新兴业务模式的技术基础
- 跨领域融合应用的催化剂

## 发展趋势预测

### 短期趋势（1-2年）
- 技术成熟度进一步提升
- 应用成本持续下降
- 标准化程度不断提高

### 中长期趋势（3-5年）
- 技术生态更加完善
- 应用领域全面拓展
- 产业价值链重构

## 挑战与机遇

**主要挑战：**
- 技术复杂性带来的实施难度
- 人才培养与技术普及的平衡
- 安全性和可靠性要求不断提高

**发展机遇：**
- 政策支持力度持续加大
- 市场需求快速增长
- 技术创新空间广阔

{topic}技术的发展前景广阔，但需要在技术创新、应用推广、人才培养等方面协同发力。"""
        return content
    
    def _generate_fast_opinion_content(self, topic: str, config: GenerationConfig) -> str:
        """快速生成观点内容"""
        content = f"""# 关于{topic}发展的思考

在当今快速变化的时代，{topic}无疑是最受关注的话题之一。作为一个深度观察者，我认为我们需要以更加理性和全面的视角来看待这一现象。

## 发展的必然性

{topic}的兴起并非偶然，而是技术进步、市场需求和社会发展共同作用的结果。从历史的角度来看，每一次技术革命都会带来生产方式的根本性变革。

## 现实的复杂性

然而，我们也必须认识到，{topic}的发展并非一帆风顺。在技术快速迭代的同时，我们也面临着诸多挑战：

**技术层面的挑战**
- 核心技术的突破需要持续投入
- 技术标准化和规范化有待完善
- 跨领域技术融合存在壁垒

**应用层面的考量**
- 实际应用效果与理论预期存在差距
- 成本效益比需要进一步优化
- 用户接受度和适应性有待提升

## 未来的可能性

尽管面临挑战，但我对{topic}的未来发展保持乐观态度。关键在于我们如何平衡创新与稳定、效率与安全、发展与规范之间的关系。

成功的关键在于：
1. 保持技术创新的持续投入
2. 建立完善的应用生态系统
3. 培养相关领域的专业人才
4. 制定合理的监管政策框架

总的来说，{topic}代表着未来发展的重要方向，但我们需要以更加务实的态度来推进相关工作。"""
        return content
    
    def _generate_fast_article_content(self, topic: str, config: GenerationConfig) -> str:
        """快速生成通用文章内容"""
        content = f"""# {topic}：塑造未来的重要力量

在21世纪的今天，{topic}已经成为推动社会进步的重要引擎。从日常生活到商业运营，从科学研究到社会治理，{topic}的影响无处不在。

## 发展历程回顾

{topic}的发展经历了从概念提出到技术突破，再到广泛应用的完整过程。每一个阶段都标志着人类对技术理解的深化和应用能力的提升。

### 早期探索阶段
在发展初期，{topic}主要停留在理论研究和实验室阶段。研究者们致力于解决基础技术问题，为后续发展奠定了坚实基础。

### 技术突破阶段
随着关键技术的不断突破，{topic}开始从实验室走向实际应用。这一阶段的特点是技术快速迭代，应用场景不断拓展。

### 规模化应用阶段
目前，{topic}正处于规模化应用阶段。技术日趋成熟，成本持续下降，应用领域不断扩大。

## 当前发展状况

### 技术水平
当前{topic}技术已经达到了相当高的水平，在多个关键指标上实现了重要突破。技术的可靠性、稳定性和实用性都有了显著提升。

### 应用领域
{topic}的应用领域正在快速扩展，从传统的核心领域向更多新兴领域渗透。这种跨领域的应用为各行各业带来了新的发展机遇。

### 产业生态
围绕{topic}形成了完整的产业生态系统，包括技术研发、产品制造、应用服务等各个环节。

## 未来发展趋势

展望未来，{topic}的发展将呈现以下几个重要趋势：

**技术持续进步**：核心技术将继续优化升级，性能指标不断提升。

**应用深度融合**：与传统行业的融合将更加深入，催生更多创新应用。

**生态日趋完善**：产业生态系统将更加成熟，协同效应更加明显。

通过持续的技术创新、合理的应用推广和完善的制度保障，{topic}必将为人类社会的进步做出更大贡献。"""
        return content
    
    def _calculate_accurate_word_count(self, content: str) -> int:
        """计算准确的中文字数"""
        import re
        
        # 1. 移除Markdown标记
        # 移除标题标记 (# ## ###)
        content = re.sub(r'^#{1,6}\s+', '', content, flags=re.MULTILINE)
        
        # 移除粗体标记 (**text**)
        content = re.sub(r'\*\*(.*?)\*\*', r'\1', content)
        
        # 移除斜体标记 (*text*)
        content = re.sub(r'\*(.*?)\*', r'\1', content)
        
        # 移除链接标记 [text](url)
        content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)
        
        # 移除代码块标记 ```code```
        content = re.sub(r'```[^`]*```', '', content, flags=re.DOTALL)
        
        # 移除行内代码标记 `code`
        content = re.sub(r'`([^`]+)`', r'\1', content)
        
        # 移除列表标记 (- * +)
        content = re.sub(r'^[\s]*[-\*\+]\s+', '', content, flags=re.MULTILINE)
        
        # 移除数字列表标记 (1. 2. 3.)
        content = re.sub(r'^[\s]*\d+\.\s+', '', content, flags=re.MULTILINE)
        
        # 2. 移除HTML标签
        content = re.sub(r'<[^>]+>', '', content)
        
        # 3. 移除多余的空白字符
        # 移除多个连续的空格
        content = re.sub(r'\s+', ' ', content)
        
        # 移除行首行尾空格
        content = content.strip()
        
        # 4. 计算实际字数
        # 对于中文内容，每个字符都算一个字
        # 对于英文内容，按单词计算
        
        # 分离中文字符和英文单词
        chinese_chars = re.findall(r'[\u4e00-\u9fff]', content)
        chinese_count = len(chinese_chars)
        
        # 移除中文字符后计算英文单词
        english_content = re.sub(r'[\u4e00-\u9fff]', '', content)
        english_words = re.findall(r'\b\w+\b', english_content)
        english_count = len(english_words)
        
        # 计算标点符号（中文标点）
        punctuation_chars = re.findall(r'[，。！？；：""''（）【】《》、]', content)
        punctuation_count = len(punctuation_chars)
        
        # 计算数字
        numbers = re.findall(r'\d+', content)
        number_count = sum(len(num) for num in numbers)
        
        # 总字数 = 中文字符 + 英文单词 + 中文标点 + 数字字符
        total_count = chinese_count + english_count + punctuation_count + number_count
        
        # 调试信息
        print(f"🔍 字数统计详情:")
        print(f"  中文字符: {chinese_count}")
        print(f"  英文单词: {english_count}")
        print(f"  中文标点: {punctuation_count}")
        print(f"  数字字符: {number_count}")
        print(f"  总字数: {total_count}")
        
        return total_count
    
    def _generate_cache_key(self, source_data: List[Dict], config: GenerationConfig) -> str:
        """生成缓存键"""
        # 创建包含源数据和配置的字符串
        source_str = json.dumps(source_data, sort_keys=True, ensure_ascii=False)
        config_str = json.dumps(config.__dict__, sort_keys=True, ensure_ascii=False)
        
        # 生成MD5哈希
        cache_data = f"{source_str}_{config_str}"
        cache_key = hashlib.md5(cache_data.encode('utf-8')).hexdigest()
        
        return f"ai_content:{cache_key}"

# 测试函数
def test_generator():
    """测试AI内容生成器"""
    print("🧪 开始测试AI内容生成器...")
    
    # 创建生成器实例（模拟模式）
    generator = AIContentGenerator()
    
    # 测试数据
    test_data = [
        {
            'title': '人工智能技术突破',
            'content': '最新的人工智能技术在多个领域取得重大突破...',
            'platform': '科技新闻'
        },
        {
            'title': '机器学习应用前景',
            'content': '机器学习技术在医疗、金融等行业的应用前景广阔...',
            'platform': '行业报告'
        }
    ]
    
    # 测试配置
    config = GenerationConfig(
        content_type="科技分析",
        writing_style="专业",
        target_length=600,
        target_audience="专业人士",
        include_keywords=["人工智能", "技术发展"]
    )
    
    # 测试内容生成
    result = generator.generate_content(test_data, config)
    print(f"生成结果标题: {result['title']}")
    print(f"内容字数: {result['word_count']}")
    
    # 测试标题生成
    title = generator.generate_title(result['content'])
    print(f"生成标题: {title}")
    
    # 测试摘要生成
    summary = generator.generate_summary(result['content'], 100)
    print(f"生成摘要: {summary}")
    
    print("✅ AI内容生成器测试完成")

if __name__ == "__main__":
    test_generator()

