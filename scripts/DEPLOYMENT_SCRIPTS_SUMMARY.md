# 部署脚本完整总结

## 概述

本文档总结了 Autograph.ai 爬虫功能的所有部署脚本、工具和流程。

## 部署脚本清单

### 1. 核心部署脚本

| 脚本 | 平台 | 用途 | 特性 |
|------|------|------|------|
| `deploy_crawler.sh` | Linux/Mac | Shell脚本部署 | 完整的部署流程、自动回滚 |
| `deploy_crawler.bat` | Windows | 批处理脚本部署 | Windows环境部署 |
| `deploy_crawler_auto.py` | 跨平台 | Python自动化部署 | CI/CD集成、JSON报告 |
| `deploy_orchestrator.py` | 跨平台 | 部署编排 | 多种部署策略 |

### 2. 健康检查脚本

| 脚本 | 用途 | 退出码 |
|------|------|--------|
| `health_check_crawler.py` | 全面健康检查 | 0=健康, 1=降级, 2=不健康 |
| `validate_deployment.py` | 部署验证 | 0=通过, 1=失败 |

### 3. 回滚脚本

| 脚本 | 平台 | 用途 |
|------|------|------|
| `rollback_crawler.sh` | Linux/Mac | 回滚到指定版本 |
| `rollback_crawler.bat` | Windows | 回滚到指定版本 |

### 4. 监控脚本

| 脚本 | 用途 |
|------|------|
| `crawler_monitor.py` | 实时监控爬虫状态 |
| `crawler_gray_release_test.py` | 灰度发布测试 |

## 部署流程

### 标准部署流程

```
┌─────────────────────────────────────────────────────────┐
│                    1. 前置检查                           │
│  ├── 检查Python环境                                      │
│  ├── 检查依赖包                                          │
│  └── 检查关键文件                                        │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    2. 创建备份                           │
│  ├── 备份爬虫模块                                        │
│  ├── 备份配置文件                                        │
│  └── 记录备份位置                                        │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    3. 安装依赖                           │
│  └── pip install -r requirements.txt                    │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    4. 运行测试                           │
│  ├── 爬虫组件测试                                        │
│  ├── 平台适配器测试                                      │
│  └── 集成测试                                            │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    5. 部署模块                           │
│  ├── 验证模块导入                                        │
│  └── 检查模块完整性                                      │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    6. 启动服务                           │
│  ├── 停止旧服务                                          │
│  └── 启动新服务                                          │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    7. 健康检查                           │
│  ├── 基础健康检查                                        │
│  └── 爬虫健康检查                                        │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    8. 功能测试                           │
│  ├── API接口测试                                         │
│  └── 数据采集测试                                        │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                    9. 生成报告                           │
│  ├── 部署日志                                            │
│  ├── 健康状态                                            │
│  └── 统计信息                                            │
└─────────────────────────────────────────────────────────┘
```

## 使用示例

### 场景1: 开发环境快速部署

```bash
# 使用Shell脚本（推荐）
bash scripts/deploy_crawler.sh

# 或使用Python脚本
python scripts/deploy_crawler_auto.py
```

### 场景2: 生产环境灰度发布

```bash
# 第一步：先发布微博平台
python scripts/deploy_orchestrator.py --strategy gray --platforms weibo

# 第二步：监控30分钟后，发布其他平台
python scripts/deploy_orchestrator.py --strategy gray --platforms zhihu douyin
```

### 场景3: CI/CD自动化部署

```yaml
# GitHub Actions
- name: Deploy
  run: python scripts/deploy_crawler_auto.py --api-url ${{ secrets.API_URL }}

- name: Validate
  run: python scripts/validate_deployment.py
```

### 场景4: 紧急回滚

```bash
# 回滚到最新备份
bash scripts/rollback_crawler.sh

# 回滚到指定版本
bash scripts/rollback_crawler.sh crawler_20241116_143000
```

### 场景5: 健康检查

```bash
# 完整健康检查
python scripts/health_check_crawler.py

# 部署验证
python scripts/validate_deployment.py

# 定时监控（Cron）
*/5 * * * * python /path/to/scripts/health_check_crawler.py
```

## 部署策略对比

| 策略 | 优点 | 缺点 | 适用场景 |
|------|------|------|---------|
| **全量部署** | 简单快速 | 风险较高 | 开发环境、小更新 |
| **灰度发布** | 风险可控、可逐步验证 | 需要手动控制 | 新功能验证 |
| **金丝雀发布** | 风险最低、自动化 | 部署时间长 | 生产环境 |
| **蓝绿部署** | 零停机、快速回滚 | 资源消耗大 | 高可用要求 |

## 文件结构

```
scripts/
├── deploy_crawler.sh                  # Linux/Mac部署脚本
├── deploy_crawler.bat                 # Windows部署脚本
├── deploy_crawler_auto.py             # Python自动化部署
├── deploy_orchestrator.py             # 部署编排器
├── health_check_crawler.py            # 健康检查
├── validate_deployment.py             # 部署验证
├── rollback_crawler.sh                # Linux/Mac回滚
├── rollback_crawler.bat               # Windows回滚
├── crawler_monitor.py                 # 监控脚本
├── crawler_gray_release_test.py       # 灰度测试
├── DEPLOYMENT_QUICK_REFERENCE.md      # 快速参考
└── DEPLOYMENT_SCRIPTS_SUMMARY.md      # 本文档

docs/deployment/
├── crawler-deployment-automation.md   # 详细部署文档
├── crawler-deployment-guide.md        # 部署指南
└── crawler-gray-release-guide.md      # 灰度发布指南

.github/workflows/
└── deploy-crawler.yml                 # GitHub Actions配置

logs/
├── deployment_*.log                   # 部署日志
├── rollback_*.log                     # 回滚日志
├── validation_report_*.json           # 验证报告
└── health_check_*.log                 # 健康检查日志

backups/
├── backup_*.tar.gz                    # 备份文件
└── latest_backup.txt                  # 最新备份记录
```

