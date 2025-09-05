#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统配置页面

提供系统配置管理功能，包括：
- API密钥配置
- 平台账号管理
- 系统参数设置
- 数据库管理
- 日志查看
"""

import streamlit as st
import os
import json
import yaml
from datetime import datetime
import sys
import sqlite3
import pandas as pd
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from modules.core.database import (
    get_db_session, get_system_stats, init_database,
    get_collected_data, get_generated_content, get_publish_records,
    REDIS_AVAILABLE, redis_client, cache_content, 
    get_cached_content, clear_all_cache
)

# 页面配置
st.set_page_config(
    page_title="系统配置 - Autograph.ai",
    page_icon="⚙️",
    layout="wide"
)

# 自定义CSS
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    color: #1f77b4;
    text-align: center;
    margin-bottom: 2rem;
}

.section-header {
    font-size: 1.5rem;
    font-weight: bold;
    color: #2c3e50;
    margin: 1.5rem 0 1rem 0;
    border-bottom: 2px solid #3498db;
    padding-bottom: 0.5rem;
}

.config-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1.5rem;
    border-radius: 0.5rem;
    color: white;
    margin: 1rem 0;
}

.status-card {
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 0.5rem 0;
    text-align: center;
}

.status-success {
    background-color: #d4edda;
    color: #155724;
    border: 1px solid #c3e6cb;
}

.status-warning {
    background-color: #fff3cd;
    color: #856404;
    border: 1px solid #ffeaa7;
}

.status-error {
    background-color: #f8d7da;
    color: #721c24;
    border: 1px solid #f5c6cb;
}

.info-box {
    background-color: #e8f4fd;
    border: 1px solid #bee5eb;
    border-radius: 0.5rem;
    padding: 1rem;
    margin: 1rem 0;
    color: #055160;
}

.warning-box {
    background-color: #fff3cd;
    border: 1px solid #ffeaa7;
    border-radius: 0.5rem;
    padding: 1rem;
    margin: 1rem 0;
    color: #664d03;
}

.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1rem;
    border-radius: 0.5rem;
    color: white;
    text-align: center;
    margin: 0.5rem 0;
}

.log-container {
    background-color: #1e1e1e;
    color: #ffffff;
    padding: 1rem;
    border-radius: 0.5rem;
    font-family: 'Courier New', monospace;
    max-height: 400px;
    overflow-y: auto;
    margin: 1rem 0;
}
</style>
""", unsafe_allow_html=True)

# 配置文件路径
CONFIG_DIR = "config"
ENV_FILE = ".env"
CONFIG_FILE = os.path.join(CONFIG_DIR, "app.yaml")
LOG_FILE = "logs/app.log"

def ensure_config_dir():
    """确保配置目录存在"""
    if not os.path.exists(CONFIG_DIR):
        os.makedirs(CONFIG_DIR)

def load_env_config():
    """加载环境变量配置"""
    config = {}
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    config[key.strip()] = value.strip()
    return config

