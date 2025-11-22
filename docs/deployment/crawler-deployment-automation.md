# 爬虫功能自动化部署指南

## 概述

本文档描述了 Autograph.ai 爬虫功能的自动化部署流程，包括部署脚本、健康检查和回滚机制。

## 部署脚本概览

### 1. 基础部署脚本

#### Linux/Mac: `deploy_crawler.sh`
```bash
# 全量部署
bash scripts/deploy_crawler.sh

# 查看日志
tail -f logs/deployment_*.log
```

#### Windows: `deploy_crawler.bat`
```cmd
REM 全量部署
scripts\deploy_crawler.bat

REM 查看日志
type logs\deployment_*.log
```

**功能特性：**
- 自动备份现有配置
- 依赖检查和安装
- 配置验证
- 服务启动和健康检查
- 功能测试
- 部署报告生成
- 失败自动回滚

### 2. Python自动化部署: `deploy_crawler_auto.py`

```bash
# 标准部署
python scripts/deploy_crawler_auto.py

# 模拟运行（不执行实际操作）
python scripts/deploy_crawler_auto.py --dry-run

# 禁用自动回滚
python scripts/deploy_crawler_auto.py --no-rollback

# 跳过测试
python scripts/deploy_crawler_auto.py --skip-tests

# 指定API地址
python scripts/deploy_crawler_auto.py --api-url http://localhost:8888
```

**功能特性：**
- Python接口，易于CI/CD集成
- 详细的步骤日志
- JSON格式部署报告
- 支持dry-run模式
- 灵活的配置选项

### 3. 部署编排器: `deploy_orchestrator.py`

```bash
# 全量部署
python scripts/deploy_orchestrator.py --strategy full

# 灰度发布（先发布微博平台）
python scripts/deploy_orchestrator.py --strategy gray --platforms weibo

# 金丝雀发布（10%流量）
python scripts/deploy_orchestrator.py --strategy canary --traffic 10

# 蓝绿部署
python scripts/deploy_orchestrator.py --strategy blue_green
```

**部署策略：**

#### 全量部署 (Full Deployment)
- 一次性部署所有功能
- 适用于：开发环境、小规模更新

#### 灰度发布 (Gray Release)
- 先发布部分平台
- 逐步扩大范围
- 适用于：新功能验证、风险控制

#### 金丝雀发布 (Canary Deployment)
- 先分配少量流量到新版本
- 逐步增加流量比例
- 适用于：生产环境、高可用要求

#### 蓝绿部署 (Blue-Green Deployment)
- 部署新环境（绿色）
- 验证后切换流量
- 保留旧环境（蓝色）用于快速回滚
- 适用于：零停机部署

## 健康检查

### 健康检查脚本: `health_check_crawler.py`

```bash
# 执行健康检查
python scripts/health_check_crawler.py

# 退出码说明：
# 0 - 健康 (healthy)
# 1 - 降级 (degraded)
# 2 - 不健康 (unhealthy)
# 3 - 检查失败
```

**检查项目：**
1. 基础健康检查
   - 系统状态
   - CPU/内存/磁盘使用率

2. 爬虫健康检查
   - 各平台状态
   - 成功率
   - 响应时间

3. 统计信息
   - 总平台数
   - 健康/降级/不健康平台数
   - 活跃告警数

4. 活跃告警
   - 严重告警
   - 错误告警
   - 警告告警

5. 最近错误
   - 最近1小时的错误日志
   - 错误频率分析

### 集成到监控系统

```bash
# Cron定时检查（每5分钟）
*/5 * * * * /usr/bin/python3 /path/to/scripts/health_check_crawler.py

# 配合告警
python scripts/health_check_crawler.py || send_alert "爬虫健康检查失败"
```

## 回滚机制

### 回滚脚本

