#!/usr/bin/env python3
"""
生产环境配置验证脚本
用途：验证所有必需的环境变量是否正确配置
"""

import os
import sys
from pathlib import Path
from typing import List, Tuple, Dict
import re

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 尝试加载.env文件
try:
    from dotenv import load_dotenv
    env_path = project_root / "backend" / ".env"
    load_dotenv(env_path)
    print(f"✓ 已加载配置文件: {env_path}")
except ImportError:
    print("⚠ 警告: python-dotenv未安装，将使用系统环境变量")
except Exception as e:
    print(f"✗ 错误: 无法加载配置文件 - {e}")
    sys.exit(1)

print("\n" + "="*60)
print("Autograph.ai 生产环境配置验证")
print("="*60 + "\n")

# 定义配置检查项
class ConfigCheck:
    def __init__(self, name: str, env_var: str, required: bool = True, 
                 validator=None, description: str = ""):
        self.name = name
        self.env_var = env_var
        self.required = required
        self.validator = validator
        self.description = description

def check_not_default(value: str, default_patterns: List[str]) -> Tuple[bool, str]:
    """检查值是否为默认值"""
    for pattern in default_patterns:
        if pattern in value.lower():
            return False, f"仍使用默认值: {pattern}"
    return True, "OK"

def check_url_format(value: str) -> Tuple[bool, str]:
    """检查URL格式"""
    if value.startswith(('http://', 'https://', 'postgresql://', 'sqlite://')):
        return True, "OK"
    return False, "URL格式不正确"

def check_boolean(value: str) -> Tuple[bool, str]:
    """检查布尔值"""
    if value.lower() in ['true', 'false']:
        return True, "OK"
    return False, "应为 true 或 false"

def check_numeric(value: str) -> Tuple[bool, str]:
    """检查数值"""
    try:
        float(value)
        return True, "OK"
    except ValueError:
        return False, "应为数值"

# 配置检查列表
checks = [
    # 核心配置
    ConfigCheck("调试模式", "DEBUG", True, 
                lambda v: (v.lower() == "false", "生产环境必须为 false" if v.lower() != "false" else "OK"),
                "生产环境必须关闭调试模式"),
    
    ConfigCheck("日志级别", "LOG_LEVEL", True,
                lambda v: (v.upper() in ["INFO", "WARNING", "ERROR"], "应为 INFO/WARNING/ERROR"),
                "推荐使用 INFO 级别"),
    
    # 安全密钥
    ConfigCheck("应用密钥", "SECRET_KEY", True,
                lambda v: check_not_default(v, ["your_", "secret_key_here", "change"]),
                "用于应用安全加密"),
    
    ConfigCheck("JWT密钥", "JWT_SECRET_KEY", True,
                lambda v: check_not_default(v, ["your_", "jwt_", "change"]),
                "用于JWT令牌签名"),
    
    ConfigCheck("加密主密钥", "ENCRYPTION_MASTER_KEY", True,
                lambda v: check_not_default(v, ["your_", "encryption_", "change"]),
                "用于API密钥加密存储"),
    
    # 数据库配置
    ConfigCheck("数据库类型", "DATABASE_TYPE", True,
                lambda v: (v.lower() in ["postgresql", "sqlite"], "应为 postgresql 或 sqlite"),
                "推荐生产环境使用 PostgreSQL"),
    
    ConfigCheck("数据库URL", "DATABASE_URL", True,
                check_url_format,
                "数据库连接字符串"),
    
    # Redis配置
    ConfigCheck("Redis启用", "REDIS_ENABLE", False,
                check_boolean,
                "是否启用Redis缓存"),
    
    ConfigCheck("Redis主机", "REDIS_HOST", False,
                None,
                "Redis服务器地址"),
    
    # 数据采集API
    ConfigCheck("聚合数据API密钥", "JUHE_API_KEY", False,
                lambda v: check_not_default(v, ["your_", "api_key_here"]),
                "用于微博、知乎、百度热搜采集"),
    
    ConfigCheck("Jina Reader API密钥", "JINA_READER_API_KEY", False,
                lambda v: check_not_default(v, ["your_", "api_key_here"]),
                "用于智能网页内容提取"),
    
    ConfigCheck("Dify API密钥", "DIFY_API_KEY", False,
                lambda v: check_not_default(v, ["your_", "api_key_here"]),
                "用于AI内容优化"),
    
    # 成本控制
    ConfigCheck("月度成本预算", "MAX_MONTHLY_COST", True,
                check_numeric,
                "API调用月度预算（元）"),
    
    ConfigCheck("成本告警阈值", "COST_ALERT_THRESHOLD", True,
                check_numeric,
                "达到预算百分比时告警"),
    
    # AI模型（至少配置一个）
    ConfigCheck("通义千问API密钥", "DASHSCOPE_API_KEY", False,
                lambda v: check_not_default(v, ["your_", "api_key_here"]),
                "阿里云通义千问"),
    
    ConfigCheck("文心一言API密钥", "WENXIN_API_KEY", False,
                lambda v: check_not_default(v, ["your_", "api_key_here"]),
                "百度文心一言"),
]

