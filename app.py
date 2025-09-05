#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Autograph.ai MVP版本 - 主应用入口

基于Streamlit的智能内容自动化平台
功能包括：数据采集、AI内容生成、多平台发布、数据统计
"""

import streamlit as st
import os
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目根目录到Python路径
sys.path.append(str(Path(__file__).parent))

# 导入工具模块
from modules.core.database import init_database, get_statistics, get_config, set_config

# 页面配置
st.set_page_config(
    page_title="Autograph.ai - 智能内容自动化平台",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': 'https://github.com/your-repo/autograph-ai',
        'Report a bug': 'https://github.com/your-repo/autograph-ai/issues',
'About': '# Autograph.ai MVP\n智能内容自动化平台 v1.0.0\n\n这是一个基于AI的智能内容自动化平台，支持数据采集、内容生成和多平台发布。'
    }
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    .feature-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    .metric-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #1f77b4;
        margin: 0.5rem 0;
    }
    
    .status-success {
        color: #28a745;
        font-weight: bold;
    }
    
    .status-error {
        color: #dc3545;
        font-weight: bold;
    }
    
    .status-warning {
        color: #ffc107;
        font-weight: bold;
    }
    
    .sidebar-info {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        margin: 1rem 0;
        border: 1px solid #dee2e6;
        color: #333;
    }
    
    .sidebar-info h4 {
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    
    .sidebar-info p {
        color: #555;
        margin: 0.3rem 0;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

def check_environment():
    """检查环境配置"""
    # 检查API密钥是否为有效值（不是占位符）
    def is_valid_api_key(key):
        return key and not key.startswith('your_') and len(key) > 10
    
    env_status = {
        'openai': is_valid_api_key(os.getenv('OPENAI_API_KEY')),
        'wechat': is_valid_api_key(os.getenv('WECHAT_APP_ID')),
        'weibo': is_valid_api_key(os.getenv('WEIBO_APP_KEY')),
        'database': os.path.exists('autograph.db') or os.path.exists('data/app.db')
    }
    return env_status

def show_environment_status():
    """显示环境状态"""
    st.sidebar.markdown("---")
    st.sidebar.subheader("⚙️ 环境状态")
    
    env_status = check_environment()
    
    # OpenAI API状态
    if env_status['openai']:
        st.sidebar.markdown('<p class="status-success">✅ OpenAI API已配置</p>', unsafe_allow_html=True)
    else:
        st.sidebar.markdown('<p class="status-error">❌ OpenAI API未配置</p>', unsafe_allow_html=True)
        st.sidebar.info("请在.env文件中设置OPENAI_API_KEY")
    
    # 微信API状态
    if env_status['wechat']:
        st.sidebar.markdown('<p class="status-success">✅ 微信API已配置</p>', unsafe_allow_html=True)
    else:
        st.sidebar.markdown('<p class="status-warning">⚠️ 微信API未配置</p>', unsafe_allow_html=True)
    
    # 微博API状态
    if env_status['weibo']:
        st.sidebar.markdown('<p class="status-success">✅ 微博API已配置</p>', unsafe_allow_html=True)
    else:
        st.sidebar.markdown('<p class="status-warning">⚠️ 微博API未配置</p>', unsafe_allow_html=True)
    
    # 数据库状态
    if env_status['database']:
        st.sidebar.markdown('<p class="status-success">✅ 数据库已初始化</p>', unsafe_allow_html=True)
    else:
        st.sidebar.markdown('<p class="status-error">❌ 数据库未初始化</p>', unsafe_allow_html=True)
        if st.sidebar.button("初始化数据库"):
            init_database()
            st.rerun()

def show_quick_stats():
    """显示快速统计"""
    stats = get_statistics()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📊 总采集数",
            value=stats.get('total_collected', 0),
            delta=f"今日 +{stats.get('today_collected', 0)}"
        )
    
    with col2:
        st.metric(
            label="🤖 总生成数",
            value=stats.get('total_generated', 0),
            delta=f"今日 +{stats.get('today_generated', 0)}"
        )
    
    with col3:
        st.metric(
            label="📱 总发布数",
            value=stats.get('total_published', 0),
            delta=f"今日 +{stats.get('today_published', 0)}"
        )
    
    with col4:
        # 计算成功率
        total_gen = stats.get('total_generated', 0)
        total_pub = stats.get('total_published', 0)
        success_rate = round((total_pub / total_gen * 100) if total_gen > 0 else 0, 1)
        
        st.metric(
            label="📈 发布成功率",
            value=f"{success_rate}%",
            delta="良好" if success_rate >= 80 else "需改进"
        )

def show_platform_distribution():
    """显示平台分布"""
    stats = get_statistics()
    platform_dist = stats.get('platform_distribution', {})
    
    if platform_dist:
        st.subheader("📊 平台数据分布")
        
        # 创建图表数据
        import pandas as pd
        df = pd.DataFrame(list(platform_dist.items()), columns=['平台', '数量'])
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.bar_chart(df.set_index('平台'))
        
        with col2:
            st.dataframe(df, use_container_width=True)

def show_recent_activity():
    """显示最近活动"""
    from modules.core.database import get_collected_data, get_generated_content, get_publish_records
    
    st.subheader("📋 最近活动")
    
    tab1, tab2, tab3 = st.tabs(["最新采集", "最新生成", "最新发布"])
    
    with tab1:
        recent_collected = get_collected_data(limit=5)
        if recent_collected:
            for item in recent_collected:
                with st.expander(f"📄 {item['title'][:50]}..."):
                    st.write(f"**平台**: {item['platform']}")
                    st.write(f"**时间**: {item['collected_at']}")
                    st.write(f"**互动数**: {item['engagement']}")
                    if item['url']:
                        st.write(f"**链接**: {item['url']}")
        else:
            st.info("暂无采集数据")
    
    with tab2:
        recent_generated = get_generated_content(limit=5)
        if recent_generated:
            for item in recent_generated:
                with st.expander(f"📝 {item['title'][:50]}..."):
                    st.write(f"**状态**: {item['status']}")
                    st.write(f"**平台**: {item['platform']}")
                    st.write(f"**字数**: {item['word_count']}")
                    st.write(f"**时间**: {item['created_at']}")
        else:
            st.info("暂无生成内容")
    
    with tab3:
        recent_published = get_publish_records(limit=5)
        if recent_published:
            for item in recent_published:
                status_color = "🟢" if item['status'] == 'success' else "🔴" if item['status'] == 'failed' else "🟡"
                with st.expander(f"{status_color} {item['content_title'][:50]}..."):
                    st.write(f"**状态**: {item['status']}")
                    st.write(f"**平台**: {item['platform']}")
                    st.write(f"**时间**: {item['created_at']}")
                    if item['error_message']:
                        st.error(f"错误: {item['error_message']}")
        else:
            st.info("暂无发布记录")

def show_quick_actions():
    """显示快速操作"""
    st.subheader("🚀 快速操作")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h4>📊 数据采集</h4>
            <p>从热门平台采集最新内容和趋势数据</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("开始采集", key="quick_collect", use_container_width=True):
            st.switch_page("pages/01_数据采集.py")
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h4>🤖 AI生成</h4>
            <p>使用AI模型生成高质量原创内容</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("生成内容", key="quick_generate", use_container_width=True):
            st.switch_page("pages/02_AI生成.py")
    
    with col3:
        st.markdown("""
        <div class="feature-card">
            <h4>📱 内容发布</h4>
            <p>一键发布到多个社交媒体平台</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("发布内容", key="quick_publish", use_container_width=True):
            st.switch_page("pages/03_内容发布.py")

