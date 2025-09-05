#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据采集页面

功能包括：
- 多平台数据采集配置
- 关键词和过滤条件设置
- 实时采集进度显示
- 采集结果预览和导出
- 历史采集数据管理
"""

import streamlit as st
import pandas as pd
import sys
from datetime import datetime, timedelta
from pathlib import Path
import time
import json

# 添加项目根目录到Python路径
sys.path.append(str(Path(__file__).parent.parent))

from modules.core.database import save_collected_data, get_collected_data, delete_collected_data
from modules.data_collection.data_collector import DataCollector

# 页面配置
st.set_page_config(
    page_title="数据采集 - Autograph.ai",
    page_icon="📊",
    layout="wide"
)

# 自定义CSS
st.markdown("""
<style>
    .collection-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #007bff;
        margin: 1rem 0;
    }
    
    .platform-tag {
        background: #e3f2fd;
        color: #1976d2;
        padding: 0.2rem 0.5rem;
        border-radius: 15px;
        font-size: 0.8rem;
        margin: 0.2rem;
        display: inline-block;
    }
    
    .engagement-high {
        color: #4caf50;
        font-weight: bold;
    }
    
    .engagement-medium {
        color: #ff9800;
        font-weight: bold;
    }
    
    .engagement-low {
        color: #f44336;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

def get_engagement_class(engagement):
    """根据互动数返回CSS类名"""
    if engagement >= 10000:
        return "engagement-high"
    elif engagement >= 1000:
        return "engagement-medium"
    else:
        return "engagement-low"

def format_engagement(engagement):
    """格式化互动数显示"""
    if engagement >= 10000:
        return f"{engagement/10000:.1f}万"
    elif engagement >= 1000:
        return f"{engagement/1000:.1f}k"
    else:
        return str(engagement)

def show_collection_config():
    """显示采集配置界面"""
    st.subheader("📊 数据采集配置")
    
    with st.form("collection_config"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**关键词设置**")
            keywords = st.text_area(
                "关键词 (每行一个)",
                value="人工智能\n机器学习\n自动化\nChatGPT\n深度学习",
                height=120,
                help="输入您感兴趣的关键词，每行一个。系统将采集包含这些关键词的内容。"
            )
            
            # 高级关键词选项
            with st.expander("🔧 高级关键词设置"):
                keyword_mode = st.radio(
                    "匹配模式",
                    ["包含任一关键词", "包含所有关键词", "精确匹配"],
                    help="选择关键词匹配方式"
                )
                
                exclude_keywords = st.text_area(
                    "排除关键词 (可选)",
                    placeholder="广告\n推广\n营销",
                    height=68,
                    help="包含这些词的内容将被过滤掉"
                )
        
        with col2:
            st.markdown("**平台选择**")
            platforms = st.multiselect(
                "选择采集平台",
                ["微博热搜", "知乎热榜", "百度热点", "今日头条", "抖音热门", "小红书"],
                default=["微博热搜", "知乎热榜"],
                help="选择要采集数据的平台"
            )
            
            st.markdown("**采集参数**")
            max_items = st.slider(
                "每平台最大采集数量", 
                10, 200, 50,
                help="每个平台最多采集多少条数据"
            )
            
            min_engagement = st.slider(
                "最小互动数过滤", 
                0, 10000, 500,
                step=100,
                help="只采集互动数大于此值的内容"
            )
            
            # 时间范围设置
            time_range = st.selectbox(
                "时间范围",
                ["最近24小时", "最近3天", "最近7天", "最近30天", "不限制"],
                help="只采集指定时间范围内的内容"
            )
        
        # 采集选项
        st.markdown("**采集选项**")
        col3, col4, col5 = st.columns(3)
        
        with col3:
            include_content = st.checkbox("包含完整内容", value=True, help="是否采集完整的文章内容")
            include_comments = st.checkbox("包含热门评论", value=False, help="是否采集热门评论数据")
        
        with col4:
            auto_translate = st.checkbox("自动翻译", value=False, help="自动翻译非中文内容")
            remove_duplicates = st.checkbox("去重处理", value=True, help="自动去除重复内容")
        
        with col5:
            save_images = st.checkbox("保存图片链接", value=False, help="保存内容中的图片链接")
            extract_tags = st.checkbox("提取标签", value=True, help="自动提取内容标签")
        
        # 提交按钮
        submitted = st.form_submit_button(
            "🚀 开始采集", 
            type="primary",
            use_container_width=True
        )
        
        return submitted, {
            'keywords': [k.strip() for k in keywords.split('\n') if k.strip()],
            'exclude_keywords': [k.strip() for k in exclude_keywords.split('\n') if k.strip()] if exclude_keywords else [],
            'platforms': platforms,
            'max_items': max_items,
            'min_engagement': min_engagement,
            'time_range': time_range,
            'keyword_mode': keyword_mode,
            'include_content': include_content,
            'include_comments': include_comments,
            'auto_translate': auto_translate,
            'remove_duplicates': remove_duplicates,
            'save_images': save_images,
            'extract_tags': extract_tags
        }

def run_collection(config):
    """执行数据采集"""
    if not config['keywords']:
        st.error("❌ 请输入至少一个关键词")
        return False
    
    if not config['platforms']:
        st.error("❌ 请选择至少一个平台")
        return False
    
    # 创建采集器
    collector = DataCollector()
    
    # 显示采集进度
    progress_container = st.container()
    
    with progress_container:
        st.info("🚀 开始数据采集...")
        
        # 创建进度条
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        all_results = []
        total_platforms = len(config['platforms'])
        
        for i, platform in enumerate(config['platforms']):
            status_text.text(f"正在采集 {platform}...")
            
            try:
                # 根据平台调用不同的采集方法
                if platform == "微博热搜":
                    results = collector.collect_weibo_trending(
                        config['keywords'],
                        max_items=config['max_items'],
                        min_engagement=config['min_engagement']
                    )
                elif platform == "知乎热榜":
                    results = collector.collect_zhihu_trending(
                        config['keywords'],
                        max_items=config['max_items'],
                        min_engagement=config['min_engagement']
                    )
                elif platform == "百度热点":
                    results = collector.collect_baidu_trending(
                        config['keywords'],
                        max_items=config['max_items'],
                        min_engagement=config['min_engagement']
                    )
                elif platform == "今日头条":
                    results = collector.collect_toutiao_trending(
                        config['keywords'],
                        max_items=config['max_items'],
                        min_engagement=config['min_engagement']
                    )
                else:
                    results = []
                    st.warning(f"⚠️ 平台 {platform} 暂未支持")
                
                # 应用过滤条件
                if config['exclude_keywords']:
                    results = [
                        item for item in results
                        if not any(exclude in item['title'] for exclude in config['exclude_keywords'])
                    ]
                
                # 去重处理
                if config['remove_duplicates']:
                    seen_titles = set()
                    unique_results = []
                    for item in results:
                        if item['title'] not in seen_titles:
                            seen_titles.add(item['title'])
                            unique_results.append(item)
                    results = unique_results
                
                all_results.extend(results)
                
                # 更新进度
                progress = (i + 1) / total_platforms
                progress_bar.progress(progress)
                
                # 显示当前平台结果
                if results:
                    st.success(f"✅ {platform}: 采集到 {len(results)} 条数据")
                else:
                    st.warning(f"⚠️ {platform}: 未采集到符合条件的数据")
                
                # 添加延迟避免被限制
                time.sleep(1)
                
            except Exception as e:
                st.error(f"❌ 采集 {platform} 时出错: {str(e)}")
                continue
        
        status_text.text("采集完成！")
        progress_bar.progress(1.0)
    
    return all_results

def show_collection_results(results):
    """显示采集结果"""
    if not results:
        st.warning("未采集到任何数据")
        return
    
    st.success(f"🎉 采集完成！共获取 {len(results)} 条数据")
    
    # 保存到数据库
    if save_collected_data(results):
        st.success("✅ 数据已保存到数据库")
    
    # 结果统计
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("总数据量", len(results))
    
    with col2:
        platforms = list(set(item['platform'] for item in results))
        st.metric("涉及平台", len(platforms))
    
    with col3:
        avg_engagement = sum(item.get('engagement', 0) for item in results) / len(results)
        st.metric("平均互动数", f"{avg_engagement:.0f}")
    
    with col4:
        high_engagement = sum(1 for item in results if item.get('engagement', 0) >= 10000)
        st.metric("高互动内容", high_engagement)
    
    # 显示结果表格
    st.subheader("📋 采集结果")
    
    # 创建DataFrame
    df = pd.DataFrame(results)
    
    # 添加筛选选项
    col1, col2, col3 = st.columns(3)
    
    with col1:
        platform_filter = st.selectbox(
            "筛选平台",
            ["全部"] + list(df['platform'].unique())
        )
    
    with col2:
        engagement_filter = st.selectbox(
            "互动数筛选",
            ["全部", "高互动(>1万)", "中等互动(1k-1万)", "低互动(<1k)"]
        )
    
    with col3:
        sort_by = st.selectbox(
            "排序方式",
            ["采集时间", "互动数", "标题"]
        )
    
    # 应用筛选
    filtered_df = df.copy()
    
    if platform_filter != "全部":
        filtered_df = filtered_df[filtered_df['platform'] == platform_filter]
    
    if engagement_filter == "高互动(>1万)":
        filtered_df = filtered_df[filtered_df['engagement'] >= 10000]
    elif engagement_filter == "中等互动(1k-1万)":
        filtered_df = filtered_df[(filtered_df['engagement'] >= 1000) & (filtered_df['engagement'] < 10000)]
    elif engagement_filter == "低互动(<1k)":
        filtered_df = filtered_df[filtered_df['engagement'] < 1000]
    
    # 排序
    if sort_by == "互动数":
        filtered_df = filtered_df.sort_values('engagement', ascending=False)
    elif sort_by == "标题":
        filtered_df = filtered_df.sort_values('title')
    else:
        filtered_df = filtered_df.sort_values('collected_at', ascending=False)
    
    # 显示筛选后的结果
    st.write(f"显示 {len(filtered_df)} / {len(df)} 条数据")
    
    # 详细展示每条数据
    for idx, row in filtered_df.iterrows():
        with st.expander(f"📄 {row['title'][:80]}..."):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown(f"**标题**: {row['title']}")
                if row.get('content'):
                    st.markdown(f"**内容**: {row['content'][:200]}...")
                if row.get('url'):
                    st.markdown(f"**链接**: [{row['url']}]({row['url']})")
            
            with col2:
                st.markdown(f"<span class='platform-tag'>{row['platform']}</span>", unsafe_allow_html=True)
                engagement_class = get_engagement_class(row.get('engagement', 0))
                engagement_text = format_engagement(row.get('engagement', 0))
                st.markdown(f"**互动数**: <span class='{engagement_class}'>{engagement_text}</span>", unsafe_allow_html=True)
                st.markdown(f"**时间**: {row.get('collected_at', '')}")
    
    # 导出选项
    st.subheader("📥 导出数据")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # CSV导出
        csv = filtered_df.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="📊 下载CSV文件",
            data=csv,
            file_name=f"collected_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )
    
    with col2:
        # JSON导出
        json_data = filtered_df.to_json(orient='records', force_ascii=False, indent=2)
        st.download_button(
            label="📋 下载JSON文件",
            data=json_data,
            file_name=f"collected_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True
        )
    
    with col3:
        # Excel导出
        if st.button("📈 生成Excel报告", use_container_width=True):
            st.info("Excel导出功能开发中...")

def show_history_data():
    """显示历史采集数据"""
    st.subheader("📚 历史采集数据")
    
    # 获取历史数据
    history_data = get_collected_data(limit=100)
    
    if not history_data:
        st.info("暂无历史采集数据")
        return
    
    # 统计信息
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("总记录数", len(history_data))
    
    with col2:
        platforms = list(set(item['platform'] for item in history_data))
        st.metric("平台数量", len(platforms))
    
    with col3:
        # 最近7天的数据
        recent_data = [
            item for item in history_data
            if datetime.fromisoformat(item['collected_at'].replace('Z', '+00:00')) > datetime.now() - timedelta(days=7)
        ]
        st.metric("近7天数据", len(recent_data))
    
    with col4:
        # 平均互动数
        avg_engagement = sum(item.get('engagement', 0) for item in history_data) / len(history_data)
        st.metric("平均互动数", f"{avg_engagement:.0f}")
    
    # 数据管理选项
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🗑️ 清理30天前数据"):
            # 这里可以添加清理逻辑
            st.success("数据清理功能开发中...")
    
    with col2:
        if st.button("📊 生成数据报告"):
            st.success("报告生成功能开发中...")
    
    # 显示历史数据表格
    df_history = pd.DataFrame(history_data)
    
    # 添加日期筛选
    date_range = st.date_input(
        "选择日期范围",
        value=(datetime.now().date() - timedelta(days=7), datetime.now().date()),
        max_value=datetime.now().date()
    )
    
    if len(date_range) == 2:
        start_date, end_date = date_range
        # 筛选日期范围内的数据
        mask = pd.to_datetime(df_history['collected_at']).dt.date.between(start_date, end_date)
        df_filtered = df_history[mask]
    else:
        df_filtered = df_history
    
    # 显示数据表格
    st.dataframe(
        df_filtered[['title', 'platform', 'engagement', 'collected_at']],
        use_container_width=True,
        column_config={
            'title': '标题',
            'platform': '平台',
            'engagement': '互动数',
            'collected_at': '采集时间'
        }
    )

def main():
    """主函数"""
    st.title("📊 数据采集")
    st.markdown("从各大平台采集热门内容和趋势数据")
    
    # 创建标签页
    tab1, tab2 = st.tabs(["🚀 新建采集", "📚 历史数据"])
    
    with tab1:
        # 显示采集配置
        submitted, config = show_collection_config()
        
        if submitted:
            # 执行采集
            with st.spinner("正在采集数据，请稍候..."):
                results = run_collection(config)
            
            if results:
                # 显示采集结果
                show_collection_results(results)
            else:
                st.error("采集失败或未获取到数据")
    
    with tab2:
        # 显示历史数据
        show_history_data()

if __name__ == "__main__":
    main()