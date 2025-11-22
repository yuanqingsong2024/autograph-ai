#!/usr/bin/env python3
"""
爬虫监控脚本

用于持续监控爬虫运行状态，适用于灰度发布期间的实时监控。

使用方法:
    python scripts/crawler_monitor.py --interval 60
    python scripts/crawler_monitor.py --interval 300 --alert
"""

import argparse
import asyncio
import time
from datetime import datetime
from typing import Dict, Any
import aiohttp
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


class CrawlerMonitor:
    """爬虫监控类"""
    
    def __init__(self, base_url: str = "http://localhost:8888", interval: int = 60, alert: bool = False):
        self.base_url = base_url
        self.interval = interval
        self.alert = alert
        self.history = []
    
    async def get_health(self) -> Dict[str, Any]:
        """获取健康度"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/api/crawler/health"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {"error": f"HTTP {response.status}"}
        except Exception as e:
            return {"error": str(e)}
    
    async def get_status(self) -> Dict[str, Any]:
        """获取状态"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/api/crawler/status"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return {"error": f"HTTP {response.status}"}
        except Exception as e:
            return {"error": str(e)}
    
    def check_alerts(self, health: Dict[str, Any], status: Dict[str, Any]):
        """检查告警条件"""
        alerts = []
        
        # 检查健康度
        if "overall_health" in health:
            overall = health["overall_health"]
            if overall.get("success_rate", 100) < 95:
                alerts.append(f"⚠️  整体成功率过低: {overall.get('success_rate', 0):.2f}%")
            if overall.get("avg_response_time", 0) > 5:
                alerts.append(f"⚠️  平均响应时间过长: {overall.get('avg_response_time', 0):.2f}秒")
        
        # 检查各平台状态
        if "crawlers" in status:
            for platform, info in status["crawlers"].items():
                if not info.get("enabled"):
                    continue
                
                success_rate = info.get("success_rate", 100)
                if success_rate < 90:
                    alerts.append(f"⚠️  {platform} 成功率过低: {success_rate:.2f}%")
                
                avg_time = info.get("average_response_time", 0)
                if avg_time > 10:
                    alerts.append(f"⚠️  {platform} 响应时间过长: {avg_time:.2f}秒")
        
        return alerts
    
    def display_status(self, health: Dict[str, Any], status: Dict[str, Any]):
        """显示状态"""
        # 清屏（Windows和Unix兼容）
        os.system('cls' if os.name == 'nt' else 'clear')
        
        print("="*80)
        print(f"爬虫监控仪表板 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
        
        # 显示整体健康度
        if "overall_health" in health:
            overall = health["overall_health"]
            print("\n【整体健康度】")
            print(f"  状态: {overall.get('status', 'unknown')}")
            print(f"  成功率: {overall.get('success_rate', 0):.2f}%")
            print(f"  平均响应时间: {overall.get('avg_response_time', 0):.2f}秒")
            print(f"  总请求数: {overall.get('total_requests', 0)}")
        
        # 显示各平台状态
        if "crawlers" in status:
            print("\n【平台状态】")
            for platform, info in status["crawlers"].items():
                enabled = "✓" if info.get("enabled") else "✗"
                success_rate = info.get("success_rate", 0)
                avg_time = info.get("average_response_time", 0)
                total = info.get("total_requests", 0)
                success = info.get("success_count", 0)
                failure = info.get("failure_count", 0)
                
                print(f"\n  {platform.upper()} {enabled}")
                print(f"    成功率: {success_rate:.2f}% ({success}/{total})")
                print(f"    失败数: {failure}")
                print(f"    平均响应: {avg_time:.2f}秒")
                
                last_success = info.get("last_success_time")
                if last_success:
                    print(f"    最后成功: {last_success}")
        
        # 显示告警
        if self.alert:
            alerts = self.check_alerts(health, status)
            if alerts:
                print("\n【告警信息】")
                for alert in alerts:
                    print(f"  {alert}")
            else:
                print("\n【告警信息】")
                print("  ✓ 无告警")
        
        # 显示历史趋势
        if len(self.history) > 1:
            print("\n【趋势分析】")
            prev = self.history[-2]
            curr = self.history[-1]
            
            prev_rate = prev.get("overall_health", {}).get("success_rate", 0)
            curr_rate = curr.get("overall_health", {}).get("success_rate", 0)
            rate_change = curr_rate - prev_rate
            
            if rate_change > 0:
                print(f"  成功率: ↑ +{rate_change:.2f}%")
            elif rate_change < 0:
                print(f"  成功率: ↓ {rate_change:.2f}%")
            else:
                print(f"  成功率: → 持平")
        
        print("\n" + "="*80)
        print(f"下次更新: {self.interval}秒后 (按 Ctrl+C 退出)")
        print("="*80)
    
    async def run(self):
        """运行监控"""
        print("启动爬虫监控...")
        print(f"监控间隔: {self.interval}秒")
        print(f"告警功能: {'启用' if self.alert else '禁用'}")
        print("\n按 Ctrl+C 停止监控\n")
        
        try:
            while True:
                # 获取数据
                health = await self.get_health()
                status = await self.get_status()
                
                # 记录历史
                self.history.append({
                    "timestamp": datetime.now().isoformat(),
                    "overall_health": health.get("overall_health", {}),
                    "status": status
                })
                
                # 只保留最近10条记录
                if len(self.history) > 10:
                    self.history.pop(0)
                
                # 显示状态
                self.display_status(health, status)
                
                # 等待下次更新
                await asyncio.sleep(self.interval)
        
        except KeyboardInterrupt:
            print("\n\n监控已停止")
        except Exception as e:
            print(f"\n\n监控异常: {str(e)}")


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="爬虫监控")
    parser.add_argument("--interval", type=int, default=60,
                        help="监控间隔（秒），默认60秒")
    parser.add_argument("--base-url", type=str, default="http://localhost:8888",
                        help="API基础URL")
    parser.add_argument("--alert", action="store_true",
                        help="启用告警检查")
    
    args = parser.parse_args()
    
    monitor = CrawlerMonitor(
        base_url=args.base_url,
        interval=args.interval,
        alert=args.alert
    )
    
    await monitor.run()


if __name__ == "__main__":
    asyncio.run(main())
