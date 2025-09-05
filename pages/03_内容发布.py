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

from modules.core.database import get_generated_content, save_publish_record, get_publish_records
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
def init_components():
    publisher = MultiPlatformPublisher()
    
    # 添加支持的平台
    platforms = ["微信公众号", "微博", "知乎", "今日头条", "小红书"]
    for platform in platforms:
        try:
            # 为微信公众号传递强制API发布配置
            config = {} if platform == "微信公众号" else None
            platform_publisher = create_publisher(platform, config)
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
            df['generated_at'] = pd.to_datetime(df['created_at'])
            return df
        return pd.DataFrame()
    except Exception as e:
        st.error(f"加载内容失败: {e}")
        return pd.DataFrame()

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

def display_platform_selection():
    """显示平台选择界面"""
    st.markdown('<div class="section-header">🌐 选择发布平台</div>', unsafe_allow_html=True)
    
    # 平台信息
    platforms_info = {
        "微信公众号": {
            "icon": "💬",
            "description": "微信公众号文章发布",
            "features": ["支持富文本", "自动排版", "定时发布"]
        },
        "微博": {
            "icon": "🐦",
            "description": "微博动态发布",
            "features": ["140字限制", "话题标签", "图片支持"]
        },
        "知乎": {
            "icon": "🎓",
            "description": "知乎文章/回答发布",
            "features": ["专业内容", "长文支持", "互动性强"]
        },
        "今日头条": {
            "icon": "📰",
            "description": "头条号文章发布",
            "features": ["算法推荐", "收益分成", "多媒体"]
        },
        "小红书": {
            "icon": "📕",
            "description": "小红书笔记发布",
            "features": ["图文并茂", "标签丰富", "种草分享"]
        }
    }
    
    # 平台选择
    selected_platforms = []
    
    cols = st.columns(3)
    
    for i, (platform, info) in enumerate(platforms_info.items()):
        with cols[i % 3]:
            # 创建平台卡片
            is_selected = st.checkbox(
                f"{info['icon']} {platform}",
                key=f"platform_{platform}"
            )
            
            if is_selected:
                selected_platforms.append(platform)
                
                # 显示平台特性
                st.caption(info['description'])
                for feature in info['features']:
                    st.caption(f"• {feature}")
    
    if selected_platforms:
        st.success(f"✅ 已选择 {len(selected_platforms)} 个平台: {', '.join(selected_platforms)}")
    
    return selected_platforms

def display_publish_config(selected_content, selected_platforms):
    """显示发布配置界面"""
    st.markdown('<div class="section-header">⚙️ 发布配置</div>', unsafe_allow_html=True)
    
    if not selected_content or not selected_platforms:
        st.markdown('<div class="warning-box">⚠️ 请先选择内容和发布平台</div>', unsafe_allow_html=True)
        return None
    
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
    
    for platform in selected_platforms:
        with st.expander(f"{platform} 配置"):
            if platform == "微博":
                # 微博特定配置
                if len(content) > 140:
                    st.warning(f"⚠️ 微博内容超过140字限制（当前{len(content)}字），将自动截取")
                    weibo_content = content[:137] + "..."
                else:
                    weibo_content = content
                
                st.text_area(f"微博内容预览", value=weibo_content, height=100, disabled=True)
                
                platform_configs[platform] = {
                    'content': weibo_content,
                    'max_length': 140
                }
            
            elif platform == "小红书":
                # 小红书特定配置
                st.info("💡 小红书建议添加相关图片和丰富的标签")
                
                xiaohongshu_tags = st.text_input(
                    f"小红书专用标签",
                    value=",".join(tags),
                    key=f"tags_{platform}"
                )
                
                platform_configs[platform] = {
                    'tags': xiaohongshu_tags.split(',') if xiaohongshu_tags else tags
                }
            
            else:
                # 其他平台的通用配置
                st.info(f"✅ {platform} 使用默认配置")
                platform_configs[platform] = {}
    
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
        df['published_at'] = pd.to_datetime(df['publish_time'])
        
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
            display_df['标题'] = display_df['content_title']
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
        selected_platforms = display_platform_selection()
        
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