# Electron 桌面应用部署文档

## 概述

本文档详细说明如何将 Autograph.ai 打包为 Electron 桌面应用，支持 Windows、macOS 和 Linux 平台。

## Electron 架构

```
┌─────────────────────────────────────┐
│      Electron 应用程序               │
├─────────────────────────────────────┤
│  主进程 (Main Process)              │
│  - 应用生命周期管理                  │
│  - 窗口管理                         │
│  - 本地 API 访问                    │
│  - 后端服务集成                     │
├─────────────────────────────────────┤
│  渲染进程 (Renderer Process)        │
│  - Vue.js 前端应用                  │
│  - 用户界面                         │
│  - 与主进程通信                     │
├─────────────────────────────────────┤
│  内置后端服务                        │
│  - FastAPI 服务器                   │
│  - SQLite 数据库                    │
│  - 本地文件系统                     │
└─────────────────────────────────────┘
```

## 系统要求

### 开发环境
- **Node.js**: 18.x 或更高版本
- **Python**: 3.9+ (用于打包后端)
- **操作系统**: Windows 10+, macOS 10.15+, Ubuntu 20.04+
- **内存**: 8GB 及以上
- **磁盘**: 10GB 可用空间

### 目标平台
- **Windows**: Windows 10/11 (x64)
- **macOS**: macOS 10.15+ (x64, arm64)
- **Linux**: Ubuntu 20.04+, Debian 10+, Fedora 32+ (x64)

## 项目结构

```
autograph-ai/
├── electron/
│   ├── main.js              # Electron 主进程
│   ├── preload.js           # 预加载脚本
│   ├── backend-server.js    # 后端服务管理
│   └── icon.png             # 应用图标
├── frontend/                # Vue.js 前端
├── backend/                 # FastAPI 后端
├── electron-builder.json    # 打包配置
└── package.json             # 项目配置
```

## 安装依赖

### 1. 安装 Electron 相关依赖

```bash
# 进入项目根目录
cd autograph-ai

# 安装 Electron 和构建工具
npm install --save-dev electron electron-builder

# 安装其他依赖
npm install --save-dev concurrently wait-on cross-env
```

### 2. 更新 package.json

添加 Electron 相关脚本：
```json
{
  "name": "autograph-ai",
  "version": "1.0.0",
  "main": "electron/main.js",
  "scripts": {
    "electron-dev": "concurrently \"npm run frontend:dev\" \"wait-on http://localhost:5173 && electron .\"",
    "electron-build": "npm run frontend:build && electron-builder",
    "electron-build:win": "npm run frontend:build && electron-builder --win",
    "electron-build:mac": "npm run frontend:build && electron-builder --mac",
    "electron-build:linux": "npm run frontend:build && electron-builder --linux",
    "frontend:dev": "cd frontend && npm run dev",
    "frontend:build": "cd frontend && npm run build"
  },
  "build": {
    "appId": "com.autograph.ai",
    "productName": "Autograph.ai",
    "directories": {
      "output": "dist-electron",
      "buildResources": "electron"
    },
    "files": [
      "electron/**/*",
      "frontend/dist/**/*",
      "backend/**/*",
      "!backend/venv/**/*",
      "!backend/__pycache__/**/*",
      "!backend/.pytest_cache/**/*"
    ],
    "extraResources": [
      {
        "from": "backend",
        "to": "backend",
        "filter": ["**/*", "!venv/**/*", "!__pycache__/**/*"]
      }
    ],
    "win": {
      "target": ["nsis", "portable"],
      "icon": "electron/icon.png"
    },
    "mac": {
      "target": ["dmg", "zip"],
      "category": "public.app-category.productivity",
      "icon": "electron/icon.png"
    },
    "linux": {
      "target": ["AppImage", "deb", "rpm"],
      "category": "Office",
      "icon": "electron/icon.png"
    },
    "nsis": {
      "oneClick": false,
      "allowToChangeInstallationDirectory": true,
      "createDesktopShortcut": true,
      "createStartMenuShortcut": true
    }
  }
}
```

## 创建 Electron 主进程

### 1. 创建 main.js

