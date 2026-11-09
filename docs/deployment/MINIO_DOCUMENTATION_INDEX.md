# MinIO 存储集成文档索引

本文档提供 MinIO 对象存储集成的完整文档导航。

> ⚠️ **索引口径说明**：仓库中与 MinIO 相关的**实际存在**的文档只有以下几份（下表已用 `git ls-files` 逐条实测）。
> 本索引曾经指向 3 份**从未入库**的文档（启动指南 / 配置说明 / 故障排查指南），现已全部改指到下列真实文件。

## 📚 文档概览

MinIO 存储集成提供了优先使用 MinIO、自动降级到本地存储的双重存储方案，解决文件存储和访问问题。

## 🚀 快速开始

如果您是第一次使用 MinIO 存储集成，请按以下顺序阅读文档：

1. **[本地依赖服务（Redis + MinIO）部署指南](./docker-deployment.md)** - 启动 MinIO + Redis 依赖服务
2. **[MinIO 生产部署建议](./minio-production-deployment.md)** - 架构、安全、性能、备份与运维
3. **[使用说明（docs/使用说明.md）](../使用说明.md)** - 本地启动与 `MINIO_*` 环境变量配置

## 📖 完整文档列表

### 1. 本地依赖服务（Redis + MinIO）部署指南
**文件**: [docker-deployment.md](./docker-deployment.md)

**内容**:
- 仓库里真实存在的 Compose 文件（`docker-compose.yml` / `docker-compose.minio.yml`）
- 3 个必填变量（`MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` / `MINIO_BUCKET`）与 fail-closed 行为
- 服务与端口（`minio` API `8400`、控制台 `8401`；`redis` `8479`）
- 与后端联调（`MINIO_ENABLED` / `MINIO_ENDPOINT`）
- 常用命令、故障排查、本地安全加固

**适用人群**: 开发者、运维人员

**阅读时间**: 10 分钟

### 2. MinIO 生产部署建议
**文件**: [minio-production-deployment.md](./minio-production-deployment.md)

**内容**:
- 生产架构设计（单节点 / 多节点集群 / 云服务）
- 安全加固措施（HTTPS、凭证强化、网络隔离、访问控制、审计日志）
- 高可用配置（分布式集群、负载均衡、故障转移）
- 性能优化策略（硬件、MinIO 配置、应用层）
- 监控和告警设置
- 备份和恢复方案、容量规划
- 部署检查清单与成本优化

**适用人群**: 系统架构师、运维团队

**阅读时间**: 45 分钟

### 3. 使用说明（本地启动与配置）
**文件**: [../使用说明.md](../使用说明.md)

**内容**:
- 本地快速开始（一键脚本 / 手动启动前后端）
- 环境变量配置（必填项 / 可选配置，含 `MINIO_*` 与存储策略）
- 本地 Docker（精简版）说明：`docker-compose.yml` 含 Redis + MinIO，不含 backend/frontend/nginx/postgres/rsshub
- 常见问题排查

**适用人群**: 开发者

**阅读时间**: 15 分钟

## 🎯 按场景查找

### 场景 1: 首次部署开发环境

**推荐阅读顺序**:
1. [本地依赖服务部署指南](./docker-deployment.md) - 启动 MinIO + Redis
2. [使用说明](../使用说明.md) - 配置 `MINIO_*` 环境变量

**关键步骤**:
```bash
# 1. 准备 .env（compose 的 3 个必填变量来源）
cp .env.example .env

# 2. 启动 Redis + MinIO + minio-init（仓库根目录）
docker compose -f docker-compose.yml up -d

# 3. 确认服务在跑
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml config --services   # minio / minio-init / redis

# 4. 验证 MinIO 健康
curl http://localhost:8400/minio/health/live
```

> 后端接入：`MINIO_ENABLED=true`、`MINIO_ENDPOINT=localhost:8400`（见 [使用说明](../使用说明.md)）。

### 场景 2: 生产环境部署

**推荐阅读**:
1. [MinIO 生产部署建议](./minio-production-deployment.md) - 架构设计 + 安全加固

**关键检查清单**:
- [ ] 启用 HTTPS
- [ ] 更改默认凭证
- [ ] 配置防火墙
- [ ] 设置监控告警
- [ ] 制定备份策略
- [ ] 进行性能测试

### 场景 3: 问题排查

**推荐阅读**:
1. [本地依赖服务部署指南](./docker-deployment.md) - 故障排查章节
2. [MinIO 生产部署建议](./minio-production-deployment.md) - 监控与告警章节

**快速诊断**:
```bash
# 查看容器状态与日志
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml logs --tail=100 minio
docker compose -f docker-compose.yml logs --tail=100 minio-init

# 检查健康状态（docker-compose.yml 的宿主端口是 8400）
curl http://localhost:8400/minio/health/live
```

> 端口提示：`docker-compose.yml` 映射 `8400:9000` / `8401:9001`；
> `docker-compose.minio.yml` 是 MinIO 单栈，映射 `9000:9000` / `9001:9001`。两套端口不要混写。

### 场景 4: 性能优化

**推荐阅读**:
1. [MinIO 生产部署建议](./minio-production-deployment.md) - 性能优化章节

**优化重点**:
- 硬件配置（SSD、网络）
- 连接池配置
- 缓存策略
- 批量操作
- 监控指标

