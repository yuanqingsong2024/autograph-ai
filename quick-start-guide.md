# Autograph.ai 快速开始指南

## 概述

本指南将帮助您快速搭建和运行 Autograph.ai 智能内容自动化平台。整个系统包含数据采集、AI内容生成、多平台发布和管理后台四个核心模块。

## 前置要求

### 系统要求
- **操作系统**: Windows 10/11, macOS 10.15+, Ubuntu 18.04+
- **内存**: 最少8GB，推荐16GB+
- **存储**: 最少50GB可用空间
- **网络**: 稳定的互联网连接

### 软件依赖
- **Docker**: 20.10+
- **Docker Compose**: 2.0+
- **Node.js**: 18.0+
- **Python**: 3.9+
- **Git**: 2.30+

### API密钥准备
在开始之前，您需要准备以下API密钥：

1. **OpenAI API Key** (必需)
   - 访问 https://platform.openai.com/api-keys
   - 创建新的API密钥
   - 确保账户有足够的余额

2. **微信公众号开发者凭据** (可选)
   - AppID 和 AppSecret
   - 服务器配置的Token

3. **微博开发者凭据** (可选)
   - App Key 和 App Secret
   - Access Token

4. **其他平台API** (可选)
   - 知乎、小红书等平台的开发者凭据

## 快速部署 (Docker方式)

### 1. 克隆项目

```bash
# 克隆项目到本地
git clone https://github.com/your-org/autograph-ai.git
cd autograph-ai

# 复制环境配置文件
cp .env.example .env
```

### 2. 配置环境变量

编辑 `.env` 文件，填入您的API密钥：

```bash
# AI服务配置
OPENAI_API_KEY=your_openai_api_key_here
CLAUDE_API_KEY=your_claude_api_key_here

# 数据库配置
DATABASE_URL=postgresql://postgres:password@postgres:5432/autograph_ai
REDIS_URL=redis://redis:6379

# 微信公众号配置
WECHAT_APP_ID=your_wechat_app_id
WECHAT_APP_SECRET=your_wechat_app_secret

# 微博配置
WEIBO_APP_KEY=your_weibo_app_key
WEIBO_APP_SECRET=your_weibo_app_secret
WEIBO_ACCESS_TOKEN=your_weibo_access_token

# 系统配置
SECRET_KEY=your_secret_key_here
ENVIRONMENT=development
```

### 3. 启动服务

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 4. 初始化数据库

```bash
# 运行数据库迁移
docker-compose exec dashboard-backend python manage.py migrate

# 创建超级用户
docker-compose exec dashboard-backend python manage.py createsuperuser

# 加载初始数据
docker-compose exec dashboard-backend python manage.py loaddata initial_data.json
```

### 5. 访问系统

服务启动后，您可以通过以下地址访问：

- **管理后台**: http://localhost:3000
- **API文档**: http://localhost:3001/docs
- **监控面板**: http://localhost:3002 (如果启用)

默认登录凭据：
- 用户名: admin
- 密码: admin123 (首次登录后请修改)

## 手动部署 (开发环境)

### 1. 后端服务部署

```bash
# 创建Python虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动数据采集服务
cd data-collector
python main.py

# 启动AI引擎服务 (新终端)
cd ai-engine
python main.py

# 启动发布服务 (新终端)
cd publisher
python main.py

# 启动后台API服务 (新终端)
cd dashboard/backend
python main.py
```

### 2. 前端服务部署

```bash
# 安装前端依赖
cd dashboard/frontend
npm install

# 启动开发服务器
npm run dev
```

### 3. 数据库服务

```bash
# 启动PostgreSQL (使用Docker)
docker run -d \
  --name postgres \
  -e POSTGRES_DB=autograph_ai \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  postgres:13

# 启动Redis (使用Docker)
docker run -d \
  --name redis \
  -p 6379:6379 \
  redis:6-alpine
```

## 基础配置

### 1. 平台账号配置

登录管理后台后，进入「平台管理」页面：

1. **添加微信公众号**
   - 填入AppID和AppSecret
   - 配置服务器URL和Token
   - 测试连接状态

2. **添加微博账号**
   - 填入App Key和App Secret
   - 授权获取Access Token
   - 验证发布权限

3. **添加其他平台**
   - 根据平台要求填入相应凭据
   - 测试API连接

### 2. 内容源配置

在「数据源管理」页面配置内容采集源：

1. **关键词设置**
   - 添加行业相关关键词
   - 设置关键词权重
   - 配置更新频率

