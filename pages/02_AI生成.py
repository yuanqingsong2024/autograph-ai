#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI内容生成页面

提供基于采集数据的智能内容生成功能，包括：
- 选择数据源
- 配置生成参数
- 实时内容生成
- 内容预览和编辑
- 保存生成结果
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import json
import sys
import os

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.database import get_collected_data, save_generated_content, get_generated_content, update_content_status
from modules.ai_models.ai_generator import AIContentGenerator, GenerationConfig

# 页面配置
st.set_page_config(
    page_title="AI内容生成 - Autograph.ai",
    page_icon="🤖",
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

.info-box {
    background-color: #e8f4fd;
    border: 1px solid #bee5eb;
    border-radius: 0.5rem;
    padding: 1rem;
    margin: 1rem 0;
}

.success-box {
    background-color: #d4edda;
    border: 1px solid #c3e6cb;
    border-radius: 0.5rem;
    padding: 1rem;
    margin: 1rem 0;
}

.warning-box {
    background-color: #fff3cd;
    border: 1px solid #ffeaa7;
    border-radius: 0.5rem;
    padding: 1rem;
    margin: 1rem 0;
}

.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1rem;
    border-radius: 0.5rem;
    color: white;
    text-align: center;
    margin: 0.5rem 0;
}

.content-preview {
    background-color: #f8f9fa;
    border: 1px solid #dee2e6;
    border-radius: 0.5rem;
    padding: 1.5rem;
    margin: 1rem 0;
    max-height: 400px;
    overflow-y: auto;
}

.generation-status {
    background-color: #fff;
    border: 2px solid #17a2b8;
    border-radius: 0.5rem;
    padding: 1rem;
    margin: 1rem 0;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)

# 初始化AI生成器
@st.cache_resource
def init_components():
    generator = AIContentGenerator()
    return generator

def load_collected_data():
    """加载采集的数据"""
    try:
        data = get_collected_data()
        if data:
            df = pd.DataFrame(data)
            df['collected_at'] = pd.to_datetime(df['collected_at'])
            return df
        return pd.DataFrame()
    except Exception as e:
        st.error(f"加载数据失败: {e}")
        return pd.DataFrame()

