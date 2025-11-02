#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
平台采集器模块

包含各个平台的具体采集器实现
"""

from .weibo_scraper import WeiboScraper
from .zhihu_scraper import ZhihuScraper
from .baidu_scraper import BaiduScraper

__all__ = ['WeiboScraper', 'ZhihuScraper', 'BaiduScraper']