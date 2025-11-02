#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配置管理器

统一管理环境变量、配置文件和数据库配置
"""

import os
import json
import yaml
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from dotenv import load_dotenv

class ConfigManager:
    """配置管理器"""
    
    def __init__(self):
        self.config_cache = {}
        self.config_sources = []
        self.load_order = ['env', 'file', 'database']
        
        # 加载环境变量
        self._load_env_config()
        
        # 配置文件路径
        self.config_dir = Path('config')
        self.config_files = {
            'app': self.config_dir / 'app.json',
            'database': self.config_dir / 'database.json',
            'ai_models': self.config_dir / 'ai_models.json',
            'platforms': self.config_dir / 'platforms.json',
            'logging': self.config_dir / 'logging.yaml'
        }
    
    def _load_env_config(self):
        """加载环境变量配置"""
        # 加载.env文件
        env_files = ['.env', '.env.local', '.env.production']
        for env_file in env_files:
            if os.path.exists(env_file):
                load_dotenv(env_file, override=True)
        
        # 环境变量配置映射
        self.env_config = {
            # 数据库配置
            'database.url': os.getenv('DATABASE_URL', 'sqlite:///./data/autograph.db'),
            'database.host': os.getenv('DB_HOST', 'localhost'),
            'database.port': int(os.getenv('DB_PORT', '5432')),
            'database.name': os.getenv('DB_NAME', 'autograph'),
            'database.user': os.getenv('DB_USER', 'postgres'),
            'database.password': os.getenv('DB_PASSWORD', ''),
            
            # Redis配置
            'redis.enabled': os.getenv('REDIS_ENABLED', 'true').lower() == 'true',
            'redis.host': os.getenv('REDIS_HOST', 'localhost'),
            'redis.port': int(os.getenv('REDIS_PORT', '6379')),
            'redis.db': int(os.getenv('REDIS_DB', '0')),
            'redis.password': os.getenv('REDIS_PASSWORD', ''),
            
            # AI模型配置
            'ai.openai.api_key': os.getenv('OPENAI_API_KEY'),
            'ai.openai.base_url': os.getenv('OPENAI_BASE_URL'),
            'ai.claude.api_key': os.getenv('CLAUDE_API_KEY'),
            'ai.default_model': os.getenv('AI_DEFAULT_MODEL', 'gpt-3.5-turbo'),
            'ai.max_tokens': int(os.getenv('AI_MAX_TOKENS', '2000')),
            'ai.temperature': float(os.getenv('AI_TEMPERATURE', '0.7')),
            
            # 平台API配置
            'platforms.wechat.app_id': os.getenv('WECHAT_APP_ID'),
            'platforms.wechat.app_secret': os.getenv('WECHAT_APP_SECRET'),
            'platforms.weibo.app_key': os.getenv('WEIBO_APP_KEY'),
            'platforms.weibo.app_secret': os.getenv('WEIBO_APP_SECRET'),
            'platforms.zhihu.client_id': os.getenv('ZHIHU_CLIENT_ID'),
            'platforms.zhihu.client_secret': os.getenv('ZHIHU_CLIENT_SECRET'),
            
            # 应用配置
            'app.debug': os.getenv('DEBUG', 'false').lower() == 'true',
            'app.secret_key': os.getenv('SECRET_KEY'),
            'app.host': os.getenv('APP_HOST', '0.0.0.0'),
            'app.port': int(os.getenv('APP_PORT', '8000')),
            'app.workers': int(os.getenv('APP_WORKERS', '1')),
            
            # 日志配置
            'logging.level': os.getenv('LOG_LEVEL', 'INFO'),
            'logging.file': os.getenv('LOG_FILE', 'logs/app.log'),
            'logging.max_size': int(os.getenv('LOG_MAX_SIZE', '10485760')),  # 10MB
            'logging.backup_count': int(os.getenv('LOG_BACKUP_COUNT', '5')),
        }
    
    def _load_file_config(self, config_type: str) -> Dict[str, Any]:
        """加载配置文件"""
        config_file = self.config_files.get(config_type)
        
        if not config_file or not config_file.exists():
            return {}
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                if config_file.suffix == '.json':
                    return json.load(f)
                elif config_file.suffix in ['.yaml', '.yml']:
                    return yaml.safe_load(f)
                else:
                    return {}
        except Exception as e:
            print(f"❌ 加载配置文件失败 {config_file}: {e}")
            return {}
    
    def _load_database_config(self) -> Dict[str, Any]:
        """从数据库加载配置"""
        try:
            # 延迟导入避免循环依赖
            from database.models.base import get_db_session
            from database.models.user import UserConfig
            
            session = get_db_session()
            configs = session.query(UserConfig).all()
            
            db_config = {}
            for config in configs:
                key = config.config_key
                value = config.config_value
                
                # 尝试解析JSON
                try:
                    if config.config_type == 'json':
                        value = json.loads(value)
                    elif config.config_type == 'number':
                        value = float(value) if '.' in value else int(value)
                    elif config.config_type == 'boolean':
                        value = value.lower() in ['true', '1', 'yes', 'on']
                except:
                    pass
                
                db_config[key] = value
            
            session.close()
            return db_config
            
        except Exception as e:
            print(f"❌ 从数据库加载配置失败: {e}")
            return {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值
        
        Args:
            key: 配置键，支持点号分隔的嵌套键
            default: 默认值
            
        Returns:
            配置值
        """
        # 检查缓存
        if key in self.config_cache:
            return self.config_cache[key]
        
        value = None
        
        # 按优先级顺序查找配置
        for source in self.load_order:
            if source == 'env':
                value = self.env_config.get(key)
            elif source == 'file':
                # 从配置文件中查找
                parts = key.split('.')
                if len(parts) >= 2:
                    config_type = parts[0]
                    file_config = self._load_file_config(config_type)
                    value = self._get_nested_value(file_config, '.'.join(parts[1:]))
            elif source == 'database':
                db_config = self._load_database_config()
                value = db_config.get(key)
            
            if value is not None:
                break
        
        # 使用默认值
        if value is None:
            value = default
        
        # 缓存结果
        self.config_cache[key] = value
        return value
    
    def set(self, key: str, value: Any, source: str = 'database', description: str = None) -> bool:
        """
        设置配置值
        
        Args:
            key: 配置键
            value: 配置值
            source: 配置源(env/file/database)
            description: 配置描述
            
        Returns:
            是否设置成功
        """
        try:
            if source == 'env':
                # 设置环境变量
                os.environ[key.upper().replace('.', '_')] = str(value)
                self.env_config[key] = value
                
            elif source == 'file':
                # 保存到配置文件
                parts = key.split('.')
                if len(parts) >= 2:
                    config_type = parts[0]
                    config_file = self.config_files.get(config_type)
                    
                    if config_file:
                        # 确保目录存在
                        config_file.parent.mkdir(parents=True, exist_ok=True)
                        
                        # 加载现有配置
                        file_config = self._load_file_config(config_type)
                        
                        # 设置嵌套值
                        self._set_nested_value(file_config, '.'.join(parts[1:]), value)
                        
                        # 保存配置文件
                        with open(config_file, 'w', encoding='utf-8') as f:
                            if config_file.suffix == '.json':
                                json.dump(file_config, f, indent=2, ensure_ascii=False)
                            elif config_file.suffix in ['.yaml', '.yml']:
                                yaml.dump(file_config, f, default_flow_style=False, allow_unicode=True)
                
            elif source == 'database':
                # 保存到数据库
                from database.models.base import get_db_session
                from database.models.user import UserConfig
                
                session = get_db_session()
                
                # 查找现有配置
                config = session.query(UserConfig).filter(UserConfig.config_key == key).first()
                
                # 确定配置类型
                config_type = 'string'
                if isinstance(value, bool):
                    config_type = 'boolean'
                elif isinstance(value, (int, float)):
                    config_type = 'number'
                elif isinstance(value, (dict, list)):
                    config_type = 'json'
                
                # 转换值为字符串
                if isinstance(value, (dict, list)):
                    value_str = json.dumps(value, ensure_ascii=False)
                else:
                    value_str = str(value)
                
                if config:
                    # 更新现有配置
                    config.config_value = value_str
                    config.config_type = config_type
                    config.description = description
                else:
                    # 创建新配置
                    config = UserConfig(
                        config_key=key,
                        config_value=value_str,
                        config_type=config_type,
                        description=description
                    )
                    session.add(config)
                
                session.commit()
                session.close()
            
            # 更新缓存
            self.config_cache[key] = value
            return True
            
        except Exception as e:
            print(f"❌ 设置配置失败 {key}: {e}")
            return False
    
    def delete(self, key: str, source: str = 'database') -> bool:
        """
        删除配置
        
        Args:
            key: 配置键
            source: 配置源
            
        Returns:
            是否删除成功
        """
        try:
            if source == 'env':
                # 删除环境变量
                env_key = key.upper().replace('.', '_')
                if env_key in os.environ:
                    del os.environ[env_key]
                if key in self.env_config:
                    del self.env_config[key]
                    
            elif source == 'database':
                # 从数据库删除
                from database.models.base import get_db_session
                from database.models.user import UserConfig
                
                session = get_db_session()
                config = session.query(UserConfig).filter(UserConfig.config_key == key).first()
                
                if config:
                    session.delete(config)
                    session.commit()
                
                session.close()
            
            # 清除缓存
            if key in self.config_cache:
                del self.config_cache[key]
            
            return True
            
        except Exception as e:
            print(f"❌ 删除配置失败 {key}: {e}")
            return False
    
    def get_all(self, prefix: str = None) -> Dict[str, Any]:
        """
        获取所有配置
        
        Args:
            prefix: 配置键前缀
            
        Returns:
            配置字典
        """
        all_config = {}
        
        # 合并所有配置源
        for source in reversed(self.load_order):  # 反向顺序，优先级高的覆盖低的
            if source == 'env':
                all_config.update(self.env_config)
            elif source == 'file':
                for config_type in self.config_files.keys():
                    file_config = self._load_file_config(config_type)
                    # 将嵌套配置展平
                    flat_config = self._flatten_dict(file_config, config_type)
                    all_config.update(flat_config)
            elif source == 'database':
                db_config = self._load_database_config()
                all_config.update(db_config)
        
        # 过滤前缀
        if prefix:
            filtered_config = {}
            for key, value in all_config.items():
                if key.startswith(prefix):
                    filtered_config[key] = value
            return filtered_config
        
        return all_config
    
    def clear_cache(self):
        """清除配置缓存"""
        self.config_cache.clear()
    
    def reload(self):
        """重新加载所有配置"""
        self.clear_cache()
        self._load_env_config()
    
    def _get_nested_value(self, data: Dict[str, Any], key: str) -> Any:
        """获取嵌套字典的值"""
        keys = key.split('.')
        value = data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return None
        
        return value
    
    def _set_nested_value(self, data: Dict[str, Any], key: str, value: Any):
        """设置嵌套字典的值"""
        keys = key.split('.')
        current = data
        
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        current[keys[-1]] = value
    
    def _flatten_dict(self, data: Dict[str, Any], prefix: str = '') -> Dict[str, Any]:
        """将嵌套字典展平"""
        result = {}
        
        for key, value in data.items():
            new_key = f"{prefix}.{key}" if prefix else key
            
            if isinstance(value, dict):
                result.update(self._flatten_dict(value, new_key))
            else:
                result[new_key] = value
        
        return result
    
    def validate_config(self) -> List[str]:
        """验证配置完整性"""
        errors = []
        
        # 必需的配置项
        required_configs = [
            'database.url',
            'app.secret_key'
        ]
        
        for config_key in required_configs:
            value = self.get(config_key)
            if not value:
                errors.append(f"缺少必需配置: {config_key}")
        
        # AI配置验证
        openai_key = self.get('ai.openai.api_key')
        claude_key = self.get('ai.claude.api_key')
        
        if not openai_key and not claude_key:
            errors.append("至少需要配置一个AI模型的API密钥")
        
        return errors
    
    def export_config(self, file_path: str, include_sensitive: bool = False) -> bool:
        """
        导出配置到文件
        
        Args:
            file_path: 导出文件路径
            include_sensitive: 是否包含敏感信息
            
        Returns:
            是否导出成功
        """
        try:
            all_config = self.get_all()
            
            # 过滤敏感信息
            if not include_sensitive:
                sensitive_keys = ['password', 'secret', 'key', 'token']
                filtered_config = {}
                
                for key, value in all_config.items():
                    is_sensitive = any(sensitive_key in key.lower() for sensitive_key in sensitive_keys)
                    if not is_sensitive:
                        filtered_config[key] = value
                    else:
                        filtered_config[key] = '***'
                
                all_config = filtered_config
            
            # 导出到文件
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(all_config, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            print(f"❌ 导出配置失败: {e}")
            return False

# 全局配置管理器实例
config_manager = ConfigManager()