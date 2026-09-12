# API 端点参考

> 最后更新：2026-09-11

## 热门话题 API

### GET `/api/trending/topics`

获取热门话题数据，支持多个数据源。

**参数**：
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| source | string | mixed | 数据源：google_trends, reddit, weibo, mixed |
| limit | int | 20 | 返回数量，1-100 |

**响应示例**：
```json
{
  "status": "success",
  "data": {
    "topics": [
      {
        "id": "reddit_seo_1",
        "title": "How to improve SEO in 2024",
        "source": "reddit",
        "platform": "r/seo",
        "url": "https://reddit.com/r/seo/post/123",
        "rank": 1,
        "score": 1500,
        "heat_index": 95
      }
    ],
    "total": 20,
    "last_updated": "2026-09-11T10:00:00",
    "sources": ["google_trends", "reddit", "weibo"]
  }
}
```

### GET `/api/trending/sources`

获取可用数据源列表及状态。

### GET `/api/trending/health`

健康检查，返回所有数据源状态。

### POST `/api/trending/analyze`

AI 分析热门话题，生成内容创作建议。

### GET `/api/trending/trends/{keyword}`

获取关键词相关趋势数据。

---

## 数据源说明

### Google Trends
- 用途：搜索趋势、关键词热度
- 依赖：`pytrends` 库
- 无需额外配置

### Reddit RSS
- 用途：社区讨论、用户需求洞察
- 依赖：标准 HTTP 请求
- 默认订阅：r/seo, r/blogging, r/content_marketing

### 微博热搜
- 用途：热点话题、社交趋势
- 当前实现：请求外部 RSS 镜像；镜像不可达时返回空列表并由统一适配器降级
- `WEIBO_APP_KEY` / `WEIBO_APP_SECRET` 已预留给微博开放平台配置，但当前热搜抓取路径尚未接入官方 OAuth 接口

---

## 速率限制

| 端点 | 限制 |
|------|------|
| /api/trending/topics | 60次/分钟 |
| /api/trending/analyze | 10次/分钟 |

---

## 错误码

| 错误码 | 说明 |
|--------|------|
| 400 | 不支持的数据源 |
| 429 | 请求过于频繁 |
| 500 | 服务器内部错误 |
