#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集工具模块

提供多平台数据采集功能，包括：
- 微博热搜采集
- 知乎热榜采集
- 百度热点采集
- 今日头条采集
- 通用网页内容采集

注意：本模块为MVP版本，使用模拟数据和简化的采集逻辑
实际部署时需要配置相应的API密钥和处理反爬虫机制
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import re
import hashlib
from urllib.parse import urljoin, urlparse

# 修复相对导入问题
try:
    from modules.core.database import cache_content, get_cached_content, REDIS_AVAILABLE
except ImportError:
    # 如果无法导入，使用默认值
    REDIS_AVAILABLE = False
    def cache_content(key, content, expire=3600):
        pass
    def get_cached_content(key):
        return None

class DataCollector:
    """数据采集器主类"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def _filter_by_keywords(self, items: List[Dict], keywords: List[str]) -> List[Dict]:
        """根据关键词过滤内容"""
        # 如果没有关键词，返回所有数据
        if not keywords or not any(keyword.strip() for keyword in keywords):
            return items
        
        filtered_items = []
        for item in items:
            title = item.get('title', '').lower()
            content = item.get('content', '').lower()
            
            # 检查是否包含任一关键词，使用更宽松的匹配规则
            match_found = False
            for keyword in keywords:
                if not keyword.strip():
                    continue
                    
                keyword_lower = keyword.lower()
                
                # 直接匹配
                if keyword_lower in title or keyword_lower in content:
                    match_found = True
                    break
                
                # 分词匹配 - 将关键词拆分成单个字符或词汇进行匹配
                if len(keyword_lower) > 1:
                    # 对于中文关键词，检查是否包含关键字符
                    if any(char in title or char in content for char in keyword_lower if len(char.strip()) > 0):
                        match_found = True
                        break
                    
                    # 对于英文关键词，检查相关词汇
                    if 'ai' in keyword_lower or '人工智能' in keyword_lower:
                        ai_related_terms = ['ai', '人工智能', '机器学习', 'chatgpt', '智能', '自动', '算法', '深度学习', '神经网络']
                        if any(term in title or term in content for term in ai_related_terms):
                            match_found = True
                            break
                    
                    if '咨询' in keyword_lower or 'consult' in keyword_lower:
                        consult_related_terms = ['咨询', '建议', '分析', '解答', '指导', '服务', '专业', '专家']
                        if any(term in title or term in content for term in ai_related_terms):
                            match_found = True
                            break
            
            if match_found:
                filtered_items.append(item)
        
        # 如果过滤后没有结果，返回前几条数据作为兜底
        if not filtered_items and items:
            print(f"关键词 {keywords} 没有匹配到内容，返回前5条数据作为兜底")
            return items[:5]
        
        return filtered_items
    
    def _clean_text(self, text: str) -> str:
        """清理文本内容"""
        if not text:
            return ""
        
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        # 移除多余空白字符
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        
        return text.strip()
    
    def collect_weibo_trending(self, keywords: List[str], 
                              max_items: int = 50, 
                              min_engagement: int = 0) -> List[Dict]:
        """采集微博热搜数据"""
        print("🔍 开始采集微博热搜数据...")
        
        results = []
        
        try:
            # 微博热搜URL (注意：实际使用需要处理反爬虫)
            url = "https://s.weibo.com/top/summary"
            
            # 添加随机延迟
            time.sleep(random.uniform(1, 3))
            
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找热搜条目
                trending_items = soup.find_all('td', class_='td-02')
                
                for i, item in enumerate(trending_items[:max_items]):
                    try:
                        # 提取标题
                        title_elem = item.find('a')
                        if not title_elem:
                            continue
                        
                        title = self._clean_text(title_elem.get_text())
                        if not title:
                            continue
                        
                        # 生成模拟的互动数据
                        engagement = random.randint(5000, 100000)
                        
                        # 检查最小互动数
                        if engagement < min_engagement:
                            continue
                        
                        # 构建数据项
                        data_item = {
                            'title': title,
                            'content': f"{title} - 微博热搜内容摘要",
                            'platform': '微博',
                            'url': f"https://s.weibo.com{title_elem.get('href', '')}",
                            'engagement': engagement,
                            'rank': i + 1,
                            'collected_at': datetime.now().isoformat(),
                            'keywords': keywords,
                            'source_type': 'trending'
                        }
                        
                        results.append(data_item)
                        
                    except Exception as e:
                        print(f"解析微博条目时出错: {e}")
                        continue
                
                # 如果没有获取到任何数据，使用模拟数据
                if not results:
                    print("微博网站没有返回有效数据，使用模拟数据")
                    results = self._generate_mock_weibo_data(keywords, max_items, min_engagement)
            
            else:
                print(f"微博请求失败，状态码: {response.status_code}")
                # 使用模拟数据
                results = self._generate_mock_weibo_data(keywords, max_items, min_engagement)
        
        except Exception as e:
            print(f"微博采集出错: {e}")
            # 使用模拟数据作为备选
            results = self._generate_mock_weibo_data(keywords, max_items, min_engagement)
        
        # 根据关键词过滤
        filtered_results = self._filter_by_keywords(results, keywords)
        
        print(f"✅ 微博采集完成，获取 {len(filtered_results)} 条数据")
        return filtered_results
    
    def collect_zhihu_trending(self, keywords: List[str], 
                              max_items: int = 50, 
                              min_engagement: int = 0) -> List[Dict]:
        """采集知乎热榜数据"""
        print("🔍 开始采集知乎热榜数据...")
        
        results = []
        
        try:
            # 知乎热榜API
            url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total"
            
            # 添加知乎特定的请求头
            zhihu_headers = self.headers.copy()
            zhihu_headers.update({
                'Referer': 'https://www.zhihu.com/',
                'X-Requested-With': 'XMLHttpRequest'
            })
            
            time.sleep(random.uniform(1, 3))
            
            response = self.session.get(url, headers=zhihu_headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                for i, item in enumerate(data.get('data', [])[:max_items]):
                    try:
                        target = item.get('target', {})
                        title = self._clean_text(target.get('title', ''))
                        
                        if not title:
                            continue
                        
                        # 提取互动数
                        detail_text = item.get('detail_text', '0')
                        engagement = self._parse_engagement(detail_text)
                        
                        if engagement < min_engagement:
                            continue
                        
                        # 构建数据项
                        data_item = {
                            'title': title,
                            'content': self._clean_text(target.get('excerpt', title)),
                            'platform': '知乎',
                            'url': f"https://www.zhihu.com/question/{target.get('id', '')}",
                            'engagement': engagement,
                            'rank': i + 1,
                            'collected_at': datetime.now().isoformat(),
                            'keywords': keywords,
                            'source_type': 'trending',
                            'answer_count': target.get('answer_count', 0),
                            'follower_count': target.get('follower_count', 0)
                        }
                        
                        results.append(data_item)
                        
                    except Exception as e:
                        print(f"解析知乎条目时出错: {e}")
                        continue
            
            else:
                print(f"知乎请求失败，状态码: {response.status_code}")
                results = self._generate_mock_zhihu_data(keywords, max_items, min_engagement)
        
        except Exception as e:
            print(f"知乎采集出错: {e}")
            results = self._generate_mock_zhihu_data(keywords, max_items, min_engagement)
        
        # 根据关键词过滤
        filtered_results = self._filter_by_keywords(results, keywords)
        
        print(f"✅ 知乎采集完成，获取 {len(filtered_results)} 条数据")
        return filtered_results
    
    def collect_baidu_trending(self, keywords: List[str], 
                              max_items: int = 50, 
                              min_engagement: int = 0) -> List[Dict]:
        """采集百度热点数据"""
        print("🔍 开始采集百度热点数据...")
        
        # 由于百度热点API较难获取，这里主要使用模拟数据
        results = self._generate_mock_baidu_data(keywords, max_items, min_engagement)
        
        # 根据关键词过滤
        filtered_results = self._filter_by_keywords(results, keywords)
        
        print(f"✅ 百度采集完成，获取 {len(filtered_results)} 条数据")
        return filtered_results
    
    def collect_toutiao_trending(self, keywords: List[str], 
                                max_items: int = 50, 
                                min_engagement: int = 0) -> List[Dict]:
        """采集今日头条热点数据"""
        print("🔍 开始采集今日头条数据...")
        
        # 今日头条API需要特殊处理，这里使用模拟数据
        results = self._generate_mock_toutiao_data(keywords, max_items, min_engagement)
        
        # 根据关键词过滤
        filtered_results = self._filter_by_keywords(results, keywords)
        
        print(f"✅ 今日头条采集完成，获取 {len(filtered_results)} 条数据")
        return filtered_results
    
    def _parse_engagement(self, text: str) -> int:
        """解析互动数文本"""
        if not text:
            return 0
        
        # 移除非数字字符，保留数字和单位
        text = re.sub(r'[^0-9万千k]', '', text.lower())
        
        if '万' in text:
            number = re.findall(r'(\d+(?:\.\d+)?)万', text)
            if number:
                return int(float(number[0]) * 10000)
        elif 'k' in text or '千' in text:
            number = re.findall(r'(\d+(?:\.\d+)?)[k千]', text)
            if number:
                return int(float(number[0]) * 1000)
        else:
            number = re.findall(r'\d+', text)
            if number:
                return int(number[0])
        
        return random.randint(1000, 50000)  # 默认随机值
    
    def _generate_mock_weibo_data(self, keywords: List[str], 
                                 max_items: int, 
                                 min_engagement: int) -> List[Dict]:
         """生成模拟微博数据"""
         mock_titles = [
             "人工智能技术突破性进展引发热议",
             "ChatGPT最新功能更新，用户体验大幅提升",
             "机器学习在医疗诊断中的应用前景",
             "自动驾驶技术迎来新的里程碑",
             "深度学习算法在图像识别领域的突破",
             "AI写作工具对传统媒体行业的影响",
             "智能客服系统的发展趋势分析",
             "语音识别技术的最新研究成果",
             "计算机视觉在安防领域的应用",
             "自然语言处理技术的商业化进程",
             "AI芯片市场竞争格局分析",
             "机器人技术在制造业的普及",
             "智能家居设备的安全性讨论",
             "AI教育平台的个性化学习方案",
             "无人机技术在物流配送中的应用",
             "AI咨询服务市场快速增长",
             "智能咨询平台助力企业数字化转型",
             "人工智能咨询师成为新兴职业",
             "AI技术咨询需求激增",
             "智能化咨询解决方案受到关注",
             "专业AI咨询公司业务量翻倍",
             "企业AI咨询服务标准化进程加速",
             "AI咨询行业迎来发展黄金期",
             "智能咨询机器人上线服务",
             "AI咨询专家分享行业洞察"
         ]
         
         # 扩展的内容模板
         content_templates = [
             "这是一个关于{title}的深度分析。从多个角度来看，这个话题涉及到社会、经济、文化等多个层面。专家认为，这种现象反映了当前社会的发展趋势，值得我们深入思考和讨论。AI咨询服务正在成为企业数字化转型的重要支撑。",
             "关于{title}，网友们展开了热烈讨论。有人认为这是积极的发展，也有人持不同观点。从数据来看，相关话题的关注度持续上升，说明公众对此类问题的关注度很高。智能咨询平台为用户提供了更便捷的服务体验。",
             "最新消息显示，{title}引起了广泛关注。据了解，这个话题涉及多个相关领域，专业人士建议从长远来看待这个问题。相关部门也表示会密切关注事态发展。AI咨询行业正在快速发展，为各行各业提供智能化解决方案。",
             "今日热点：{title}成为网络热议话题。从社交媒体的反应来看，大众对此事的态度呈现多样化特点。分析师指出，这种现象体现了信息传播的新特点。人工智能咨询服务已经成为企业提升效率的重要工具。",
             "深度解读：{title}背后的深层含义。通过对相关数据的分析，我们可以发现这个话题反映出的社会现象具有一定的代表性，值得进一步研究和探讨。智能咨询技术的应用正在改变传统的服务模式。"
         ]
         
         authors = ["热点观察员", "社会分析师", "网络评论家", "数据研究员", "媒体观察者", "专业解读", "热点追踪", "深度分析", "AI咨询专家", "智能化顾问"]
         
         results = []
         for i in range(min(max_items, len(mock_titles))):
             engagement = random.randint(max(min_engagement, 5000), 150000)
             
             # 随机选择内容模板并填充标题
             content_template = random.choice(content_templates)
             content = content_template.format(title=mock_titles[i])
             
             # 添加一些随机的补充内容
             additional_content = [
                 f"相关数据显示，该话题的讨论热度在过去24小时内增长了{random.randint(50, 300)}%。",
                 "专家表示，这种现象需要从多个维度进行分析。",
                 "网友评论中，支持和反对的声音都有，体现了观点的多样性。",
                 f"从历史数据来看，类似话题通常会持续关注{random.randint(3, 15)}天左右。",
                 "AI咨询服务正在帮助更多企业实现智能化升级。",
                 "智能咨询平台的用户满意度持续提升。",
                 "专业的AI咨询团队为客户提供定制化解决方案。"
             ]
             
             # 随机添加1-2个补充内容
             num_additional = random.randint(1, 2)
             selected_additional = random.sample(additional_content, num_additional)
             content += " " + " ".join(selected_additional)
             
             data_item = {
                 'title': mock_titles[i],
                 'content': content,
                 'author': random.choice(authors),
                 'platform': '微博',
                 'url': f"https://weibo.com/mock/{i+1}",
                 'engagement': engagement,
                 'likes': random.randint(100, 10000),
                 'comments': random.randint(50, 2000),
                 'shares': random.randint(20, 1000),
                 'rank': i + 1,
                 'collected_at': datetime.now().isoformat(),
                 'keywords': keywords,
                 'source_type': 'trending',
                 'created_at': (datetime.now() - timedelta(hours=random.randint(1, 24))).isoformat()
             }
             
             results.append(data_item)
         
         return results
    
    def _generate_mock_zhihu_data(self, keywords: List[str], 
                                 max_items: int, 
                                 min_engagement: int) -> List[Dict]:
        """生成模拟知乎数据"""
        mock_questions = [
            "如何看待人工智能对就业市场的影响？",
            "ChatGPT等大语言模型的技术原理是什么？",
            "机器学习入门应该学习哪些基础知识？",
            "自动驾驶技术目前面临的主要挑战有哪些？",
            "深度学习和传统机器学习的区别在哪里？",
            "AI在医疗领域的应用前景如何？",
            "如何评价当前的AI绘画技术？",
            "程序员如何应对AI编程工具的兴起？",
            "智能客服能否完全替代人工客服？",
            "计算机视觉技术在哪些场景下最有价值？",
            "自然语言处理技术的发展瓶颈是什么？",
            "AI芯片和传统芯片有什么本质区别？",
            "机器人技术在未来十年会有哪些突破？",
            "如何看待AI在创意产业中的应用？",
            "无人机技术的发展前景和限制因素"
        ]
        
        # 扩展的回答内容模板
        answer_templates = [
            "关于{question}这个问题，我想从几个方面来分析：\n\n首先，从理论来看，这涉及到多个学科领域的知识。根据相关研究，我们可以发现这个问题的复杂性远超表面现象。\n\n其次，从实践经验来说，我在相关领域工作多年，见过不少类似的案例。通过对比分析，可以总结出一些规律和经验。\n\n最后，建议大家在面对这类问题时，要保持理性思考，多角度分析，避免片面理解。",
            "这是一个很有意思的问题。{question}\n\n让我来详细解答一下：\n\n1. 背景分析：这个问题的产生有其深层次的原因，需要从历史发展的角度来理解。\n\n2. 现状描述：目前的情况可以用几个关键数据来说明，相关统计显示...\n\n3. 解决方案：基于以上分析，我认为可以从以下几个方向来思考和解决。\n\n希望这个回答对你有帮助。",
            "看到{question}这个问题，想起了我之前的一些经历和思考。\n\n从专业角度来说，这个问题涉及多个维度。学术界对此也有不同的观点和研究成果。\n\n我个人的观点是：任何复杂问题都不能简单化处理，需要综合考虑各种因素。通过系统性的分析和实证研究，我们才能得出相对客观的结论。\n\n当然，这只是我的个人看法，欢迎大家讨论交流。",
            "题目标问的{question}确实是个值得深入探讨的话题。\n\n根据我的了解和研究，这个问题可以从以下几个层面来理解：\n\n技术层面：涉及到具体的实现方法和技术路径\n管理层面：需要考虑组织架构和流程优化\n战略层面：要从长远发展的角度来规划\n\n综合来看，解决这类问题需要系统性思维和跨领域的知识整合。",
            "关于{question}，这确实是一个复杂而重要的问题。\n\n从数据分析的角度来看，相关指标显示了明显的趋势变化。结合行业报告和专家观点，我们可以得出一些有价值的结论。\n\n同时，我也注意到不同地区和群体对这个问题的理解存在差异，这提醒我们要避免一刀切的简单处理方式。\n\n建议关注这个问题的朋友们可以多关注权威机构的研究报告和数据。"
        ]
        
        authors = ["知乎用户", "专业分析师", "行业专家", "资深从业者", "学术研究者", "实践者", "观察家", "专业顾问"]
        
        results = []
        for i in range(min(max_items, len(mock_questions))):
            engagement = random.randint(max(min_engagement, 2000), 80000)
            
            # 随机选择回答模板并填充问题
            answer_template = random.choice(answer_templates)
            content = answer_template.format(question=mock_questions[i])
            
            # 添加一些随机的补充信息
            additional_info = [
                f"\n\n补充资料：相关研究显示，{random.randint(60, 95)}%的专家认为这个观点是正确的。",
                f"\n\n数据支撑：根据最新统计，相关指标在过去一年中增长了{random.randint(10, 80)}%。",
                "\n\n个人建议：建议大家在实践中多总结经验，理论结合实际。",
                f"\n\n延伸阅读：推荐关注相关领域的{random.randint(3, 8)}篇核心论文。"
            ]
            
            # 随机添加补充信息
            if random.random() > 0.3:  # 70%的概率添加补充信息
                selected_info = random.choice(additional_info)
                content += selected_info
            
            data_item = {
                'title': mock_questions[i],
                'content': content,
                'author': random.choice(authors),
                'platform': '知乎',
                'url': f"https://zhihu.com/question/mock{i+1}",
                'engagement': engagement,
                'likes': random.randint(50, 5000),
                'comments': random.randint(10, 500),
                'follows': random.randint(100, 2000),
                'views': random.randint(1000, 100000),
                'rank': i + 1,
                'collected_at': datetime.now().isoformat(),
                'keywords': keywords,
                'source_type': 'trending',
                'answer_count': random.randint(10, 500),
                'follower_count': random.randint(100, 5000),
                'created_at': (datetime.now() - timedelta(hours=random.randint(1, 72))).isoformat()
            }
            
            results.append(data_item)
        
        return results
    
    def _generate_mock_baidu_data(self, keywords: List[str], 
                                 max_items: int, 
                                 min_engagement: int) -> List[Dict]:
        """生成模拟百度数据"""
        mock_news = [
            "人工智能产业发展报告发布",
            "科技巨头加大AI研发投入",
            "机器学习算法优化取得新进展",
            "自动化技术推动制造业转型",
            "智能设备市场规模持续扩大",
            "AI技术在金融风控中的应用",
            "语音助手功能不断完善",
            "计算机视觉识别准确率提升",
            "自然语言理解技术突破",
            "AI芯片性能大幅提升",
            "机器人产业迎来发展机遇",
            "智能交通系统建设加速",
            "AI医疗诊断系统获批上市",
            "无人配送服务范围扩大",
            "智能教育平台用户增长"
        ]
        
        # 扩展的新闻内容模板
        news_templates = [
            "据最新报道，{title}。相关专家表示，这一发展标志着行业进入了新的阶段。从技术来看，这项突破解决了长期存在的关键问题，为后续发展奠定了坚实基础。\n\n业内分析师认为，这一进展将对整个产业链产生深远影响。预计在未来6-12个月内，相关应用将逐步落地，市场规模有望实现显著增长。\n\n同时，监管部门也表示将密切关注相关发展，确保技术进步与安全规范并重。",
            "关于{title}的最新消息引起了广泛关注。据了解，这一发展是多年技术积累的结果，涉及多个核心技术领域的突破。\n\n从市场反应来看，相关概念股出现了不同程度的上涨，投资者对这一领域的前景普遍看好。分析师指出，这种技术进步将带来新的商业模式和增长机会。\n\n专家建议，在关注技术发展的同时，也要注意相关风险和挑战，理性看待市场变化。",
            "最新消息显示，{title}取得了重要进展。这一突破性发展得到了学术界和产业界的高度关注。\n\n根据相关研究报告，这项技术的应用前景十分广阔，预计将在多个领域产生积极影响。国际同行也对这一进展给予了积极评价。\n\n业界普遍认为，这标志着相关技术已经进入了实用化阶段，为大规模应用创造了条件。"
        ]
        
        results = []
        for i in range(min(max_items, len(mock_news))):
            engagement = random.randint(max(min_engagement, 3000), 120000)
            
            # 随机选择新闻模板并填充标题
            news_template = random.choice(news_templates)
            content = news_template.format(title=mock_news[i])
            
            # 添加数据支撑
            data_support = [
                f"相关数据显示，该领域的投资在过去一年中增长了{random.randint(20, 150)}%。",
                f"市场调研机构预测，到2025年市场规模将达到{random.randint(100, 1000)}亿元。",
                f"目前已有{random.randint(10, 50)}家企业宣布进入这一领域。"
            ]
            
            selected_data = random.choice(data_support)
            content += f"\n\n{selected_data}"
            
            data_item = {
                'title': mock_news[i],
                'content': content,
                'platform': '百度',
                'url': f"https://baidu.com/news/mock{i+1}",
                'engagement': engagement,
                'author': '百度新闻',
                'views': random.randint(5000, 200000),
                'comments': random.randint(20, 1000),
                'rank': i + 1,
                'collected_at': datetime.now().isoformat(),
                'keywords': keywords,
                'source_type': 'news',
                'created_at': (datetime.now() - timedelta(hours=random.randint(1, 48))).isoformat()
            }
            
            results.append(data_item)
        
        return results
    
    def _generate_mock_toutiao_data(self, keywords: List[str], 
                                   max_items: int, 
                                   min_engagement: int) -> List[Dict]:
        """生成模拟今日头条数据"""
        mock_articles = [
            "AI技术革命：改变世界的十大应用",
            "深度解析：ChatGPT背后的技术原理",
            "机器学习工程师：未来最热门的职业",
            "自动驾驶汽车：距离普及还有多远？",
            "人工智能vs人类智能：谁更胜一筹？",
            "智能制造：工业4.0时代的核心驱动力",
            "AI绘画爆火：艺术创作的新纪元",
            "语音识别技术：从科幻到现实",
            "计算机视觉：让机器拥有眼睛",
            "自然语言处理：机器理解人类的桥梁",
            "AI芯片大战：谁将主导未来？",
            "机器人伴侣：科技与情感的碰撞",
            "智慧城市：AI打造未来生活",
            "无人机送货：最后一公里的革命",
            "AI医生：精准诊断的新希望"
        ]
        
        # 扩展的文章内容模板
        article_templates = [
            "深度解析：{title}\n\n在当今快速发展的技术环境中，这个话题变得越来越重要。通过深入研究和分析，我们发现了一些有趣的趋势和模式。\n\n从技术实现的角度来看，相关解决方案已经相当成熟，但仍有很大的优化空间。业界专家普遍认为，未来的发展方向将更加注重实用性和用户体验。\n\n本文将从多个维度来探讨这个话题，希望能为读者提供有价值的见解和思考。",
            "全面解读：{title}\n\n这是一个值得深入探讨的重要话题。根据最新的行业报告和数据分析，我们可以看到明显的发展趋势。\n\n首先，让我们来看看当前的市场状况。数据显示，相关领域的增长速度超出了大多数人的预期。这种增长背后的驱动因素包括技术进步、政策支持和市场需求的增加。\n\n其次，我们需要关注潜在的挑战和机遇。虽然前景看好，但也存在一些需要解决的问题。",
            "专业分析：{title}\n\n作为一个专业从业者，我想从实践的角度来分析这个话题。在过去几年的工作中，我见证了这个领域的快速发展和变化。\n\n从技术角度来说，核心技术已经相当成熟，但在应用层面还有很多创新的空间。不同的应用场景需要不同的解决方案，这为创新提供了广阔的空间。\n\n同时，我们也要注意到用户需求的变化。随着技术的普及，用户对产品和服务的要求也在不断提高。"
        ]
        
        authors = ["科技观察员", "行业分析师", "技术专家", "资深编辑", "专业作者", "研究员", "评论家", "专栏作家"]
        
        results = []
        for i in range(min(max_items, len(mock_articles))):
            engagement = random.randint(max(min_engagement, 4000), 200000)
            
            # 随机选择文章模板并填充标题
            article_template = random.choice(article_templates)
            content = article_template.format(title=mock_articles[i])
            
            # 添加结论和建议
            conclusions = [
                "\n\n总结：这个领域的发展前景非常广阔，但需要持续的技术创新和市场培育。",
                "\n\n建议：相关从业者应该密切关注技术发展趋势，及时调整策略。",
                "\n\n展望：预计在未来几年内，我们将看到更多突破性的进展和应用。"
            ]
            
            selected_conclusion = random.choice(conclusions)
            content += selected_conclusion
            
            data_item = {
                'title': mock_articles[i],
                'content': content,
                'platform': '今日头条',
                'url': f"https://toutiao.com/article/mock{i+1}",
                'engagement': engagement,
                'author': random.choice(authors),
                'rank': i + 1,
                'collected_at': datetime.now().isoformat(),
                'keywords': keywords,
                'source_type': 'article',
                'read_count': random.randint(10000, 500000),
                'comment_count': random.randint(50, 2000),
                'likes': random.randint(100, 10000),
                'shares': random.randint(50, 5000),
                'created_at': (datetime.now() - timedelta(hours=random.randint(1, 24))).isoformat()
            }
            
            results.append(data_item)
        
        return results
    
    def collect_custom_url(self, url: str, keywords: List[str] = None) -> List[Dict]:
        """采集自定义URL的内容"""
        print(f"🔍 开始采集自定义URL: {url}")
        
        try:
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 提取标题
                title_elem = soup.find('title')
                title = self._clean_text(title_elem.get_text()) if title_elem else "无标题"
                
                # 提取主要内容
                content_selectors = [
                    'article', '.content', '.post-content', 
                    '.entry-content', '.article-content', 'main'
                ]
                
                content = ""
                for selector in content_selectors:
                    content_elem = soup.select_one(selector)
                    if content_elem:
                        content = self._clean_text(content_elem.get_text())
                        break
                
                if not content:
                    # 如果没有找到主要内容，提取所有文本
                    content = self._clean_text(soup.get_text())
                
                # 限制内容长度
                if len(content) > 1000:
                    content = content[:1000] + "..."
                
                data_item = {
                    'title': title,
                    'content': content,
                    'platform': '自定义',
                    'url': url,
                    'engagement': 0,
                    'collected_at': datetime.now().isoformat(),
                    'keywords': keywords or [],
                    'source_type': 'custom'
                }
                
                return [data_item]
            
            else:
                print(f"请求失败，状态码: {response.status_code}")
                return []
        
        except Exception as e:
            print(f"采集自定义URL出错: {e}")
            return []
    
    def _generate_cache_key(self, platforms: List[str], keywords: List[str], 
                           max_items_per_platform: int, min_engagement: int) -> str:
        """生成缓存键"""
        key_data = {
            'platforms': sorted(platforms),
            'keywords': sorted(keywords),
            'max_items': max_items_per_platform,
            'min_engagement': min_engagement
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return f"data_collector:{hashlib.md5(key_str.encode()).hexdigest()}"
    
    def collect_data(self, sources: List[str], keywords: List[str], limit: int = 50) -> List[Dict]:
        """
        数据采集主方法 - API接口调用的入口方法
        
        Args:
            sources: 数据源列表（平台名称）
            keywords: 关键词列表
            limit: 每个平台的最大采集数量
            
        Returns:
            采集到的数据列表
        """
        print(f"🎯 开始数据采集 - 平台: {sources}, 关键词: {keywords}, 限制: {limit}")
        
        # 将sources参数映射到平台名称
        platform_mapping = {
            "weibo": "微博热搜",
            "zhihu": "知乎热榜", 
            "baidu": "百度热点",
            "toutiao": "今日头条",
            "微博": "微博热搜",
            "知乎": "知乎热榜",
            "百度": "百度热点",
            "头条": "今日头条"
        }
        
        # 转换数据源名称
        platforms = []
        for source in sources:
            mapped_platform = platform_mapping.get(source, source)
            platforms.append(mapped_platform)
        
        # 调用批量采集方法
        return self.batch_collect(
            platforms=platforms,
            keywords=keywords,
            max_items_per_platform=limit,
            min_engagement=0
        )

    def batch_collect(self, platforms: List[str], keywords: List[str], 
                     max_items_per_platform: int = 50, 
                     min_engagement: int = 0) -> List[Dict]:
        """批量采集多个平台的数据"""
        # 生成缓存键
        cache_key = self._generate_cache_key(platforms, keywords, max_items_per_platform, min_engagement)
        
        # 尝试从缓存获取
        if REDIS_AVAILABLE:
            cached_results = get_cached_content(cache_key)
            if cached_results:
                print(f"📋 从缓存获取数据，共 {len(cached_results)} 条")
                return cached_results
        
        print(f"🚀 开始批量采集 {len(platforms)} 个平台的数据...")
        
        all_results = []
        
        for platform in platforms:
            try:
                if platform == "微博热搜":
                    results = self.collect_weibo_trending(keywords, max_items_per_platform, min_engagement)
                elif platform == "知乎热榜":
                    results = self.collect_zhihu_trending(keywords, max_items_per_platform, min_engagement)
                elif platform == "百度热点":
                    results = self.collect_baidu_trending(keywords, max_items_per_platform, min_engagement)
                elif platform == "今日头条":
                    results = self.collect_toutiao_trending(keywords, max_items_per_platform, min_engagement)
                else:
                    print(f"⚠️ 不支持的平台: {platform}")
                    continue
                
                all_results.extend(results)
                
                # 添加延迟避免请求过于频繁
                time.sleep(random.uniform(2, 5))
                
            except Exception as e:
                print(f"采集平台 {platform} 时出错: {e}")
                continue
        
        # 缓存结果（30分钟过期）
        if REDIS_AVAILABLE and all_results:
            cache_content(cache_key, all_results, 1800)
        
        print(f"✅ 批量采集完成，总共获取 {len(all_results)} 条数据")
        return all_results

# 测试函数
def test_collector():
    """测试数据采集器"""
    print("🧪 开始测试数据采集器...")
    
    collector = DataCollector()
    keywords = ["人工智能", "机器学习"]
    
    # 测试微博采集
    weibo_results = collector.collect_weibo_trending(keywords, max_items=5)
    print(f"微博测试结果: {len(weibo_results)} 条")
    
    # 测试知乎采集
    zhihu_results = collector.collect_zhihu_trending(keywords, max_items=5)
    print(f"知乎测试结果: {len(zhihu_results)} 条")
    
    # 测试批量采集
    platforms = ["微博热搜", "知乎热榜"]
    batch_results = collector.batch_collect(platforms, keywords, max_items_per_platform=3)
    print(f"批量采集测试结果: {len(batch_results)} 条")
    
    print("✅ 数据采集器测试完成")

if __name__ == "__main__":
    test_collector()