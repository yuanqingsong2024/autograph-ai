#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
爬虫健康检查工具
用途：检查爬虫系统的健康状态，可用于监控和告警
"""

import sys
import os
import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, List, Tuple

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 配置
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8888")
TIMEOUT = 10
RETRY_COUNT = 3
RETRY_DELAY = 2

# 颜色代码
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


def print_header(text: str):
    """打印标题"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}\n")


def print_success(text: str):
    """打印成功信息"""
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")


def print_warning(text: str):
    """打印警告信息"""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.RESET}")


def print_error(text: str):
    """打印错误信息"""
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")


def print_info(text: str):
    """打印信息"""
    print(f"{Colors.BLUE}ℹ {text}{Colors.RESET}")


def make_request(url: str, method: str = "GET", **kwargs) -> Tuple[bool, Any]:
    """
    发起HTTP请求
    
    Args:
        url: 请求URL
        method: 请求方法
        **kwargs: 其他请求参数
    
    Returns:
        (成功标志, 响应数据或错误信息)
    """
    for attempt in range(RETRY_COUNT):
        try:
            if method == "GET":
                response = requests.get(url, timeout=TIMEOUT, **kwargs)
            elif method == "POST":
                response = requests.post(url, timeout=TIMEOUT, **kwargs)
            else:
                return False, f"不支持的请求方法: {method}"
            
            response.raise_for_status()
            
            try:
                data = response.json()
                return True, data
            except json.JSONDecodeError:
                return True, response.text
        
        except requests.exceptions.Timeout:
            if attempt < RETRY_COUNT - 1:
                time.sleep(RETRY_DELAY)
                continue
            return False, "请求超时"
        
        except requests.exceptions.ConnectionError:
            if attempt < RETRY_COUNT - 1:
                time.sleep(RETRY_DELAY)
                continue
            return False, "连接失败"
        
        except requests.exceptions.HTTPError as e:
            return False, f"HTTP错误: {e.response.status_code}"
        
        except Exception as e:
            return False, f"未知错误: {str(e)}"
    
    return False, "请求失败"


def check_basic_health() -> bool:
    """检查基础健康状态"""
    print_header("基础健康检查")
    
    url = f"{BASE_URL}/api/monitoring/health"
    success, data = make_request(url)
    
    if not success:
        print_error(f"基础健康检查失败: {data}")
        return False
    
    if isinstance(data, dict):
        status = data.get("status", "unknown")
        
        if status == "healthy":
            print_success(f"系统状态: {status}")
        elif status == "degraded":
            print_warning(f"系统状态: {status}")
        else:
            print_error(f"系统状态: {status}")
            return False
        
        # 显示系统信息
        if "system" in data:
            system = data["system"]
            print_info(f"CPU使用率: {system.get('cpu_percent', 0):.1f}%")
            print_info(f"内存使用率: {system.get('memory_percent', 0):.1f}%")
            print_info(f"磁盘使用率: {system.get('disk_percent', 0):.1f}%")
        
        return status in ["healthy", "degraded"]
    
    print_error("无法解析健康检查响应")
    return False


def check_crawler_health() -> bool:
    """检查爬虫健康状态"""
    print_header("爬虫健康检查")
    
    url = f"{BASE_URL}/api/crawler-monitoring/health"
    success, data = make_request(url)
    
    if not success:
        print_error(f"爬虫健康检查失败: {data}")
        return False
    
    if not isinstance(data, dict) or not data.get("success"):
        print_error("爬虫健康检查返回失败")
        return False
    
    platforms_data = data.get("data", {})
    
    if not platforms_data:
        print_warning("未找到任何平台数据")
        return True
    
    all_healthy = True
    
    for platform, status_data in platforms_data.items():
        status = status_data.get("status", "unknown")
        metrics = status_data.get("metrics", {})
        
        success_rate = metrics.get("success_rate", 0)
        avg_response_time = metrics.get("average_response_time", 0)
        
        if status == "healthy":
            print_success(f"{platform}: {status} (成功率: {success_rate:.1f}%, 响应时间: {avg_response_time:.2f}s)")
        elif status == "degraded":
            print_warning(f"{platform}: {status} (成功率: {success_rate:.1f}%, 响应时间: {avg_response_time:.2f}s)")
            all_healthy = False
        else:
            print_error(f"{platform}: {status} (成功率: {success_rate:.1f}%, 响应时间: {avg_response_time:.2f}s)")
            all_healthy = False
        
        # 显示问题
        issues = status_data.get("issues", [])
        if issues:
            for issue in issues:
                print_info(f"  - {issue}")
    
    return all_healthy


