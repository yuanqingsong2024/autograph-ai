# MinIO 存储集成文档索引

本文档提供 MinIO 对象存储集成的完整文档导航。

## 📚 文档概览

MinIO 存储集成提供了优先使用 MinIO、自动降级到本地存储的双重存储方案，解决文件存储和访问问题。

## 🚀 快速开始

如果您是第一次使用 MinIO 存储集成，请按以下顺序阅读文档：

1. **[MinIO 启动指南](./minio-startup-guide.md)** - 快速启动 MinIO 服务
2. **[MinIO 配置说明](./minio-configuration-guide.md)** - 了解配置选项
3. **[故障排查指南](./minio-troubleshooting-guide.md)** - 解决常见问题

## 📖 完整文档列表

### 1. MinIO 启动指南
**文件**: [minio-startup-guide.md](./minio-startup-guide.md)

**内容**:
- 前置要求和系统需求
- 快速启动步骤（Windows/Linux/macOS）
- 验证安装
- 访问管理控制台
- 停止和重启服务
- 常见启动问题

**适用人群**: 开发者、运维人员

**阅读时间**: 10 分钟

### 2. MinIO 配置说明文档
**文件**: [minio-configuration-guide.md](./minio-configuration-guide.md)

**内容**:
- 环境变量配置详解
- Docker Compose 配置
- 存储策略配置（auto/minio/local）
- 安全配置（HTTPS、访问控制）
- 性能优化配置
- 高级配置选项

**适用人群**: 系统管理员、DevOps 工程师

**阅读时间**: 30 分钟

### 3. MinIO 故障排查指南
**文件**: [minio-troubleshooting-guide.md](./minio-troubleshooting-guide.md)

**内容**:
- 快速诊断检查清单
- 启动问题解决方案
- 连接问题排查
- 上传和访问问题
- 性能问题诊断
- 数据问题处理
- 日志分析方法

**适用人群**: 所有用户

**阅读时间**: 20 分钟（按需查阅）

### 4. MinIO 生产部署建议
**文件**: [minio-production-deployment.md](./minio-production-deployment.md)

**内容**:
- 生产架构设计
- 安全加固措施
- 高可用配置
- 性能优化策略
- 监控和告警设置
- 备份和恢复方案
- 容量规划
- 部署检查清单

**适用人群**: 系统架构师、运维团队

**阅读时间**: 45 分钟

## 🎯 按场景查找

### 场景 1: 首次部署开发环境

**推荐阅读顺序**:
1. [MinIO 启动指南](./minio-startup-guide.md) - 快速启动
2. [MinIO 配置说明](./minio-configuration-guide.md) - 开发环境配置
3. [故障排查指南](./minio-troubleshooting-guide.md) - 遇到问题时查阅

**关键步骤**:
```bash
# 1. 启动 MinIO
start-minio.bat  # Windows
./start-minio.sh # Linux/macOS

# 2. 验证配置
cd backend
python verify_minio_config.py

# 3. 测试上传
python test_minio_storage.py
```

### 场景 2: 生产环境部署

**推荐阅读顺序**:
1. [MinIO 生产部署建议](./minio-production-deployment.md) - 架构设计
2. [MinIO 配置说明](./minio-configuration-guide.md) - 生产配置
3. [MinIO 启动指南](./minio-startup-guide.md) - 部署步骤
4. [故障排查指南](./minio-troubleshooting-guide.md) - 备用参考

**关键检查清单**:
- [ ] 启用 HTTPS
- [ ] 更改默认凭证
- [ ] 配置防火墙
- [ ] 设置监控告警
- [ ] 制定备份策略
- [ ] 进行性能测试

### 场景 3: 问题排查

**推荐阅读**:
1. [故障排查指南](./minio-troubleshooting-guide.md) - 主要参考
2. [MinIO 配置说明](./minio-configuration-guide.md) - 检查配置
3. [MinIO 启动指南](./minio-startup-guide.md) - 验证基础设置

**快速诊断**:
```bash
# 运行诊断脚本
cd backend
python diagnose_minio.py

# 查看日志
docker logs autograph-minio --tail=100

# 检查健康状态
curl http://localhost:9000/minio/health/live
```

### 场景 4: 性能优化