### 场景 5: 安全加固

**推荐阅读**:
1. [MinIO 生产部署建议](./minio-production-deployment.md) - 安全加固章节
2. [本地依赖服务部署指南](./docker-deployment.md) - 安全加固章节（本地）

**安全检查清单**:
- [ ] 启用 HTTPS
- [ ] 强化访问凭证
- [ ] 配置网络隔离
- [ ] 设置访问控制
- [ ] 启用审计日志
- [ ] 定期安全审计

## 🔧 相关资源

### 项目文件

- **统一 Compose（Redis + MinIO）**: [docker-compose.yml](../../docker-compose.yml)
- **MinIO 单栈 Compose**: [docker-compose.minio.yml](../../docker-compose.minio.yml)
- **企业私有化部署说明**: [docker-compose.enterprise.md](../../docker-compose.enterprise.md)

> 仓库中**不存在** `start-minio.sh` / `start-minio.bat` / `stop-minio.sh` / `stop-minio.bat`
> 之类的 MinIO 启停脚本——请统一使用上面的 Docker Compose 方式。

### 代码实现

- **存储抽象**: [backend/services/storage/base_storage.py](../../backend/services/storage/base_storage.py)
- **MinIO 实现**: [backend/services/storage/minio_storage.py](../../backend/services/storage/minio_storage.py)
- **本地存储**: [backend/services/storage/local_storage.py](../../backend/services/storage/local_storage.py)
- **健康监控**: [backend/services/storage/health_monitor.py](../../backend/services/storage/health_monitor.py)
- **存储管理器**: [backend/services/storage/storage_manager.py](../../backend/services/storage/storage_manager.py)
- **MinIO 客户端**: [backend/core/minio_client.py](../../backend/core/minio_client.py)

### 测试文件

- **MinIO 单元测试**: [backend/tests/unit/test_minio.py](../../backend/tests/unit/test_minio.py)
- **文件存储路由集成测试**: [backend/tests/integration/test_file_storage_routes.py](../../backend/tests/integration/test_file_storage_routes.py)

### 配置文件

- **根环境变量示例**: [.env.example](../../.env.example)
- **后端环境变量示例**: [backend/.env.example](../../backend/.env.example)

> `.env` / `.env.template` 不在版本库中（`.env` 已被 `.gitignore` 忽略），请从 `.env.example` 复制生成。

## 📞 获取帮助

### 常见问题

如果遇到问题，请先查阅：
1. [本地依赖服务部署指南](./docker-deployment.md) - 故障排查章节
2. [使用说明](../使用说明.md) - 常见问题排查
3. MinIO 官方文档

### 外部资源

- **MinIO 官方文档**: https://min.io/docs/minio/linux/index.html
- **MinIO GitHub**: https://github.com/minio/minio
- **Docker 文档**: https://docs.docker.com/
- **Docker Compose 文档**: https://docs.docker.com/compose/

### 报告问题

如果文档中的信息不准确或需要改进，请：
1. 创建 Issue 描述问题
2. 提供具体的改进建议
3. 提交 Pull Request

## 📝 文档维护

### 更新记录

| 日期 | 版本 | 更新内容 | 作者 |
|------|------|---------|------|
| 2024-01-XX | 1.0.0 | 初始版本，创建所有文档 | Kiro |

### 文档状态

- ✅ 本地依赖服务（Redis + MinIO）部署指南 - 完成
- ✅ MinIO 生产部署建议 - 完成
- ✅ 使用说明（本地启动与配置） - 完成

### 贡献指南

欢迎贡献文档改进：
1. Fork 项目
2. 创建文档分支
3. 提交改进
4. 创建 Pull Request

## 🎓 学习路径

### 初级（开发者）

**目标**: 能够在本地环境启动和使用 MinIO

**学习内容**:
1. 阅读 [本地依赖服务部署指南](./docker-deployment.md)
2. 完成快速启动
3. 了解基本配置
4. 测试文件上传

**预计时间**: 1-2 小时

### 中级（系统管理员）

**目标**: 能够配置和维护 MinIO 服务

**学习内容**:
1. 深入学习配置选项
2. 掌握故障排查方法
3. 了解性能优化
4. 实践监控和日志

**预计时间**: 1 天

### 高级（架构师/DevOps）

**目标**: 能够设计和部署生产级 MinIO 系统

**学习内容**:
1. 学习架构设计
2. 掌握安全加固
3. 实施高可用配置
4. 制定运维策略

**预计时间**: 2-3 天

## 📊 文档统计

- **总文档数**: 3 个主要文档 + 1 个索引
- **代码示例**: 100+ 个
- **配置示例**: 50+ 个
- **故障排查场景**: 20+ 个

## 🔄 下一步

根据您的需求，选择合适的文档开始：

- **新手**: 从 [本地依赖服务部署指南](./docker-deployment.md) 开始
- **配置**: 查看 [使用说明](../使用说明.md)
- **问题**: 参考 [本地依赖服务部署指南](./docker-deployment.md) 的故障排查章节
- **生产**: 阅读 [生产部署建议](./minio-production-deployment.md)

---

**最后更新**: 2024-01-XX  
**文档版本**: 1.0.0  
**维护者**: Autograph.ai Team
