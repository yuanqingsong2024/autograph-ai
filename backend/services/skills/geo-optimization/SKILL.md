---
name: geo-optimization
description: "GEO 生成式引擎优化 - 优化内容在 AI 搜索引擎(ChatGPT Search、Bing Chat、Google SGE)中的表现，包括实体分析、引用优化、结构化数据生成。"
version: "1.0"
category: "optimization"
timeout: 45000
---
# GEO 优化技能

## 功能概述
优化内容以适应生成式搜索引擎 (Generative Engine Optimization)。

## 分析维度

### 1. 实体分析 (Entity Analysis)
- 识别文本中的实体 (人物、地点、组织、概念)
- 计算实体密度和分布
- 评估实体类型覆盖度
- 检测实体关系

### 2. 引用评分 (Citation Score)
- 评估内容被 AI 引用的可能性
- 检查引用锚文本
- 建议可引用的关键陈述
- 优化引用格式

### 3. 结构优化 (Structure Optimization)
- 评估内容结构对 AI 的友好度
- 建议 JSON-LD Schema 类型
- 优化段落长度
- 增强可引用性

### 4. 权威性评估
- 评估引用来源的权威性
- 检测数据引用覆盖率
- 建议权威来源补充

## 输入参数

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `content` | string | 是 | 要优化的内容 |
| `title` | string | 是 | 内容标题 |
| `target_platform` | string | 否 | 目标平台 (cn/global) |
| `content_type` | string | 否 | 内容类型 (article/tutorial/news/product/faq) |

## 输出格式

```json
{
  "overall_score": 78,
  "entity_analysis": {
    "score": 85,
    "entities": [
      {"type": "PERSON", "value": "张三", "count": 3},
      {"type": "ORG", "value": "Google", "count": 2}
    ],
    "total_entities": 15,
    "type_coverage": 0.8,
    "density": 0.05
  },
  "citation_score": 72,
  "structure_score": 80,
  "authoritativeness_score": 75,
  "schema_suggestions": [
    {"type": "Article", "priority": "high", "properties": ["headline", "author", "datePublished"]},
    {"type": "FAQPage", "priority": "medium"}
  ],
  "suggestions": [
    {
      "type": "entity",
      "priority": "high",
      "message": "建议添加更多具体数据/统计来增强权威性",
      "action": "补充具体数字和百分比"
    }
  ]
}
```

## 执行流程

1. **实体识别**
   - NER 命名实体识别
   - 实体类型分类
   - 实体关系抽取

2. **引用分析**
   - 关键陈述提取
   - 可引用片段识别
   - 引用格式建议

3. **结构评分**
   - 段落长度评估
   - 列表/表格使用
   - 标题层级分析

4. **综合评分**
   - 权重: 实体 25%, 引用 30%, 结构 25%, 权威 20%

5. **优化建议**
   - 按优先级排序
   - 提供具体修改建议

## 参考资料
详见 [GEO 指标详解](../references/geo-metrics.md)
