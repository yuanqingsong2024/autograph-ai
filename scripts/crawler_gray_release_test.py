#!/usr/bin/env python3
"""
爬虫灰度发布测试脚本

用于自动化测试爬虫功能的各个阶段，监控运行状态和性能指标。

使用方法:
    python scripts/crawler_gray_release_test.py --stage 1
    python scripts/crawler_gray_release_test.py --stage 2
    python scripts/crawler_gray_release_test.py --stage 3
"""

import argparse
import asyncio
import time
import json
from datetime import datetime
from typing import Dict, List, Any
import aiohttp
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


class GrayReleaseTest:
    """灰度发布测试类"""
    
    def __init__(self, base_url: str = "http://localhost:8888"):
        self.base_url = base_url
        self.results = {
            "start_time": datetime.now().isoformat(),
            "tests": [],
            "summary": {}
        }
    
    async def test_connection(self, platform: str) -> Dict[str, Any]:
        """测试爬虫连接"""
        print(f"\n测试 {platform} 爬虫连接...")
        
        start_time = time.time()
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/api/data-collection/test/{platform}"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                    elapsed = time.time() - start_time
                    
                    if response.status == 200:
                        data = await response.json()
                        print(f"✓ {platform} 连接成功 (耗时: {elapsed:.2f}秒)")
                        return {
                            "platform": platform,
                            "test": "connection",
                            "success": True,
                            "elapsed": elapsed,
                            "data": data
                        }
                    else:
                        print(f"✗ {platform} 连接失败: HTTP {response.status}")
                        return {
                            "platform": platform,
                            "test": "connection",
                            "success": False,
                            "elapsed": elapsed,
                            "error": f"HTTP {response.status}"
                        }
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"✗ {platform} 连接异常: {str(e)}")
            return {
                "platform": platform,
                "test": "connection",
                "success": False,
                "elapsed": elapsed,
                "error": str(e)
            }
    
    async def test_collect(self, platform: str, count: int = 20) -> Dict[str, Any]:
        """测试数据采集"""
        print(f"\n测试 {platform} 数据采集...")
        
        start_time = time.time()
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/api/data-collection/collect"
                params = {"platform": platform, "count": count}
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=60)) as response:
                    elapsed = time.time() - start_time
                    
                    if response.status == 200:
                        data = await response.json()
                        item_count = len(data.get("items", []))
                        print(f"✓ {platform} 采集成功: {item_count}条数据 (耗时: {elapsed:.2f}秒)")
                        return {
                            "platform": platform,
                            "test": "collect",
                            "success": True,
                            "elapsed": elapsed,
                            "item_count": item_count,
                            "data": data
                        }
                    else:
                        print(f"✗ {platform} 采集失败: HTTP {response.status}")
                        return {
                            "platform": platform,
                            "test": "collect",
                            "success": False,
                            "elapsed": elapsed,
                            "error": f"HTTP {response.status}"
                        }
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"✗ {platform} 采集异常: {str(e)}")
            return {
                "platform": platform,
                "test": "collect",
                "success": False,
                "elapsed": elapsed,
                "error": str(e)
            }
    
    async def test_concurrent_collect(self, platforms: List[str]) -> Dict[str, Any]:
        """测试并发采集"""
        print(f"\n测试并发采集: {', '.join(platforms)}...")
        
        start_time = time.time()
        try:
            tasks = [self.test_collect(platform) for platform in platforms]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            elapsed = time.time() - start_time
            
            success_count = sum(1 for r in results if isinstance(r, dict) and r.get("success"))
            print(f"✓ 并发采集完成: {success_count}/{len(platforms)} 成功 (总耗时: {elapsed:.2f}秒)")
            
            return {
                "test": "concurrent_collect",
                "platforms": platforms,
                "success": success_count == len(platforms),
                "elapsed": elapsed,
                "success_count": success_count,
                "total_count": len(platforms),
                "results": results
            }
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"✗ 并发采集异常: {str(e)}")
            return {
                "test": "concurrent_collect",
                "platforms": platforms,
                "success": False,
                "elapsed": elapsed,
                "error": str(e)
            }
    
    async def get_crawler_status(self) -> Dict[str, Any]:
        """获取爬虫状态"""
        print("\n获取爬虫状态...")
        
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/api/crawler/status"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        print("✓ 状态获取成功")
                        return data
                    else:
                        print(f"✗ 状态获取失败: HTTP {response.status}")
                        return {}
        except Exception as e:
            print(f"✗ 状态获取异常: {str(e)}")
            return {}
    
    async def get_crawler_health(self) -> Dict[str, Any]:
        """获取爬虫健康度"""
        print("\n获取爬虫健康度...")
        
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/api/crawler/health"
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        print("✓ 健康度获取成功")
                        return data
                    else:
                        print(f"✗ 健康度获取失败: HTTP {response.status}")
                        return {}
        except Exception as e:
            print(f"✗ 健康度获取异常: {str(e)}")
            return {}
    
    async def run_stage_1(self):
        """阶段1: 单平台测试（微博）"""
        print("\n" + "="*60)
        print("阶段1: 单平台测试（微博）")
        print("="*60)
        
        # 测试连接
        result = await self.test_connection("weibo")
        self.results["tests"].append(result)
        
        # 测试采集
        result = await self.test_collect("weibo", 20)
        self.results["tests"].append(result)
        
        # 获取状态
        status = await self.get_crawler_status()
        self.results["status"] = status
        
        # 获取健康度
        health = await self.get_crawler_health()
        self.results["health"] = health
        
        # 生成报告
        self._generate_report("stage_1")
    
    async def run_stage_2(self):
        """阶段2: 双平台测试（微博 + 知乎）"""
        print("\n" + "="*60)
        print("阶段2: 双平台测试（微博 + 知乎）")
        print("="*60)
        
        # 测试连接
        for platform in ["weibo", "zhihu"]:
            result = await self.test_connection(platform)
            self.results["tests"].append(result)
        
        # 测试单独采集
        for platform in ["weibo", "zhihu"]:
            result = await self.test_collect(platform, 20)
            self.results["tests"].append(result)
        
        # 测试并发采集
        result = await self.test_concurrent_collect(["weibo", "zhihu"])
        self.results["tests"].append(result)
        
        # 获取状态和健康度
        self.results["status"] = await self.get_crawler_status()
        self.results["health"] = await self.get_crawler_health()
        
        # 生成报告
        self._generate_report("stage_2")
    
    async def run_stage_3(self):
        """阶段3: 全平台测试（微博 + 知乎 + 抖音）"""
        print("\n" + "="*60)
        print("阶段3: 全平台测试（微博 + 知乎 + 抖音）")
        print("="*60)
        
        platforms = ["weibo", "zhihu", "douyin"]
        
        # 测试连接
        for platform in platforms:
            result = await self.test_connection(platform)
            self.results["tests"].append(result)
        
        # 测试单独采集
        for platform in platforms:
            result = await self.test_collect(platform, 20)
            self.results["tests"].append(result)
        
        # 测试并发采集
        result = await self.test_concurrent_collect(platforms)
        self.results["tests"].append(result)
        
        # 获取状态和健康度
        self.results["status"] = await self.get_crawler_status()
        self.results["health"] = await self.get_crawler_health()
        
        # 生成报告
        self._generate_report("stage_3")
    
    def _generate_report(self, stage: str):
        """生成测试报告"""
        print("\n" + "="*60)
        print(f"测试报告 - {stage}")
        print("="*60)
        
        # 统计成功率
        total_tests = len(self.results["tests"])
        success_tests = sum(1 for t in self.results["tests"] if t.get("success"))
        success_rate = (success_tests / total_tests * 100) if total_tests > 0 else 0
        
        print(f"\n总测试数: {total_tests}")
        print(f"成功数: {success_tests}")
        print(f"失败数: {total_tests - success_tests}")
        print(f"成功率: {success_rate:.2f}%")
        
        # 统计响应时间
        elapsed_times = [t.get("elapsed", 0) for t in self.results["tests"] if "elapsed" in t]
        if elapsed_times:
            avg_elapsed = sum(elapsed_times) / len(elapsed_times)
            max_elapsed = max(elapsed_times)
            print(f"\n平均响应时间: {avg_elapsed:.2f}秒")
            print(f"最大响应时间: {max_elapsed:.2f}秒")
        
        # 验收标准检查
        print("\n验收标准检查:")
        print(f"{'✓' if success_rate >= 95 else '✗'} 成功率 >= 95% (当前: {success_rate:.2f}%)")
        if elapsed_times:
            print(f"{'✓' if avg_elapsed < 5 else '✗'} 平均响应时间 < 5秒 (当前: {avg_elapsed:.2f}秒)")
        
        # 保存报告
        self.results["end_time"] = datetime.now().isoformat()
        self.results["summary"] = {
            "total_tests": total_tests,
            "success_tests": success_tests,
            "success_rate": success_rate,
            "avg_elapsed": avg_elapsed if elapsed_times else 0,
            "max_elapsed": max_elapsed if elapsed_times else 0
        }
        
        report_file = f"reports/crawler_gray_release_{stage}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        os.makedirs("reports", exist_ok=True)
        with open(report_file, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        
        print(f"\n报告已保存: {report_file}")
        
        # 判断是否通过
        passed = success_rate >= 95 and (not elapsed_times or avg_elapsed < 5)
        if passed:
            print("\n✓ 测试通过！可以进入下一阶段。")
        else:
            print("\n✗ 测试未通过，请检查问题后重试。")
        
        return passed


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="爬虫灰度发布测试")
    parser.add_argument("--stage", type=int, choices=[1, 2, 3], required=True,
                        help="测试阶段: 1=单平台, 2=双平台, 3=全平台")
    parser.add_argument("--base-url", type=str, default="http://localhost:8888",
                        help="API基础URL")
    
    args = parser.parse_args()
    
    tester = GrayReleaseTest(base_url=args.base_url)
    
    if args.stage == 1:
        await tester.run_stage_1()
    elif args.stage == 2:
        await tester.run_stage_2()
    elif args.stage == 3:
        await tester.run_stage_3()


if __name__ == "__main__":
    asyncio.run(main())