def show_system_info():
    """显示系统信息"""
    with st.expander("🔧 系统信息", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**应用版本**: 1.0.0 MVP")
            st.write(f"**Python版本**: {sys.version.split()[0]}")
            st.write(f"**Streamlit版本**: {st.__version__}")
            st.write(f"**当前时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        with col2:
            st.write(f"**工作目录**: {os.getcwd()}")
            st.write(f"**数据库**: {'已连接' if os.path.exists('data/app.db') else '未连接'}")
            st.write(f"**日志目录**: logs/")
            st.write(f"**配置文件**: .env")

def main():
    """主函数"""
    # 初始化数据库
    if not os.path.exists('data/app.db'):
        with st.spinner("正在初始化数据库..."):
            init_database()
    
    # 侧边栏
    st.sidebar.title("🤖 Autograph.ai")
    st.sidebar.markdown("**智能内容自动化平台**")
    
    # 显示环境状态
    show_environment_status()
    
    # 侧边栏导航提示
    st.sidebar.markdown("""
    <div class="sidebar-info">
        <h4>📖 使用指南</h4>
        <p>1. 首先进行数据采集</p>
        <p>2. 使用AI生成内容</p>
        <p>3. 发布到各平台</p>
        <p>4. 查看历史记录</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 主页面内容
    st.markdown('<h1 class="main-header">🤖 Autograph.ai</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; font-size: 1.2rem; color: #666;">智能内容自动化平台 MVP版本</p>', unsafe_allow_html=True)
    
    # 欢迎信息
    st.markdown("""
    ### 🎉 欢迎使用 Autograph.ai MVP版本
    
    这是一个专为个人和小团队设计的智能内容自动化平台，帮助您：
    
    - 🔍 **智能采集**: 从微博、知乎等平台自动采集热门内容和趋势
    - 🤖 **AI生成**: 使用先进的AI模型生成高质量原创文章
    - 📱 **多平台发布**: 一键发布到微信公众号、微博、知乎等平台
    - 📊 **数据分析**: 实时监控发布效果和用户反馈
    
    请从左侧导航栏选择功能模块开始使用，或使用下方的快速操作按钮。
    """)
    
    # 快速统计
    st.markdown("---")
    show_quick_stats()
    
    # 快速操作
    st.markdown("---")
    show_quick_actions()
    
    # 平台分布图表
    st.markdown("---")
    show_platform_distribution()
    
    # 最近活动
    st.markdown("---")
    show_recent_activity()
    
    # 系统信息
    st.markdown("---")
    show_system_info()
    
    # 页脚
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; margin-top: 2rem;">
        <p>Autograph.ai MVP v1.0.0 | 基于 Streamlit 构建</p>
        <p>💡 提示：这是MVP版本，适合个人和小团队使用</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()