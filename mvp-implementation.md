# Autograph.ai MVP版本实施方案

## 项目定位

**目标用户**: 个人用户或小团队（1-5人）
**使用场景**: 个人自媒体运营、小型工作室内容管理
**技术要求**: 快速开发、易部署、低维护成本
**性能要求**: 支持单用户并发，无需考虑高并发场景

## 技术选型简化

### 后端技术栈

**Python + Flask** (替代FastAPI)
- **优势**: 简单易学，快速开发，丰富的插件生态
- **适用**: MVP快速验证，个人项目
- **版本**: Python 3.9+, Flask 2.3+

**SQLite** (替代PostgreSQL)
- **优势**: 零配置，文件数据库，易于备份和迁移
- **适用**: 小数据量，单用户场景
- **升级路径**: 后期可无缝迁移到PostgreSQL

### 前端技术栈

**Vue.js 3 + Element Plus** (替代React)
- **优势**: 学习曲线平缓，中文文档丰富
- **UI库**: Element Plus (成熟的Vue3 UI库)
- **构建工具**: Vite

### 开源框架选择

**核心框架推荐**:

1. **Streamlit** (推荐用于快速原型)
   - 纯Python开发，无需前端知识
   - 快速构建数据应用和管理界面
   - 适合个人使用的MVP版本

2. **Django + Django Admin** (推荐用于完整应用)
   - 内置管理后台，开箱即用
   - 丰富的第三方包生态
   - 快速开发，适合小团队

3. **Flask + Flask-Admin** (推荐用于轻量级应用)
   - 轻量级，灵活性高
   - Flask-Admin提供现成的管理界面
   - 易于定制和扩展

## 方案一：基于Streamlit的极简版本

### 项目结构

```
autograph-ai-mvp/
├── app.py                 # 主应用入口
├── pages/                 # 页面模块
│   ├── 01_数据采集.py
│   ├── 02_内容生成.py
│   ├── 03_内容发布.py
│   └── 04_历史记录.py
├── utils/                 # 工具模块
│   ├── data_collector.py  # 数据采集
│   ├── ai_generator.py    # AI生成
│   ├── publisher.py       # 内容发布
│   └── database.py        # 数据库操作
├── config/
│   └── settings.py        # 配置文件
├── data/
│   └── app.db            # SQLite数据库
├── requirements.txt       # 依赖包
└── README.md
```

### 核心代码实现

#### 1. 主应用 (app.py)

```python
import streamlit as st
import sqlite3
from datetime import datetime
import os

# 页面配置
st.set_page_config(
    page_title="Autograph.ai - 智能内容自动化平台",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化数据库
from utils.database import init_database
init_database()

# 侧边栏导航
st.sidebar.title("🤖 Autograph.ai")
st.sidebar.markdown("---")

# 主页面
st.title("智能内容自动化平台")
st.markdown("""
### 欢迎使用 Autograph.ai MVP版本

这是一个简化的个人版本，包含以下核心功能：

- 📊 **数据采集**: 从微博、知乎等平台采集热门内容
- 🤖 **AI生成**: 使用GPT模型生成原创文章
- 📱 **多平台发布**: 发布到微信公众号、微博等平台
- 📈 **数据统计**: 查看发布历史和效果分析

请从左侧导航栏选择功能模块开始使用。
""")

# 显示系统状态
with st.expander("系统状态", expanded=False):
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("今日采集", "0", "0")
    
    with col2:
        st.metric("今日生成", "0", "0")
    
    with col3:
        st.metric("今日发布", "0", "0")

# API配置检查
st.sidebar.markdown("---")
st.sidebar.subheader("⚙️ 配置状态")

# 检查OpenAI API
openai_key = os.getenv('OPENAI_API_KEY')
if openai_key:
    st.sidebar.success("✅ OpenAI API已配置")
else:
    st.sidebar.error("❌ 请配置OpenAI API Key")
    st.sidebar.info("在环境变量中设置 OPENAI_API_KEY")

# 检查微信配置
wechat_config = os.getenv('WECHAT_APP_ID')
if wechat_config:
    st.sidebar.success("✅ 微信API已配置")
else:
    st.sidebar.warning("⚠️ 微信API未配置")
```