## 配置说明

### 环境变量

```bash
# API配置
export API_BASE_URL=http://localhost:8888

# 部署配置
export DEPLOYMENT_ENV=production
export ROLLBACK_ENABLED=true
export HEALTH_CHECK_TIMEOUT=60
export HEALTH_CHECK_INTERVAL=5

# 日志配置
export LOG_LEVEL=INFO
export LOG_DIR=logs
```

### 部署参数

```bash
# deploy_crawler_auto.py 参数
--dry-run              # 模拟运行
--no-rollback          # 禁用自动回滚
--skip-tests           # 跳过测试
--api-url URL          # 指定API地址

# deploy_orchestrator.py 参数
--strategy STRATEGY    # 部署策略 (full/gray/canary/blue_green)
--platforms PLATFORMS  # 灰度平台列表
--traffic PERCENTAGE   # 金丝雀流量百分比
```

## 监控指标

### 部署指标

- **部署成功率**: 成功部署次数 / 总部署次数
- **部署时长**: 从开始到完成的平均时间
- **回滚率**: 回滚次数 / 总部署次数
- **首次部署成功率**: 无需回滚的部署次数 / 总部署次数

### 健康指标

- **服务可用性**: 服务正常运行时间 / 总时间
- **API响应时间**: 平均API响应时间
- **错误率**: 错误请求数 / 总请求数
- **爬虫成功率**: 成功采集次数 / 总采集次数

## 故障处理

### 常见问题

#### 1. 部署失败

**症状**: 部署脚本返回错误
**排查**:
```bash
# 查看部署日志
tail -f logs/deployment_*.log

# 检查服务状态
ps aux | grep python
netstat -tulpn | grep 8888

# 检查依赖
pip list | grep -E "beautifulsoup4|lxml|aiohttp"
```

**解决**:
```bash
# 手动回滚
bash scripts/rollback_crawler.sh

# 重新部署
bash scripts/deploy_crawler.sh
```

#### 2. 健康检查失败

**症状**: health_check_crawler.py 返回非0退出码
**排查**:
```bash
# 测试API
curl http://localhost:8888/api/monitoring/health
curl http://localhost:8888/api/crawler-monitoring/health

# 查看错误日志
tail -f logs/backend.log
tail -f logs/crawler_*.log
```

**解决**:
```bash
# 重启服务
cd backend && python main.py

# 或回滚
bash scripts/rollback_crawler.sh
```

#### 3. 服务无响应

**症状**: API请求超时
**排查**:
```bash
# 检查进程
ps aux | grep "python.*main.py"

# 检查端口
netstat -tulpn | grep 8888

# 检查资源
top
df -h
```

**解决**:
```bash
# 强制停止
pkill -9 -f "python.*main.py"

# 重新启动
cd backend && python main.py
```

## 最佳实践

### 部署前

1. ✅ 运行所有测试
2. ✅ 创建备份
3. ✅ 通知团队
4. ✅ 准备回滚计划
5. ✅ 检查依赖版本

### 部署中

1. ✅ 实时监控日志
2. ✅ 检查系统资源
3. ✅ 验证API响应
4. ✅ 测试关键功能
5. ✅ 准备回滚

### 部署后

1. ✅ 运行健康检查
2. ✅ 验证数据采集
3. ✅ 检查监控指标
4. ✅ 查看告警信息
5. ✅ 收集反馈

### 灰度发布

1. ✅ 先发布低流量平台
2. ✅ 监控至少30分钟
3. ✅ 逐步增加平台
4. ✅ 保持回滚能力
5. ✅ 记录问题

## 安全考虑

### 访问控制

- 限制部署脚本执行权限
- 使用环境变量存储敏感信息
- 记录所有部署操作
- 定期审计部署日志

### 数据保护

- 自动创建备份
- 加密敏感配置
- 定期清理旧备份
- 验证备份完整性

### 网络安全

- 使用HTTPS通信
- 验证API证书
- 限制API访问IP
- 启用请求签名

## 性能优化

### 部署速度

- 并行安装依赖
- 缓存Python包
- 跳过非必要测试
- 使用增量部署

### 资源使用

- 限制并发数
- 优化备份大小
- 清理临时文件
- 监控内存使用

## 文档链接

- [详细部署文档](../../docs/deployment/crawler-deployment-automation.md)
- [快速参考](./DEPLOYMENT_QUICK_REFERENCE.md)
- [灰度发布指南](../../docs/deployment/crawler-gray-release-guide.md)
- [部署检查清单](../../docs/deployment/QUICK_DEPLOYMENT_GUIDE.md)

## 支持

如有问题，请联系：
- 技术支持: support@autograph.ai
- 开发团队: dev@autograph.ai
- 紧急热线: emergency@autograph.ai

## 更新日志

### 2024-11-16
- ✅ 创建完整的部署脚本套件
- ✅ 实现自动化部署流程
- ✅ 添加健康检查机制
- ✅ 实现回滚功能
- ✅ 支持多种部署策略
- ✅ 集成CI/CD工作流
- ✅ 完善文档和示例
