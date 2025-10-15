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
            api_key: OpenAI API密钥
            base_url: API基础URL（可选，用于使用其他兼容的API服务）
            model_name: 模型名称（用于选择具体模型，默认从环境变量或gpt-3.5-turbo）
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.base_url = base_url or os.getenv('OPENAI_BASE_URL')
        self.model_name = model_name or os.getenv('OPENAI_MODEL') or 'gpt-3.5-turbo'
        
        if not self.api_key:
            print("⚠️ 未设置OpenAI API密钥，将使用模拟生成模式")
            self.mock_mode = True
        else:
            self.mock_mode = False
            # 配置OpenAI客户端
            if self.base_url:
                openai.api_base = self.base_url
            openai.api_key = self.api_key
        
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
            
            response = openai.ChatCompletion.create(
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
                
                response = openai.ChatCompletion.create(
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
            
            response = openai.ChatCompletion.create(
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
            
            response = openai.ChatCompletion.create(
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
        """生成模拟内容"""
        mock_content = f"""随着科技的快速发展，人工智能技术正在深刻改变着我们的生活和工作方式。从智能手机到自动驾驶汽车，从语音助手到智能推荐系统，AI技术的应用已经渗透到社会的各个角落。

在{config.writing_style}的视角下，我们可以看到这一技术革命带来的深远影响。对于{config.target_audience}而言，理解和适应这些变化显得尤为重要。

首先，人工智能在提高效率方面表现出色。通过自动化处理重复性任务，AI技术释放了人力资源，让人们能够专注于更具创造性的工作。这种转变不仅提高了生产力，也为个人职业发展开辟了新的道路。

其次，AI技术在决策支持方面发挥着重要作用。通过分析大量数据，人工智能系统能够识别模式、预测趋势，为企业和个人提供有价值的洞察。这种能力在金融、医疗、教育等领域都有广泛应用。

然而，我们也必须认识到人工智能发展过程中面临的挑战。数据隐私、算法偏见、就业影响等问题需要我们认真对待和解决。只有在技术发展与社会责任之间找到平衡，才能确保AI技术真正造福人类。

展望未来，人工智能技术将继续快速发展。我们需要保持开放的心态，积极学习和适应新技术，同时也要理性看待技术的局限性。通过合理规划和应用，人工智能必将为人类社会带来更多福祉。

总的来说，人工智能技术的发展是一个充满机遇和挑战的过程。我们应该以{config.tone}的态度面对这一变革，既要拥抱技术带来的便利，也要审慎处理可能出现的问题。只有这样，我们才能在智能时代中找到属于自己的位置，实现个人和社会的共同发展。"""
        
        # 根据目标长度调整内容
        if config.target_length < 500:
            mock_content = mock_content[:config.target_length]
        elif config.target_length > 1000:
            mock_content += "\n\n" + mock_content[:config.target_length-len(mock_content)]
        
        title = self._generate_mock_title(mock_content, config)
        
        return {
            'title': title,
            'content': mock_content,
            'word_count': len(mock_content),
            'config': config.__dict__,
            'generated_at': datetime.now().isoformat(),
            'source_count': len(source_data),
            'model': 'mock_generator',
            'from_cache': False
        }
    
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