def check_crawler_statistics() -> bool:
    """检查爬虫统计信息"""
    print_header("爬虫统计信息")
    
    url = f"{BASE_URL}/api/crawler-monitoring/statistics"
    success, data = make_request(url)
    
    if not success:
        print_error(f"获取统计信息失败: {data}")
        return False
    
    if not isinstance(data, dict) or not data.get("success"):
        print_error("统计信息返回失败")
        return False
    
    stats = data.get("data", {})
    
    total_platforms = stats.get("total_platforms", 0)
    status_counts = stats.get("status_counts", {})
    total_alerts = stats.get("total_active_alerts", 0)
    
    print_info(f"总平台数: {total_platforms}")
    print_info(f"健康平台: {status_counts.get('healthy', 0)}")
    
    if status_counts.get('degraded', 0) > 0:
        print_warning(f"降级平台: {status_counts.get('degraded', 0)}")
    
    if status_counts.get('unhealthy', 0) > 0:
        print_error(f"不健康平台: {status_counts.get('unhealthy', 0)}")
    
    if total_alerts > 0:
        print_warning(f"活跃告警: {total_alerts}")
    else:
        print_success(f"活跃告警: {total_alerts}")
    
    # 显示不健康的平台
    unhealthy_platforms = stats.get("unhealthy_platforms", [])
    if unhealthy_platforms:
        print_error(f"不健康平台列表: {', '.join(unhealthy_platforms)}")
    
    # 显示降级的平台
    degraded_platforms = stats.get("degraded_platforms", [])
    if degraded_platforms:
        print_warning(f"降级平台列表: {', '.join(degraded_platforms)}")
    
    return status_counts.get('unhealthy', 0) == 0


def check_active_alerts() -> bool:
    """检查活跃告警"""
    print_header("活跃告警检查")
    
    url = f"{BASE_URL}/api/crawler-monitoring/alerts/active"
    success, data = make_request(url)
    
    if not success:
        print_error(f"获取告警信息失败: {data}")
        return False
    
    if not isinstance(data, dict) or not data.get("success"):
        print_error("告警信息返回失败")
        return False
    
    alerts_data = data.get("data", {})
    
    if not alerts_data:
        print_success("无活跃告警")
        return True
    
    total_alerts = 0
    critical_alerts = 0
    
    for platform, alerts in alerts_data.items():
        if not alerts:
            continue
        
        total_alerts += len(alerts)
        
        for alert in alerts:
            level = alert.get("alert_level", "unknown")
            message = alert.get("message", "")
            
            if level == "critical":
                critical_alerts += 1
                print_error(f"[{platform}] {level.upper()}: {message}")
            elif level == "error":
                print_error(f"[{platform}] {level.upper()}: {message}")
            elif level == "warning":
                print_warning(f"[{platform}] {level.upper()}: {message}")
            else:
                print_info(f"[{platform}] {level.upper()}: {message}")
    
    if critical_alerts > 0:
        print_error(f"发现 {critical_alerts} 个严重告警")
        return False
    
    if total_alerts > 0:
        print_warning(f"发现 {total_alerts} 个告警")
    
    return True


def check_recent_errors() -> bool:
    """检查最近的错误"""
    print_header("最近错误检查")
    
    url = f"{BASE_URL}/api/crawler-monitoring/logs/recent-errors?hours=1&limit=10"
    success, data = make_request(url)
    
    if not success:
        print_error(f"获取错误日志失败: {data}")
        return False
    
    if not isinstance(data, dict) or not data.get("success"):
        print_error("错误日志返回失败")
        return False
    
    errors = data.get("data", {}).get("errors", [])
    
    if not errors:
        print_success("最近1小时无错误")
        return True
    
    print_warning(f"最近1小时发现 {len(errors)} 个错误")
    
    # 显示前5个错误
    for i, error in enumerate(errors[:5], 1):
        platform = error.get("platform", "unknown")
        message = error.get("message", "")
        timestamp = error.get("timestamp", "")
        
        print_info(f"{i}. [{platform}] {timestamp}")
        print_info(f"   {message}")
    
    if len(errors) > 5:
        print_info(f"   ... 还有 {len(errors) - 5} 个错误")
    
    return len(errors) < 10  # 如果错误少于10个，认为可接受


def generate_health_report() -> Dict[str, Any]:
    """生成健康报告"""
    report = {
        "timestamp": datetime.now().isoformat(),
        "checks": {
            "basic_health": False,
            "crawler_health": False,
            "statistics": False,
            "alerts": False,
            "recent_errors": False
        },
        "overall_status": "unknown"
    }
    
    # 执行各项检查
    report["checks"]["basic_health"] = check_basic_health()
    report["checks"]["crawler_health"] = check_crawler_health()
    report["checks"]["statistics"] = check_crawler_statistics()
    report["checks"]["alerts"] = check_active_alerts()
    report["checks"]["recent_errors"] = check_recent_errors()
    
    # 计算总体状态
    passed_checks = sum(1 for v in report["checks"].values() if v)
    total_checks = len(report["checks"])
    
    if passed_checks == total_checks:
        report["overall_status"] = "healthy"
    elif passed_checks >= total_checks * 0.6:
        report["overall_status"] = "degraded"
    else:
        report["overall_status"] = "unhealthy"
    
    return report


def main():
    """主函数"""
    print_header("Autograph.ai 爬虫健康检查")
    print_info(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print_info(f"API地址: {BASE_URL}")
    
    # 生成健康报告
    report = generate_health_report()
    
    # 显示总体结果
    print_header("检查结果汇总")
    
    for check_name, passed in report["checks"].items():
        if passed:
            print_success(f"{check_name}: 通过")
        else:
            print_error(f"{check_name}: 失败")
    
    print()
    overall_status = report["overall_status"]
    
    if overall_status == "healthy":
        print_success(f"总体状态: {overall_status.upper()}")
        return 0
    elif overall_status == "degraded":
        print_warning(f"总体状态: {overall_status.upper()}")
        return 1
    else:
        print_error(f"总体状态: {overall_status.upper()}")
        return 2


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n检查已取消")
        sys.exit(130)
    except Exception as e:
        print_error(f"检查过程中发生错误: {str(e)}")
        sys.exit(3)
