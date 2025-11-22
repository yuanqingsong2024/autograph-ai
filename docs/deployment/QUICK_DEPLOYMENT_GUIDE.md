# 爬虫功能快速部署指南

## 快速开始（5分钟）

### 1. 安装依赖（1分钟）

```bash
cd backend
pip install lxml==5.1.0
```

### 2. 配置环境变量（2分钟）

编辑 `backend/.env` 文件，添加以下配置：

```env
# 启用爬虫
CRAWLER_ENABLED=true

# 启用微博爬虫（推荐先测试单个平台）
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=false
DOUYIN_CRAWLER_ENABLED=false

# 基础配置
WEIBO_CRAWLER_RATE_LIMIT=10
WEIBO_CRAWLER_TIMEOUT=30
WEIBO_CRAWLER_CACHE_TTL=300

# 数据源策略（auto=自动选择，优先API）
DATA_SOURCE_STRATEGY=auto
```

### 3. 启动服务（1分钟）

```bash
cd backend
python main.py
```

### 4. 测试功能（1分钟）

```bash
# 测试微博爬虫
curl http://localhost:8888/api/data-collection/test/weibo

# 采集数据
curl http://localhost:8888/api/data-collection/collect?platform=weibo&count=20
```

## 完整部署流程

### 阶段1: 单平台测试（微博）

**配置**:
```env
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=false
DOUYIN_CRAWLER_ENABLED=false
```

**测试**:
```bash
python scripts/crawler_gray_release_test.py --stage 1
```

**监控**:
```bash
python scripts/crawler_monitor.py --interval 60 --alert
```

**验收**: 成功率 > 95%，响应时间 < 5秒，稳定运行24小时

### 阶段2: 双平台测试（微博 + 知乎）

**配置**:
```env
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=true
DOUYIN_CRAWLER_ENABLED=false
```

**测试**:
```bash
python scripts/crawler_gray_release_test.py --stage 2
```

**验收**: 两个平台均达标，稳定运行24小时

### 阶段3: 全平台测试（微博 + 知乎 + 抖音）

**配置**:
```env
WEIBO_CRAWLER_ENABLED=true
ZHIHU_CRAWLER_ENABLED=true
DOUYIN_CRAWLER_ENABLED=true
```

**测试**:
```bash
python scripts/crawler_gray_release_test.py --stage 3
```

**验收**: 三个平台均达标，稳定运行48小时

## 常用命令

### 测试命令
```bash
# 测试连接
curl http://localhost:8888/api/data-collection/test/{platform}

# 采集数据
curl http://localhost:8888/api/data-collection/collect?platform={platform}&count=20

# 查看状态
curl http://localhost:8888/api/crawler/status

# 查看健康度
curl http://localhost:8888/api/crawler/health
```

### 监控命令
```bash
# 实时监控（每60秒更新）
python scripts/crawler_monitor.py --interval 60

# 启用告警
python scripts/crawler_monitor.py --interval 60 --alert

# 查看日志
tail -f backend/logs/crawler.log
```

### 管理命令
```bash
# 启动服务
cd backend && python main.py

# 停止服务
pkill -f "python main.py"

# 重启服务
pkill -f "python main.py" && cd backend && python main.py
```

## 故障排查

### 问题1: 爬虫无法获取数据

**检查**:
```bash
# 1. 检查配置
cat backend/.env | grep CRAWLER

# 2. 检查日志
tail -n 50 backend/logs/crawler.log

# 3. 测试网络
curl -I https://s.weibo.com
```

**解决**:
- 降低频率限制: `WEIBO_CRAWLER_RATE_LIMIT=5`
- 增加超时时间: `WEIBO_CRAWLER_TIMEOUT=60`
- 检查网络连接

### 问题2: 成功率低

**检查**:
```bash
curl http://localhost:8888/api/crawler/status | jq
```

**解决**:
- 降低频率限制
- 增加缓存时间
- 检查反爬虫机制

### 问题3: 响应时间长

**检查**:
```bash
curl http://localhost:8888/api/crawler/health | jq
```

**解决**:
- 启用缓存
- 优化网络
- 降低超时时间

## 回滚方案

### 快速禁用爬虫

编辑 `backend/.env`:
```env
CRAWLER_ENABLED=false
```

重启服务:
```bash
pkill -f "python main.py" && cd backend && python main.py
```

### 完全回滚

```bash
# 1. 停止服务
pkill -f "python main.py"

# 2. 恢复代码
git reset --hard HEAD~1

# 3. 重启服务
cd backend && python main.py
```

## 生产环境配置建议

```env
# 保守的频率限制
WEIBO_CRAWLER_RATE_LIMIT=6
ZHIHU_CRAWLER_RATE_LIMIT=6
DOUYIN_CRAWLER_RATE_LIMIT=6

# 较长的缓存时间
WEIBO_CRAWLER_CACHE_TTL=600
ZHIHU_CRAWLER_CACHE_TTL=600
DOUYIN_CRAWLER_CACHE_TTL=600

# 自动选择数据源
DATA_SOURCE_STRATEGY=auto
```

## 检查清单

部署前检查:
- [ ] 依赖已安装
- [ ] 环境变量已配置
- [ ] 服务可以启动
- [ ] 测试接口可访问

部署后检查:
- [ ] 爬虫连接测试通过
- [ ] 数据采集正常
- [ ] 成功率 > 95%
- [ ] 响应时间 < 5秒
- [ ] 监控正常运行

## 相关文档

- [详细配置说明](../guides/crawler-configuration.md)
- [灰度发布指南](./crawler-gray-release-guide.md)
- [用户使用指南](../guides/crawler-user-guide.md)
- [开发者文档](../guides/crawler-developer-guide.md)

## 支持

如遇问题，请查看:
1. 日志文件: `backend/logs/crawler.log`
2. 配置文档: `docs/guides/crawler-configuration.md`
3. 故障排查: `docs/deployment/crawler-gray-release-guide.md`
