# Autograph SEO MCP Server 配置指南

本指南帮助你配置 Claude Code 连接 Autograph SEO MCP Server。

## 前置要求

1. **安装 Claude Code**
   ```bash
   npm install -g @anthropic-ai/claude-code
   ```

2. **启动 Autograph AI 后端服务**
   ```bash
   cd backend
   source venv/bin/activate
   python main.py
   ```

3. **获取 JWT Token**
   
   通过登录获取 token：
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username": "your-username", "password": "your-password"}'
   ```

## 配置步骤

### 1. 创建 MCP 配置文件

在项目根目录创建 `.claude/mcp.json`：

```json
{
  "mcpServers": {
    "autograph-seo": {
      "url": "http://localhost:8000/mcp/sse",
      "headers": {
        "Authorization": "Bearer <your-jwt-token>"
      }
    }
  }
}
```

### 2. 启动 Claude Code

```bash
claude
```

## 可用工具

### 排名追踪
- `seo_get_rank_tracking_configs` - 获取用户的排名追踪配置
- `seo_get_keyword_rankings` - 获取关键词排名结果
- `seo_get_ranking_trends` - 获取排名趋势数据
- `seo_track_keyword_rank` - 追踪单个关键词排名

### 关键词研究
- `seo_expand_keywords` - 基于种子关键词扩展相关关键词
- `seo_analyze_keyword_difficulty` - 分析关键词难度
- `seo_group_keywords` - 将关键词分组
- `seo_get_keyword_suggestions` - 获取关键词建议

### 竞争对手分析
- `seo_discover_competitors` - 发现竞争对手
- `seo_compare_sites` - 网站对比分析
- `seo_analyze_backlinks` - 分析反向链接
- `seo_find_content_gaps` - 查找内容差距

### 网站审计
- `seo_audit_site` - 网站全面审计
- `seo_check_technical_seo` - 技术 SEO 检查
- `seo_analyze_page_speed` - 页面速度分析

## 使用示例

### 追踪关键词排名

```
用户: 帮我追踪 "人工智能" 这个关键词在我网站上的排名

Claude Code 使用工具:
- seo_track_keyword_rank({
    keyword: "人工智能",
    domain: "example.com",
    location: "zh-CN"
  })
```

### 关键词研究

```
用户: 我想拓展一些关于 "Python教程" 的长尾关键词

Claude Code 使用工具:
- seo_expand_keywords({
    seed_keyword: "Python教程",
    max_results: 50
  })
```

### 竞争对手分析

```
用户: 找出我的主要竞争对手

Claude Code 使用工具:
- seo_discover_competitors({
    url: "example.com",
    keywords: ["人工智能教程", "机器学习入门"]
  })
```

## 认证

MCP 服务使用 JWT Bearer Token 进行认证。

**获取 Token:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "password": "pass"}' | jq -r '.data.access_token'
```

**更新 Token:**
编辑 `.claude/mcp.json` 中的 Authorization header。

## 故障排除

### 连接失败

1. 确认后端服务正在运行
   ```bash
   curl http://localhost:8000/health
   ```

2. 确认 JWT token 有效
   ```bash
   curl http://localhost:8000/mcp
   ```

### 工具调用失败

1. 检查工具参数是否正确
2. 确认用户有权限访问相关资源
3. 查看后端日志获取详细错误信息

## 相关资源

- [Autograph AI 项目](https://github.com/autograph-ai/autograph.ai)
- [MCP 协议文档](https://modelcontextprotocol.io)
- [Claude Code 文档](https://docs.anthropic.com/claude-code)