#### 2. 数据采集页面 (pages/01_数据采集.py)

```python
import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import sys
sys.path.append('..')
from utils.data_collector import DataCollector
from utils.database import save_collected_data, get_collected_data

st.title("📊 数据采集")

# 采集配置
st.subheader("采集配置")

col1, col2 = st.columns(2)

with col1:
    keywords = st.text_area(
        "关键词 (每行一个)",
        value="人工智能\n机器学习\n自动化",
        height=100
    )
    
with col2:
    platforms = st.multiselect(
        "选择平台",
        ["微博热搜", "知乎热榜", "百度热点", "今日头条"],
        default=["微博热搜", "知乎热榜"]
    )

# 采集参数
max_items = st.slider("最大采集数量", 10, 100, 50)
min_engagement = st.slider("最小互动数", 0, 1000, 100)

# 开始采集
if st.button("🚀 开始采集", type="primary"):
    if not keywords.strip():
        st.error("请输入关键词")
    elif not platforms:
        st.error("请选择至少一个平台")
    else:
        with st.spinner("正在采集数据..."):
            collector = DataCollector()
            keyword_list = [k.strip() for k in keywords.split('\n') if k.strip()]
            
            results = []
            progress_bar = st.progress(0)
            
            for i, platform in enumerate(platforms):
                st.write(f"正在采集 {platform}...")
                
                try:
                    if platform == "微博热搜":
                        data = collector.collect_weibo_trending(keyword_list)
                    elif platform == "知乎热榜":
                        data = collector.collect_zhihu_trending(keyword_list)
                    elif platform == "百度热点":
                        data = collector.collect_baidu_trending(keyword_list)
                    else:
                        data = []
                    
                    # 过滤数据
                    filtered_data = [
                        item for item in data 
                        if item.get('engagement', 0) >= min_engagement
                    ][:max_items]
                    
                    results.extend(filtered_data)
                    
                except Exception as e:
                    st.error(f"采集 {platform} 时出错: {str(e)}")
                
                progress_bar.progress((i + 1) / len(platforms))
            
            if results:
                # 保存到数据库
                save_collected_data(results)
                
                st.success(f"✅ 采集完成！共获取 {len(results)} 条数据")
                
                # 显示结果
                df = pd.DataFrame(results)
                st.dataframe(df, use_container_width=True)
                
                # 下载选项
                csv = df.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label="📥 下载CSV文件",
                    data=csv,
                    file_name=f"collected_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            else:
                st.warning("未采集到符合条件的数据")

# 历史数据
st.subheader("历史采集数据")

history_data = get_collected_data(limit=20)
if history_data:
    df_history = pd.DataFrame(history_data)
    st.dataframe(df_history, use_container_width=True)
else:
    st.info("暂无历史数据")
```

#### 3. AI内容生成页面 (pages/02_内容生成.py)