# 执行检查
results: Dict[str, List[Tuple[str, str, str]]] = {
    "passed": [],
    "failed": [],
    "warning": [],
    "skipped": []
}

for check in checks:
    value = os.getenv(check.env_var)
    
    if value is None or value.strip() == "":
        if check.required:
            results["failed"].append((check.name, check.env_var, "未配置（必需）"))
        else:
            results["skipped"].append((check.name, check.env_var, "未配置（可选）"))
        continue
    
    if check.validator:
        is_valid, message = check.validator(value)
        if is_valid:
            results["passed"].append((check.name, check.env_var, message))
        else:
            if check.required:
                results["failed"].append((check.name, check.env_var, message))
            else:
                results["warning"].append((check.name, check.env_var, message))
    else:
        results["passed"].append((check.name, check.env_var, "已配置"))

# 显示结果
def print_results(title: str, items: List[Tuple[str, str, str]], symbol: str, color: str = ""):
    if not items:
        return
    
    print(f"\n{title}")
    print("-" * 60)
    for name, env_var, message in items:
        print(f"{symbol} {name} ({env_var})")
        print(f"  {message}")

print_results("✓ 通过的配置", results["passed"], "✓")
print_results("⚠ 警告", results["warning"], "⚠")
print_results("○ 跳过的配置", results["skipped"], "○")
print_results("✗ 失败的配置", results["failed"], "✗")

# 统计
print("\n" + "="*60)
print("配置验证摘要")
print("="*60)
print(f"通过: {len(results['passed'])}")
print(f"警告: {len(results['warning'])}")
print(f"跳过: {len(results['skipped'])}")
print(f"失败: {len(results['failed'])}")

# 额外检查
print("\n" + "="*60)
print("额外检查")
print("="*60)

# 检查是否至少配置了一个AI模型
ai_models = ["DASHSCOPE_API_KEY", "WENXIN_API_KEY", "ZHIPU_API_KEY", "OPENAI_API_KEY"]
ai_configured = any(
    os.getenv(key) and "your_" not in os.getenv(key, "").lower() 
    for key in ai_models
)

if ai_configured:
    print("✓ 至少配置了一个AI模型")
else:
    print("✗ 警告: 未配置任何AI模型API密钥")
    results["failed"].append(("AI模型", "至少一个", "需要配置至少一个AI模型"))

# 检查是否至少配置了一个数据采集API
collection_apis = ["JUHE_API_KEY", "JINA_READER_API_KEY"]
collection_configured = any(
    os.getenv(key) and "your_" not in os.getenv(key, "").lower() 
    for key in collection_apis
)

if collection_configured:
    print("✓ 至少配置了一个数据采集API")
else:
    print("⚠ 警告: 未配置数据采集API，数据采集功能将不可用")

# 检查目录
required_dirs = ["logs", "backups", "database"]
for dir_name in required_dirs:
    dir_path = project_root / dir_name
    if dir_path.exists():
        print(f"✓ 目录存在: {dir_name}/")
    else:
        print(f"⚠ 目录不存在: {dir_name}/ (将自动创建)")

# 最终结果
print("\n" + "="*60)
if results["failed"]:
    print("✗ 配置验证失败")
    print("="*60)
    print("\n请修复以上失败的配置项后重新运行验证。")
    print("参考文档: docs/deployment/production-environment-setup.md")
    sys.exit(1)
else:
    print("✓ 配置验证通过")
    print("="*60)
    if results["warning"]:
        print("\n注意: 存在一些警告项，建议检查并修复。")
    print("\n可以开始部署应用！")
    sys.exit(0)
