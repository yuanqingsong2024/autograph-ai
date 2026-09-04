---
name: content-generation
description: "AI 内容生成 - 根据关键词和主题生成 SEO 优化的文章内容，支持多种内容类型和风格。"
version: "1.0"
category: "generation"
timeout: 60000
---
# 内容生成技能

## 功能概述
使用 AI 生成高质量、SEO 优化的内容。

## 支持的内容类型

| 类型 | 说明 | 典型长度 |
|------|------|----------|
| `article` | 通用文章 | 1500-3000 字 |
| `tutorial` | 教程指南 | 2000-4000 字 |
| `news` | 新闻报道 | 500-1000 字 |
| `product` | 产品介绍 | 800-1500 字 |
| `faq` | FAQ 页面 | 1000-2000 字 |
| `comparison` | 对比评测 | 2000-3500 字 |

## 输入参数

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| `topic` | string | 是 | 内容主题/标题 |
| `keywords` | string[] | 是 | 目标关键词 (3-5个) |
| `content_type` | string | 是 | 内容类型 |
| `target_platform` | string | 否 | 目标平台 |
| `tone` | string | 否 | 写作风格 (formal/casual/technical) |
| `word_count` | number | 否 | 目标字数 |

## 输出格式

```json
{
  "title": "SEO 优化完整指南 2024",
  "content": "完整文章内容...",
  "meta": {
    "title": "SEO优化完整指南2024（附15个实战技巧）",
    "description": "本文详细介绍SEO优化的核心策略，包括关键词研究...",
    "keywords": ["SEO优化", "搜索引擎优化", "网站排名"]
  },
  "structure": {
    "headings": ["H2: SEO基础", "H3: 关键词研究"],
    "word_count": 2500,
    "reading_time": "8分钟"
  },
  "suggestions": {
    "internal_links": ["相关文章1", "相关文章2"],
    "external_links": ["权威来源1", "权威来源2"],
    "images": ["配图建议1"]
  }
}
```

## 生成流程

### 1. 关键词分析
- 主关键词确定
- 次关键词规划
- LSI 语义词扩展

### 2. 内容规划
- 大纲生成
- H1/H2/H3 层级
- 段落分配

### 3. 内容生成
- SEO 优化写入
- 自然关键词融入
- 可读性优化

### 4. Meta 生成
- Title 优化 (<60字符)
- Description 优化 (<160字符)
- Keywords 列表

### 5. 后处理
- 错别字检查
- 重复内容检测
- 格式规范化

## 质量标准

### SEO 要求
- [ ] 关键词在首段出现
- [ ] H1 包含主关键词
- [ ] 关键词密度 1-3%
- [ ] 使用相关长尾词
- [ ] 包含内部链接机会
- [ ] 外部权威链接

### 可读性要求
- [ ] 段落平均 <150 字
- [ ] 使用项目符号列表
- [ ] 避免被动语态
- [ ] 术语解释清晰
- [ ] 图片/表格辅助

### E-E-A-T 要求
- [ ] 作者介绍
- [ ] 更新时间标注
- [ ] 引用来源
- [ ] 经验分享

## 参考资料
详见 [提示词模板](../references/prompt-templates.md)