创建 `electron/main.js`：
```javascript
const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');

let mainWindow;
let backendProcess;

// 后端服务器配置
const BACKEND_PORT = 8888;
const isDev = !app.isPackaged;

// 创建主窗口
function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 1024,
    minHeight: 768,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      nodeIntegration: false,
      contextIsolation: true,
      enableRemoteModule: false
    },
    icon: path.join(__dirname, 'icon.png'),
    show: false // 等待加载完成后显示
  });

  // 加载前端应用
  if (isDev) {
    // 开发模式：加载开发服务器
    mainWindow.loadURL('http://localhost:5173');
    mainWindow.webContents.openDevTools();
  } else {
    // 生产模式：加载打包后的文件
    mainWindow.loadFile(path.join(__dirname, '../frontend/dist/index.html'));
  }

  // 窗口准备好后显示
  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  // 窗口关闭事件
  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// 启动后端服务器
function startBackendServer() {
  return new Promise((resolve, reject) => {
    const pythonPath = isDev
      ? 'python'  // 开发模式使用系统 Python
      : getPythonExecutable();  // 生产模式使用打包的 Python

    const backendPath = isDev
      ? path.join(__dirname, '../backend')
      : path.join(process.resourcesPath, 'backend');

    const mainScript = path.join(backendPath, 'main.py');

    console.log('Starting backend server...');
    console.log('Python path:', pythonPath);
    console.log('Backend path:', backendPath);
    console.log('Main script:', mainScript);

    // 设置环境变量
    const env = {
      ...process.env,
      DATABASE_TYPE: 'sqlite',
      DATABASE_URL: `sqlite:///${path.join(app.getPath('userData'), 'autograph_ai.db')}`,
      PORT: BACKEND_PORT.toString(),
      HOST: '127.0.0.1'
    };

    // 启动后端进程
    backendProcess = spawn(pythonPath, [mainScript], {
      cwd: backendPath,
      env: env,
      stdio: ['ignore', 'pipe', 'pipe']
    });

    // 监听输出
    backendProcess.stdout.on('data', (data) => {
      console.log(`Backend: ${data}`);
      if (data.toString().includes('Uvicorn running')) {
        resolve();
      }
    });

    backendProcess.stderr.on('data', (data) => {
      console.error(`Backend Error: ${data}`);
    });

    backendProcess.on('error', (error) => {
      console.error('Failed to start backend:', error);
      reject(error);
    });

    backendProcess.on('close', (code) => {
      console.log(`Backend process exited with code ${code}`);
    });

    // 超时处理
    setTimeout(() => {
      if (backendProcess && !backendProcess.killed) {
        resolve(); // 假设启动成功
      }
    }, 5000);
  });
}

// 获取打包后的 Python 可执行文件路径
function getPythonExecutable() {
  const platform = process.platform;
  const resourcesPath = process.resourcesPath;

  if (platform === 'win32') {
    return path.join(resourcesPath, 'backend', 'venv', 'Scripts', 'python.exe');
  } else {
    return path.join(resourcesPath, 'backend', 'venv', 'bin', 'python');
  }
}

// 停止后端服务器
function stopBackendServer() {
  if (backendProcess) {
    console.log('Stopping backend server...');
    backendProcess.kill();
    backendProcess = null;
  }
}

