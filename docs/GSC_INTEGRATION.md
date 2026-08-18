# Google Search Console 集成

本文档说明如何在 Autograph AI 中配置和使用 Google Search Console (GSC) API。

## 功能特性

- **OAuth 授权**：安全的 Google 账号连接
- **搜索分析数据**：获取点击量、展示量、 CTR 等
- **趋势分析**：跟踪关键词排名变化趋势
- **页面性能分析**：分析特定页面的 SEO 表现
- **MCP 工具集成**：为 AI Agent 提供 SEO 数据查询能力

## 配置步骤

### 1. 创建 Google Cloud 项目

1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建新项目或选择现有项目
3. 启用 **Google Search Console API**
   - 导航到 **APIs & Services** > **Library**
   - 搜索 "Google Search Console API"
   - 点击启用

### 2. 创建 OAuth 2.0 凭证

1. 前往 **APIs & Services** > **Credentials**
2. 点击 **Create Credentials** > **OAuth client ID**
3. 选择应用类型：**Web application**
4. 配置授权重定向 URI：
   ```
   http://localhost:8888/api/v1/gsc/callback
   ```
   （生产环境请替换为实际域名）
5. 点击创建，下载 JSON 文件

### 3. 配置凭证文件

将下载的凭证文件保存到项目目录：

```bash
# 创建数据目录
mkdir -p backend/data

# 移动凭证文件
mv ~/Downloads/client_secret_*.json backend/data/gsc_credentials.json
```

### 4. 配置环境变量

在 `.env` 文件中添加：

```bash
# Google Search Console
GSC_ENABLED=true
GSC_CREDENTIALS_PATH=backend/data/gsc_credentials.json
GSC_TOKEN_DIR=backend/data
```

### 5. 启动服务

```bash
cd backend
python main.py
```

## API 端点

### OAuth 授权

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/gsc/connect` | GET | 获取授权 URL |
| `/api/v1/gsc/callback` | GET | OAuth 回调处理 |
| `/api/v1/gsc/status` | GET | 获取连接状态 |
| `/api/v1/gsc/disconnect` | POST | 断开连接 |
| `/api/v1/gsc/sites` | GET | 列出验证的网站 |
| `/api/v1/gsc/test` | POST | 测试连接 |

### 使用示例

#### 1. 获取授权 URL

```bash
curl -X GET "http://localhost:8888/api/v1/gsc/connect"
```

响应：
```json
{
  "success": true,
  "auth_url": "https://accounts.google.com/o/oauth2/auth?...",
  "state": "xxx",
  "message": "请在浏览器中访问 auth_url 进行授权"
}
```

#### 2. 用户授权后访问回调

浏览器自动打开回调 URL，完成授权。

#### 3. 检查连接状态

```bash
curl -X GET "http://localhost:8888/api/v1/gsc/status"
```

响应：
```json
{
  "connected": true,
  "email": "user@gmail.com",
  "sites": [
    {"site_url": "sc-domain:example.com", "permission_level": "owner"}
  ],
  "default_site": "sc-domain:example.com"
}
```

#### 4. 获取搜索分析数据

```bash
curl -X POST "http://localhost:8888/api/v1/gsc/analytics" \
  -H "Content-Type: application/json" \
  -d '{
    "site_url": "sc-domain:example.com",
    "start_date": "2024-01-01",
    "end_date": "2024-01-31",
    "dimensions": ["query"]
  }'
```

## MCP 工具

GSC 数据也可以通过 MCP 工具供 AI Agent 使用：

| 工具名称 | 功能 |
|---------|------|
| `list_sites` | 列出用户验证的所有网站 |
| `get_search_analytics` | 获取搜索分析数据 |
| `analyze_url` | 分析特定 URL 的 SEO 表现 |
| `get_search_trends` | 获取搜索趋势数据 |
| `get_top_queries` | 获取热门查询 |
| `analyze_page_performance` | 分析页面性能 |

## 数据存储

用户 OAuth 令牌存储在：
```
backend/data/.gsc_token_{user_id}.json
```

**注意**：生产环境建议：
1. 将令牌存储到数据库加密保存
2. 定期刷新令牌
3. 实现令牌撤销机制

## 故障排除

### 凭证文件未找到

```
Error: GSC credentials 文件未找到
```

解决：确保 `gsc_credentials.json` 存在于配置的路径。

### OAuth 错误

| 错误 | 说明 | 解决 |
|------|------|------|
| `invalid_client` | 客户端 ID/secret 错误 | 检查凭证文件内容 |
| `redirect_uri_mismatch` | 重定向 URI 不匹配 | 在 Google Cloud Console 更新 URI |
| `access_denied` | 用户拒绝授权 | 用户需要重新授权 |

### API 权限错误

```
Error: User does not have permission
```

解决：确保用户在 Google Search Console 中验证了网站，并且具有读取权限。

## 参考资料

- [Google Search Console API 文档](https://developers.google.com/webmaster-tools/search-console-api-original)
- [Google OAuth 2.0 文档](https://developers.google.com/identity/protocols/oauth2)
- [python-google-search-console 库](https://github.com/serpapi/google-search-results-python)
