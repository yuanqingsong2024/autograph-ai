#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
GSC 集成测试脚本

用于测试 Google Search Console API 连接和功能。

使用方法:
    1. 确保已配置 GSC 凭证 (见 backend/data/gsc_credentials.json)
    2. 运行测试:
       cd backend
       python test_gsc_integration.py
"""

import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

import asyncio
import logging
from datetime import datetime, timedelta

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_credentials():
    """检查 GSC 凭证文件是否存在"""
    print("\n" + "="*60)
    print("📋 检查 GSC 凭证配置")
    print("="*60)

    credentials_path = os.getenv('GSC_CREDENTIALS_PATH', 'backend/data/gsc_credentials.json')

    if not os.path.exists(credentials_path):
        print(f"\n❌ 凭证文件不存在: {credentials_path}")
        print("\n请按以下步骤配置:")
        print("  1. 访问 https://console.cloud.google.com/")
        print("  2. 创建 OAuth 2.0 客户端凭证")
        print("  3. 下载 JSON 文件并保存为:", credentials_path)
        return False

    print(f"✅ 凭证文件存在: {credentials_path}")

    # 验证凭证内容
    import json
    try:
        with open(credentials_path, 'r') as f:
            creds = json.load(f)

        if 'installed' in creds:
            client_info = creds['installed']
            print(f"   客户端 ID: {client_info.get('client_id', 'N/A')[:30]}...")
        elif 'web' in creds:
            client_info = creds['web']
            print(f"   客户端 ID: {client_info.get('client_id', 'N/A')[:30]}...")
        else:
            print("   ⚠️ 凭证格式未知")
            return False

    except json.JSONDecodeError as e:
        print(f"❌ 凭证文件 JSON 格式错误: {e}")
        return False

    return True


async def test_api_connection():
    """测试 API 连接"""
    print("\n" + "="*60)
    print("🔗 测试 API 连接")
    print("="*60)

    from backend.services.google_search_console import GoogleSearchConsoleClient

    client = GoogleSearchConsoleClient()

    # 检查是否有 token
    if not client._has_token():
        print("\n⚠️  未找到授权令牌，需要进行 OAuth 授权")
        print("\n请在浏览器中完成授权...")

        # 启动授权流程
        success = client.authorize()
        if not success:
            print("\n❌ OAuth 授权失败")
            return None

        print("\n✅ OAuth 授权成功")

    # 测试列出网站
    try:
        sites = await client.list_sites()
        print(f"\n✅ 成功连接到 Google Search Console API")
        print(f"   已验证网站数量: {len(sites)}")

        if sites:
            print("\n已验证的网站:")
            for site in sites[:5]:  # 只显示前5个
                print(f"   - {site['site_url']} ({site['permission_level']})")

        return sites
    except Exception as e:
        print(f"\n❌ API 调用失败: {e}")
        return None


async def test_search_analytics(site_url: str):
    """测试搜索分析数据获取"""
    print("\n" + "="*60)
    print(f"📊 测试搜索分析数据 (网站: {site_url})")
    print("="*60)

    from backend.services.google_search_console import GoogleSearchConsoleClient

    client = GoogleSearchConsoleClient()

    # 获取过去 7 天的数据
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')

    try:
        # 获取按查询的搜索分析数据
        data = await client.get_searchanalytics(
            site_url=site_url,
            start_date=start_date,
            end_date=end_date,
            dimensions=['query'],
            row_limit=10
        )

        print(f"\n✅ 成功获取搜索分析数据")
        print(f"   时间范围: {start_date} 至 {end_date}")
        print(f"   返回记录数: {len(data)}")

        if data:
            print("\n热门查询 (Top 10):")
            print("-" * 70)
            print(f"{'查询':<30} {'点击':>8} {'展示':>10} {'CTR':>8} {'排名':>8}")
            print("-" * 70)

            for row in data[:10]:
                keys = row.get('keys', [''])
                query = keys[0] if keys else 'N/A'
                clicks = row.get('clicks', 0)
                impressions = row.get('impressions', 0)
                ctr = row.get('ctr', 0) * 100
                position = row.get('position', 0)

                print(f"{query[:28]:<30} {clicks:>8} {impressions:>10} {ctr:>7.2f}% {position:>8.1f}")

        return data

    except Exception as e:
        print(f"\n❌ 获取搜索分析数据失败: {e}")
        return None


async def test_url_analysis(site_url: str):
    """测试 URL 分析功能"""
    print("\n" + "="*60)
    print(f"🔍 测试 URL 分析功能")
    print("="*60)

    from backend.services.google_search_console import GoogleSearchConsoleClient

    client = GoogleSearchConsoleClient()

    # 获取按页面的搜索分析数据
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')

    try:
        data = await client.get_searchanalytics(
            site_url=site_url,
            start_date=start_date,
            end_date=end_date,
            dimensions=['page'],
            row_limit=5
        )

        print(f"\n✅ 成功获取页面分析数据")
        print(f"   时间范围: {start_date} 至 {end_date}")

        if data:
            print("\n表现最佳的页面 (Top 5):")
            print("-" * 70)

            for i, row in enumerate(data[:5], 1):
                keys = row.get('keys', [''])
                page = keys[0] if keys else 'N/A'
                clicks = row.get('clicks', 0)
                impressions = row.get('impressions', 0)
                ctr = row.get('ctr', 0) * 100
                position = row.get('position', 0)

                # 截断长 URL
                display_page = page[:50] + "..." if len(page) > 50 else page
                print(f"{i}. {display_page}")
                print(f"   点击: {clicks:,} | 展示: {impressions:,} | CTR: {ctr:.2f}% | 排名: {position:.1f}")

        return data

    except Exception as e:
        print(f"\n❌ 获取页面分析数据失败: {e}")
        return None


async def test_trends_analysis(site_url: str):
    """测试趋势分析功能"""
    print("\n" + "="*60)
    print(f"📈 测试趋势分析功能")
    print("="*60)

    from backend.services.google_search_console import GoogleSearchConsoleClient

    client = GoogleSearchConsoleClient()

    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=28)).strftime('%Y-%m-%d')

    try:
        data = await client.get_searchanalytics(
            site_url=site_url,
            start_date=start_date,
            end_date=end_date,
            dimensions=['date'],
            row_limit=100
        )

        print(f"\n✅ 成功获取趋势数据")
        print(f"   时间范围: {start_date} 至 {end_date}")

        if data:
            # 计算总点击和展示
            total_clicks = sum(row.get('clicks', 0) for row in data)
            total_impressions = sum(row.get('impressions', 0) for row in data)

            # 计算平均 CTR 和排名
            avg_ctr = sum(row.get('ctr', 0) for row in data) / len(data) * 100
            avg_position = sum(row.get('position', 0) for row in data) / len(data)

            print(f"\n28天趋势汇总:")
            print("-" * 50)
            print(f"   总点击量:     {total_clicks:,}")
            print(f"   总展示量:     {total_impressions:,}")
            print(f"   平均 CTR:     {avg_ctr:.2f}%")
            print(f"   平均排名:     {avg_position:.1f}")

            # 显示最近7天的数据
            print(f"\n最近7天数据:")
            print("-" * 50)
            print(f"{'日期':<12} {'点击':>10} {'展示':>12} {'CTR':>8} {'排名':>8}")
            print("-" * 50)

            for row in data[-7:]:
                keys = row.get('keys', [''])
                date = keys[0] if keys else 'N/A'
                clicks = row.get('clicks', 0)
                impressions = row.get('impressions', 0)
                ctr = row.get('ctr', 0) * 100
                position = row.get('position', 0)

                print(f"{date:<12} {clicks:>10,} {impressions:>12,} {ctr:>7.2f}% {position:>8.1f}")

        return data

    except Exception as e:
        print(f"\n❌ 获取趋势数据失败: {e}")
        return None


async def main():
    """主测试流程"""
    print("\n" + "="*60)
    print("🚀 Google Search Console 集成测试")
    print("="*60)

    # 1. 检查凭证
    if not check_credentials():
        print("\n" + "="*60)
        print("⚠️  配置不完整，请先完成 GSC 凭证配置")
        print("   详细说明见: docs/GSC_INTEGRATION.md")
        print("="*60)
        return

    # 2. 测试 API 连接
    sites = await test_api_connection()
    if not sites:
        return

    # 如果有验证的网站，测试各项功能
    if sites:
        # 使用第一个网站进行测试
        site_url = sites[0]['site_url']

        # 测试搜索分析
        await test_search_analytics(site_url)

        # 测试 URL 分析
        await test_url_analysis(site_url)

        # 测试趋势分析
        await test_trends_analysis(site_url)

    # 打印总结
    print("\n" + "="*60)
    print("📝 测试总结")
    print("="*60)
    print("✅ Google Search Console 集成测试完成!")
    print("\n后续步骤:")
    print("  1. 启动后端服务: cd backend && python main.py")
    print("  2. 访问 API 文档: http://localhost:8888/docs")
    print("  3. 查看 GSC OAuth 端点: /api/v1/gsc/connect")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