// 应用准备就绪
app.whenReady().then(async () => {
  try {
    // 启动后端服务器
    await startBackendServer();
    
    // 创建窗口
    createWindow();
  } catch (error) {
    console.error('Failed to start application:', error);
    app.quit();
  }

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

// 所有窗口关闭
app.on('window-all-closed', () => {
  stopBackendServer();
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

// 应用退出前
app.on('before-quit', () => {
  stopBackendServer();
});

// IPC 通信示例
ipcMain.handle('get-app-path', () => {
  return app.getPath('userData');
});

ipcMain.handle('get-backend-url', () => {
  return `http://127.0.0.1:${BACKEND_PORT}`;
});
```

### 2. 创建 preload.js

创建 `electron/preload.js`：
```javascript
const { contextBridge, ipcRenderer } = require('electron');

// 暴露安全的 API 给渲染进程
contextBridge.exposeInMainWorld('electronAPI', {
  // 获取应用路径
  getAppPath: () => ipcRenderer.invoke('get-app-path'),
  
  // 获取后端 URL
  getBackendUrl: () => ipcRenderer.invoke('get-backend-url'),
  
  // 平台信息
  platform: process.platform,
  
  // 版本信息
  versions: {
    node: process.versions.node,
    chrome: process.versions.chrome,
    electron: process.versions.electron
  }
});
```

## 打包配置

### 1. 创建 electron-builder.json

创建 `electron-builder.json`：
```json
{
  "appId": "com.autograph.ai",
  "productName": "Autograph.ai",
  "copyright": "Copyright © 2024 Autograph.ai",
  "directories": {
    "output": "dist-electron",
    "buildResources": "electron"
  },
  "files": [
    "electron/**/*",
    "frontend/dist/**/*",
    "backend/**/*",
    "!backend/venv/**/*",
    "!backend/__pycache__/**/*",
    "!backend/.pytest_cache/**/*",
    "!backend/database/**/*",
    "!**/*.pyc",
    "!**/__pycache__"
  ],
  "extraResources": [
    {
      "from": "backend",
      "to": "backend",
      "filter": [
        "**/*",
        "!venv/**/*",
        "!__pycache__/**/*",
        "!*.pyc",
        "!database/**/*"
      ]
    }
  ],
  "win": {
    "target": [
      {
        "target": "nsis",
        "arch": ["x64"]
      },
      {
        "target": "portable",
        "arch": ["x64"]
      }
    ],
    "icon": "electron/icon.png",
    "artifactName": "${productName}-${version}-${arch}.${ext}"
  },
  "nsis": {
    "oneClick": false,
    "allowToChangeInstallationDirectory": true,
    "allowElevation": true,
    "createDesktopShortcut": true,
    "createStartMenuShortcut": true,
    "shortcutName": "Autograph.ai",
    "installerIcon": "electron/icon.png",
    "uninstallerIcon": "electron/icon.png",
    "installerHeaderIcon": "electron/icon.png",
    "deleteAppDataOnUninstall": false
  },
  "mac": {
    "target": [
      {
        "target": "dmg",
        "arch": ["x64", "arm64"]
      },
      {
        "target": "zip",
        "arch": ["x64", "arm64"]
      }
    ],
    "category": "public.app-category.productivity",
    "icon": "electron/icon.png",
    "hardenedRuntime": true,
    "gatekeeperAssess": false,
    "entitlements": "electron/entitlements.mac.plist",
    "entitlementsInherit": "electron/entitlements.mac.plist",
    "artifactName": "${productName}-${version}-${arch}.${ext}"
  },
  "dmg": {
    "contents": [
      {
        "x": 130,
        "y": 220
      },
      {
        "x": 410,
        "y": 220,
        "type": "link",
        "path": "/Applications"
      }
    ],
    "title": "Autograph.ai ${version}",
    "icon": "electron/icon.png"
  },
  "linux": {
    "target": [
      {
        "target": "AppImage",
        "arch": ["x64"]
      },
      {
        "target": "deb",
        "arch": ["x64"]
      },
      {
        "target": "rpm",
        "arch": ["x64"]
      }
    ],
    "category": "Office",
    "icon": "electron/icon.png",
    "artifactName": "${productName}-${version}-${arch}.${ext}",
    "desktop": {
      "Name": "Autograph.ai",
      "Comment": "AI-powered content creation platform",
      "Categories": "Office;Productivity;"
    }
  },
  "appImage": {
    "license": "LICENSE"
  },
  "publish": null
}
```

### 2. 准备应用图标

图标要求：
- **Windows**: 256x256 PNG 或 ICO
- **macOS**: 512x512 PNG 或 ICNS
- **Linux**: 512x512 PNG

将图标文件放置在 `electron/icon.png`。

可以使用在线工具生成多平台图标：
- https://www.electron.build/icons
- https://icon.kitchen/

## 构建命令

### 开发模式

```bash
# 启动 Electron 开发模式
npm run electron-dev

# 这将同时启动：
# 1. 前端开发服务器 (http://localhost:5173)
# 2. Electron 应用
```

### 生产构建

**构建所有平台**：
```bash
npm run electron-build
```

**构建 Windows 版本**：
```bash
npm run electron-build:win

# 输出文件：
# dist-electron/Autograph.ai-1.0.0-x64.exe (安装程序)
# dist-electron/Autograph.ai-1.0.0-x64-portable.exe (便携版)
```

**构建 macOS 版本**：
```bash
npm run electron-build:mac

# 输出文件：
# dist-electron/Autograph.ai-1.0.0-x64.dmg
# dist-electron/Autograph.ai-1.0.0-arm64.dmg
# dist-electron/Autograph.ai-1.0.0-x64.zip
```

**构建 Linux 版本**：
```bash
npm run electron-build:linux

# 输出文件：
# dist-electron/Autograph.ai-1.0.0-x64.AppImage
# dist-electron/Autograph.ai-1.0.0-x64.deb
# dist-electron/Autograph.ai-1.0.0-x64.rpm
```

## Python 后端打包

### 方式一：使用 PyInstaller

```bash
# 安装 PyInstaller
pip install pyinstaller

# 创建打包脚本
cd backend
pyinstaller --onefile --name autograph-backend main.py

# 将生成的可执行文件复制到 Electron 资源目录
```

### 方式二：打包整个 Python 环境

```bash
# 创建独立的 Python 环境
cd backend
python -m venv venv-portable

# 激活环境
# Windows
venv-portable\Scripts\activate
# macOS/Linux
source venv-portable/bin/activate

# 安装依赖
pip install -r requirements.txt

# 将整个 venv-portable 目录包含在 Electron 打包中
```

### 方式三：使用 Python Embedded（Windows）

```bash
# 下载 Python Embedded
# https://www.python.org/downloads/windows/

# 解压到 backend/python-embedded/

# 安装 pip
python-embedded/python.exe get-pip.py

# 安装依赖
python-embedded/python.exe -m pip install -r requirements.txt
```

## 代码签名

### Windows 代码签名

```bash
# 需要代码签名证书 (.pfx 文件)

# 在 electron-builder.json 中配置
{
  "win": {
    "certificateFile": "path/to/certificate.pfx",
    "certificatePassword": "your-password",
    "signingHashAlgorithms": ["sha256"],
    "signDlls": true
  }
}

# 或使用环境变量
set CSC_LINK=path/to/certificate.pfx
set CSC_KEY_PASSWORD=your-password
npm run electron-build:win
```

### macOS 代码签名

```bash
# 需要 Apple Developer 账号和证书

# 配置签名
{
  "mac": {
    "identity": "Developer ID Application: Your Name (TEAM_ID)",
    "hardenedRuntime": true,
    "gatekeeperAssess": false,
    "entitlements": "electron/entitlements.mac.plist"
  }
}

# 创建 entitlements.mac.plist
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>com.apple.security.cs.allow-unsigned-executable-memory</key>
  <true/>
  <key>com.apple.security.cs.allow-jit</key>
  <true/>
</dict>
</plist>

# 公证（Notarization）
export APPLE_ID=your-apple-id@example.com
export APPLE_ID_PASSWORD=app-specific-password
npm run electron-build:mac
```

## 自动更新

### 配置自动更新

安装依赖：
```bash
npm install electron-updater
```

在 `main.js` 中添加：
```javascript
const { autoUpdater } = require('electron-updater');

// 配置更新服务器
autoUpdater.setFeedURL({
  provider: 'github',
  owner: 'your-org',
  repo: 'autograph-ai'
});

// 检查更新
app.whenReady().then(() => {
  autoUpdater.checkForUpdatesAndNotify();
});

// 更新事件
autoUpdater.on('update-available', () => {
  console.log('Update available');
});

autoUpdater.on('update-downloaded', () => {
  console.log('Update downloaded');
  autoUpdater.quitAndInstall();
});
```

配置发布：
```json
{
  "publish": {
    "provider": "github",
    "owner": "your-org",
    "repo": "autograph-ai",
    "releaseType": "release"
  }
}
```

## 测试

### 本地测试

```bash
# 构建应用
npm run electron-build

# 安装并运行
# Windows
dist-electron/Autograph.ai-1.0.0-x64.exe

# macOS
open dist-electron/Autograph.ai-1.0.0-x64.dmg

# Linux
chmod +x dist-electron/Autograph.ai-1.0.0-x64.AppImage
./dist-electron/Autograph.ai-1.0.0-x64.AppImage
```

### 测试清单

- [ ] 应用启动正常
- [ ] 后端服务自动启动
- [ ] 前端界面正常显示
- [ ] 数据库创建成功
- [ ] 用户登录功能正常
- [ ] AI 生成功能正常
- [ ] 数据持久化正常
- [ ] 应用关闭后数据保留
- [ ] 重新打开应用数据恢复
- [ ] 窗口大小和位置记忆
- [ ] 系统托盘功能（如果有）
- [ ] 自动更新功能（如果启用）

## 分发

### Windows 分发

**NSIS 安装程序**：
- 提供完整的安装向导
- 支持自定义安装路径
- 创建桌面和开始菜单快捷方式
- 支持卸载

**便携版**：
- 无需安装，解压即用
- 适合 U 盘携带
- 数据存储在应用目录

### macOS 分发

**DMG 镜像**：
- 标准的 macOS 安装方式
- 拖拽到 Applications 文件夹
- 需要代码签名和公证

**ZIP 压缩包**：
- 简单的压缩包
- 解压后直接运行
- 适合快速分发

### Linux 分发

**AppImage**：
- 单文件可执行
- 无需安装
- 兼容性最好

**DEB 包**：
- Debian/Ubuntu 系统
- 使用 `dpkg -i` 安装
- 集成到系统包管理

**RPM 包**：
- Fedora/CentOS 系统
- 使用 `rpm -i` 安装
- 集成到系统包管理

## 优化建议

### 减小包体积

```json
{
  "files": [
    "!**/*.map",
    "!**/*.md",
    "!**/LICENSE",
    "!**/.git*"
  ],
  "asarUnpack": [
    "backend/**/*"
  ]
}
```

### 性能优化

- 使用 ASAR 打包加快加载速度
- 延迟加载非关键模块
- 优化后端启动时间
- 使用 SQLite 而不是 PostgreSQL
- 预编译 Python 代码

### 安全加固

- 启用 contextIsolation
- 禁用 nodeIntegration
- 使用 preload 脚本
- 验证所有 IPC 消息
- 加密敏感数据

## 故障排查

### 常见问题

**问题：后端服务启动失败**
- 检查 Python 路径是否正确
- 检查依赖是否完整
- 查看后端日志输出

**问题：数据库无法创建**
- 检查应用数据目录权限
- 确保 SQLite 库已包含
- 检查磁盘空间

**问题：打包后体积过大**
- 排除不必要的文件
- 使用 ASAR 打包
- 压缩资源文件

**问题：macOS 无法打开应用**
- 检查代码签名
- 完成公证流程
- 允许来自任何来源的应用

## 持续集成

### GitHub Actions 示例

创建 `.github/workflows/build.yml`：
```yaml
name: Build Electron App

on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [windows-latest, macos-latest, ubuntu-latest]

    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: 18
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: 3.9
      
      - name: Install dependencies
        run: |
          npm install
          cd backend && pip install -r requirements.txt
      
      - name: Build Electron app
        run: npm run electron-build
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Upload artifacts
        uses: actions/upload-artifact@v3
        with:
          name: ${{ matrix.os }}-build
          path: dist-electron/*
```

## 下一步

- 阅读 [开发环境部署](./development-setup.md)
- 了解 [生产环境部署](./production-deployment.md)
- 查看 [数据库部署](./database-deployment.md)
- 本地依赖服务 Docker 部署（Redis / MinIO）：[Docker 部署](./docker-deployment.md)
- 生产部署（Railway + Vercel）：[部署指南](../DEPLOYMENT.md)

## 参考资源

- [Electron 官方文档](https://www.electronjs.org/docs)
- [electron-builder 文档](https://www.electron.build/)
- [Electron 安全指南](https://www.electronjs.org/docs/tutorial/security)
- [代码签名指南](https://www.electron.build/code-signing)
