#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
微博平台采集器

采集微博热搜、关键词相关内容等
"""

import json
import re
from typing import List, Dict, Any
from datetime import datetime
from urllib.parse import quote
from ..base_scraper import BaseScraper, ContentItem

class WeiboScraper(BaseScraper):
    """微博采集器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.base_url = "https://weibo.com"
        self.api_base = "https://m.weibo.cn/api"
        
    def get_platform_name(self) -> str:
        return "weibo"
    
    async def scrape_trending(self, limit: int = 20) -> List[ContentItem]:
        """采集微博热搜榜"""
        try:
            # 微博热搜API（移动端）
            url = f"{self.api_base}/container/getIndex?containerid=106003type%3D25%26t%3D3%26disable_hot%3D1%26filter_type%3Drealtimehot"
            
            response = await self._make_request(url)
            if not response:
                return []
            
            data = await response.json()
            
            if not data.get('ok') or not data.get('data', {}).get('cards'):
                return []
            
            items = []
            cards = data['data']['cards']
            
            for card in cards[:limit]:
                if card.get('card_type') != 9:  # 热搜卡片类型
                    continue
                
                card_group = card.get('card_group', [])
                for item_data in card_group:
                    if len(items) >= limit:
                        break
                    
                    desc = item_data.get('desc', '')
                    if not desc:
                        continue
                    
                    # 提取热搜信息
                    title = desc
                    content = item_data.get('desc_extr', desc)
                    
                    # 解析互动数据
                    engagement = {}
                    if 'icon_desc' in item_data:
                        # 尝试从icon_desc中提取热度信息
                        icon_desc = item_data['icon_desc']
                        if '万' in icon_desc:
                            try:
                                hot_value = float(icon_desc.replace('万', '')) * 10000
                                engagement['hot_value'] = int(hot_value)
                            except:
                                pass
                    
                    item = ContentItem(
                        title=title,
                        content=content,
                        platform=self.platform_name,
                        url=item_data.get('scheme', ''),
                        engagement=engagement,
                        keywords=self._extract_keywords(title + ' ' + content),
                        category='热搜'
                    )
                    
                    if await self.validate_content(item):
                        items.append(item)
            
            return items
            
        except Exception as e:
            print(f"微博热搜采集失败: {e}")
            return []
    
    async def scrape_by_keywords(self, keywords: List[str], limit: int = 50) -> List[ContentItem]:
        """根据关键词采集微博内容"""
        try:
            all_items = []
            
            for keyword in keywords:
                if len(all_items) >= limit:
                    break
                
                # 微博搜索API
                encoded_keyword = quote(keyword)
                url = f"{self.api_base}/container/getIndex?containerid=100103type%3D1%26q%3D{encoded_keyword}"
                
                response = await self._make_request(url)
                if not response:
                    continue
                
                data = await response.json()
                
                if not data.get('ok') or not data.get('data', {}).get('cards'):
                    continue
                
                cards = data['data']['cards']
                
                for card in cards:
                    if len(all_items) >= limit:
                        break
                    
                    if card.get('card_type') != 9:  # 微博卡片类型
                        continue
                    
                    mblog = card.get('mblog', {})
                    if not mblog:
                        continue
                    
                    # 提取微博信息
                    title = self._clean_text(mblog.get('text', ''))[:100] + '...'
                    content = self._clean_text(mblog.get('text', ''))
                    author = mblog.get('user', {}).get('screen_name', '')
                    
                    # 解析发布时间
                    created_at = mblog.get('created_at', '')
                    publish_time = self._parse_weibo_time(created_at)
                    
                    # 解析互动数据
                    engagement = {
                        'like_count': mblog.get('attitudes_count', 0),
                        'share_count': mblog.get('reposts_count', 0),
                        'comment_count': mblog.get('comments_count', 0)
                    }
                    
                    # 构建微博链接
                    mid = mblog.get('mid', '')
                    url = f"https://weibo.com/{mblog.get('user', {}).get('id', '')}/{mid}" if mid else ""
                    
                    item = ContentItem(
                        title=title,
                        content=content,
                        author=author,
                        platform=self.platform_name,
                        url=url,
                        publish_time=publish_time,
                        engagement=engagement,
                        keywords=self._extract_keywords(content),
                        category='搜索结果'
                    )
                    
                    if await self.validate_content(item):
                        all_items.append(item)
            
            return all_items[:limit]
            
        except Exception as e:
            print(f"微博关键词采集失败: {e}")
            return []
    
    def _parse_weibo_time(self, time_str: str) -> Optional[datetime]:
        """解析微博时间格式"""
        if not time_str:
            return None
        
        try:
            # 微博时间格式: "Wed Oct 25 15:30:45 +0800 2023"
            import time
            from datetime import datetime
            
            # 移除时区信息
            time_str = re.sub(r'\s\+\d{4}', '', time_str)
            
            # 解析时间
            time_struct = time.strptime(time_str, "%a %b %d %H:%M:%S %Y")
            return datetime(*time_struct[:6])
            
        except Exception as e:
            print(f"微博时间解析失败: {e}")
            return None
    
    async def scrape_user_posts(self, user_id: str, limit: int = 20) -> List[ContentItem]:
        """采集指定用户的微博"""
        try:
            url = f"{self.api_base}/container/getIndex?containerid=107603{user_id}"
            
            response = await self._make_request(url)
            if not response:
                return []
            
            data = await response.json()
            
            if not data.get('ok') or not data.get('data', {}).get('cards'):
                return []
            
            items = []
            cards = data['data']['cards']
            
            for card in cards[:limit]:
                if card.get('card_type') != 9:
                    continue
                
                mblog = card.get('mblog', {})
                if not mblog:
                    continue
                
                # 提取微博信息
                title = self._clean_text(mblog.get('text', ''))[:100] + '...'
                content = self._clean_text(mblog.get('text', ''))
                author = mblog.get('user', {}).get('screen_name', '')
                
                # 解析发布时间
                created_at = mblog.get('created_at', '')
                publish_time = self._parse_weibo_time(created_at)
                
                # 解析互动数据
                engagement = {
                    'like_count': mblog.get('attitudes_count', 0),
                    'share_count': mblog.get('reposts_count', 0),
                    'comment_count': mblog.get('comments_count', 0)
                }
                
                item = ContentItem(
                    title=title,
                    content=content,
                    author=author,
                    platform=self.platform_name,
                    publish_time=publish_time,
                    engagement=engagement,
                    keywords=self._extract_keywords(content),
                    category='用户微博'
                )
                
                if await self.validate_content(item):
                    items.append(item)
            
            return items
            
        except Exception as e:
            print(f"微博用户内容采集失败: {e}")
            return []
    
    async def get_hot_topics(self, limit: int = 10) -> List[str]:
        """获取微博热门话题"""
        try:
            # 微博话题榜API
            url = f"{self.api_base}/container/getIndex?containerid=106003type%3D25%26t%3D3%26disable_hot%3D1%26filter_type%3Dtopic"
            
            response = await self._make_request(url)
            if not response:
                return []
            
            data = await response.json()
            
            if not data.get('ok') or not data.get('data', {}).get('cards'):
                return []
            
            topics = []
            cards = data['data']['cards']
            
            for card in cards[:limit]:
                if card.get('card_type') != 9:
                    continue
                
                card_group = card.get('card_group', [])
                for item_data in card_group:
                    if len(topics) >= limit:
                        break
                    
                    desc = item_data.get('desc', '')
                    if desc and desc not in topics:
                        topics.append(desc)
            
            return topics
            
        except Exception as e:
            print(f"微博热门话题获取失败: {e}")
            return []