2. **平台源配置**
   - 选择要监控的平台
   - 设置采集规则
   - 配置过滤条件

### 3. AI模型配置

在「AI设置」页面配置生成参数：

1. **模型选择**
   - 主要模型：GPT-4
   - 备用模型：Claude-3
   - 本地模型：可选

2. **生成参数**
   - 温度值：0.7 (创造性)
   - 最大长度：2000字
   - 风格设置：专业/轻松/幽默

3. **内容模板**
   - 创建不同类型的内容模板
   - 设置模板变量
   - 配置格式规则

## 第一次使用

### 1. 创建内容任务

1. 进入「内容管理」页面
2. 点击「新建任务」
3. 填写任务信息：
   - 任务名称：「AI技术趋势分析」
   - 内容类型：「技术文章」
   - 目标平台：「微信公众号」
   - 发布时间：「立即发布」或「定时发布」

### 2. 配置生成参数

1. 选择内容源：
   - 关键词：「人工智能, 机器学习, 深度学习」
   - 时间范围：「最近7天」
   - 内容数量：「10-20篇」

2. 设置生成选项：
   - 文章长度：「1500-2000字」
   - 写作风格：「专业但易懂」
   - 目标受众：「技术爱好者」

### 3. 预览和发布

1. 点击「生成预览」
2. 查看生成的内容
3. 如需修改，点击「重新生成」或「手动编辑」
4. 确认无误后，点击「发布」

### 4. 监控发布状态

1. 在「任务列表」中查看发布状态
2. 点击任务名称查看详细信息
3. 查看各平台的发布结果
4. 分析内容表现数据

## 常见问题解决

### 1. 服务启动失败

**问题**: Docker容器启动失败

**解决方案**:
```bash
# 检查Docker状态
docker --version
docker-compose --version

# 清理旧容器
docker-compose down
docker system prune -f

# 重新构建
docker-compose build --no-cache
docker-compose up -d
```

### 2. API连接失败

**问题**: OpenAI API调用失败

**解决方案**:
1. 检查API密钥是否正确
2. 确认账户余额充足
3. 检查网络连接
4. 查看API使用限制

```bash
# 测试API连接
curl -H "Authorization: Bearer YOUR_API_KEY" \
     https://api.openai.com/v1/models
```

### 3. 数据库连接问题

**问题**: 无法连接到数据库

**解决方案**:
```bash
# 检查数据库容器状态
docker-compose ps postgres

# 查看数据库日志
docker-compose logs postgres

# 重启数据库服务
docker-compose restart postgres
```

### 4. 平台发布失败

**问题**: 内容发布到平台失败

**解决方案**:
1. 检查平台API凭据
2. 确认账号权限
3. 查看平台API限制
4. 检查内容格式是否符合平台要求

## 性能优化建议

### 1. 系统性能

- **内存优化**: 为AI服务分配足够内存 (推荐8GB+)
- **并发设置**: 根据服务器性能调整并发数
- **缓存策略**: 启用Redis缓存提高响应速度

### 2. 成本控制

- **API使用**: 监控AI API调用量，设置使用限制
- **内容缓存**: 缓存生成的内容，避免重复调用
- **批量处理**: 批量生成内容降低API成本

### 3. 内容质量

- **模板优化**: 不断优化内容生成模板
- **人工审核**: 对重要内容进行人工审核
- **A/B测试**: 测试不同风格的内容效果

## 下一步

完成基础配置后，您可以：

1. **探索高级功能**
   - 自定义内容模板
   - 设置自动化工作流
   - 配置智能推荐

2. **扩展平台支持**
   - 添加更多发布平台
   - 开发自定义插件
   - 集成第三方服务

3. **优化运营策略**
   - 分析内容表现数据
   - 调整发布策略
   - 优化用户互动

4. **参与社区**
   - 加入用户交流群
   - 提交功能建议
   - 贡献代码改进

## 技术支持

如果您在使用过程中遇到问题，可以通过以下方式获取帮助：

- **文档中心**: https://docs.autograph.ai
- **GitHub Issues**: https://github.com/your-org/autograph-ai/issues
- **社区论坛**: https://community.autograph.ai
- **技术支持邮箱**: support@autograph.ai

---

**祝您使用愉快！**

通过 Autograph.ai，您将能够：
- ✅ 自动收集热门内容和趋势
- ✅ 使用AI生成高质量原创文章
- ✅ 一键发布到多个平台
- ✅ 智能分析内容表现
- ✅ 大幅提升内容运营效率

开始您的智能内容自动化之旅吧！