#### Linux/Mac: `rollback_crawler.sh`
```bash
# 回滚到最新备份
bash scripts/rollback_crawler.sh

# 回滚到指定部署
bash scripts/rollback_crawler.sh crawler_20241116_143000

# 列出所有备份
bash scripts/rollback_crawler.sh --list
```

#### Windows: `rollback_crawler.bat`
```cmd
REM 回滚到最新备份
scripts\rollback_crawler.bat

REM 回滚到指定部署
scripts\rollback_crawler.bat crawler_20241116_143000

REM 列出所有备份
scripts\rollback_crawler.bat -l
```

**回滚流程：**
1. 停止当前服务
2. 创建回滚前备份
3. 恢复指定备份
4. 重启服务
5. 验证服务状态
6. 生成回滚报告

### 自动回滚

部署脚本在检测到以下情况时会自动回滚：
- 健康检查失败
- 功能测试失败
- 服务启动失败
- 部署后验证失败

可以通过 `--no-rollback` 参数禁用自动回滚。

## 部署流程

### 标准部署流程

```
1. 前置检查
   ├── 检查Python环境
   ├── 检查依赖包
   └── 检查关键文件

2. 创建备份
   ├── 备份爬虫模块
   ├── 备份配置文件
   └── 记录备份位置

3. 安装依赖
   └── pip install -r requirements.txt

4. 运行测试
   ├── 爬虫组件测试
   ├── 平台适配器测试
   └── 集成测试

5. 部署模块
   ├── 验证模块导入
   └── 检查模块完整性

6. 启动服务
   ├── 停止旧服务
   └── 启动新服务

7. 健康检查
   ├── 基础健康检查
   └── 爬虫健康检查

8. 功能测试
   ├── API接口测试
   └── 数据采集测试

9. 生成报告
   ├── 部署日志
   ├── 健康状态
   └── 统计信息
```

### 灰度发布流程

```
1. 部署基础设施
   └── 运行标准部署流程

2. 启用单个平台
   └── 例如：先启用微博

3. 监控运行状态
   ├── 监控30分钟
   ├── 检查错误率
   └── 检查响应时间

4. 逐步启用其他平台
   ├── 知乎
   ├── 抖音
   └── 其他平台

5. 全量监控
   └── 监控所有平台
```

## CI/CD集成

### GitHub Actions示例

```yaml
name: Deploy Crawler

on:
  push:
    branches:
      - main
    paths:
      - 'backend/services/crawlers/**'

jobs:
  deploy:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v2
      
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      
      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
      
      - name: Run tests
        run: |
          cd backend
          python -m pytest test_crawler_*.py
      
      - name: Deploy
        run: |
          python scripts/deploy_crawler_auto.py
      
      - name: Health check
        run: |
          python scripts/health_check_crawler.py
      
      - name: Notify
        if: failure()
        run: |
          echo "Deployment failed, rolling back..."
```

### GitLab CI示例

```yaml
stages:
  - test
  - deploy
  - verify

test:
  stage: test
  script:
    - pip install -r backend/requirements.txt
    - cd backend
    - python -m pytest test_crawler_*.py

deploy:
  stage: deploy
  script:
    - python scripts/deploy_crawler_auto.py
  only:
    - main

verify:
  stage: verify
  script:
    - python scripts/health_check_crawler.py
  when: always
```

### Jenkins Pipeline示例

```groovy
pipeline {
    agent any
    
    stages {
        stage('Test') {
            steps {
                sh 'pip install -r backend/requirements.txt'
                sh 'cd backend && python -m pytest test_crawler_*.py'
            }
        }
        
        stage('Deploy') {
            steps {
                sh 'python scripts/deploy_crawler_auto.py'
            }
        }
        
        stage('Health Check') {
            steps {
                sh 'python scripts/health_check_crawler.py'
            }
        }
    }
    
    post {
        failure {
            sh 'bash scripts/rollback_crawler.sh'
        }
    }
}
```

## 监控和告警

### 部署监控指标

