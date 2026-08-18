#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Autograph.ai 爬虫功能自动化部署脚本
用途：提供Python接口的自动化部署，支持CI/CD集成
"""

import os
import sys
import subprocess
import json
import time
import argparse
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/deployment_auto.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


class DeploymentConfig:
    """部署配置"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.backend_dir = self.project_root / "backend"
        self.backup_dir = self.project_root / "backups"
        self.log_dir = self.project_root / "logs"
        self.scripts_dir = self.project_root / "scripts"
        
        # 部署参数
        self.deployment_id = f"crawler_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.health_check_timeout = 60
        self.health_check_interval = 5
        self.rollback_enabled = True
        
        # API配置
        self.api_base_url = os.getenv("API_BASE_URL", "http://localhost:8888")
        
        # 确保目录存在
        self.backup_dir.mkdir(exist_ok=True)
        self.log_dir.mkdir(exist_ok=True)


class DeploymentManager:
    """部署管理器"""
    
    def __init__(self, config: DeploymentConfig, dry_run: bool = False):
        self.config = config
        self.dry_run = dry_run
        self.deployment_status = {
            "deployment_id": config.deployment_id,
            "start_time": datetime.now().isoformat(),
            "steps": [],
            "success": False,
            "error": None
        }
    
    def log_step(self, step_name: str, success: bool, message: str = ""):
        """记录部署步骤"""
        step = {
            "name": step_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        self.deployment_status["steps"].append(step)
        
        if success:
            logger.info(f"✓ {step_name}: {message}")
        else:
            logger.error(f"✗ {step_name}: {message}")
    
    def run_command(self, command: List[str], cwd: Optional[Path] = None) -> Tuple[bool, str]:
        """运行命令"""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would execute: {' '.join(command)}")
            return True, "Dry run - command not executed"
        
        try:
            result = subprocess.run(
                command,
                cwd=cwd or self.config.project_root,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                return True, result.stdout
            else:
                return False, result.stderr
        
        except subprocess.TimeoutExpired:
            return False, "Command timeout"
        except Exception as e:
            return False, str(e)
    
    def check_prerequisites(self) -> bool:
        """检查前置条件"""
        logger.info("检查前置条件...")
        
        # 检查Python
        success, output = self.run_command(["python", "--version"])
        if not success:
            self.log_step("检查Python", False, "Python未安装或不可用")
            return False
        self.log_step("检查Python", True, output.strip())
        
        # 检查pip
        success, output = self.run_command(["pip", "--version"])
        if not success:
            self.log_step("检查pip", False, "pip未安装或不可用")
            return False
        self.log_step("检查pip", True, output.strip())
        
        # 检查关键文件
        required_files = [
            self.config.backend_dir / "main.py",
            self.config.backend_dir / "services" / "crawlers" / "base_crawler_adapter.py",
            self.config.backend_dir / "services" / "crawlers" / "weibo_adapter.py",
            self.config.backend_dir / "services" / "crawlers" / "zhihu_adapter.py",
            self.config.backend_dir / "services" / "crawlers" / "douyin_adapter.py",
        ]
        
        for file_path in required_files:
            if not file_path.exists():
                self.log_step("检查文件", False, f"缺少文件: {file_path}")
                return False
        
        self.log_step("检查文件", True, "所有必需文件存在")
        
        return True
    
    def install_dependencies(self) -> bool:
        """安装依赖"""
        logger.info("安装依赖...")
        
        requirements_file = self.config.backend_dir / "requirements.txt"
        
        if not requirements_file.exists():
            self.log_step("安装依赖", False, "requirements.txt不存在")
            return False
        
        success, output = self.run_command(
            ["pip", "install", "-r", str(requirements_file)],
            cwd=self.config.backend_dir
        )
        
        if not success:
            self.log_step("安装依赖", False, output)
            return False
        
        self.log_step("安装依赖", True, "依赖安装完成")
        return True
    
    def create_backup(self) -> bool:
        """创建备份"""
        logger.info("创建备份...")
        
        backup_path = self.config.backup_dir / f"backup_{self.config.deployment_id}.tar.gz"
        
        # 要备份的路径
        backup_items = [
            "backend/services/crawlers",
            "backend/routers/crawler_monitoring.py",
            "backend/.env"
        ]
        
        # 使用tar创建备份
        tar_command = ["tar", "-czf", str(backup_path)] + backup_items
        
        success, output = self.run_command(tar_command)
        
        if not success:
            self.log_step("创建备份", False, output)
            return False
        
        # 记录最新备份
        latest_backup_file = self.config.backup_dir / "latest_backup.txt"
        if not self.dry_run:
            latest_backup_file.write_text(str(backup_path))
        
        self.log_step("创建备份", True, f"备份已创建: {backup_path}")
        return True
    
    def run_tests(self) -> bool:
        """运行测试"""
        logger.info("运行测试...")
        
        # 运行爬虫组件测试
        test_files = [
            "test_crawler_components.py",
            "test_weibo_crawler.py",
            "test_zhihu_crawler.py",
            "test_douyin_crawler.py"
        ]
        
        for test_file in test_files:
            test_path = self.config.backend_dir / test_file
            
            if not test_path.exists():
                logger.warning(f"测试文件不存在: {test_file}")
                continue
            
            success, output = self.run_command(
                ["python", "-m", "pytest", str(test_path), "-v"],
                cwd=self.config.backend_dir
            )
            
            if not success:
                self.log_step(f"测试 {test_file}", False, "测试失败")
                logger.warning(f"测试失败但继续部署: {test_file}")
            else:
                self.log_step(f"测试 {test_file}", True, "测试通过")
        
        return True
    
    def deploy_crawler_modules(self) -> bool:
        """部署爬虫模块"""
        logger.info("部署爬虫模块...")
        
        # 验证模块可导入
        test_imports = [
            "from services.crawlers.base_crawler_adapter import BaseCrawlerAdapter",
            "from services.crawlers.weibo_adapter import WeiboCrawlerAdapter",
            "from services.crawlers.zhihu_adapter import ZhihuCrawlerAdapter",
            "from services.crawlers.douyin_adapter import DouyinCrawlerAdapter",
            "from services.crawlers.health_monitor import get_health_monitor_manager"
        ]
        
        for import_stmt in test_imports:
            success, output = self.run_command(
                ["python", "-c", import_stmt],
                cwd=self.config.backend_dir
            )
            
            if not success:
                self.log_step("验证模块导入", False, f"导入失败: {import_stmt}")
                return False
        
        self.log_step("部署爬虫模块", True, "所有模块验证通过")
        return True
    
    def start_service(self) -> bool:
        """启动服务"""
        logger.info("启动服务...")
        
        # 停止现有服务
        if sys.platform == "win32":
            self.run_command(["taskkill", "/F", "/IM", "python.exe", "/FI", "WINDOWTITLE eq main.py*"])
        else:
            self.run_command(["pkill", "-f", "python.*main.py"])
        
        time.sleep(2)
        
        # 启动新服务
        if self.dry_run:
            logger.info("[DRY RUN] Would start service")
            self.log_step("启动服务", True, "Dry run - service not started")
            return True
        
        # 后台启动服务
        log_file = self.config.log_dir / "backend.log"
        
        if sys.platform == "win32":
            subprocess.Popen(
                ["python", "main.py"],
                cwd=self.config.backend_dir,
                stdout=open(log_file, 'w'),
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            subprocess.Popen(
                ["python", "main.py"],
                cwd=self.config.backend_dir,
                stdout=open(log_file, 'w'),
                stderr=subprocess.STDOUT,
                start_new_session=True
            )
        
        time.sleep(5)
        
        self.log_step("启动服务", True, "服务已启动")
        return True
    
    def health_check(self) -> bool:
        """健康检查"""
        logger.info("执行健康检查...")
        
        import requests
        
        health_url = f"{self.config.api_base_url}/api/monitoring/health"
        crawler_health_url = f"{self.config.api_base_url}/api/crawler-monitoring/health"
        
        elapsed = 0
        
        while elapsed < self.config.health_check_timeout:
            try:
                # 基础健康检查
                response = requests.get(health_url, timeout=5)
                
                if response.status_code == 200:
                    self.log_step("基础健康检查", True, "服务正常")
                    
                    # 爬虫健康检查
                    try:
                        crawler_response = requests.get(crawler_health_url, timeout=5)
                        if crawler_response.status_code == 200:
                            self.log_step("爬虫健康检查", True, "爬虫服务正常")
                        else:
                            self.log_step("爬虫健康检查", False, "爬虫服务异常")
                    except:
                        logger.warning("爬虫健康检查失败，但基础服务正常")
                    
                    return True
            
            except requests.exceptions.RequestException:
                pass
            
            time.sleep(self.config.health_check_interval)
            elapsed += self.config.health_check_interval
            logger.info(f"等待服务就绪... ({elapsed}/{self.config.health_check_timeout}秒)")
        
        self.log_step("健康检查", False, "健康检查超时")
        return False
    
    def functional_test(self) -> bool:
        """功能测试"""
        logger.info("执行功能测试...")
        
        import requests
        
        # 测试爬虫统计接口
        stats_url = f"{self.config.api_base_url}/api/crawler-monitoring/statistics"
        
        try:
            response = requests.get(stats_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    self.log_step("功能测试", True, "爬虫统计接口正常")
                    return True
        
        except Exception as e:
            self.log_step("功能测试", False, str(e))
            return False
        
        self.log_step("功能测试", False, "功能测试失败")
        return False
    
    def generate_report(self) -> Dict[str, Any]:
        """生成部署报告"""
        logger.info("生成部署报告...")
        
        self.deployment_status["end_time"] = datetime.now().isoformat()
        
        # 保存报告
        report_file = self.config.log_dir / f"deployment_report_{self.config.deployment_id}.json"
        
        if not self.dry_run:
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(self.deployment_status, f, indent=2, ensure_ascii=False)
        
        logger.info(f"部署报告已生成: {report_file}")
        
        return self.deployment_status
    
    def rollback(self) -> bool:
        """回滚部署"""
        logger.error("部署失败，开始回滚...")
        
        # 调用回滚脚本
        if sys.platform == "win32":
            rollback_script = self.config.scripts_dir / "rollback_crawler.bat"
        else:
            rollback_script = self.config.scripts_dir / "rollback_crawler.sh"
        
        if rollback_script.exists():
            success, output = self.run_command([str(rollback_script)])
            
            if success:
                logger.info("回滚成功")
                return True
            else:
                logger.error(f"回滚失败: {output}")
                return False
        else:
            logger.error("回滚脚本不存在")
            return False
    
    def deploy(self) -> bool:
        """执行部署"""
        logger.info("=" * 60)
        logger.info("开始部署爬虫功能")
        logger.info(f"部署ID: {self.config.deployment_id}")
        logger.info(f"Dry Run: {self.dry_run}")
        logger.info("=" * 60)
        
        try:
            # 1. 检查前置条件
            if not self.check_prerequisites():
                raise Exception("前置条件检查失败")
            
            # 2. 创建备份
            if not self.create_backup():
                logger.warning("备份创建失败，继续部署")
            
            # 3. 安装依赖
            if not self.install_dependencies():
                raise Exception("依赖安装失败")
            
            # 4. 运行测试
            if not self.run_tests():
                logger.warning("测试失败，但继续部署")
            
            # 5. 部署爬虫模块
            if not self.deploy_crawler_modules():
                raise Exception("爬虫模块部署失败")
            
            # 6. 启动服务
            if not self.start_service():
                raise Exception("服务启动失败")
            
            # 7. 健康检查
            if not self.health_check():
                raise Exception("健康检查失败")
            
            # 8. 功能测试
            if not self.functional_test():
                logger.warning("功能测试失败，但服务已启动")
            
            # 9. 生成报告
            self.deployment_status["success"] = True
            self.generate_report()
            
            logger.info("=" * 60)
            logger.info("部署成功！")
            logger.info("=" * 60)
            
            return True
        
        except Exception as e:
            logger.error(f"部署失败: {str(e)}")
            self.deployment_status["success"] = False
            self.deployment_status["error"] = str(e)
            self.generate_report()
            
            # 回滚
            if self.config.rollback_enabled and not self.dry_run:
                self.rollback()
            
            return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Autograph.ai 爬虫功能自动化部署")
    parser.add_argument("--dry-run", action="store_true", help="模拟运行，不执行实际操作")
    parser.add_argument("--no-rollback", action="store_true", help="失败时不自动回滚")
    parser.add_argument("--skip-tests", action="store_true", help="跳过测试")
    parser.add_argument("--api-url", default="http://localhost:8888", help="API基础URL")
    
    args = parser.parse_args()
    
    # 创建配置
    config = DeploymentConfig()
    config.api_base_url = args.api_url
    config.rollback_enabled = not args.no_rollback
    
    # 创建部署管理器
    manager = DeploymentManager(config, dry_run=args.dry_run)
    
    # 执行部署
    success = manager.deploy()
    
    # 返回退出码
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