```python
import streamlit as st
import openai
import os
from datetime import datetime
import sys
sys.path.append('..')
from utils.ai_generator import AIGenerator
from utils.database import get_collected_data, save_generated_content

st.title("🤖 AI内容生成")

# 检查API配置
if not os.getenv('OPENAI_API_KEY'):
    st.error("❌ 请先配置OpenAI API Key")
    st.info("在环境变量中设置 OPENAI_API_KEY")
    st.stop()

# 内容源选择
st.subheader("选择内容源")

source_option = st.radio(
    "内容来源",
    ["使用采集的数据", "手动输入主题"]
)

if source_option == "使用采集的数据":
    # 获取最近采集的数据
    recent_data = get_collected_data(limit=50)
    
    if not recent_data:
        st.warning("暂无采集数据，请先进行数据采集")
        st.stop()
    
    # 显示可选数据
    selected_items = st.multiselect(
        "选择要参考的内容 (最多5条)",
        options=range(len(recent_data)),
        format_func=lambda x: f"{recent_data[x]['title'][:50]}...",
        max_selections=5
    )
    
    if selected_items:
        st.write("已选择的参考内容:")
        for idx in selected_items:
            with st.expander(f"📄 {recent_data[idx]['title'][:50]}..."):
                st.write(f"**平台**: {recent_data[idx]['platform']}")
                st.write(f"**内容**: {recent_data[idx]['content'][:200]}...")
                st.write(f"**互动数**: {recent_data[idx].get('engagement', 0)}")
else:
    # 手动输入主题
    manual_topic = st.text_area(
        "输入文章主题或要点",
        placeholder="例如：人工智能在教育领域的应用前景",
        height=100
    )

# 生成参数配置
st.subheader("生成参数")

col1, col2 = st.columns(2)

with col1:
    target_platform = st.selectbox(
        "目标平台",
        ["微信公众号", "微博", "知乎", "小红书", "通用"]
    )
    
    content_type = st.selectbox(
        "内容类型",
        ["技术文章", "观点评论", "新闻解读", "教程指南", "行业分析"]
    )

with col2:
    writing_style = st.selectbox(
        "写作风格",
        ["专业严谨", "轻松幽默", "深入浅出", "激情澎湃", "客观中性"]
    )
    
    word_count = st.selectbox(
        "文章长度",
        ["短文 (500-800字)", "中等 (800-1500字)", "长文 (1500-3000字)"]
    )

# 高级选项
with st.expander("高级选项", expanded=False):
    temperature = st.slider("创造性 (Temperature)", 0.1, 1.0, 0.7, 0.1)
    include_emoji = st.checkbox("包含表情符号", value=True)
    include_hashtags = st.checkbox("包含话题标签", value=True)
    custom_prompt = st.text_area(
        "自定义提示词 (可选)",
        placeholder="在这里添加特殊要求..."
    )

# 生成内容
if st.button("✨ 生成内容", type="primary"):
    # 验证输入
    if source_option == "使用采集的数据" and not selected_items:
        st.error("请选择至少一条参考内容")
    elif source_option == "手动输入主题" and not manual_topic.strip():
        st.error("请输入文章主题")
    else:
        with st.spinner("AI正在生成内容，请稍候..."):
            try:
                generator = AIGenerator()
                
                # 准备生成参数
                if source_option == "使用采集的数据":
                    source_content = [recent_data[i] for i in selected_items]
                    topic = "基于热门内容的深度分析"
                else:
                    source_content = []
                    topic = manual_topic
                
                # 生成内容
                result = generator.generate_article(
                    topic=topic,
                    source_content=source_content,
                    platform=target_platform,
                    content_type=content_type,
                    style=writing_style,
                    word_count=word_count,
                    temperature=temperature,
                    include_emoji=include_emoji,
                    include_hashtags=include_hashtags,
                    custom_prompt=custom_prompt
                )
                
                if result:
                    st.success("✅ 内容生成完成！")
                    
                    # 显示生成的内容
                    st.subheader("📝 生成结果")
                    
                    # 标题
                    st.markdown(f"### {result['title']}")
                    
                    # 摘要
                    if result.get('summary'):
                        st.markdown(f"**摘要**: {result['summary']}")
                    
                    # 正文
                    st.markdown("**正文**:")
                    st.markdown(result['content'])
                    
                    # 标签
                    if result.get('tags'):
                        st.markdown(f"**标签**: {' '.join(result['tags'])}")
                    
                    # 保存选项
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if st.button("💾 保存草稿"):
                            save_generated_content(result, status='draft')
                            st.success("已保存为草稿")
                    
                    with col2:
                        if st.button("📋 复制内容"):
                            st.write("请手动复制上方内容")
                    
                    with col3:
                        # 导出为文本文件
                        content_text = f"{result['title']}\n\n{result['content']}"
                        st.download_button(
                            label="📥 下载文本",
                            data=content_text,
                            file_name=f"article_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                            mime="text/plain"
                        )
                    
                    # 重新生成选项
                    if st.button("🔄 重新生成"):
                        st.experimental_rerun()
                        
                else:
                    st.error("生成失败，请检查API配置或重试")
                    
            except Exception as e:
                st.error(f"生成过程中出现错误: {str(e)}")
```

#### 4. 工具模块实现

**数据采集工具 (utils/data_collector.py)**