def display_data_selection(df):
    """显示数据选择界面"""
    st.markdown('<div class="section-header">📊 选择数据源</div>', unsafe_allow_html=True)
    
    if df.empty:
        st.markdown('<div class="warning-box">⚠️ 暂无采集数据，请先前往数据采集页面采集内容。</div>', unsafe_allow_html=True)
        return []
    
    # 数据统计
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f'<div class="metric-card"><h3>{len(df)}</h3><p>总数据量</p></div>', unsafe_allow_html=True)
    
    with col2:
        platform_count = df['platform'].nunique()
        st.markdown(f'<div class="metric-card"><h3>{platform_count}</h3><p>数据平台</p></div>', unsafe_allow_html=True)
    
    with col3:
        recent_count = len(df[df['collected_at'] > datetime.now() - timedelta(days=1)])
        st.markdown(f'<div class="metric-card"><h3>{recent_count}</h3><p>24小时内</p></div>', unsafe_allow_html=True)
    
    with col4:
        avg_engagement = int(df['engagement'].mean()) if 'engagement' in df.columns else 0
        st.markdown(f'<div class="metric-card"><h3>{avg_engagement:,}</h3><p>平均互动</p></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 筛选选项
    col1, col2, col3 = st.columns(3)
    
    with col1:
        selected_platforms = st.multiselect(
            "选择平台",
            options=df['platform'].unique().tolist(),
            default=df['platform'].unique().tolist()
        )
    
    with col2:
        date_range = st.date_input(
            "选择日期范围",
            value=(datetime.now().date() - timedelta(days=7), datetime.now().date()),
            max_value=datetime.now().date()
        )
    
    with col3:
        min_engagement = st.number_input(
            "最小互动数",
            min_value=0,
            value=0,
            step=1000
        )
    
    # 应用筛选
    filtered_df = df[
        (df['platform'].isin(selected_platforms)) &
        (df['collected_at'].dt.date >= date_range[0]) &
        (df['collected_at'].dt.date <= date_range[1]) &
        (df['engagement'] >= min_engagement)
    ]
    
    if filtered_df.empty:
        st.warning("筛选条件下没有数据，请调整筛选条件。")
        return []
    
    # 显示筛选后的数据
    st.markdown(f"**筛选结果: {len(filtered_df)} 条数据**")
    
    # 数据选择
    selection_mode = st.radio(
        "选择模式",
        ["手动选择", "自动选择热门", "全部使用"]
    )
    
    selected_data = []
    
    if selection_mode == "手动选择":
        # 显示数据表格供用户选择
        display_df = filtered_df[['title', 'platform', 'engagement', 'collected_at']].copy()
        display_df['collected_at'] = display_df['collected_at'].dt.strftime('%Y-%m-%d %H:%M')
        
        selected_indices = st.multiselect(
            "选择要使用的数据（可多选）",
            options=range(len(display_df)),
            format_func=lambda x: f"{display_df.iloc[x]['platform']} - {display_df.iloc[x]['title'][:50]}...",
            max_selections=10
        )
        
        if selected_indices:
            selected_data = filtered_df.iloc[selected_indices].to_dict('records')
            # 转换时间戳为字符串以避免JSON序列化错误
            for item in selected_data:
                if 'collected_at' in item and hasattr(item['collected_at'], 'isoformat'):
                    item['collected_at'] = item['collected_at'].isoformat()
                if 'created_at' in item and hasattr(item['created_at'], 'isoformat'):
                    item['created_at'] = item['created_at'].isoformat()
    
    elif selection_mode == "自动选择热门":
        # 自动选择互动数最高的数据
        top_count = st.slider("选择热门数据数量", 1, min(20, len(filtered_df)), 5)
        top_data = filtered_df.nlargest(top_count, 'engagement')
        selected_data = top_data.to_dict('records')
        # 转换时间戳为字符串以避免JSON序列化错误
        for item in selected_data:
            if 'collected_at' in item and hasattr(item['collected_at'], 'isoformat'):
                item['collected_at'] = item['collected_at'].isoformat()
            if 'created_at' in item and hasattr(item['created_at'], 'isoformat'):
                item['created_at'] = item['created_at'].isoformat()
        
        st.success(f"已自动选择互动数最高的 {len(selected_data)} 条数据")
    
    else:  # 全部使用
        if len(filtered_df) > 20:
            st.warning("数据量较大，将使用前20条数据")
            selected_data = filtered_df.head(20).to_dict('records')
        else:
            selected_data = filtered_df.to_dict('records')
        # 转换时间戳为字符串以避免JSON序列化错误
        for item in selected_data:
            if 'collected_at' in item and hasattr(item['collected_at'], 'isoformat'):
                item['collected_at'] = item['collected_at'].isoformat()
            if 'created_at' in item and hasattr(item['created_at'], 'isoformat'):
                item['created_at'] = item['created_at'].isoformat()
        
        st.success(f"已选择全部 {len(selected_data)} 条数据")
    
    # 显示选中的数据预览
    if selected_data:
        with st.expander(f"查看选中的 {len(selected_data)} 条数据", expanded=False):
            preview_df = pd.DataFrame(selected_data)[['title', 'platform', 'engagement']]
            st.dataframe(preview_df, use_container_width=True)
    
    return selected_data

def display_generation_config():
    """显示生成配置界面"""
    st.markdown('<div class="section-header">⚙️ 生成配置</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        content_type = st.selectbox(
            "内容类型",
            ["新闻报道", "科技分析", "观点评论", "教程指南", "营销文案", "学术论文"]
        )
        
        writing_style = st.selectbox(
            "写作风格",
            ["专业", "通俗", "幽默", "正式", "创意"]
        )
        
        target_length = st.slider(
            "目标字数",
            min_value=200,
            max_value=3000,
            value=800,
            step=100
        )
        
        target_audience = st.selectbox(
            "目标读者",
            ["大众", "专业人士", "学生", "企业"]
        )
    
    with col2:
        tone = st.selectbox(
            "语调",
            ["中性", "积极", "批判", "客观"]
        )
        
        language = st.selectbox(
            "语言",
            ["中文", "英文"]
        )
        
        temperature = st.slider(
            "创意度",
            min_value=0.1,
            max_value=1.0,
            value=0.7,
            step=0.1,
            help="数值越高，生成内容越有创意但可能不够准确"
        )
        
        include_keywords = st.text_input(
            "必须包含的关键词（用逗号分隔）",
            placeholder="例如：人工智能,机器学习,技术发展"
        )
    
    # 解析关键词
    keywords = []
    if include_keywords:
        keywords = [kw.strip() for kw in include_keywords.split(',') if kw.strip()]
    
    # 创建配置对象
    config = GenerationConfig(
        content_type=content_type,
        writing_style=writing_style,
        target_length=target_length,
        target_audience=target_audience,
        tone=tone,
        include_keywords=keywords,
        language=language,
        temperature=temperature
    )
    
    return config

def display_generation_interface(generator, selected_data, config):
    """显示生成界面"""
    st.markdown('<div class="section-header">🤖 AI内容生成</div>', unsafe_allow_html=True)
    
    if not selected_data:
        st.markdown('<div class="warning-box">⚠️ 请先选择数据源</div>', unsafe_allow_html=True)
        return
    
    # 生成按钮
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if st.button("🚀 开始生成内容", type="primary", use_container_width=True):
            # 显示生成状态
            status_placeholder = st.empty()
            progress_bar = st.progress(0)
            
            with status_placeholder.container():
                st.markdown('<div class="generation-status">🔄 正在分析数据源...</div>', unsafe_allow_html=True)
            
            progress_bar.progress(20)
            
            try:
                # 生成内容
                with status_placeholder.container():
                    st.markdown('<div class="generation-status">🤖 AI正在生成内容...</div>', unsafe_allow_html=True)
                
                progress_bar.progress(60)
                
                result = generator.generate_content(selected_data, config)
                
                progress_bar.progress(80)
                
                if result:
                    # 保存到数据库
                    with status_placeholder.container():
                        st.markdown('<div class="generation-status">💾 正在保存结果...</div>', unsafe_allow_html=True)
                    
                    content_data = {
                        'title': result['title'],
                        'content': result['content'],
                        'tags': ','.join(result.get('tags', [])),
                        'platform': 'ai_generated',
                        'content_type': config.content_type,
                        'style': config.writing_style,
                        'source_data_ids': json.dumps([item.get('id') for item in selected_data if item.get('id')]),
                        'word_count': result['word_count']
                    }
                    save_result = save_generated_content(content_data)
                    
                    progress_bar.progress(100)
                    
                    # 清除状态显示
                    status_placeholder.empty()
                    progress_bar.empty()
                    
                    if save_result:
                        st.success("✅ 内容生成并保存成功！")
                        
                        # 存储到session state
                        st.session_state.generated_result = result
                        st.session_state.show_result = True
                    else:
                        st.error("❌ 保存失败，但内容已生成")
                        st.session_state.generated_result = result
                        st.session_state.show_result = True
                else:
                    progress_bar.empty()
                    status_placeholder.empty()
                    st.error("❌ 内容生成失败，请检查配置或重试")
            
            except Exception as e:
                progress_bar.empty()
                status_placeholder.empty()
                st.error(f"❌ 生成过程中出现错误: {e}")
    
    # 显示生成结果
    if st.session_state.get('show_result') and st.session_state.get('generated_result'):
        display_generated_content(st.session_state.generated_result)

def display_generated_content(result):
    """显示生成的内容"""
    st.markdown('<div class="section-header">📝 生成结果</div>', unsafe_allow_html=True)
    
    # 基本信息
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("字数", result['word_count'])
    
    with col2:
        st.metric("数据源", result['source_count'])
    
    with col3:
        st.metric("模型", result.get('model', 'Unknown'))
    
    with col4:
        generation_time = result.get('generated_at', '')
        if generation_time:
            time_str = generation_time.split('T')[1][:5]  # 只显示时间
            st.metric("生成时间", time_str)
    
    # 标题
    st.markdown("**📌 标题:**")
    title = st.text_input("标题", value=result['title'], key="edit_title")
    
    # 内容
    st.markdown("**📄 内容:**")
    content = st.text_area(
        "内容", 
        value=result['content'], 
        height=400,
        key="edit_content"
    )
    
    # 配图建议
    st.markdown("**🖼️ 配图建议:**")
    with st.expander("💡 智能配图推荐", expanded=False):
        st.markdown("""
        **基于内容的配图建议：**
        
        📸 **图片类型推荐：**
        - 如果是技术文章：代码截图、架构图、流程图
        - 如果是教程内容：步骤示意图、对比图、效果展示
        - 如果是产品介绍：产品截图、功能演示、用户界面
        - 如果是开源项目：项目Logo、GitHub截图、使用示例
        
        🎨 **配图最佳实践：**
        - 保持图片清晰度，建议分辨率不低于1200x800
        - 使用统一的配色方案和设计风格
        - 添加简洁的文字说明或标注
        - 确保图片与内容高度相关
        
        🔗 **推荐图片来源：**
        - Unsplash (免费高质量图片)
        - GitHub项目截图
        - 自制的架构图和流程图
        - 产品官方素材
        """)
        
        # 根据内容类型提供具体建议
        if "技术" in content or "代码" in content or "开发" in content:
            st.info("💻 检测到技术内容，建议添加：代码示例截图、技术架构图、或相关工具界面")
        elif "教程" in content or "步骤" in content or "如何" in content:
            st.info("📚 检测到教程内容，建议添加：步骤流程图、操作截图、或对比效果图")
        elif "项目" in content or "开源" in content or "GitHub" in content:
            st.info("🚀 检测到项目内容，建议添加：项目Logo、GitHub仓库截图、或功能演示图")
        else:
            st.info("📝 建议根据内容主题添加相关的配图，提升文章的视觉效果和可读性")
    
    # 操作按钮
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("💾 保存修改", type="primary"):
            if title != result['title'] or content != result['content']:
                # 更新结果
                updated_result = result.copy()
                updated_result['title'] = title
                updated_result['content'] = content
                updated_result['word_count'] = len(content)
                
                # 保存到数据库
                content_data = {
                    'title': title,
                    'content': content,
                    'tags': '',
                    'platform': 'ai_generated',
                    'content_type': 'article',
                    'style': 'default',
                    'source_data_ids': '[]',
                    'word_count': len(content)
                }
                save_result = save_generated_content(content_data)
                
                if save_result:
                    st.success("✅ 修改已保存")
                    st.session_state.generated_result = updated_result
                else:
                    st.error("❌ 保存失败")
            else:
                st.info("ℹ️ 内容未修改")
    
    with col2:
        if st.button("🔄 重新生成"):
            st.session_state.show_result = False
            st.session_state.generated_result = None
            st.rerun()
    
    with col3:
        if st.button("📋 复制内容"):
            st.code(f"标题: {title}\n\n{content}", language="text")
            st.success("✅ 内容已显示，可手动复制")
    
    with col4:
        if st.button("📤 发布内容"):
            st.info("💡 请前往内容发布页面进行发布")
            # 可以在这里添加跳转到发布页面的逻辑

def display_history():
    """显示生成历史"""
    st.markdown('<div class="section-header">📚 生成历史</div>', unsafe_allow_html=True)
    
    try:
        history = get_generated_content(limit=20)
        
        if not history:
            st.info("暂无生成历史")
            return
        
        # 转换为DataFrame
        df = pd.DataFrame(history)
        df['generated_at'] = pd.to_datetime(df['generated_at'])
        df['date'] = df['generated_at'].dt.strftime('%Y-%m-%d %H:%M')
        
        # 显示历史记录
        for _, row in df.iterrows():
            with st.expander(f"📝 {row['title']} ({row['date']})"):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.write(f"**字数:** {row['word_count']}")
                    st.write(f"**内容预览:** {row['content'][:200]}...")
                
                with col2:
                    if st.button(f"查看详情", key=f"view_{row['id']}"):
                        st.session_state.generated_result = {
                            'title': row['title'],
                            'content': row['content'],
                            'word_count': row['word_count'],
                            'generated_at': row['generated_at'].isoformat(),
                            'config': json.loads(row['config']) if row['config'] else {},
                            'source_count': 0
                        }
                        st.session_state.show_result = True
                        st.rerun()
    
    except Exception as e:
        st.error(f"加载历史记录失败: {e}")

def main():
    """主函数"""
    # 页面标题
    st.markdown('<div class="main-header">🤖 AI内容生成</div>', unsafe_allow_html=True)
    
    # 初始化组件
    generator = init_components()
    
    # 检查API配置
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        st.markdown('<div class="warning-box">⚠️ 未配置OpenAI API密钥，将使用模拟生成模式。如需使用真实AI生成，请在.env文件中配置OPENAI_API_KEY。</div>', unsafe_allow_html=True)
    
    # 初始化session state
    if 'show_result' not in st.session_state:
        st.session_state.show_result = False
    if 'generated_result' not in st.session_state:
        st.session_state.generated_result = None
    
    # 主要功能区域
    tab1, tab2 = st.tabs(["📝 内容生成", "📚 生成历史"])
    
    with tab1:
        # 加载数据
        df = load_collected_data()
        
        # 数据选择
        selected_data = display_data_selection(df)
        
        # 生成配置
        config = display_generation_config()
        
        # 生成界面
        display_generation_interface(generator, selected_data, config)
    
    with tab2:
        display_history()

if __name__ == "__main__":
    main()