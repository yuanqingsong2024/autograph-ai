# Agent Skills 工作流

本文档定义了可复用的 AI Agent 工作流，帮助自动化执行 SEO 任务。

## 目录

- [关键词研究工作流](#关键词研究工作流)
- [竞争对手分析工作流](#竞争对手分析工作流)
- [网站审计工作流](#网站审计工作流)
- [排名追踪工作流](#排名追踪工作流)
- [内容优化工作流](#内容优化工作流)

---

## 关键词研究工作流

### 工作流概述

从种子关键词开始，系统性地扩展、分析和分组关键词。

### 步骤

```markdown
1. **输入**: 种子关键词
2. **扩展**: 使用 seo_expand_keywords 扩展相关关键词
3. **获取建议**: 使用 seo_get_keyword_suggestions 获取更多变体
4. **分析难度**: 对每个关键词调用 seo_analyze_keyword_difficulty
5. **分组**: 使用 seo_group_keywords 按语义/意图分组
6. **输出**: 关键词分组报告，包含搜索量、难度、建议
```

### 使用场景

- 新网站启动前的关键词规划
- 内容营销策略制定
- PPC 广告关键词选择

### 示例对话

```
用户: 我想做一个 Python 教程网站，帮我做关键词研究

Agent:
1. seo_expand_keywords({ seed_keyword: "Python教程", max_results: 100 })
2. seo_get_keyword_suggestions({ seed_keyword: "Python教程" })
3. seo_group_keywords({ keywords: [扩展结果...] })
4. 生成关键词策略报告
```

---

## 竞争对手分析工作流

### 工作流概述

全面分析竞争对手的 SEO 策略，发现机会和差距。

### 步骤

```markdown
1. **输入**: 目标网站 URL + 核心关键词
2. **发现竞品**: 使用 seo_discover_competitors 发现竞争对手
3. **对比分析**: 使用 seo_compare_sites 对比多个网站
4. **分析外链**: 使用 seo_analyze_backlinks 分析外链情况
5. **内容差距**: 使用 seo_find_content_gaps 找出内容机会
6. **输出**: 竞争对手分析报告，包含策略建议
```

### 使用场景

- 市场竞争分析
- SEO 策略制定
- 内容差异化策略

### 示例对话

```
用户: 帮我分析一下竞争对手的 SEO 策略

Agent:
1. seo_discover_competitors({ 
     url: "my-site.com",
     keywords: ["核心关键词1", "核心关键词2"]
   })
2. seo_compare_sites({
     target_url: "my-site.com",
     competitor_urls: [竞品列表...]
   })
3. seo_find_content_gaps({
     target_url: "my-site.com",
     competitor_urls: [竞品列表...]
   })
4. 生成竞争对手分析报告
```

---

## 网站审计工作流

### 工作流概述

对网站进行全面的技术 SEO 审计，发现并修复问题。

### 步骤

```markdown
1. **输入**: 网站 URL
2. **全面审计**: 使用 seo_audit_site 进行全面审计
3. **技术检查**: 使用 seo_check_technical_seo 检查技术要素
4. **速度分析**: 使用 seo_analyze_page_speed 分析加载速度
5. **输出**: 审计报告，包含问题清单和修复优先级
```

### 使用场景

- 新网站上线前检查
- 定期网站健康检查
- SEO 问题诊断

### 示例对话

```
用户: 帮我审计一下网站的技术 SEO

Agent:
1. seo_audit_site({ url: "example.com", audit_type: "comprehensive" })
2. seo_check_technical_seo({ url: "example.com" })
3. seo_analyze_page_speed({ url: "example.com", device: "desktop" })
4. seo_analyze_page_speed({ url: "example.com", device: "mobile" })
5. 生成技术 SEO 审计报告
```

---

## 排名追踪工作流

### 工作流概述

监控关键词排名变化，分析趋势并提供优化建议。

### 步骤

```markdown
1. **输入**: 排名追踪配置 ID
2. **获取配置**: 使用 seo_get_rank_tracking_configs 查看所有配置
3. **获取排名**: 使用 seo_get_keyword_rankings 获取最新排名
4. **获取趋势**: 使用 seo_get_ranking_trends 获取历史趋势
5. **分析变化**: 分析排名上升/下降的关键词
6. **输出**: 排名报告，包含变化分析和优化建议
```

### 使用场景

- 日常排名监控
- SEO 效果评估
- 竞争对手排名对比

### 示例对话

```
用户: 帮我看看最近一周的排名变化

Agent:
1. seo_get_rank_tracking_configs({})
2. seo_get_ranking_trends({ config_id: 123, since_days: 7 })
3. seo_get_keyword_rankings({ config_id: 123 })
4. 分析排名上升/下降的关键词
5. 生成排名变化报告
```

---

## 内容优化工作流

### 工作流概述

基于关键词研究和竞争分析，优化现有内容或规划新内容。

### 步骤

```markdown
1. **输入**: 目标关键词 + 竞品 URL
2. **关键词研究**: 扩展相关关键词，分析难度
3. **竞品分析**: 获取竞品内容的外链和关键词
4. **内容差距**: 使用 seo_find_content_gaps 找机会
5. **内容建议**: 基于数据生成内容优化建议
6. **输出**: 内容优化方案，包含关键词密度、标题建议等
```

### 使用场景

- 现有内容优化
- 新内容规划
- 竞品内容复制

### 示例对话

```
用户: 帮我优化一篇关于 Python 基础语法的文章

Agent:
1. seo_expand_keywords({ seed_keyword: "Python基础语法", max_results: 30 })
2. seo_analyze_keyword_difficulty({ keyword: "Python基础语法" })
3. seo_analyze_backlinks({ url: "竞品相关页面" })
4. seo_find_content_gaps({
     target_url: "my-python-article.com",
     competitor_urls: ["竞品页面1", "竞品页面2"]
   })
5. 生成内容优化建议
```

---

## 自动化脚本示例

### 定期排名监控脚本

```markdown
# 每周一执行

1. 获取所有排名追踪配置
2. 获取过去 7 天的排名趋势
3. 识别排名变化超过 5 位的关键词
4. 生成周报并发送通知
```

### 竞品监控脚本

```markdown
# 每日执行

1. 获取竞品网站的最新排名
2. 对比目标网站与竞品的差距变化
3. 识别新出现的竞品内容
4. 生成每日竞品动态报告
```

---

## 最佳实践

1. **渐进式分析**: 先获取概览，再深入分析具体细节
2. **批量处理**: 多个关键词/URL 可以并行调用工具
3. **缓存结果**: 频繁访问的数据建议缓存
4. **定期执行**: 关键工作流设置定时任务自动执行
5. **结果验证**: 重要决策前验证数据的准确性

---

## 工具速查表

### 排名追踪
| 工具 | 参数 | 返回 |
|------|------|------|
| seo_get_rank_tracking_configs | - | 配置列表 |
| seo_get_keyword_rankings | config_id, device | 排名结果 |
| seo_get_ranking_trends | config_id, since_days | 趋势数据 |
| seo_track_keyword_rank | keyword, domain | 单一排名 |

### 关键词研究
| 工具 | 参数 | 返回 |
|------|------|------|
| seo_expand_keywords | seed_keyword, max_results | 关键词列表 |
| seo_analyze_keyword_difficulty | keyword | 难度分析 |
| seo_group_keywords | keywords, strategy | 分组结果 |
| seo_get_keyword_suggestions | seed_keyword | 建议列表 |

### 竞争对手
| 工具 | 参数 | 返回 |
|------|------|------|
| seo_discover_competitors | url, keywords | 竞品列表 |
| seo_compare_sites | target_url, competitor_urls | 对比结果 |
| seo_analyze_backlinks | url | 外链分析 |
| seo_find_content_gaps | target_url, competitor_urls | 差距分析 |

### 网站审计
| 工具 | 参数 | 返回 |
|------|------|------|
| seo_audit_site | url, audit_type | 审计报告 |
| seo_check_technical_seo | url | 技术检查 |
| seo_analyze_page_speed | url, device | 速度分析 |
