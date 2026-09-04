---
name: seo-analysis
description: "SEO 搜索引擎优化分析 - 分析网页的搜索引擎友好度，包括关键词密度、结构优化、技术SEO指标，返回优化建议和评分。"
version: "1.0"
category: "analysis"
timeout: 30000
---
# SEO 分析技能

## 功能概述
执行全面的 SEO 分析，评估内容在搜索引擎中的表现潜力。

## 分析维度

### 1. 关键词分析
- 目标关键词识别
- 关键词密度计算 (建议 1-3%)
- 长尾关键词建议
- 关键词分布检查

### 2. 内容结构
- 标题层级 (H1-H6) 检查
- 段落长度评估
- 列表和引用使用
- 图片 Alt 文本检查

### 3. 技术 SEO
- Meta 标签分析 (title, description, keywords)
- Canonical URL 检查
- Robots.txt 建议
- 结构化数据 Schema 建议

### 4. 可读性评估
- 句子长度平均
- 段落平均长度
- 专业术语密度
- Flesch 阅读分数

## 输入参数

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `content` | string | 是 | 要分析的内容 |
| `title` | string | 否 | 页面标题 |
| `target_keywords` | string[] | 否 | 目标关键词列表 |

## 输出格式

```json
{
  "overall_score": 75,
  "grade": "B+",
  "keyword_analysis": {
    "density": 2.5,
    "primary_keyword": "SEO优化",
    "keyword_positions": {
      "title": true,
      "first_paragraph": true,
      "headings": true
    }
  },
  "structure_score": 80,
  "technical_seo": {
    "meta_tags_complete": true,
    "schema_recommended": ["Article", "FAQPage"]
  },
  "suggestions": [
    {
      "type": "structure",
      "priority": "high",
      "message": "建议在 H2 标题中加入目标关键词"
    }
  ]
}
```

## 执行流程

1. **解析内容**
   - 提取标题层级
   - 分词处理
   - 计算段落结构

2. **关键词分析**
   - TF-IDF 计算
   - 密度分析
   - 位置分布

3. **评分计算**
   - 权重: 关键词 30%, 结构 40%, 技术 30%

4. **建议生成**
   - 按优先级排序
   - 提供具体可操作建议

## 参考资料
详见 [E-E-A-T 指标](../references/eeat-metrics.md) 和 [关键词策略](../references/keyword-strategy.md)
