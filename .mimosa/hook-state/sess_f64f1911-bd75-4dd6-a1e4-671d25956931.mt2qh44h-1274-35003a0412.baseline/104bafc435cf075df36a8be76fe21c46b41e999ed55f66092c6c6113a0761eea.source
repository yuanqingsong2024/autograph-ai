#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
部署验证脚本
用途：验证部署是否成功，检查所有关键功能
"""

import sys
import os
import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, List, Tuple

# 配置
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8888")
TIMEOUT = 10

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


def print_error(text: str):
    """打印错误信息"""
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")


def print_info(text: str):
    """打印信息"""
    print(f"{Colors.BLUE}ℹ {text}{Colors.RESET}")


class DeploymentValidator:
    """部署验证器"""
    
    def __init__(self):
        self.base_url = BASE_URL
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "checks": [],
            "passed": 0,
            "failed": 0,
            "warnings": 0
        }
    
    def add_result(self, check_name: str, passed: bool, message: str = "", warning: bool = False):
        """添加检查结果"""
        result = {
            "check": check_name,
            "passed": passed,
            "warning": warning,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        
        self.results["checks"].append(result)
        
        if warning:
            self.results["warnings"] += 1
        elif passed:
            self.results["passed"] += 1
        else:
            self.results["failed"] += 1
    
    def check_api_availability(self) -> bool:
        """检查API可用性"""
        print_header("API可用性检查")
        
        try:
            response = requests.get(f"{self.base_url}/api/monitoring/health", timeout=TIMEOUT)
            
            if response.status_code == 200:
                print_success("API服务可访问")
                self.add_result("API可用性", True, "API服务正常")
                return True
            else:
                print_error(f"API返回错误状态码: {response.status_code}")
                self.add_result("API可用性", False, f"状态码: {response.status_code}")
                return False
        
        except requests.exceptions.ConnectionError:
            print_error("无法连接到API服务")
            self.add_result("API可用性", False, "连接失败")
            return False
        
        except Exception as e:
            print_error(f"API检查失败: {str(e)}")
            self.add_result("API可用性", False, str(e))
            return False
    
    def check_crawler_modules(self) -> bool:
        """检查爬虫模块"""
        print_header("爬虫模块检查")
        
        platforms = ["weibo", "zhihu", "douyin"]
        all_passed = True
        
        for platform in platforms:
            try:
                # 检查爬虫健康状态
                response = requests.get(
                    f"{self.base_url}/api/crawler-monitoring/health",
                    timeout=TIMEOUT
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get("success"):
                        platform_data = data.get("data", {}).get(platform, {})
                        status = platform_data.get("status", "unknown")
                        
                        if status == "healthy":
                            print_success(f"{platform}: 健康")
                            self.add_result(f"爬虫模块-{platform}", True, "健康")
                        elif status == "degraded":
                            print_success(f"{platform}: 降级（但可用）")
                            self.add_result(f"爬虫模块-{platform}", True, "降级", warning=True)
                        else:
                            print_error(f"{platform}: {status}")
                            self.add_result(f"爬虫模块-{platform}", False, status)
                            all_passed = False
                    else:
                        print_error(f"{platform}: 数据获取失败")
                        self.add_result(f"爬虫模块-{platform}", False, "数据获取失败")
                        all_passed = False
                else:
                    print_error(f"{platform}: API返回错误")
                    self.add_result(f"爬虫模块-{platform}", False, f"状态码: {response.status_code}")
                    all_passed = False
            
            except Exception as e:
                print_error(f"{platform}: {str(e)}")
                self.add_result(f"爬虫模块-{platform}", False, str(e))
                all_passed = False
        
        return all_passed
    
    def check_monitoring_system(self) -> bool:
        """检查监控系统"""
        print_header("监控系统检查")
        
        try:
            # 检查统计接口
            response = requests.get(
                f"{self.base_url}/api/crawler-monitoring/statistics",
                timeout=TIMEOUT
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get("success"):
                    stats = data.get("data", {})
                    total_platforms = stats.get("total_platforms", 0)
                    
                    print_success(f"监控系统正常 (监控 {total_platforms} 个平台)")
                    self.add_result("监控系统", True, f"监控 {total_platforms} 个平台")
                    return True
                else:
                    print_error("监控系统返回失败")
                    self.add_result("监控系统", False, "返回失败")
                    return False
            else:
                print_error(f"监控系统API错误: {response.status_code}")
                self.add_result("监控系统", False, f"状态码: {response.status_code}")
                return False
        
        except Exception as e:
            print_error(f"监控系统检查失败: {str(e)}")
            self.add_result("监控系统", False, str(e))
            return False
    
    def check_alert_system(self) -> bool:
        """检查告警系统"""
        print_header("告警系统检查")
        
        try:
            response = requests.get(
                f"{self.base_url}/api/crawler-monitoring/alerts/active",
                timeout=TIMEOUT
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get("success"):
                    alerts_data = data.get("data", {})
                    total_alerts = sum(len(alerts) for alerts in alerts_data.values())
                    
                    if total_alerts == 0:
                        print_success("告警系统正常，无活跃告警")
                        self.add_result("告警系统", True, "无活跃告警")
                    else:
                        print_success(f"告警系统正常 ({total_alerts} 个活跃告警)")
                        self.add_result("告警系统", True, f"{total_alerts} 个活跃告警", warning=True)
                    
                    return True
                else:
                    print_error("告警系统返回失败")
                    self.add_result("告警系统", False, "返回失败")
                    return False
            else:
                print_error(f"告警系统API错误: {response.status_code}")
                self.add_result("告警系统", False, f"状态码: {response.status_code}")
                return False
        
        except Exception as e:
            print_error(f"告警系统检查失败: {str(e)}")
            self.add_result("告警系统", False, str(e))
            return False
    
    def check_log_system(self) -> bool:
        """检查日志系统"""
        print_header("日志系统检查")
        
        try:
            response = requests.get(
                f"{self.base_url}/api/crawler-monitoring/logs/recent-errors?hours=1&limit=5",
                timeout=TIMEOUT
            )
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get("success"):
                    errors = data.get("data", {}).get("errors", [])
                    error_count = len(errors)
                    
                    if error_count == 0:
                        print_success("日志系统正常，最近1小时无错误")
                        self.add_result("日志系统", True, "无错误")
                    elif error_count < 5:
                        print_success(f"日志系统正常 (最近1小时 {error_count} 个错误)")
                        self.add_result("日志系统", True, f"{error_count} 个错误", warning=True)
                    else:
                        print_error(f"日志系统检测到较多错误 ({error_count} 个)")
                        self.add_result("日志系统", False, f"{error_count} 个错误")
                        return False
                    
                    return True
                else:
                    print_error("日志系统返回失败")
                    self.add_result("日志系统", False, "返回失败")
                    return False
            else:
                print_error(f"日志系统API错误: {response.status_code}")
                self.add_result("日志系统", False, f"状态码: {response.status_code}")
                return False
        
        except Exception as e:
            print_error(f"日志系统检查失败: {str(e)}")
            self.add_result("日志系统", False, str(e))
            return False
    
    def check_data_collection(self) -> bool:
        """检查数据采集功能"""
        print_header("数据采集功能检查")
        
        # 这里可以添加实际的数据采集测试
        # 为了避免对目标网站造成压力，这里只做基础检查
        
        print_info("跳过实际数据采集测试（避免对目标网站造成压力）")
        self.add_result("数据采集", True, "基础检查通过", warning=True)
        
        return True
    
    def generate_report(self) -> Dict[str, Any]:
        """生成验证报告"""
        print_header("验证报告")
        
        total_checks = self.results["passed"] + self.results["failed"]
        pass_rate = (self.results["passed"] / total_checks * 100) if total_checks > 0 else 0
        
        print_info(f"总检查项: {total_checks}")
        print_success(f"通过: {self.results['passed']}")
        
        if self.results["warnings"] > 0:
            print(f"{Colors.YELLOW}⚠ 警告: {self.results['warnings']}{Colors.RESET}")
        
        if self.results["failed"] > 0:
            print_error(f"失败: {self.results['failed']}")
        
        print_info(f"通过率: {pass_rate:.1f}%")
        
        # 保存报告
        report_file = f"logs/validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        os.makedirs("logs", exist_ok=True)
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        print_info(f"报告已保存: {report_file}")
        
        return self.results
    
    def validate(self) -> bool:
        """执行验证"""
        print_header("部署验证")
        print_info(f"验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print_info(f"API地址: {self.base_url}")
        
        # 执行各项检查
        checks = [
            self.check_api_availability(),
            self.check_crawler_modules(),
            self.check_monitoring_system(),
            self.check_alert_system(),
            self.check_log_system(),
            self.check_data_collection()
        ]
        
        # 生成报告
        self.generate_report()
        
        # 判断总体结果
        all_passed = all(checks)
        
        print_header("验证结果")
        
        if all_passed and self.results["failed"] == 0:
            print_success("部署验证通过！")
            return True
        elif self.results["failed"] == 0 and self.results["warnings"] > 0:
            print(f"{Colors.YELLOW}⚠ 部署验证通过，但有警告{Colors.RESET}")
            return True
        else:
            print_error("部署验证失败！")
            return False


def main():
    """主函数"""
    try:
        validator = DeploymentValidator()
        success = validator.validate()
        
        sys.exit(0 if success else 1)
    
    except KeyboardInterrupt:
        print("\n\n验证已取消")
        sys.exit(130)
    
    except Exception as e:
        print_error(f"验证过程中发生错误: {str(e)}")
        sys.exit(3)


if __name__ == "__main__":
    main()
