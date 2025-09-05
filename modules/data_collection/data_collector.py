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
from ..core.database import cache_content, get_cached_content, REDIS_AVAILABLE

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
        if not keywords:
            return items
        
        filtered_items = []
        for item in items:
            title = item.get('title', '').lower()
            content = item.get('content', '').lower()
            
            # 检查是否包含任一关键词
            if any(keyword.lower() in title or keyword.lower() in content for keyword in keywords):
                filtered_items.append(item)
        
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
            "无人机技术在物流配送中的应用"
        ]
        
        results = []
        for i in range(min(max_items, len(mock_titles))):
            engagement = random.randint(max(min_engagement, 5000), 150000)
            
            data_item = {
                'title': mock_titles[i],
                'content': f"{mock_titles[i]} - 相关讨论和分析内容",
                'platform': '微博',
                'url': f"https://weibo.com/mock/{i+1}",
                'engagement': engagement,
                'rank': i + 1,
                'collected_at': datetime.now().isoformat(),
                'keywords': keywords,
                'source_type': 'trending'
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
        
        results = []
        for i in range(min(max_items, len(mock_questions))):
            engagement = random.randint(max(min_engagement, 2000), 80000)
            
            data_item = {
                'title': mock_questions[i],
                'content': f"关于{mock_questions[i]}的详细讨论和专业分析",
                'platform': '知乎',
                'url': f"https://zhihu.com/question/mock{i+1}",
                'engagement': engagement,
                'rank': i + 1,
                'collected_at': datetime.now().isoformat(),
                'keywords': keywords,
                'source_type': 'trending',
                'answer_count': random.randint(10, 500),
                'follower_count': random.randint(100, 5000)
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
        
        results = []
        for i in range(min(max_items, len(mock_news))):
            engagement = random.randint(max(min_engagement, 3000), 120000)
            
            data_item = {
                'title': mock_news[i],
                'content': f"{mock_news[i]} - 详细新闻内容和背景分析",
                'platform': '百度',
                'url': f"https://baidu.com/news/mock{i+1}",
                'engagement': engagement,
                'rank': i + 1,
                'collected_at': datetime.now().isoformat(),
                'keywords': keywords,
                'source_type': 'news'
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
        
        results = []
        for i in range(min(max_items, len(mock_articles))):
            engagement = random.randint(max(min_engagement, 4000), 200000)
            
            data_item = {
                'title': mock_articles[i],
                'content': f"{mock_articles[i]} - 深度分析文章内容摘要",
                'platform': '今日头条',
                'url': f"https://toutiao.com/article/mock{i+1}",
                'engagement': engagement,
                'rank': i + 1,
                'collected_at': datetime.now().isoformat(),
                'keywords': keywords,
                'source_type': 'article',
                'read_count': random.randint(10000, 500000),
                'comment_count': random.randint(50, 2000)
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