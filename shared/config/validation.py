#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配置验证器

提供配置项的验证规则和验证功能
"""

import re
import json
from typing import Any, Dict, List, Optional, Callable, Union
from urllib.parse import urlparse

class ValidationRule:
    """验证规则基类"""
    
    def __init__(self, error_message: str = None):
        self.error_message = error_message or "验证失败"
    
    def validate(self, value: Any) -> bool:
        """验证值是否符合规则"""
        raise NotImplementedError
    
    def get_error_message(self, key: str, value: Any) -> str:
        """获取错误消息"""
        return f"{key}: {self.error_message}"

class RequiredRule(ValidationRule):
    """必需值验证规则"""
    
    def __init__(self):
        super().__init__("此项为必需配置")
    
    def validate(self, value: Any) -> bool:
        return value is not None and value != ""

class TypeRule(ValidationRule):
    """类型验证规则"""
    
    def __init__(self, expected_type: type):
        self.expected_type = expected_type
        super().__init__(f"必须是 {expected_type.__name__} 类型")
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        return isinstance(value, self.expected_type)

class RangeRule(ValidationRule):
    """数值范围验证规则"""
    
    def __init__(self, min_value: Union[int, float] = None, max_value: Union[int, float] = None):
        self.min_value = min_value
        self.max_value = max_value
        
        if min_value is not None and max_value is not None:
            message = f"必须在 {min_value} 到 {max_value} 之间"
        elif min_value is not None:
            message = f"必须大于等于 {min_value}"
        elif max_value is not None:
            message = f"必须小于等于 {max_value}"
        else:
            message = "数值范围验证失败"
        
        super().__init__(message)
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        if not isinstance(value, (int, float)):
            return False
        
        if self.min_value is not None and value < self.min_value:
            return False
        
        if self.max_value is not None and value > self.max_value:
            return False
        
        return True

class LengthRule(ValidationRule):
    """字符串长度验证规则"""
    
    def __init__(self, min_length: int = None, max_length: int = None):
        self.min_length = min_length
        self.max_length = max_length
        
        if min_length is not None and max_length is not None:
            message = f"长度必须在 {min_length} 到 {max_length} 之间"
        elif min_length is not None:
            message = f"长度必须大于等于 {min_length}"
        elif max_length is not None:
            message = f"长度必须小于等于 {max_length}"
        else:
            message = "长度验证失败"
        
        super().__init__(message)
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        if not isinstance(value, str):
            return False
        
        length = len(value)
        
        if self.min_length is not None and length < self.min_length:
            return False
        
        if self.max_length is not None and length > self.max_length:
            return False
        
        return True

class RegexRule(ValidationRule):
    """正则表达式验证规则"""
    
    def __init__(self, pattern: str, error_message: str = None):
        self.pattern = re.compile(pattern)
        super().__init__(error_message or f"必须匹配模式: {pattern}")
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        if not isinstance(value, str):
            return False
        
        return bool(self.pattern.match(value))

class EmailRule(ValidationRule):
    """邮箱验证规则"""
    
    def __init__(self):
        self.pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        super().__init__("必须是有效的邮箱地址")
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        if not isinstance(value, str):
            return False
        
        return bool(self.pattern.match(value))

class URLRule(ValidationRule):
    """URL验证规则"""
    
    def __init__(self, schemes: List[str] = None):
        self.schemes = schemes or ['http', 'https']
        super().__init__("必须是有效的URL地址")
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        if not isinstance(value, str):
            return False
        
        try:
            parsed = urlparse(value)
            return parsed.scheme in self.schemes and bool(parsed.netloc)
        except:
            return False

class ChoicesRule(ValidationRule):
    """选择项验证规则"""
    
    def __init__(self, choices: List[Any]):
        self.choices = choices
        super().__init__(f"必须是以下选项之一: {', '.join(map(str, choices))}")
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        return value in self.choices

class JSONRule(ValidationRule):
    """JSON格式验证规则"""
    
    def __init__(self):
        super().__init__("必须是有效的JSON格式")
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        if not isinstance(value, str):
            return False
        
        try:
            json.loads(value)
            return True
        except:
            return False

class CustomRule(ValidationRule):
    """自定义验证规则"""
    
    def __init__(self, validator_func: Callable[[Any], bool], error_message: str):
        self.validator_func = validator_func
        super().__init__(error_message)
    
    def validate(self, value: Any) -> bool:
        if value is None:
            return True
        
        return self.validator_func(value)

class ConfigValidator:
    """配置验证器"""
    
    def __init__(self):
        self.rules = {}
        self._setup_default_rules()
    
    def _setup_default_rules(self):
        """设置默认验证规则"""
        
        # 数据库配置
        self.add_rule('database.url', [RequiredRule(), TypeRule(str)])
        self.add_rule('database.host', [TypeRule(str)])
        self.add_rule('database.port', [TypeRule(int), RangeRule(1, 65535)])
        self.add_rule('database.name', [RequiredRule(), TypeRule(str), LengthRule(1, 100)])
        self.add_rule('database.user', [TypeRule(str)])
        self.add_rule('database.password', [TypeRule(str)])
        
        # Redis配置
        self.add_rule('redis.enabled', [TypeRule(bool)])
        self.add_rule('redis.host', [TypeRule(str)])
        self.add_rule('redis.port', [TypeRule(int), RangeRule(1, 65535)])
        self.add_rule('redis.db', [TypeRule(int), RangeRule(0, 15)])
        self.add_rule('redis.password', [TypeRule(str)])
        
        # AI模型配置
        self.add_rule('ai.openai.api_key', [TypeRule(str), LengthRule(10)])
        self.add_rule('ai.claude.api_key', [TypeRule(str), LengthRule(10)])
        self.add_rule('ai.default_model', [TypeRule(str), ChoicesRule([
            'gpt-3.5-turbo', 'gpt-4', 'gpt-4-turbo', 'claude-3-sonnet', 'claude-3-opus'
        ])])
        self.add_rule('ai.max_tokens', [TypeRule(int), RangeRule(1, 8000)])
        self.add_rule('ai.temperature', [TypeRule(float), RangeRule(0.0, 2.0)])
        
        # 应用配置
        self.add_rule('app.debug', [TypeRule(bool)])
        self.add_rule('app.secret_key', [RequiredRule(), TypeRule(str), LengthRule(16)])
        self.add_rule('app.host', [TypeRule(str)])
        self.add_rule('app.port', [TypeRule(int), RangeRule(1, 65535)])
        self.add_rule('app.workers', [TypeRule(int), RangeRule(1, 32)])
        
        # 日志配置
        self.add_rule('logging.level', [TypeRule(str), ChoicesRule([
            'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'
        ])])
        self.add_rule('logging.file', [TypeRule(str)])
        self.add_rule('logging.max_size', [TypeRule(int), RangeRule(1024, 104857600)])  # 1KB-100MB
        self.add_rule('logging.backup_count', [TypeRule(int), RangeRule(1, 100)])
        
        # 平台API配置
        self.add_rule('platforms.wechat.app_id', [TypeRule(str), LengthRule(10)])
        self.add_rule('platforms.wechat.app_secret', [TypeRule(str), LengthRule(20)])
        self.add_rule('platforms.weibo.app_key', [TypeRule(str), LengthRule(10)])
        self.add_rule('platforms.weibo.app_secret', [TypeRule(str), LengthRule(20)])
        self.add_rule('platforms.zhihu.client_id', [TypeRule(str), LengthRule(10)])
        self.add_rule('platforms.zhihu.client_secret', [TypeRule(str), LengthRule(20)])
    
    def add_rule(self, config_key: str, rules: List[ValidationRule]):
        """
        添加验证规则
        
        Args:
            config_key: 配置键
            rules: 验证规则列表
        """
        self.rules[config_key] = rules
    
    def remove_rule(self, config_key: str):
        """
        移除验证规则
        
        Args:
            config_key: 配置键
        """
        if config_key in self.rules:
            del self.rules[config_key]
    
    def validate_value(self, config_key: str, value: Any) -> List[str]:
        """
        验证单个配置值
        
        Args:
            config_key: 配置键
            value: 配置值
            
        Returns:
            错误消息列表
        """
        errors = []
        
        if config_key not in self.rules:
            return errors
        
        for rule in self.rules[config_key]:
            if not rule.validate(value):
                errors.append(rule.get_error_message(config_key, value))
        
        return errors
    
    def validate_config(self, config: Dict[str, Any]) -> Dict[str, List[str]]:
        """
        验证配置字典
        
        Args:
            config: 配置字典
            
        Returns:
            错误字典，键为配置键，值为错误消息列表
        """
        errors = {}
        
        # 验证现有配置
        for config_key, value in config.items():
            validation_errors = self.validate_value(config_key, value)
            if validation_errors:
                errors[config_key] = validation_errors
        
        # 检查必需配置是否缺失
        for config_key, rules in self.rules.items():
            if config_key not in config:
                # 检查是否有必需规则
                for rule in rules:
                    if isinstance(rule, RequiredRule):
                        if config_key not in errors:
                            errors[config_key] = []
                        errors[config_key].append(rule.get_error_message(config_key, None))
                        break
        
        return errors
    
    def is_valid_config(self, config: Dict[str, Any]) -> bool:
        """
        检查配置是否有效
        
        Args:
            config: 配置字典
            
        Returns:
            是否有效
        """
        errors = self.validate_config(config)
        return len(errors) == 0
    
    def get_config_schema(self) -> Dict[str, Any]:
        """
        获取配置模式
        
        Returns:
            配置模式字典
        """
        schema = {}
        
        for config_key, rules in self.rules.items():
            rule_info = {
                'required': False,
                'type': None,
                'constraints': []
            }
            
            for rule in rules:
                if isinstance(rule, RequiredRule):
                    rule_info['required'] = True
                elif isinstance(rule, TypeRule):
                    rule_info['type'] = rule.expected_type.__name__
                elif isinstance(rule, RangeRule):
                    constraint = {}
                    if rule.min_value is not None:
                        constraint['min'] = rule.min_value
                    if rule.max_value is not None:
                        constraint['max'] = rule.max_value
                    rule_info['constraints'].append(constraint)
                elif isinstance(rule, LengthRule):
                    constraint = {}
                    if rule.min_length is not None:
                        constraint['min_length'] = rule.min_length
                    if rule.max_length is not None:
                        constraint['max_length'] = rule.max_length
                    rule_info['constraints'].append(constraint)
                elif isinstance(rule, ChoicesRule):
                    rule_info['constraints'].append({
                        'choices': rule.choices
                    })
            
            schema[config_key] = rule_info
        
        return schema
    
    def validate_platform_credentials(self, platform: str, credentials: Dict[str, Any]) -> List[str]:
        """
        验证平台凭据
        
        Args:
            platform: 平台名称
            credentials: 凭据字典
            
        Returns:
            错误消息列表
        """
        errors = []
        
        if platform == 'wechat':
            if not credentials.get('app_id'):
                errors.append("微信公众号 App ID 不能为空")
            if not credentials.get('app_secret'):
                errors.append("微信公众号 App Secret 不能为空")
                
        elif platform == 'weibo':
            if not credentials.get('app_key'):
                errors.append("微博 App Key 不能为空")
            if not credentials.get('app_secret'):
                errors.append("微博 App Secret 不能为空")
                
        elif platform == 'zhihu':
            if not credentials.get('client_id'):
                errors.append("知乎 Client ID 不能为空")
            if not credentials.get('client_secret'):
                errors.append("知乎 Client Secret 不能为空")
        
        return errors
    
    def validate_ai_config(self, ai_config: Dict[str, Any]) -> List[str]:
        """
        验证AI配置
        
        Args:
            ai_config: AI配置字典
            
        Returns:
            错误消息列表
        """
        errors = []
        
        # 检查至少有一个AI模型配置
        has_openai = bool(ai_config.get('openai', {}).get('api_key'))
        has_claude = bool(ai_config.get('claude', {}).get('api_key'))
        
        if not has_openai and not has_claude:
            errors.append("至少需要配置一个AI模型的API密钥")
        
        # 验证默认模型
        default_model = ai_config.get('default_model')
        if default_model:
            valid_models = ['gpt-3.5-turbo', 'gpt-4', 'gpt-4-turbo', 'claude-3-sonnet', 'claude-3-opus']
            if default_model not in valid_models:
                errors.append(f"默认模型必须是以下之一: {', '.join(valid_models)}")
        
        return errors

# 全局配置验证器实例
config_validator = ConfigValidator()