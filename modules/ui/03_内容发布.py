#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容发布页面

提供多平台内容发布功能，包括：
- 选择发布内容
- 配置发布平台
- 自定义发布参数
- 批量发布管理
- 发布状态监控
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import json
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 尝试导入数据库模块，优先使用SQLite
try:
    from backend.core.sqlite_database import (
        get_generated_content, save_publish_record, get_publish_records,
        get_user_platform_configs
    )
    print("✅ 使用SQLite数据库")
    USE_SQLITE = True
except ImportError:
    try:
        from modules.core.database import (
            get_generated_content, save_publish_record, get_publish_records
        )
        print("✅ 使用默认数据库")
        USE_SQLITE = False
    except ImportError:
        print("⚠️ 数据库模块不可用，使用演示模式")
        USE_SQLITE = False
        
        # 定义演示函数
        def get_generated_content(limit=50):
            return []
        
        def save_publish_record(*args, **kwargs):
            return True
        
        def get_publish_records(limit=50):
            return []
from modules.publishing.publisher import (
    MultiPlatformPublisher, PublishConfig, PublishStatus,
    create_publisher
)

# 页面配置
st.set_page_config(
    page_title="内容发布 - Autograph.ai",
    page_icon="📤",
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

.platform-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1rem;
    border-radius: 0.5rem;
    color: white;
    text-align: center;
    margin: 0.5rem;
    cursor: pointer;
    transition: transform 0.2s;
}

.platform-card:hover {
    transform: translateY(-2px);
}

.platform-card.selected {
    background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
    box-shadow: 0 4px 8px rgba(0,0,0,0.2);
}

.publish-status {
    padding: 0.5rem 1rem;
    border-radius: 0.25rem;
    font-weight: bold;
    text-align: center;
    margin: 0.25rem 0;
}

.status-success {
    background-color: #d4edda;
    color: #155724;
    border: 1px solid #c3e6cb;
}

.status-failed {
    background-color: #f8d7da;
    color: #721c24;
    border: 1px solid #f5c6cb;
}

.status-pending {
    background-color: #fff3cd;
    color: #664d03;
    border: 1px solid #ffeaa7;
}

.content-preview {
    background-color: #f8f9fa;
    border: 1px solid #dee2e6;
    border-radius: 0.5rem;
    padding: 1.5rem;
    margin: 1rem 0;
    max-height: 300px;
    overflow-y: auto;
}