**推荐阅读**:
1. [MinIO 生产部署建议](./minio-production-deployment.md) - 性能优化章节
2. [MinIO 配置说明](./minio-configuration-guide.md) - 性能配置
3. [故障排查指南](./minio-troubleshooting-guide.md) - 性能问题

**优化重点**:
- 硬件配置（SSD、网络）
- 连接池配置
- 缓存策略
- 批量操作
- 监控指标

### 场景 5: 安全加固

**推荐阅读**:
1. [MinIO 生产部署建议](./minio-production-deployment.md) - 安全加固章节
2. [MinIO 配置说明](./minio-configuration-guide.md) - 安全配置

**安全检查清单**:
- [ ] 启用 HTTPS
- [ ] 强化访问凭证
- [ ] 配置网络隔离
- [ ] 设置访问控制
- [ ] 启用审计日志
- [ ] 定期安全审计

## 🔧 相关资源

### 项目文件

- **Docker 配置**: [docker-compose.minio.yml](../../docker-compose.minio.yml)
- **启动脚本**: 
  - Windows: [start-minio.bat](../../start-minio.bat)
  - Linux/macOS: [start-minio.sh](../../start-minio.sh)
- **停止脚本**:
  - Windows: [stop-minio.bat](../../stop-minio.bat)
  - Linux/macOS: [stop-minio.sh](../../stop-minio.sh)

### 代码实现

- **存储抽象**: [backend/services/storage/base_storage.py](../../backend/services/storage/base_storage.py)
- **MinIO 实现**: [backend/services/storage/minio_storage.py](../../backend/services/storage/minio_storage.py)
- **本地存储**: [backend/services/storage/local_storage.py](../../backend/services/storage/local_storage.py)
- **健康监控**: [backend/services/storage/health_monitor.py](../../backend/services/storage/health_monitor.py)
- **存储管理器**: [backend/services/storage/storage_manager.py](../../backend/services/storage/storage_manager.py)

### 测试文件

- **MinIO 测试**: [backend/test_minio_storage.py](../../backend/test_minio_storage.py)
- **本地存储测试**: [backend/test_local_storage.py](../../backend/test_local_storage.py)
- **健康监控测试**: [backend/test_health_monitor.py](../../backend/test_health_monitor.py)
- **存储管理器测试**: [backend/test_storage_manager.py](../../backend/test_storage_manager.py)
- **集成测试**: [backend/test_avatar_upload_integration.py](../../backend/test_avatar_upload_integration.py)

### 配置文件

- **环境变量示例**: [.env.example](../../.env.example)
- **环境变量模板**: [.env.template](../../.env.template)
- **当前配置**: [.env](../../.env)

### 规格文档

- **需求文档**: [.kiro/specs/minio-storage-integration/requirements.md](../../.kiro/specs/minio-storage-integration/requirements.md)
- **设计文档**: [.kiro/specs/minio-storage-integration/design.md](../../.kiro/specs/minio-storage-integration/design.md)
- **任务列表**: [.kiro/specs/minio-storage-integration/tasks.md](../../.kiro/specs/minio-storage-integration/tasks.md)

## 📞 获取帮助

### 常见问题

如果遇到问题，请先查阅：
1. [故障排查指南](./minio-troubleshooting-guide.md)
2. 项目 Issues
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

- ✅ MinIO 启动指南 - 完成
- ✅ MinIO 配置说明 - 完成
- ✅ 故障排查指南 - 完成
- ✅ 生产部署建议 - 完成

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
1. 阅读 MinIO 启动指南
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

- **总文档数**: 4 个主要文档 + 1 个索引
- **总字数**: 约 25,000 字
- **代码示例**: 100+ 个
- **配置示例**: 50+ 个
- **故障排查场景**: 20+ 个

## 🔄 下一步

根据您的需求，选择合适的文档开始：

- **新手**: 从 [MinIO 启动指南](./minio-startup-guide.md) 开始
- **配置**: 查看 [MinIO 配置说明](./minio-configuration-guide.md)
- **问题**: 参考 [故障排查指南](./minio-troubleshooting-guide.md)
- **生产**: 阅读 [生产部署建议](./minio-production-deployment.md)

---

**最后更新**: 2024-01-XX  
**文档版本**: 1.0.0  
**维护者**: Autograph.ai Team
