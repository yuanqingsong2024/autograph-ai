# GEO 指标详解

## GEO vs SEO

| 维度 | SEO | GEO |
|------|-----|-----|
| **目标** | 传统搜索引擎 | AI 生成引擎 |
| **核心指标** | 排名、点击率 | 引用率、理解度 |
| **优化重点** | 关键词、外链 | 实体、引用、权威 |
| **内容需求** | 关键词匹配 | 事实准确、结构清晰 |
| **评估方式** | 排名位置 | AI 引用概率 |

## 核心指标

### 1. 实体密度 (Entity Density)
- 定义: 实体词占总词数的比例
- 目标范围: 3% - 8%
- 过高 = 堆砌，过低 = 缺乏具体性

### 2. 引用潜力 (Citation Potential)
- 可被 AI 引用的事实陈述比例
- 高引用潜力特征:
  - 具体数据/统计
  - 明确的观点
  - 可验证的陈述
  - 专家引述

### 3. 结构化程度 (Structured Score)
- Schema.org 覆盖度
- 标题层级合理性
- 列表/表格使用率
- 段落平均长度 (<150字)

### 4. 权威性评分 (Authoritativeness)
- 引用来源权威度
- 数据引用覆盖率
- 作者可信度信号
- 网站整体权威

## AI 搜索引擎偏好

### ChatGPT (GPT 商城)
- 偏好权威来源
- 重视实体准确性
- 倾向引用权威媒体
- 结构化内容优先

### Bing Chat / Copilot
- 结合传统 SEO + GEO
- 引用实时 web 内容
- 偏好 FAQ 结构
- 支持多模态

### Google SGE (Search Generative Experience)
- E-E-A-T 权重更高
- 重视对话友好度
- 强调第一人称经验
- 时效性要求高

## 优化策略

### 实体优化
```
❌ 错误: "这个工具很好用"
✅ 正确: "根据 G2 2024 Q1 报告，该工具在易用性评分达 4.5/5"
```

### 引用优化
```
❌ 错误: "研究表明..."
✅ 正确: "根据斯坦福大学人机交互实验室 2023 年发表在 CHI 期刊的研究..."
```

### 结构优化
```
1. 使用具体标题
   ❌ "关于 SEO"
   ✅ "SEO 基础: 2024 年完整指南"

2. 添加 FAQ 部分
   - 覆盖常见问题
   - 使用 question/answer 格式

3. Schema 标记
   - Article
   - FAQPage
   - HowTo
   - Product
```

## 评估工具

| 工具 | 功能 | 特点 |
|------|------|------|
| 自有 GEO 分析 | 全维度评估 | 针对中文优化 |
| SEOptimer | SEO + GEO | 在线工具 |
| Schema Markup Validator | Schema 检查 | Google 官方 |
| Bing Webmaster | Bing GEO | 免费使用 |
| AnswerThePublic | 问题发现 | FAQ 内容 |

## 评分算法

```python
def calculate_geo_score(content: str) -> float:
    entity_score = calculate_entity_density(content) * 25
    citation_score = calculate_citation_potential(content) * 30
    structure_score = calculate_structure_score(content) * 25
    authority_score = calculate_authority_score(content) * 20

    total = entity_score + citation_score + structure_score + authority_score
    return min(100, total)
```

## 行业基准

| 内容类型 | GEO 平均分 | 说明 |
|----------|-----------|------|
| 新闻文章 | 65-75 | 时效性强 |
| 教程指南 | 70-85 | 结构清晰 |
| 产品评测 | 60-75 | 主观性强 |
| FAQ | 75-90 | 高度结构化 |
| 学术论文 | 80-95 | 引用丰富 |