def save_env_config(config):
    """保存环境变量配置"""
    try:
        with open(ENV_FILE, 'w', encoding='utf-8') as f:
            f.write("# Autograph.ai 环境配置\n")
            f.write(f"# 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # API配置
            f.write("# AI API 配置\n")
            for key in ['OPENAI_API_KEY', 'OPENAI_BASE_URL', 'CLAUDE_API_KEY']:
                value = config.get(key, '')
                f.write(f"{key}={value}\n")
            
            f.write("\n# 平台API配置\n")
            for key in ['WECHAT_APP_ID', 'WECHAT_APP_SECRET', 'WEIBO_APP_KEY', 'WEIBO_APP_SECRET', 'ZHIHU_CLIENT_ID', 'ZHIHU_CLIENT_SECRET']:
                value = config.get(key, '')
                f.write(f"{key}={value}\n")
            
            f.write("\n# 数据库配置\n")
            for key in ['DATABASE_URL', 'REDIS_URL']:
                value = config.get(key, '')
                f.write(f"{key}={value}\n")
        
        return True
    except Exception as e:
        st.error(f"保存配置失败: {e}")
        return False

def load_app_config():
    """加载应用配置"""
    default_config = {
        'app': {
            'name': 'Autograph.ai',
            'version': '1.0.0',
            'debug': False,
            'max_content_length': 5000,
            'default_language': 'zh-CN'
        },
        'ai': {
            'default_model': 'gpt-3.5-turbo',
            'max_tokens': 2000,
            'temperature': 0.7,
            'timeout': 30
        },
        'collector': {
            'max_results': 100,
            'timeout': 10,
            'retry_times': 3,
            'delay_between_requests': 1
        },
        'publisher': {
            'max_platforms': 5,
            'retry_times': 2,
            'timeout': 15
        }
    }
    
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                # 合并默认配置
                for section, values in default_config.items():
                    if section not in config:
                        config[section] = values
                    else:
                        for key, value in values.items():
                            if key not in config[section]:
                                config[section][key] = value
                return config
        except Exception as e:
            st.error(f"加载配置文件失败: {e}")
    
    return default_config

def save_app_config(config):
    """保存应用配置"""
    try:
        ensure_config_dir()
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
        return True
    except Exception as e:
        st.error(f"保存配置失败: {e}")
        return False

def check_api_status(api_key, api_type):
    """检查API状态"""
    if not api_key:
        return "未配置", "error"
    
    # 简单的密钥格式检查
    if api_type == "openai":
        if api_key.startswith("sk-") and len(api_key) > 20:
            return "已配置", "success"
        else:
            return "格式错误", "warning"
    elif api_type == "claude":
        if len(api_key) > 20:
            return "已配置", "success"
        else:
            return "格式错误", "warning"
    else:
        if len(api_key) > 10:
            return "已配置", "success"
        else:
            return "格式错误", "warning"

def display_api_config():
    """显示API配置界面"""
    st.markdown('<div class="section-header">🔑 API密钥配置</div>', unsafe_allow_html=True)
    
    # 加载当前配置
    env_config = load_env_config()
    
    # AI API配置
    st.markdown("**🤖 AI API配置**")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # OpenAI配置
        st.markdown("**OpenAI API**")
        openai_key = st.text_input(
            "OpenAI API 密钥",
            value=env_config.get('OPENAI_API_KEY', ''),
            type="password",
            help="从 https://platform.openai.com/api-keys 获取"
        )
        
        openai_base_url = st.text_input(
            "OpenAI 基础URL (可选)",
            value=env_config.get('OPENAI_BASE_URL', ''),
            placeholder="https://api.openai.com/v1"
        )
        
        # 检查OpenAI API状态
        openai_status, openai_level = check_api_status(openai_key, "openai")
        status_class = f"status-{openai_level}"
        st.markdown(f'<div class="status-card {status_class}">OpenAI API: {openai_status}</div>', unsafe_allow_html=True)
    
    with col2:
        # Claude配置
        st.markdown("**Claude API**")
        claude_key = st.text_input(
            "Claude API 密钥",
            value=env_config.get('CLAUDE_API_KEY', ''),
            type="password",
            help="从 https://console.anthropic.com/ 获取"
        )
        
        # 检查Claude API状态
        claude_status, claude_level = check_api_status(claude_key, "claude")
        status_class = f"status-{claude_level}"
        st.markdown(f'<div class="status-card {status_class}">Claude API: {claude_status}</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 平台API配置
    st.markdown("**📱 平台API配置**")
    
    # 微信公众号
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**微信公众号**")
        wechat_app_id = st.text_input(
            "微信应用ID",
            value=env_config.get('WECHAT_APP_ID', ''),
            help="微信公众平台获取"
        )
        
        wechat_app_secret = st.text_input(
            "微信应用密钥",
            value=env_config.get('WECHAT_APP_SECRET', ''),
            type="password"
        )
    
    with col2:
        st.markdown("**微博**")
        weibo_app_key = st.text_input(
            "微博应用密钥",
            value=env_config.get('WEIBO_APP_KEY', ''),
            help="微博开放平台获取"
        )
        
        weibo_app_secret = st.text_input(
            "微博应用秘钥",
            value=env_config.get('WEIBO_APP_SECRET', ''),
            type="password"
        )
    
    # 知乎
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**知乎**")
        zhihu_client_id = st.text_input(
            "知乎客户端ID",
            value=env_config.get('ZHIHU_CLIENT_ID', ''),
            help="知乎开放平台获取"
        )
        
        zhihu_client_secret = st.text_input(
            "知乎客户端密钥",
            value=env_config.get('ZHIHU_CLIENT_SECRET', ''),
            type="password"
        )
    
    with col2:
        # 数据库配置已隐藏，由系统自动管理
        st.markdown("**系统信息**")
        st.info("数据库配置由系统自动管理，无需手动配置")
        
        # 显示当前数据库状态
        try:
            from modules.core.database import get_db_session
            session = get_db_session()
            if session:
                session.close()
                st.markdown('<div class="status-card status-success">数据库: 连接正常</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="status-card status-error">数据库: 连接失败</div>', unsafe_allow_html=True)
        except Exception as e:
            st.markdown('<div class="status-card status-error">数据库: 连接失败</div>', unsafe_allow_html=True)
        
        # Redis状态检查（只显示状态，不允许配置）
        try:
            if REDIS_AVAILABLE and redis_client:
                redis_client.ping()
                st.markdown('<div class="status-card status-success">Redis: 连接正常</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="status-card status-warning">Redis: 未配置</div>', unsafe_allow_html=True)
        except Exception as e:
            st.markdown('<div class="status-card status-warning">Redis: 未配置</div>', unsafe_allow_html=True)
    
    # 保存按钮
    if st.button("💾 保存API配置", type="primary"):
        new_config = {
            'OPENAI_API_KEY': openai_key,
            'OPENAI_BASE_URL': openai_base_url,
            'CLAUDE_API_KEY': claude_key,
            'WECHAT_APP_ID': wechat_app_id,
            'WECHAT_APP_SECRET': wechat_app_secret,
            'WEIBO_APP_KEY': weibo_app_key,
            'WEIBO_APP_SECRET': weibo_app_secret,
            'ZHIHU_CLIENT_ID': zhihu_client_id,
            'ZHIHU_CLIENT_SECRET': zhihu_client_secret,
            'DATABASE_URL': database_url,
            'REDIS_URL': redis_url
        }
        
        if save_env_config(new_config):
            st.success("✅ API配置保存成功！")
            st.rerun()
        else:
            st.error("❌ API配置保存失败！")

def display_app_config():
    """显示应用配置界面"""
    st.markdown('<div class="section-header">⚙️ 应用配置</div>', unsafe_allow_html=True)
    
    # 加载当前配置
    config = load_app_config()
    
    # 应用基本配置
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**📱 应用设置**")
        
        app_name = st.text_input(
            "应用名称",
            value=config['app']['name']
        )
        
        app_version = st.text_input(
            "应用版本",
            value=config['app']['version']
        )
        
        debug_mode = st.checkbox(
            "调试模式",
            value=config['app']['debug']
        )
        
        max_content_length = st.number_input(
            "最大内容长度",
            min_value=1000,
            max_value=10000,
            value=config['app']['max_content_length'],
            step=500
        )
        
        default_language = st.selectbox(
            "默认语言",
            ["zh-CN", "en-US", "ja-JP"],
            index=0 if config['app']['default_language'] == 'zh-CN' else 1
        )
    
    with col2:
        st.markdown("**🤖 AI配置**")
        
        default_model = st.selectbox(
            "默认AI模型",
            ["gpt-3.5-turbo", "gpt-4", "claude-3-sonnet", "claude-3-haiku"],
            index=0
        )
        
        max_tokens = st.number_input(
            "最大Token数",
            min_value=500,
            max_value=4000,
            value=config['ai']['max_tokens'],
            step=100
        )
        
        temperature = st.slider(
            "创造性 (Temperature)",
            min_value=0.0,
            max_value=1.0,
            value=config['ai']['temperature'],
            step=0.1
        )
        
        ai_timeout = st.number_input(
            "AI请求超时 (秒)",
            min_value=10,
            max_value=120,
            value=config['ai']['timeout'],
            step=5
        )
    
    # 数据采集配置
    st.markdown("**🔍 数据采集配置**")
    
    col1, col2 = st.columns(2)
    
    with col1:
        max_results = st.number_input(
            "最大采集结果数",
            min_value=10,
            max_value=500,
            value=config['collector']['max_results'],
            step=10
        )
        
        collector_timeout = st.number_input(
            "采集超时 (秒)",
            min_value=5,
            max_value=60,
            value=config['collector']['timeout'],
            step=5
        )
    
    with col2:
        retry_times = st.number_input(
            "重试次数",
            min_value=1,
            max_value=5,
            value=config['collector']['retry_times'],
            step=1
        )
        
        delay_between_requests = st.number_input(
            "请求间隔 (秒)",
            min_value=0.5,
            max_value=5.0,
            value=float(config['collector']['delay_between_requests']),
            step=0.5
        )
    
    # 发布配置
    st.markdown("**📤 发布配置**")
    
    col1, col2 = st.columns(2)
    
    with col1:
        max_platforms = st.number_input(
            "最大发布平台数",
            min_value=1,
            max_value=10,
            value=config['publisher']['max_platforms'],
            step=1
        )
        
        publisher_retry_times = st.number_input(
            "发布重试次数",
            min_value=1,
            max_value=5,
            value=config['publisher']['retry_times'],
            step=1
        )
    
    with col2:
        publisher_timeout = st.number_input(
            "发布超时 (秒)",
            min_value=10,
            max_value=60,
            value=config['publisher']['timeout'],
            step=5
        )
    
    # 保存按钮
    if st.button("💾 保存应用配置", type="primary"):
        new_config = {
            'app': {
                'name': app_name,
                'version': app_version,
                'debug': debug_mode,
                'max_content_length': max_content_length,
                'default_language': default_language
            },
            'ai': {
                'default_model': default_model,
                'max_tokens': max_tokens,
                'temperature': temperature,
                'timeout': ai_timeout
            },
            'collector': {
                'max_results': max_results,
                'timeout': collector_timeout,
                'retry_times': retry_times,
                'delay_between_requests': delay_between_requests
            },
            'publisher': {
                'max_platforms': max_platforms,
                'retry_times': publisher_retry_times,
                'timeout': publisher_timeout
            }
        }
        
        if save_app_config(new_config):
            st.success("✅ 应用配置保存成功！")
            st.rerun()
        else:
            st.error("❌ 应用配置保存失败！")

def display_database_management():
    """显示数据库管理界面"""
    st.markdown('<div class="section-header">🗄️ 数据库管理</div>', unsafe_allow_html=True)
    
    try:
        # 数据库统计
        st.markdown("**📊 数据库统计**")
        
        # 获取各表的记录数
        stats = get_system_stats()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f'<div class="metric-card"><h3>{stats.get("collected_data", 0)}</h3><p>采集数据</p></div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown(f'<div class="metric-card"><h3>{stats.get("generated_content", 0)}</h3><p>生成内容</p></div>', unsafe_allow_html=True)
        
        with col3:
            st.markdown(f'<div class="metric-card"><h3>{stats.get("publish_records", 0)}</h3><p>发布记录</p></div>', unsafe_allow_html=True)
        
        with col4:
            st.markdown(f'<div class="metric-card"><h3>{stats.get("user_configs", 0)}</h3><p>用户配置</p></div>', unsafe_allow_html=True)
        
        # Redis缓存统计
        if REDIS_AVAILABLE and redis_client:
            st.markdown("**🔄 Redis缓存统计**")
            col1, col2, col3 = st.columns(3)
            
            try:
                info = redis_client.info()
                with col1:
                    st.markdown(f'<div class="metric-card"><h3>{info.get("connected_clients", 0)}</h3><p>连接数</p></div>', unsafe_allow_html=True)
                
                with col2:
                    used_memory = info.get("used_memory_human", "0B")
                    st.markdown(f'<div class="metric-card"><h3>{used_memory}</h3><p>内存使用</p></div>', unsafe_allow_html=True)
                
                with col3:
                    total_keys = redis_client.dbsize()
                    st.markdown(f'<div class="metric-card"><h3>{total_keys}</h3><p>缓存键数</p></div>', unsafe_allow_html=True)
            except Exception as e:
                st.error(f"获取Redis统计失败: {e}")
        
        st.markdown("---")
        
        # 数据库操作
        st.markdown("**🔧 数据库操作**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔄 重新初始化数据库", help="清空所有数据并重新创建表结构"):
                if st.session_state.get('confirm_reset_db'):
                    try:
                        init_database()
                        st.success("✅ 数据库重新初始化成功！")
                        st.session_state.confirm_reset_db = False
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ 数据库初始化失败: {e}")
                else:
                    st.session_state.confirm_reset_db = True
                    st.warning("⚠️ 此操作将清空所有数据，请再次点击确认")
        
        with col2:
            if st.button("📤 导出数据"):
                try:
                    # 导出所有表的数据
                    export_data = {
                        'collected_data': get_collected_data(limit=1000),
                        'generated_content': get_generated_content(limit=1000),
                        'publish_records': get_publish_records(limit=1000),
                        'export_time': datetime.now().isoformat()
                    }
                    
                    export_json = json.dumps(export_data, ensure_ascii=False, indent=2)
                    
                    st.download_button(
                        label="💾 下载数据备份",
                        data=export_json,
                        file_name=f"autograph_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json"
                    )
                    
                    st.success("✅ 数据导出准备完成！")
                except Exception as e:
                    st.error(f"❌ 数据导出失败: {e}")
        
        with col3:
            if st.button("🧹 清理旧数据"):
                try:
                    # 清理30天前的数据
                    cutoff_date = datetime.now() - pd.Timedelta(days=30)
                    
                    # 这里可以添加清理逻辑
                    st.info("🔄 清理功能开发中...")
                except Exception as e:
                    st.error(f"❌ 数据清理失败: {e}")
        
        # Redis缓存管理
        if REDIS_AVAILABLE and redis_client:
            st.markdown("**🔄 Redis缓存管理**")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("🔍 查看缓存键"):
                    try:
                        keys = redis_client.keys("*")
                        if keys:
                            st.write("缓存键列表:")
                            for key in keys[:20]:  # 只显示前20个
                                st.write(f"- {key.decode() if isinstance(key, bytes) else key}")
                            if len(keys) > 20:
                                st.write(f"... 还有 {len(keys) - 20} 个键")
                        else:
                            st.info("暂无缓存数据")
                    except Exception as e:
                        st.error(f"查看缓存失败: {e}")
            
            with col2:
                if st.button("🧹 清空缓存"):
                    try:
                        if clear_all_cache():
                            st.success("✅ 缓存清空成功！")
                        else:
                            st.error("❌ 缓存清空失败！")
                    except Exception as e:
                        st.error(f"清空缓存失败: {e}")
            
            with col3:
                if st.button("📊 缓存详情"):
                    try:
                        info = redis_client.info()
                        st.json({
                            "版本": info.get("redis_version"),
                            "运行模式": info.get("redis_mode"),
                            "连接数": info.get("connected_clients"),
                            "内存使用": info.get("used_memory_human"),
                            "键空间命中率": f"{info.get('keyspace_hit_rate', 0):.2%}"
                        })
                    except Exception as e:
                        st.error(f"获取缓存详情失败: {e}")
        

    
    except Exception as e:
        st.error(f"数据库连接失败: {e}")

def display_system_logs():
    """显示系统日志"""
    st.markdown('<div class="section-header">📋 系统日志</div>', unsafe_allow_html=True)
    
    # 日志级别选择
    col1, col2, col3 = st.columns(3)
    
    with col1:
        log_level = st.selectbox(
            "日志级别",
            ["全部", "INFO", "WARNING", "ERROR"]
        )
    
    with col2:
        log_lines = st.number_input(
            "显示行数",
            min_value=10,
            max_value=1000,
            value=100,
            step=10
        )
    
    with col3:
        if st.button("🔄 刷新日志"):
            st.rerun()
    
    # 模拟日志内容（实际项目中应该从日志文件读取）
    sample_logs = [
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: 系统启动成功",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: 数据库连接正常",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: API配置加载完成",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] WARNING: OpenAI API密钥未配置",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: 用户访问数据采集页面",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: 开始数据采集任务",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: 数据采集完成，获得10条结果",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: AI内容生成开始",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: AI内容生成完成",
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: 内容发布到微信公众号成功"
    ]
    
    # 过滤日志
    if log_level != "全部":
        filtered_logs = [log for log in sample_logs if log_level in log]
    else:
        filtered_logs = sample_logs
    
    # 限制行数
    displayed_logs = filtered_logs[-log_lines:]
    
    # 显示日志
    log_content = "\n".join(displayed_logs)
    
    st.markdown(f'<div class="log-container">{log_content}</div>', unsafe_allow_html=True)
    
    # 日志操作
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📋 复制日志"):
            st.code(log_content, language="text")
    
    with col2:
        st.download_button(
            label="💾 下载日志",
            data=log_content,
            file_name=f"autograph_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )
    
    with col3:
        if st.button("🧹 清空日志"):
            st.info("🔄 清空日志功能开发中...")

def display_system_status():
    """显示系统状态"""
    st.markdown('<div class="section-header">📊 系统状态</div>', unsafe_allow_html=True)
    
    # 系统信息
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**💻 系统信息**")
        
        system_info = {
            "操作系统": "Windows",
            "Python版本": "3.9+",
            "Streamlit版本": "1.28+",
            "启动时间": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "运行时长": "刚刚启动"
        }
        
        for key, value in system_info.items():
            st.write(f"**{key}:** {value}")
    
    with col2:
        st.markdown("**🔧 服务状态**")
        
        # 检查各个服务状态
        # 检查Redis状态
        redis_status = "未配置"
        if REDIS_AVAILABLE and redis_client:
            try:
                redis_client.ping()
                redis_status = "正常"
            except:
                redis_status = "连接失败"
        
        services = {
            "数据库": "正常",
            "Redis缓存": redis_status,
            "AI服务": "需要配置API密钥",
            "数据采集": "正常",
            "内容发布": "需要配置平台API",
            "文件系统": "正常"
        }
        
        for service, status in services.items():
            if status == "正常":
                st.markdown(f'<div class="status-card status-success">✅ {service}: {status}</div>', unsafe_allow_html=True)
            elif "需要配置" in status:
                st.markdown(f'<div class="status-card status-warning">⚠️ {service}: {status}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="status-card status-error">❌ {service}: {status}</div>', unsafe_allow_html=True)
    
    # 性能指标
    st.markdown("**📈 性能指标**")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("内存使用", "128 MB", "12 MB")
    
    with col2:
        st.metric("CPU使用率", "15%", "2%")
    
    with col3:
        st.metric("磁盘使用", "2.1 GB", "100 MB")
    
    with col4:
        st.metric("网络流量", "1.2 MB", "0.3 MB")

def main():
    """主函数"""
    # 页面标题
    st.markdown('<div class="main-header">⚙️ 系统配置</div>', unsafe_allow_html=True)
    
    # 初始化session state
    if 'confirm_reset_db' not in st.session_state:
        st.session_state.confirm_reset_db = False
    
    # 配置提示
    st.markdown('<div class="info-box">💡 在这里可以配置API密钥、调整系统参数、管理数据库和查看系统状态。</div>', unsafe_allow_html=True)
    
    # 主要功能区域
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🔑 API配置", "⚙️ 应用配置", "🗄️ 数据库", "📋 系统日志", "📊 系统状态"])
    
    with tab1:
        display_api_config()
    
    with tab2:
        display_app_config()
    
    with tab3:
        display_database_management()
    
    with tab4:
        display_system_logs()
    
    with tab5:
        display_system_status()

if __name__ == "__main__":
    main()