```python
import requests
from bs4 import BeautifulSoup
import json
import time
from typing import List, Dict
import random

class DataCollector:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def collect_weibo_trending(self, keywords: List[str]) -> List[Dict]:
        """采集微博热搜数据"""
        results = []
        
        try:
            # 模拟微博热搜API (实际需要使用官方API)
            url = "https://s.weibo.com/top/summary"
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 解析热搜榜单 (简化版本)
                trending_items = soup.find_all('td', class_='td-02')
                
                for item in trending_items[:20]:  # 取前20条
                    try:
                        title_elem = item.find('a')
                        if title_elem:
                            title = title_elem.get_text().strip()
                            
                            # 检查是否包含关键词
                            if any(keyword in title for keyword in keywords):
                                results.append({
                                    'title': title,
                                    'content': title,  # 简化版本
                                    'platform': '微博',
                                    'url': f"https://s.weibo.com{title_elem.get('href', '')}",
                                    'engagement': random.randint(1000, 50000),  # 模拟数据
                                    'collected_at': time.strftime('%Y-%m-%d %H:%M:%S')
                                })
                    except Exception as e:
                        continue
                        
        except Exception as e:
            print(f"微博采集错误: {e}")
        
        return results
    
    def collect_zhihu_trending(self, keywords: List[str]) -> List[Dict]:
        """采集知乎热榜数据"""
        results = []
        
        try:
            # 知乎热榜API (需要处理反爬虫)
            url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total"
            
            response = requests.get(url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                for item in data.get('data', [])[:20]:
                    try:
                        target = item.get('target', {})
                        title = target.get('title', '')
                        
                        # 检查关键词
                        if any(keyword in title for keyword in keywords):
                            results.append({
                                'title': title,
                                'content': target.get('excerpt', title),
                                'platform': '知乎',
                                'url': f"https://www.zhihu.com/question/{target.get('id', '')}",
                                'engagement': item.get('detail_text', '0').replace('万热度', '0000'),
                                'collected_at': time.strftime('%Y-%m-%d %H:%M:%S')
                            })
                    except Exception as e:
                        continue
                        
        except Exception as e:
            print(f"知乎采集错误: {e}")
        
        return results
    
    def collect_baidu_trending(self, keywords: List[str]) -> List[Dict]:
        """采集百度热点数据"""
        results = []
        
        # 模拟百度热点数据
        mock_data = [
            "人工智能最新突破",
            "机器学习在医疗领域应用",
            "自动驾驶技术发展",
            "ChatGPT使用技巧",
            "深度学习算法优化"
        ]
        
        for i, title in enumerate(mock_data):
            if any(keyword in title for keyword in keywords):
                results.append({
                    'title': title,
                    'content': f"{title}相关内容详情...",
                    'platform': '百度',
                    'url': f"https://www.baidu.com/s?wd={title}",
                    'engagement': random.randint(5000, 100000),
                    'collected_at': time.strftime('%Y-%m-%d %H:%M:%S')
                })
        
        return results
```

**AI生成工具 (utils/ai_generator.py)**

