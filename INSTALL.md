# Autograph.ai 安装指南

## 系统要求

- Windows 10/11
- Python 3.9 或更高版本
- 至少 2GB 可用磁盘空间
- 稳定的网络连接

## 安装步骤

### 1. 安装 Python

#### 方法一：从官网下载（推荐）

1. 访问 [Python官网](https://www.python.org/downloads/)
2. 下载最新版本的 Python 3.9+ for Windows
3. 运行安装程序，**重要：勾选 "Add Python to PATH"**
4. 选择 "Install Now" 进行安装

#### 方法二：使用 Microsoft Store

1. 打开 Microsoft Store
2. 搜索 "Python 3.11" 或更新版本
3. 点击安装

#### 方法三：使用 Chocolatey（高级用户）

```powershell
# 以管理员身份运行 PowerShell
choco install python
```

### 2. 验证 Python 安装

打开命令提示符或 PowerShell，运行：

```bash
python --version
# 或者
py --version
```

应该显示 Python 版本信息，如：`Python 3.11.5`

### 3. 安装项目依赖

在项目目录中运行：

```bash
# 安装依赖包
pip install -r requirements.txt

# 或者使用 py 命令
py -m pip install -r requirements.txt
```

### 4. 初始化项目

```bash
# 运行初始化脚本
python setup.py

# 或者
py setup.py
```

这将会：
- 创建必要的目录结构
- 初始化 SQLite 数据库
- 创建配置文件模板

### 5. 启动应用

```bash
# 启动 Streamlit 应用
streamlit run app.py

# 或者
py -m streamlit run app.py
```

应用将在浏览器中自动打开，默认地址：`http://localhost:8501`

## 配置说明

### API 密钥配置

1. 启动应用后，访问 "系统配置" 页面
2. 在 "API配置" 标签页中配置以下密钥：

#### OpenAI API（推荐）
- 访问 [OpenAI Platform](https://platform.openai.com/api-keys)
- 创建新的 API 密钥
- 在配置页面输入密钥

#### Claude API（可选）
- 访问 [Anthropic Console](https://console.anthropic.com/)
- 获取 API 密钥
- 在配置页面输入密钥

#### 平台发布 API（可选）
- **微信公众号**：从微信公众平台获取 App ID 和 App Secret
- **微博**：从微博开放平台获取 App Key 和 App Secret
- **知乎**：从知乎开放平台获取 Client ID 和 Client Secret

### 目录结构

安装完成后，项目目录结构如下：

```
Autograph.ai/
├── app.py                 # 主应用文件
├── setup.py              # 初始化脚本
├── requirements.txt      # 依赖包列表
├── INSTALL.md           # 安装指南
├── .env                 # 环境变量配置
├── .env.template        # 环境变量模板
├── pages/               # Streamlit 页面
│   ├── 01_数据采集.py
│   ├── 02_AI生成.py
│   ├── 03_内容发布.py
│   └── 04_系统配置.py
├── utils/               # 工具模块
│   ├── database.py      # 数据库操作
│   ├── data_collector.py # 数据采集
│   ├── ai_generator.py   # AI生成
│   └── publisher.py      # 内容发布
├── config/              # 配置文件
│   └── app.yaml         # 应用配置
├── data/                # 数据目录
│   └── autograph.db     # SQLite 数据库
└── logs/                # 日志目录
```

## 常见问题

### Q: Python 命令不被识别

**A:** 确保在安装 Python 时勾选了 "Add Python to PATH"。如果没有勾选，可以：
1. 重新安装 Python 并勾选该选项
2. 或者手动添加 Python 到系统 PATH
3. 使用 `py` 命令代替 `python` 命令

### Q: pip 安装依赖失败

**A:** 尝试以下解决方案：
```bash
# 升级 pip
python -m pip install --upgrade pip

# 使用国内镜像源
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple/

# 或者逐个安装
pip install streamlit pandas numpy requests beautifulsoup4
```

### Q: Streamlit 启动失败

**A:** 检查以下几点：
1. 确保所有依赖都已安装
2. 检查端口 8501 是否被占用
3. 尝试指定其他端口：`streamlit run app.py --server.port 8502`

### Q: 数据库初始化失败

**A:** 确保：
1. 有足够的磁盘空间
2. 项目目录有写入权限
3. 没有其他程序占用数据库文件

### Q: API 调用失败

**A:** 检查：
1. API 密钥是否正确配置
2. 网络连接是否正常
3. API 配额是否充足
4. 防火墙是否阻止了连接

## 更新项目

```bash
# 拉取最新代码（如果使用 Git）
git pull origin main

# 更新依赖
pip install -r requirements.txt --upgrade

# 重新初始化（如果需要）
python setup.py
```

## 卸载

1. 删除项目目录
2. 如果不再需要 Python，可以从控制面板卸载
3. 清理环境变量（如果手动添加过）

## 技术支持

如果遇到问题，请：
1. 查看系统日志（在应用的 "系统配置" -> "系统日志" 页面）
2. 检查配置是否正确
3. 确保网络连接正常
4. 查看 GitHub Issues 或提交新的 Issue

## 性能优化建议

1. **硬件要求**：
   - 推荐 8GB+ 内存
   - SSD 硬盘可提升数据库性能
   - 稳定的网络连接

2. **配置优化**：
   - 在 "系统配置" 中调整 AI 模型参数
   - 根据需要调整采集和发布的超时时间
   - 定期清理旧数据

3. **使用建议**：
   - 避免同时运行大量采集任务
   - 合理设置 API 调用频率
   - 定期备份重要数据

---

**祝您使用愉快！** 🎉