- **部署成功率**: 成功部署次数 / 总部署次数
- **部署时长**: 从开始到完成的时间
- **回滚次数**: 自动回滚和手动回滚次数
- **健康检查通过率**: 健康检查成功次数 / 总检查次数

### 告警规则

```python
# 部署失败告警
if deployment_failed:
    send_alert(
        level="critical",
        message="爬虫部署失败",
        details=deployment_error
    )

# 健康检查失败告警
if health_check_failed:
    send_alert(
        level="error",
        message="爬虫健康检查失败",
        details=health_status
    )

# 回滚告警
if rollback_triggered:
    send_alert(
        level="warning",
        message="爬虫部署已回滚",
        details=rollback_reason
    )
```

## 最佳实践

### 1. 部署前准备

- [ ] 备份数据库
- [ ] 通知团队成员
- [ ] 准备回滚计划
- [ ] 检查依赖版本
- [ ] 验证配置文件

### 2. 部署中监控

- [ ] 实时查看部署日志
- [ ] 监控系统资源使用
- [ ] 检查错误日志
- [ ] 验证API响应
- [ ] 测试关键功能

### 3. 部署后验证

- [ ] 运行健康检查
- [ ] 验证数据采集
- [ ] 检查监控指标
- [ ] 查看告警信息
- [ ] 收集用户反馈

### 4. 灰度发布建议

- 先发布低流量平台
- 监控至少30分钟
- 逐步增加平台数量
- 保持回滚能力
- 记录问题和解决方案

### 5. 回滚决策

立即回滚的情况：
- 服务完全不可用
- 数据丢失或损坏
- 严重性能问题
- 安全漏洞

考虑回滚的情况：
- 错误率超过阈值
- 响应时间显著增加
- 部分功能异常
- 用户投诉增加

## 故障排查

### 部署失败

```bash
# 查看部署日志
tail -f logs/deployment_*.log

# 查看服务日志
tail -f logs/backend.log

# 检查进程状态
ps aux | grep python

# 检查端口占用
netstat -tulpn | grep 8888
```

### 健康检查失败

```bash
# 手动测试API
curl http://localhost:8888/api/monitoring/health
curl http://localhost:8888/api/crawler-monitoring/health

# 查看爬虫日志
tail -f logs/crawler_*.log

# 检查数据库连接
python -c "from backend.core.database import get_db; next(get_db())"
```

### 回滚失败

```bash
# 手动停止服务
pkill -f "python.*main.py"

# 手动恢复备份
tar -xzf backups/backup_*.tar.gz -C .

# 手动启动服务
cd backend && python main.py
```

## 附录

### A. 部署检查清单

```markdown
## 部署前检查
- [ ] 代码已合并到主分支
- [ ] 所有测试通过
- [ ] 依赖已更新
- [ ] 配置已验证
- [ ] 备份已创建

## 部署中检查
- [ ] 服务正常启动
- [ ] 健康检查通过
- [ ] 功能测试通过
- [ ] 无错误日志
- [ ] 性能指标正常

## 部署后检查
- [ ] 所有平台可用
- [ ] 数据采集正常
- [ ] 监控指标正常
- [ ] 无活跃告警
- [ ] 用户反馈良好
```

### B. 常用命令

```bash
# 部署
bash scripts/deploy_crawler.sh
python scripts/deploy_crawler_auto.py
python scripts/deploy_orchestrator.py --strategy gray

# 健康检查
python scripts/health_check_crawler.py

# 回滚
bash scripts/rollback_crawler.sh
bash scripts/rollback_crawler.sh crawler_20241116_143000

# 监控
python scripts/crawler_monitor.py

# 日志查看
tail -f logs/deployment_*.log
tail -f logs/backend.log
tail -f logs/crawler_*.log
```

### C. 联系方式

如有问题，请联系：
- 技术支持: support@autograph.ai
- 开发团队: dev@autograph.ai
- 紧急联系: emergency@autograph.ai