```python
import openai
import os
from typing import List, Dict, Optional
import json

class AIGenerator:
    def __init__(self):
        openai.api_key = os.getenv('OPENAI_API_KEY')
        self.model = "gpt-3.5-turbo"  # 使用更经济的模型
    
    def generate_article(self, 
                        topic: str,
                        source_content: List[Dict] = None,
                        platform: str = "通用",
                        content_type: str = "技术文章",
                        style: str = "专业严谨",
                        word_count: str = "中等 (800-1500字)",
                        temperature: float = 0.7,
                        include_emoji: bool = True,
                        include_hashtags: bool = True,
                        custom_prompt: str = "") -> Optional[Dict]:
        
        try:
            # 构建提示词
            prompt = self._build_prompt(
                topic, source_content, platform, content_type, 
                style, word_count, include_emoji, include_hashtags, custom_prompt
            )
            
            # 调用OpenAI API
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的内容创作助手，擅长创作各种类型的高质量文章。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            
            # 解析生成的内容
            result = self._parse_generated_content(content)
            
            return result
            
        except Exception as e:
            print(f"AI生成错误: {e}")
            return None
    
    def _build_prompt(self, topic, source_content, platform, content_type, 
                     style, word_count, include_emoji, include_hashtags, custom_prompt):
        
        prompt = f"""
请根据以下要求创作一篇文章：

主题：{topic}
平台：{platform}
内容类型：{content_type}
写作风格：{style}
文章长度：{word_count}

"""
        
        if source_content:
            prompt += "\n参考内容：\n"
            for i, content in enumerate(source_content[:3]):
                prompt += f"{i+1}. {content['title']}\n   {content['content'][:200]}...\n\n"
        
        # 平台特定要求
        platform_requirements = {
            "微信公众号": "适合微信阅读，段落清晰，有引言和结论，语言生动",
            "微博": "简洁有力，适合转发，包含话题标签",
            "知乎": "逻辑清晰，有理有据，专业性强",
            "小红书": "轻松活泼，图文并茂，适合年轻用户"
        }
        
        if platform in platform_requirements:
            prompt += f"\n平台要求：{platform_requirements[platform]}\n"
        
        if include_emoji:
            prompt += "\n请在适当位置添加表情符号。\n"
        
        if include_hashtags:
            prompt += "\n请在文末添加3-5个相关话题标签。\n"
        
        if custom_prompt:
            prompt += f"\n特殊要求：{custom_prompt}\n"
        
        prompt += """
请按以下格式输出：

标题：[文章标题]
摘要：[文章摘要，50字以内]
正文：[文章正文]
标签：[话题标签，用空格分隔]
"""
        
        return prompt
    
    def _parse_generated_content(self, content: str) -> Dict:
        """解析生成的内容"""
        lines = content.strip().split('\n')
        
        result = {
            'title': '',
            'summary': '',
            'content': '',
            'tags': []
        }
        
        current_section = None
        content_lines = []
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('标题：'):
                result['title'] = line.replace('标题：', '').strip()
                current_section = 'title'
            elif line.startswith('摘要：'):
                result['summary'] = line.replace('摘要：', '').strip()
                current_section = 'summary'
            elif line.startswith('正文：'):
                current_section = 'content'
                content_line = line.replace('正文：', '').strip()
                if content_line:
                    content_lines.append(content_line)
            elif line.startswith('标签：'):
                tags_text = line.replace('标签：', '').strip()
                result['tags'] = [tag.strip() for tag in tags_text.split() if tag.strip()]
                current_section = 'tags'
            elif current_section == 'content' and line:
                content_lines.append(line)
        
        result['content'] = '\n\n'.join(content_lines)
        
        # 如果解析失败，使用原始内容
        if not result['title'] or not result['content']:
            result['title'] = "AI生成文章"
            result['content'] = content
            result['summary'] = content[:100] + "..."
        
        return result
```

### 快速部署指南

#### 1. 环境准备

```bash
# 创建项目目录
mkdir autograph-ai-mvp
cd autograph-ai-mvp

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install streamlit openai requests beautifulsoup4 pandas sqlite3
```

#### 2. 配置环境变量

创建 `.env` 文件：
```bash
OPENAI_API_KEY=your_openai_api_key_here
WECHAT_APP_ID=your_wechat_app_id
WECHAT_APP_SECRET=your_wechat_app_secret
```

#### 3. 运行应用

```bash
# 启动Streamlit应用
streamlit run app.py
```

应用将在 `http://localhost:8501` 启动。

### 功能特点

✅ **零配置部署** - 使用SQLite，无需额外数据库配置
✅ **可视化界面** - Streamlit提供现成的Web界面
✅ **快速开发** - 纯Python开发，无需前端知识
✅ **易于扩展** - 模块化设计，便于添加新功能
✅ **成本控制** - 使用GPT-3.5-turbo，成本更低
✅ **个人友好** - 适合个人用户和小团队使用

### 后续扩展计划

1. **Week 1-2**: 完成基础框架和核心功能
2. **Week 3-4**: 添加更多平台支持和发布功能
3. **Week 5-6**: 优化用户界面和用户体验
4. **Week 7-8**: 添加数据分析和统计功能
5. **Week 9-10**: 性能优化和bug修复

这个MVP版本可以让您快速验证想法，积累用户反馈，为后续的完整版本开发奠定基础。