.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1rem;
    border-radius: 0.5rem;
    color: white;
    text-align: center;
    margin: 0.5rem 0;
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
</style>
""", unsafe_allow_html=True)

# 初始化组件
@st.cache_resource
def init_components():
    publisher = MultiPlatformPublisher()
    
    # 添加支持的平台
    platforms = ["微信公众号", "微博", "知乎", "今日头条", "小红书"]
    for platform in platforms:
        try:
            platform_publisher = create_publisher(platform)
            publisher.add_platform(platform, platform_publisher)
        except Exception as e:
            print(f"添加平台 {platform} 失败: {e}")
    
    return publisher

def load_generated_content():
    """加载生成的内容"""
    try:
        content = get_generated_content(limit=50)
        if content:
            df = pd.DataFrame(content)
            # 确保必要的列存在
            if 'created_at' in df.columns:
                df['generated_at'] = pd.to_datetime(df['created_at'])
            else:
                df['generated_at'] = pd.to_datetime('now')
            
            # 确保word_count列存在
            if 'word_count' not in df.columns:
                df['word_count'] = df['content'].str.len()
            
            # 填充缺失的字段
            df['title'] = df['title'].fillna('未命名内容')
            df['content'] = df['content'].fillna('')
            df['word_count'] = df['word_count'].fillna(0)
            
            return df
        return pd.DataFrame()
    except Exception as e:
        st.error(f"加载内容失败: {e}")
        # 返回示例数据用于演示
        sample_data = {
            'id': [1, 2, 3],
            'title': ['AI技术发展趋势分析', '数字化转型实践指南', '未来科技展望'],
            'content': [
                '人工智能技术正在快速发展，深度学习、机器学习等技术不断突破，为各行各业带来了前所未有的机遇...',
                '数字化转型已成为企业发展的必然趋势，通过技术创新和业务模式变革，企业可以提升效率...',
                '未来科技将呈现多元化发展趋势，量子计算、生物技术、新能源等领域将迎来重大突破...'
            ],
            'word_count': [500, 800, 600],
            'created_at': [
                datetime.now().isoformat(),
                (datetime.now() - timedelta(hours=2)).isoformat(),
                (datetime.now() - timedelta(days=1)).isoformat()
            ],
            'status': ['draft', 'draft', 'approved']
        }
        df = pd.DataFrame(sample_data)
        df['generated_at'] = pd.to_datetime(df['created_at'])
        return df

def display_content_selection(df):
    """显示内容选择界面"""
    st.markdown('<div class="section-header">📝 选择发布内容</div>', unsafe_allow_html=True)
    
    if df.empty:
        st.markdown('<div class="warning-box">⚠️ 暂无生成内容，请先前往AI生成页面创建内容。</div>', unsafe_allow_html=True)
        return None
    
    # 内容统计
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f'<div class="metric-card"><h3>{len(df)}</h3><p>总内容数</p></div>', unsafe_allow_html=True)
    
    with col2:
        recent_count = len(df[df['generated_at'] > datetime.now() - timedelta(days=1)])
        st.markdown(f'<div class="metric-card"><h3>{recent_count}</h3><p>24小时内</p></div>', unsafe_allow_html=True)
    
    with col3:
        avg_words = int(df['word_count'].mean()) if 'word_count' in df.columns else 0
        st.markdown(f'<div class="metric-card"><h3>{avg_words}</h3><p>平均字数</p></div>', unsafe_allow_html=True)
    
    with col4:
        total_words = df['word_count'].sum() if 'word_count' in df.columns else 0
        st.markdown(f'<div class="metric-card"><h3>{total_words:,}</h3><p>总字数</p></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 内容筛选
    col1, col2 = st.columns(2)
    
    with col1:
        date_range = st.date_input(
            "选择日期范围",
            value=(datetime.now().date() - timedelta(days=7), datetime.now().date()),
            max_value=datetime.now().date()
        )
    
    with col2:
        min_words = st.number_input(
            "最小字数",
            min_value=0,
            value=0,
            step=100
        )
    
    # 应用筛选
    filtered_df = df[
        (df['generated_at'].dt.date >= date_range[0]) &
        (df['generated_at'].dt.date <= date_range[1]) &
        (df['word_count'] >= min_words)
    ]
    
    if filtered_df.empty:
        st.warning("筛选条件下没有内容，请调整筛选条件。")
        return None
    
    # 内容选择
    st.markdown(f"**可选内容: {len(filtered_df)} 篇**")
    
    # 显示内容列表
    selected_content = None
    
    for idx, row in filtered_df.iterrows():
        with st.expander(f"📄 {row['title']} ({row['generated_at'].strftime('%Y-%m-%d %H:%M')})"):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.write(f"**字数:** {row['word_count']}")
                st.write(f"**内容预览:** {row['content'][:200]}...")
            
            with col2:
                if st.button(f"选择此内容", key=f"select_{row['id']}", type="primary"):
                    selected_content = row.to_dict()
                    st.session_state.selected_content = selected_content
                    st.success("✅ 内容已选择")
                    st.rerun()
    
    # 返回已选择的内容
    return st.session_state.get('selected_content')

def load_configured_platforms():
    """加载已配置的平台"""
    try:
        # 优先尝试从SQLite数据库获取
        if USE_SQLITE:
            try:
                platform_data = get_user_platform_configs(1)  # 用户ID为1
                platforms = platform_data.get("platforms", {})
                
                # 转换为发布页面需要的格式
                configured_platforms = {}
                
                # 平台名称映射
                platform_name_mapping = {
                    "wechat": "微信公众号",
                    "weibo": "新浪微博", 
                    "zhihu": "知乎",
                    "toutiao": "今日头条",
                    "xiaohongshu": "小红书",
                    "douyin": "抖音",
                    "bilibili": "哔哩哔哩",
                    "kuaishou": "快手"
                }
                
                for platform_key, platform_config in platforms.items():
                    # 只包含已启用且已配置的平台
                    if (platform_config.get("enabled", False) and 
                        platform_config.get("configured", False) and
                        platform_config.get("status") == "已启用"):
                        
                        platform_name = platform_name_mapping.get(platform_key, platform_key)
                        
                        # 创建账号信息（从配置中提取）
                        config_data = platform_config.get("config", {})
                        account_name = config_data.get("account_name", f"{platform_name}账号")
                        
                        configured_platforms[platform_name] = [{
                            'id': platform_key,
                            'name': account_name,
                            'status': 'active',
                            'last_used': platform_config.get("last_updated"),
                            'platform_key': platform_key,
                            'config': config_data
                        }]
                
                print(f"从SQLite数据库获取到的平台配置: {configured_platforms}")
                if configured_platforms:
                    return configured_platforms
                    
            except Exception as e:
                print(f"SQLite数据库查询失败: {e}")
        
        # 尝试从后端API获取平台配置
        import requests
        import json
        
        api_url = "http://localhost:8000/api/config/configs/platform"
        
        # 模拟用户认证（实际应用中应该从session或其他地方获取）
        headers = {
            "Authorization": "Bearer demo_token",  # 实际应该是真实的JWT token
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.get(api_url, headers=headers, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if data.get("success") and "data" in data:
                    platform_data = data["data"]
                    platforms = platform_data.get("platforms", {})
                    
                    # 转换为发布页面需要的格式
                    configured_platforms = {}
                    
                    # 平台名称映射
                    platform_name_mapping = {
                        "wechat": "微信公众号",
                        "weibo": "新浪微博", 
                        "zhihu": "知乎",
                        "toutiao": "今日头条",
                        "xiaohongshu": "小红书",
                        "douyin": "抖音",
                        "bilibili": "哔哩哔哩",
                        "kuaishou": "快手"
                    }
                    
                    for platform_key, platform_config in platforms.items():
                        # 只包含已启用且已配置的平台
                        if (platform_config.get("enabled", False) and 
                            platform_config.get("configured", False) and
                            platform_config.get("status") == "已启用"):
                            
                            platform_name = platform_name_mapping.get(platform_key, platform_key)
                            
                            # 创建账号信息（从配置中提取）
                            config_data = platform_config.get("config", {})
                            account_name = config_data.get("account_name", f"{platform_name}账号")
                            
                            configured_platforms[platform_name] = [{
                                'id': platform_key,
                                'name': account_name,
                                'status': 'active',
                                'last_used': platform_config.get("last_updated"),
                                'platform_key': platform_key,
                                'config': config_data
                            }]
                    
                    print(f"从API获取到的平台配置: {configured_platforms}")
                    return configured_platforms
            
        except requests.exceptions.RequestException as e:
            print(f"API请求失败: {e}")
        
        # 如果API调用失败，尝试从本地配置文件获取
        try:
            import os
            config_file = os.path.join(os.path.dirname(__file__), '../../config/platform_config.json')
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    local_config = json.load(f)
                    return local_config.get("configured_platforms", {})
        except Exception as e:
            print(f"读取本地配置失败: {e}")
        
        # 最后返回示例配置用于演示
        print("使用演示配置数据")
        return get_demo_platform_config()
            
    except Exception as e:
        print(f"获取配置平台失败: {e}")
        # 返回示例配置用于演示
        return get_demo_platform_config()

def get_demo_platform_config():
    """获取演示平台配置"""
    return {
        "微信公众号": [{
            "id": "wechat_demo", 
            "name": "AI科技公众号", 
            "status": "active", 
            "platform_key": "wechat",
            "last_used": "2024-12-19"
        }],
        "新浪微博": [{
            "id": "weibo_demo", 
            "name": "AI科技微博", 
            "status": "active", 
            "platform_key": "weibo",
            "last_used": "2024-12-18"
        }],
        "知乎": [{
            "id": "zhihu_demo", 
            "name": "AI技术专栏", 
            "status": "active", 
            "platform_key": "zhihu",
            "last_used": "2024-12-17"
        }],
        "小红书": [{
            "id": "xiaohongshu_demo", 
            "name": "AI生活分享", 
            "status": "active", 
            "platform_key": "xiaohongshu",
            "last_used": "2024-12-16"
        }],
        "今日头条": [{
            "id": "toutiao_demo", 
            "name": "AI资讯头条", 
            "status": "active", 
            "platform_key": "toutiao",
            "last_used": "2024-12-15"
        }]
    }

def display_platform_selection():
    """显示平台选择界面"""
    st.markdown('<div class="section-header">🌐 选择发布平台</div>', unsafe_allow_html=True)
    
    # 获取已配置的平台
    configured_platforms = load_configured_platforms()
    
    if not configured_platforms:
        st.markdown('<div class="warning-box">⚠️ 暂无已配置的发布平台，请先前往系统配置页面配置平台账号。</div>', unsafe_allow_html=True)
        
        # 提供配置链接提示
        col1, col2 = st.columns([2, 1])
        with col1:
            st.info("💡 您可以在系统配置页面配置各个平台的发布账号")
        with col2:
            if st.button("🔧 前往配置", type="primary"):
                st.switch_page("pages/02_系统配置.py")
        
        return []
    
    # 平台信息（扩展支持更多平台）
    platforms_info = {
        "微信公众号": {
            "icon": "💬",
            "description": "微信公众号文章发布",
            "features": ["支持富文本", "自动排版", "定时发布"],
            "color": "#07C160"
        },
        "新浪微博": {
            "icon": "🐦", 
            "description": "新浪微博动态发布",
            "features": ["140字限制", "话题标签", "图片支持"],
            "color": "#E6162D"
        },
        "知乎": {
            "icon": "🎓",
            "description": "知乎文章/回答发布",
            "features": ["专业内容", "长文支持", "互动性强"],
            "color": "#0084FF"
        },
        "今日头条": {
            "icon": "📰",
            "description": "头条号文章发布",
            "features": ["算法推荐", "收益分成", "多媒体"],
            "color": "#FF6B35"
        },
        "小红书": {
            "icon": "📕",
            "description": "小红书笔记发布",
            "features": ["图文并茂", "标签丰富", "种草分享"],
            "color": "#FF2442"
        },
        "抖音": {
            "icon": "🎵",
            "description": "抖音短视频发布",
            "features": ["短视频", "热门话题", "算法推荐"],
            "color": "#000000"
        },
        "哔哩哔哩": {
            "icon": "📺",
            "description": "B站视频/专栏发布",
            "features": ["视频内容", "弹幕互动", "UP主生态"],
            "color": "#00A1D6"
        },
        "快手": {
            "icon": "⚡",
            "description": "快手短视频发布",
            "features": ["短视频", "直播带货", "社区互动"],
            "color": "#FF6600"
        }
    }
    
    st.markdown(f"**📊 已配置平台: {len(configured_platforms)} 个**")
    
    # 显示配置状态
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("可用平台", len(configured_platforms))
    with col2:
        total_accounts = sum(len(accounts) for accounts in configured_platforms.values())
        st.metric("总账号数", total_accounts)
    with col3:
        active_accounts = sum(
            len([acc for acc in accounts if acc['status'] == 'active']) 
            for accounts in configured_platforms.values()
        )
        st.metric("活跃账号", active_accounts)
    
    # 平台选择
    selected_platforms = []
    selected_accounts = {}
    
    st.markdown("---")
    st.markdown("**🎯 选择发布平台和账号:**")
    
    # 使用网格布局显示平台卡片
    cols_per_row = 2
    platforms_list = list(configured_platforms.items())
    
    for i in range(0, len(platforms_list), cols_per_row):
        cols = st.columns(cols_per_row)
        
        for j, (platform, accounts) in enumerate(platforms_list[i:i+cols_per_row]):
            with cols[j]:
                info = platforms_info.get(platform, {
                    "icon": "🔗",
                    "description": f"{platform}平台发布",
                    "features": ["内容发布"],
                    "color": "#666666"
                })
                
                # 创建平台卡片
                card_color = info.get("color", "#667eea")
                
                # 平台卡片HTML
                card_html = f"""
                <div style="
                    background: linear-gradient(135deg, {card_color}22 0%, {card_color}44 100%);
                    border: 2px solid {card_color};
                    border-radius: 12px;
                    padding: 16px;
                    margin: 8px 0;
                    text-align: center;
                    min-height: 120px;
                ">
                    <div style="font-size: 2rem; margin-bottom: 8px;">{info['icon']}</div>
                    <div style="font-weight: bold; font-size: 1.1rem; color: {card_color}; margin-bottom: 4px;">{platform}</div>
                    <div style="font-size: 0.9rem; color: #666; margin-bottom: 8px;">{info['description']}</div>
                    <div style="font-size: 0.8rem; color: #888;">账号数: {len(accounts)}</div>
                </div>
                """
                
                st.markdown(card_html, unsafe_allow_html=True)
                
                # 账号选择逻辑
                if len(accounts) == 1:
                    # 只有一个账号，直接选择平台
                    is_selected = st.checkbox(
                        f"发布到 {platform}",
                        key=f"platform_{platform}"
                    )
                    
                    if is_selected:
                        selected_platforms.append(platform)
                        selected_accounts[platform] = accounts[0]['id']
                        st.success(f"✅ 使用: {accounts[0]['name']}")
                
                else:
                    # 多个账号，需要选择具体账号
                    account_options = ["不发布到此平台"] + [f"{acc['name']}" for acc in accounts]
                    
                    selected_account_name = st.selectbox(
                        f"选择账号",
                        options=account_options,
                        key=f"account_{platform}"
                    )
                    
                    if selected_account_name != "不发布到此平台":
                        selected_platforms.append(platform)
                        # 找到对应的账号ID
                        for acc in accounts:
                            if acc['name'] == selected_account_name:
                                selected_accounts[platform] = acc['id']
                                break
                        st.success(f"✅ 已选择: {selected_account_name}")
    
    # 显示选择结果
    if selected_platforms:
        st.markdown("---")
        st.success(f"✅ 已选择 {len(selected_platforms)} 个平台: {', '.join(selected_platforms)}")
        
        # 显示选择的账号详情
        with st.expander("📋 发布详情预览", expanded=True):
            for platform in selected_platforms:
                account_id = selected_accounts.get(platform)
                # 找到对应的账号信息
                account_info = None
                for acc in configured_platforms[platform]:
                    if acc['id'] == account_id:
                        account_info = acc
                        break
                
                if account_info:
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        info = platforms_info.get(platform, {})
                        st.write(f"{info.get('icon', '🔗')} **{platform}**")
                    with col2:
                        st.write(f"账号: {account_info['name']}")
                    with col3:
                        status_color = "🟢" if account_info['status'] == 'active' else "🔴"
                        st.write(f"状态: {status_color} {account_info['status']}")
                    with col4:
                        if account_info.get('last_used'):
                            st.write(f"最后使用: {account_info['last_used'][:10]}")
                        else:
                            st.write("最后使用: 未知")
    else:
        st.info("💡 请选择至少一个发布平台")
    
    return selected_platforms, selected_accounts

def check_platform_config_status():
    """检查平台配置状态"""
    try:
        import requests
        
        api_url = "http://localhost:8000/api/config/configs/platform"
        headers = {
            "Authorization": "Bearer demo_token",
            "Content-Type": "application/json"
        }
        
        response = requests.get(api_url, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get("success") and "data" in data:
                platform_data = data["data"]
                summary = platform_data.get("summary", {})
                
                return {
                    "total_platforms": summary.get("total_platforms", 0),
                    "enabled_platforms": summary.get("enabled_platforms", 0),
                    "configured_platforms": summary.get("configured_platforms", 0),
                    "status": "success"
                }
    except Exception as e:
        print(f"检查平台配置状态失败: {e}")
    
    return {
        "total_platforms": 8,
        "enabled_platforms": 3,
        "configured_platforms": 3,
        "status": "demo"
    }

def display_publish_config(selected_content, selected_platforms):
    """显示发布配置界面"""
    st.markdown('<div class="section-header">⚙️ 发布配置</div>', unsafe_allow_html=True)
    
    if not selected_content or not selected_platforms:
        st.markdown('<div class="warning-box">⚠️ 请先选择内容和发布平台</div>', unsafe_allow_html=True)
        return None
    
    # 显示平台配置状态
    config_status = check_platform_config_status()
    
    if config_status["status"] == "demo":
        st.markdown('<div class="info-box">💡 当前为演示模式，实际发布需要在系统配置中配置各平台的API密钥</div>', unsafe_allow_html=True)
    else:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("支持平台", config_status["total_platforms"])
        with col2:
            st.metric("已配置", config_status["configured_platforms"])
        with col3:
            st.metric("已启用", config_status["enabled_platforms"])
    
    # 基本配置
    col1, col2 = st.columns(2)
    
    with col1:
        # 标题编辑
        title = st.text_input(
            "发布标题",
            value=selected_content['title'],
            max_chars=100
        )
        
        # 标签设置
        tags_input = st.text_input(
            "标签（用逗号分隔）",
            placeholder="例如：人工智能,科技,趋势分析"
        )
        
        tags = [tag.strip() for tag in tags_input.split(',') if tag.strip()] if tags_input else []
        
        # 发布时间
        publish_mode = st.radio(
            "发布时间",
            ["立即发布", "定时发布"]
        )
        
        publish_time = None
        if publish_mode == "定时发布":
            col_date, col_time = st.columns(2)
            with col_date:
                publish_date = st.date_input(
                    "发布日期",
                    min_value=datetime.now().date()
                )
            with col_time:
                publish_time_input = st.time_input(
                    "发布时间",
                    value=datetime.now().time()
                )
            
            publish_time = datetime.combine(publish_date, publish_time_input)
    
    with col2:
        # 内容设置
        is_original = st.checkbox("标记为原创", value=True)
        allow_comment = st.checkbox("允许评论", value=True)
        
        visibility = st.selectbox(
            "可见性",
            ["公开", "仅粉丝", "私密"]
        )
        
        # 分类设置
        category = st.selectbox(
            "内容分类",
            ["科技", "教育", "娱乐", "生活", "商业", "其他"]
        )
        
        # 封面图片
        st.markdown("**🖼️ 封面图片**")
        cover_image_file = st.file_uploader(
            "上传封面图片",
            type=['png', 'jpg', 'jpeg', 'gif', 'webp'],
            help="支持 PNG、JPG、JPEG、GIF、WebP 格式"
        )
        
        # 图片预览
        if cover_image_file is not None:
            st.image(cover_image_file, caption="封面图片预览", width=300)
            cover_image = cover_image_file.name
        else:
            cover_image = None
            
        # 备用：也可以输入图片URL
        cover_image_url = st.text_input(
            "或输入图片URL（可选）",
            placeholder="https://example.com/image.jpg",
            help="如果没有上传图片，可以输入图片链接"
        )
        
        if cover_image_url and not cover_image_file:
            try:
                st.image(cover_image_url, caption="封面图片预览", width=300)
                cover_image = cover_image_url
            except:
                st.error("❌ 无法加载图片URL，请检查链接是否有效")
    
    # 内容预览和编辑
    st.markdown("**📄 内容预览与编辑**")
    
    content = st.text_area(
        "发布内容",
        value=selected_content['content'],
        height=300,
        help="可以在此编辑内容，适配不同平台的要求"
    )
    
    # 平台特定配置
    st.markdown("**🔧 平台特定配置**")
    
    platform_configs = {}
    
    # 平台特定规则和配置
    platform_rules = {
        "新浪微博": {
            "max_length": 140,
            "supports_images": True,
            "supports_hashtags": True,
            "content_type": "短文本"
        },
        "微信公众号": {
            "max_length": 10000,
            "supports_images": True,
            "supports_rich_text": True,
            "content_type": "长文章"
        },
        "知乎": {
            "max_length": 50000,
            "supports_images": True,
            "supports_rich_text": True,
            "content_type": "专业文章"
        },
        "小红书": {
            "max_length": 1000,
            "supports_images": True,
            "supports_hashtags": True,
            "content_type": "图文笔记"
        },
        "今日头条": {
            "max_length": 20000,
            "supports_images": True,
            "supports_rich_text": True,
            "content_type": "资讯文章"
        },
        "抖音": {
            "max_length": 55,
            "supports_video": True,
            "supports_hashtags": True,
            "content_type": "短视频"
        },
        "哔哩哔哩": {
            "max_length": 2000,
            "supports_video": True,
            "supports_rich_text": True,
            "content_type": "视频/专栏"
        },
        "快手": {
            "max_length": 50,
            "supports_video": True,
            "supports_hashtags": True,
            "content_type": "短视频"
        }
    }
    
    for platform in selected_platforms:
        rules = platform_rules.get(platform, {})
        max_length = rules.get("max_length", 10000)
        content_type = rules.get("content_type", "通用内容")
        
        with st.expander(f"{platform} 配置 - {content_type}"):
            # 内容长度检查
            current_length = len(content)
            
            if current_length > max_length:
                st.warning(f"⚠️ {platform}内容超过{max_length}字限制（当前{current_length}字）")
                
                # 提供内容截取选项
                truncate_option = st.radio(
                    f"处理方式",
                    ["自动截取", "手动编辑", "保持原样"],
                    key=f"truncate_{platform}"
                )
                
                if truncate_option == "自动截取":
                    platform_content = content[:max_length-3] + "..."
                    st.text_area(f"{platform}内容预览", value=platform_content, height=100, disabled=True)
                elif truncate_option == "手动编辑":
                    platform_content = st.text_area(
                        f"编辑{platform}内容",
                        value=content[:max_length],
                        max_chars=max_length,
                        height=150,
                        key=f"content_{platform}"
                    )
                else:
                    platform_content = content
                    st.warning("⚠️ 内容可能无法正常发布")
            else:
                st.success(f"✅ 内容长度符合{platform}要求（{current_length}/{max_length}字）")
                platform_content = content
            
            # 平台特定设置
            if platform in ["新浪微博", "小红书", "抖音", "快手"] and rules.get("supports_hashtags"):
                # 话题标签设置
                hashtags = st.text_input(
                    f"{platform}话题标签（用空格分隔）",
                    placeholder="例如：#人工智能 #科技趋势 #AI发展",
                    key=f"hashtags_{platform}"
                )
                
                platform_configs[platform] = {
                    'content': platform_content,
                    'hashtags': hashtags.split() if hashtags else [],
                    'max_length': max_length
                }
            
            elif platform == "小红书":
                # 小红书特殊配置
                st.info("💡 小红书建议添加相关图片和丰富的标签")
                
                xiaohongshu_tags = st.text_input(
                    f"小红书标签（用逗号分隔）",
                    value=",".join(tags),
                    key=f"tags_{platform}"
                )
                
                # 小红书封面图片要求
                st.markdown("**📸 封面图片要求**")
                st.caption("• 建议尺寸：3:4 或 1:1")
                st.caption("• 图片清晰，主题突出")
                st.caption("• 避免过多文字")
                
                platform_configs[platform] = {
                    'content': platform_content,
                    'tags': xiaohongshu_tags.split(',') if xiaohongshu_tags else tags,
                    'max_length': max_length
                }
            
            elif platform in ["抖音", "快手", "哔哩哔哩"] and rules.get("supports_video"):
                # 视频平台配置
                st.info(f"📹 {platform}主要为视频内容平台，文字内容将作为视频描述")
                
                video_title = st.text_input(
                    f"{platform}视频标题",
                    value=title,
                    key=f"video_title_{platform}"
                )
                
                platform_configs[platform] = {
                    'content': platform_content,
                    'video_title': video_title,
                    'content_type': 'video_description',
                    'max_length': max_length
                }
            
            else:
                # 其他平台的通用配置
                st.info(f"✅ {platform} 使用默认配置")
                platform_configs[platform] = {
                    'content': platform_content,
                    'max_length': max_length
                }
    
    # 创建发布配置
    config = PublishConfig(
        platform="multi",
        account_id="default",
        title=title,
        content=content,
        tags=tags,
        cover_image=cover_image if cover_image else None,
        publish_time=publish_time,
        is_original=is_original,
        allow_comment=allow_comment,
        visibility=visibility.lower(),
        category=category
    )
    
    return config, platform_configs

def display_publish_interface(publisher, config, selected_platforms, platform_configs, selected_content):
    """显示发布界面"""
    st.markdown('<div class="section-header">🚀 执行发布</div>', unsafe_allow_html=True)
    
    if not config or not selected_platforms:
        st.markdown('<div class="warning-box">⚠️ 请完成发布配置</div>', unsafe_allow_html=True)
        return
    
    # 发布预览
    with st.expander("📋 发布预览", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"**标题:** {config.title}")
            st.write(f"**平台:** {', '.join(selected_platforms)}")
            st.write(f"**标签:** {', '.join(config.tags) if config.tags else '无'}")
            st.write(f"**字数:** {len(config.content)}")
        
        with col2:
            st.write(f"**发布时间:** {'立即发布' if not config.publish_time else config.publish_time.strftime('%Y-%m-%d %H:%M')}")
            st.write(f"**原创标记:** {'是' if config.is_original else '否'}")
            st.write(f"**允许评论:** {'是' if config.allow_comment else '否'}")
            st.write(f"**可见性:** {config.visibility}")
    
    # 发布按钮
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if st.button("🚀 开始发布", type="primary", use_container_width=True):
            # 显示发布进度
            progress_bar = st.progress(0)
            status_placeholder = st.empty()
            
            with status_placeholder.container():
                st.info("🔄 正在准备发布...")
            
            try:
                # 执行发布
                results = publisher.publish_to_platforms(selected_platforms, config)
                
                progress_bar.progress(80)
                
                # 保存发布记录
                for result in results['results']:
                    save_publish_record(
                        content_id=selected_content['id'],
                        platform=result['platform'],
                        platform_post_id=result.get('publish_id', ''),
                        status="成功" if result['success'] else "失败",
                        response_data=None,
                        error_message=result.get('message', '') if not result['success'] else None
                    )
                
                progress_bar.progress(100)
                
                # 清除进度显示
                progress_bar.empty()
                status_placeholder.empty()
                
                # 显示发布结果
                st.session_state.publish_results = results
                st.session_state.show_results = True
                
                st.rerun()
            
            except Exception as e:
                progress_bar.empty()
                status_placeholder.empty()
                st.error(f"❌ 发布过程中出现错误: {e}")
    
    # 显示发布结果
    if st.session_state.get('show_results') and st.session_state.get('publish_results'):
        display_publish_results(st.session_state.publish_results)

def display_publish_results(results):
    """显示发布结果"""
    st.markdown('<div class="section-header">📊 发布结果</div>', unsafe_allow_html=True)
    
    # 总体统计
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("总平台数", results['total_platforms'])
    
    with col2:
        st.metric("成功发布", results['success_count'], delta=results['success_count'])
    
    with col3:
        st.metric("发布失败", results['failed_count'], delta=-results['failed_count'] if results['failed_count'] > 0 else 0)
    
    # 详细结果
    st.markdown("**📋 详细结果:**")
    
    for result in results['results']:
        if result['success']:
            st.markdown(f'<div class="publish-status status-success">✅ {result["platform"]}: {result["message"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="publish-status status-failed">❌ {result["platform"]}: {result["message"]}</div>', unsafe_allow_html=True)
    
    # 操作按钮
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📋 复制结果"):
            result_text = f"发布结果 ({results['published_at']})\n"
            result_text += f"成功: {results['success_count']}, 失败: {results['failed_count']}\n\n"
            
            for result in results['results']:
                status = "✅" if result['success'] else "❌"
                result_text += f"{status} {result['platform']}: {result['message']}\n"
            
            st.code(result_text, language="text")
    
    with col2:
        if st.button("🔄 重新发布失败项"):
            failed_platforms = [r['platform'] for r in results['results'] if not r['success']]
            if failed_platforms:
                st.info(f"将重新发布到: {', '.join(failed_platforms)}")
                # 这里可以添加重新发布的逻辑
            else:
                st.success("所有平台都发布成功，无需重新发布")
    
    with col3:
        if st.button("🆕 发布新内容"):
            # 清除结果和选择
            st.session_state.show_results = False
            st.session_state.publish_results = None
            st.session_state.selected_content = None
            st.rerun()

def display_publish_history():
    """显示发布历史"""
    st.markdown('<div class="section-header">📚 发布历史</div>', unsafe_allow_html=True)
    
    try:
        history = get_publish_records(limit=50)
        
        if not history:
            st.info("暂无发布历史")
            return
        
        # 转换为DataFrame
        df = pd.DataFrame(history)
        df['published_at'] = pd.to_datetime(df['published_at'])
        
        # 统计信息
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_records = len(df)
            st.metric("总发布次数", total_records)
        
        with col2:
            success_count = len(df[df['status'] == '成功'])
            st.metric("成功次数", success_count)
        
        with col3:
            failed_count = len(df[df['status'] == '失败'])
            st.metric("失败次数", failed_count)
        
        with col4:
            success_rate = (success_count / total_records * 100) if total_records > 0 else 0
            st.metric("成功率", f"{success_rate:.1f}%")
        
        # 平台统计
        st.markdown("**📊 平台统计:**")
        platform_stats = df.groupby('platform')['status'].value_counts().unstack(fill_value=0)
        
        if not platform_stats.empty:
            st.dataframe(platform_stats, use_container_width=True)
        
        # 历史记录
        st.markdown("**📋 发布记录:**")
        
        # 筛选选项
        col1, col2, col3 = st.columns(3)
        
        with col1:
            platform_filter = st.selectbox(
                "筛选平台",
                ["全部"] + df['platform'].unique().tolist()
            )
        
        with col2:
            status_filter = st.selectbox(
                "筛选状态",
                ["全部", "成功", "失败"]
            )
        
        with col3:
            days_filter = st.selectbox(
                "时间范围",
                ["全部", "今天", "最近7天", "最近30天"]
            )
        
        # 应用筛选
        filtered_df = df.copy()
        
        if platform_filter != "全部":
            filtered_df = filtered_df[filtered_df['platform'] == platform_filter]
        
        if status_filter != "全部":
            filtered_df = filtered_df[filtered_df['status'] == status_filter]
        
        if days_filter != "全部":
            days_map = {"今天": 1, "最近7天": 7, "最近30天": 30}
            days = days_map[days_filter]
            cutoff_date = datetime.now() - timedelta(days=days)
            filtered_df = filtered_df[filtered_df['published_at'] >= cutoff_date]
        
        # 显示筛选后的记录
        if filtered_df.empty:
            st.info("筛选条件下没有记录")
        else:
            # 格式化显示
            display_df = filtered_df.copy()
            display_df['发布时间'] = display_df['published_at'].dt.strftime('%Y-%m-%d %H:%M')
            display_df['标题'] = display_df['title']
            display_df['平台'] = display_df['platform']
            display_df['状态'] = display_df['status']
            
            # 只显示需要的列
            show_columns = ['发布时间', '标题', '平台', '状态']
            st.dataframe(
                display_df[show_columns],
                use_container_width=True,
                hide_index=True
            )
    
    except Exception as e:
        st.error(f"加载发布历史失败: {e}")

def main():
    """主函数"""
    # 页面标题
    st.markdown('<div class="main-header">📤 内容发布</div>', unsafe_allow_html=True)
    
    # 初始化组件
    publisher = init_components()
    
    # 初始化session state
    if 'selected_content' not in st.session_state:
        st.session_state.selected_content = None
    if 'show_results' not in st.session_state:
        st.session_state.show_results = False
    if 'publish_results' not in st.session_state:
        st.session_state.publish_results = None
    
    # API配置提示
    st.markdown('<div class="info-box">💡 当前为演示模式，实际发布需要配置各平台的API密钥。发布结果将以模拟方式显示。</div>', unsafe_allow_html=True)
    
    # 主要功能区域
    tab1, tab2 = st.tabs(["📤 发布内容", "📚 发布历史"])
    
    with tab1:
        # 加载生成的内容
        df = load_generated_content()
        
        # 内容选择
        selected_content = display_content_selection(df)
        
        # 平台选择
        platform_result = display_platform_selection()
        if isinstance(platform_result, tuple):
            selected_platforms, selected_accounts = platform_result
        else:
            selected_platforms = platform_result if platform_result else []
            selected_accounts = {}
        
        # 发布配置
        config_result = display_publish_config(selected_content, selected_platforms)
        
        if config_result:
            config, platform_configs = config_result
            
            # 发布界面
            display_publish_interface(publisher, config, selected_platforms, platform_configs, selected_content)
    
    with tab2:
        display_publish_history()

if __name__ == "__main__":
    main()