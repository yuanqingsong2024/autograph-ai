const {
  app,
  BrowserWindow,
  Menu,
  ipcMain,
  dialog,
  shell,
  nativeTheme,
} = require("electron");
const path = require("path");
const isDev =
  process.env.NODE_ENV === "development" || process.argv.includes("--dev");
const { autoUpdater } = require("electron-updater");
const windowStateKeeper = require("electron-window-state");
const OAuthServer = require("./oauth-server");

// 保持对window对象的全局引用，避免JavaScript垃圾回收时窗口被自动关闭
let mainWindow;
let splashWindow;
let oauthServer = null;

// 应用配置
const APP_CONFIG = {
  name: "Autograph.ai",
  version: app.getVersion(),
  minWidth: 1000,
  minHeight: 650,
  defaultWidth: 1100,
  defaultHeight: 700,
};

// 创建启动画面
function createSplashWindow() {
  splashWindow = new BrowserWindow({
    width: 400,
    height: 300,
    frame: false,
    alwaysOnTop: true,
    transparent: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
    },
  });

  const splashHtml = `
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        body {
          margin: 0;
          padding: 0;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          height: 100vh;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
          color: white;
          border-radius: 12px;
        }
        .logo {
          width: 80px;
          height: 80px;
          margin-bottom: 20px;
          animation: pulse 2s infinite;
        }
        .title {
          font-size: 24px;
          font-weight: 600;
          margin-bottom: 8px;
        }
        .subtitle {
          font-size: 14px;
          opacity: 0.8;
          margin-bottom: 30px;
        }
        .loading {
          width: 30px;
          height: 30px;
          border: 3px solid rgba(255,255,255,0.3);
          border-top: 3px solid white;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }
        @keyframes pulse {
          0%, 100% { transform: scale(1); }
          50% { transform: scale(1.1); }
        }
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      </style>
    </head>
    <body>
      <svg class="logo" viewBox="0 0 100 100" fill="none">
        <circle cx="50" cy="50" r="45" stroke="rgba(255,255,255,0.2)" stroke-width="4"/>
        <path d="M50 10 L70 30 L50 50 L30 30 Z" fill="white"/>
        <path d="M50 50 L70 70 L50 90 L30 70 Z" fill="rgba(255,255,255,0.8)"/>
        <circle cx="50" cy="50" r="8" fill="white"/>
      </svg>
      <div class="title">Autograph.ai</div>
      <div class="subtitle">智能内容创作与发布平台</div>
      <div class="loading"></div>
    </body>
    </html>
  `;

  splashWindow.loadURL(
    `data:text/html;charset=utf-8,${encodeURIComponent(splashHtml)}`,
  );

  // 3秒后关闭启动画面
  setTimeout(() => {
    if (splashWindow) {
      splashWindow.close();
      splashWindow = null;
    }
  }, 3000);
}

// 创建主窗口
function createMainWindow() {
  console.log("Creating main window...");

  // 恢复窗口状态
  const mainWindowState = windowStateKeeper({
    defaultWidth: APP_CONFIG.defaultWidth,
    defaultHeight: APP_CONFIG.defaultHeight,
  });

  // 始终默认窗口化，不恢复最大化状态
  mainWindowState.isMaximized = false;

  // 创建浏览器窗口
  mainWindow = new BrowserWindow({
    width: APP_CONFIG.defaultWidth, // 强制使用默认宽度，不使用记忆的内容
    height: APP_CONFIG.defaultHeight, // 强制使用默认高度，不使用记忆的内容
    minWidth: APP_CONFIG.minWidth,
    minHeight: APP_CONFIG.minHeight,
    show: false, // 初始不显示，等加载完成后再显示
    autoHideMenuBar: true,
    icon: path.join(__dirname, "../public/icon.png"),
    titleBarStyle: process.platform === "darwin" ? "hiddenInset" : "hidden",
    frame: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, "preload.js"),
      webSecurity: !isDev,
      allowRunningInsecureContent: isDev,
    },
  });

  // 禁用 windowStateKeeper 管理窗口，防止它在加载后强制最大化
  // mainWindowState.manage(mainWindow);

  // 加载应用
  if (isDev) {
    const devServerUrl = process.env.VITE_DEV_SERVER_URL || "http://localhost:6655";
    console.log(`Loading development URL: ${devServerUrl}`);
    mainWindow.loadURL(devServerUrl);
    // mainWindow.webContents.openDevTools() // 开启开发者工具调试窗口
  } else {
    console.log("Loading production file");
    // 修复生产环境路径
    const indexPath = path.join(__dirname, "..", "dist", "index.html");
    console.log("Index path:", indexPath);
    mainWindow.loadFile(indexPath).catch((err) => {
      console.error("Failed to load index.html:", err);
      // 尝试备用路径
      const altPath = path.join(
        process.resourcesPath,
        "app",
        "dist",
        "index.html",
      );
      console.log("Trying alternative path:", altPath);
      mainWindow.loadFile(altPath).catch((err2) => {
        console.error("Failed to load from alternative path:", err2);
      });
    });
  }

  // 窗口准备好后显示
  mainWindow.once("ready-to-show", () => {
    console.log("Main window ready to show");
    mainWindow.show();

    // 强制取消最大化
    if (mainWindow.isMaximized()) {
      mainWindow.unmaximize();
    }

    // 强制设置大小
    mainWindow.setSize(APP_CONFIG.defaultWidth, APP_CONFIG.defaultHeight);
    mainWindow.center();

    // 聚焦窗口
    if (isDev) {
      mainWindow.focus();
    }
  });

  // 当窗口被关闭时触发
  mainWindow.on("closed", () => {
    mainWindow = null;
  });

  // 处理窗口关闭事件
  mainWindow.on("close", (event) => {
    if (process.platform === "darwin") {
      // macOS上隐藏窗口而不是退出应用
      event.preventDefault();
      mainWindow.hide();
    }
  });

  // 处理外部链接
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });

  // 阻止导航到外部URL
  mainWindow.webContents.on("will-navigate", (event, navigationUrl) => {
    const parsedUrl = new URL(navigationUrl);

    if (
      parsedUrl.origin !== "http://localhost:6655" &&
      parsedUrl.origin !== "file://"
    ) {
      event.preventDefault();
      shell.openExternal(navigationUrl);
    }
  });

  // 监听窗口状态变化
  mainWindow.on("maximize", () => {
    mainWindow.webContents.send("window-state-changed", true);
  });

  mainWindow.on("unmaximize", () => {
    mainWindow.webContents.send("window-state-changed", false);
  });

  return mainWindow;
}

// 创建应用菜单
function createMenu() {
  const template = [
    {
      label: "文件",
      submenu: [
        {
          label: "新建项目",
          accelerator: "CmdOrCtrl+N",
          click: () => {
            mainWindow.webContents.send("menu-new-project");
          },
        },
        {
          label: "打开项目",
          accelerator: "CmdOrCtrl+O",
          click: async () => {
            const result = await dialog.showOpenDialog(mainWindow, {
              properties: ["openDirectory"],
              title: "选择项目文件夹",
            });

            if (!result.canceled && result.filePaths.length > 0) {
              mainWindow.webContents.send(
                "menu-open-project",
                result.filePaths[0],
              );
            }
          },
        },
        { type: "separator" },
        {
          label: "导入数据",
          accelerator: "CmdOrCtrl+I",
          click: async () => {
            const result = await dialog.showOpenDialog(mainWindow, {
              properties: ["openFile", "multiSelections"],
              filters: [
                { name: "数据文件", extensions: ["json", "csv", "xlsx"] },
                { name: "所有文件", extensions: ["*"] },
              ],
              title: "选择要导入的数据文件",
            });

            if (!result.canceled && result.filePaths.length > 0) {
              mainWindow.webContents.send("menu-import-data", result.filePaths);
            }
          },
        },
        {
          label: "导出数据",
          accelerator: "CmdOrCtrl+E",
          click: async () => {
            const result = await dialog.showSaveDialog(mainWindow, {
              filters: [
                { name: "JSON文件", extensions: ["json"] },
                { name: "CSV文件", extensions: ["csv"] },
                { name: "Excel文件", extensions: ["xlsx"] },
              ],
              title: "导出数据",
            });

            if (!result.canceled) {
              mainWindow.webContents.send("menu-export-data", result.filePath);
            }
          },
        },
        { type: "separator" },
        {
          label: "退出",
          accelerator: process.platform === "darwin" ? "Cmd+Q" : "Ctrl+Q",
          click: () => {
            app.quit();
          },
        },
      ],
    },
    {
      label: "编辑",
      submenu: [
        { label: "撤销", accelerator: "CmdOrCtrl+Z", role: "undo" },
        { label: "重做", accelerator: "Shift+CmdOrCtrl+Z", role: "redo" },
        { type: "separator" },
        { label: "剪切", accelerator: "CmdOrCtrl+X", role: "cut" },
        { label: "复制", accelerator: "CmdOrCtrl+C", role: "copy" },
        { label: "粘贴", accelerator: "CmdOrCtrl+V", role: "paste" },
        { label: "全选", accelerator: "CmdOrCtrl+A", role: "selectall" },
      ],
    },
    {
      label: "视图",
      submenu: [
        { label: "重新加载", accelerator: "CmdOrCtrl+R", role: "reload" },
        {
          label: "强制重新加载",
          accelerator: "CmdOrCtrl+Shift+R",
          role: "forceReload",
        },
        { label: "切换开发者工具", accelerator: "F12", role: "toggleDevTools" },
        { type: "separator" },
        { label: "实际大小", accelerator: "CmdOrCtrl+0", role: "resetZoom" },
        { label: "放大", accelerator: "CmdOrCtrl+Plus", role: "zoomIn" },
        { label: "缩小", accelerator: "CmdOrCtrl+-", role: "zoomOut" },
        { type: "separator" },
        { label: "切换全屏", accelerator: "F11", role: "togglefullscreen" },
      ],
    },
    {
      label: "工具",
      submenu: [
        {
          label: "数据采集",
          accelerator: "CmdOrCtrl+1",
          click: () => {
            mainWindow.webContents.send("menu-navigate", "/data-collection");
          },
        },
        {
          label: "AI生成",
          accelerator: "CmdOrCtrl+2",
          click: () => {
            mainWindow.webContents.send("menu-navigate", "/ai-generation");
          },
        },
        {
          label: "内容发布",
          accelerator: "CmdOrCtrl+3",
          click: () => {
            mainWindow.webContents.send("menu-navigate", "/publishing");
          },
        },
        { type: "separator" },
        {
          label: "系统设置",
          accelerator: "CmdOrCtrl+,",
          click: () => {
            mainWindow.webContents.send("menu-navigate", "/settings");
          },
        },
      ],
    },
    {
      label: "窗口",
      submenu: [
        { label: "最小化", accelerator: "CmdOrCtrl+M", role: "minimize" },
        { label: "关闭", accelerator: "CmdOrCtrl+W", role: "close" },
      ],
    },
    {
      label: "帮助",
      submenu: [
        {
          label: "关于 " + APP_CONFIG.name,
          click: () => {
            dialog.showMessageBox(mainWindow, {
              type: "info",
              title: "关于",
              message: APP_CONFIG.name,
              detail: `版本: ${APP_CONFIG.version}\n\n智能内容创作与发布平台\n\n© 2024 Autograph.ai Team`,
            });
          },
        },
        {
          label: "检查更新",
          click: () => {
            autoUpdater.checkForUpdatesAndNotify();
          },
        },
        { type: "separator" },
        {
          label: "用户手册",
          click: () => {
            mainWindow.webContents.send("menu-navigate", "/help");
          },
        },
        {
          label: "反馈问题",
          click: () => {
            shell.openExternal(
              "https://github.com/autograph-ai/autograph/issues",
            );
          },
        },
        {
          label: "官方网站",
          click: () => {
            shell.openExternal("https://autograph.ai");
          },
        },
      ],
    },
  ];

  // macOS特殊处理
  if (process.platform === "darwin") {
    template.unshift({
      label: APP_CONFIG.name,
      submenu: [
        { label: "关于 " + APP_CONFIG.name, role: "about" },
        { type: "separator" },
        { label: "服务", role: "services", submenu: [] },
        { type: "separator" },
        {
          label: "隐藏 " + APP_CONFIG.name,
          accelerator: "Command+H",
          role: "hide",
        },
        {
          label: "隐藏其他",
          accelerator: "Command+Shift+H",
          role: "hideothers",
        },
        { label: "显示全部", role: "unhide" },
        { type: "separator" },
        { label: "退出", accelerator: "Command+Q", click: () => app.quit() },
      ],
    });

    // 窗口菜单
    template[5].submenu = [
      { label: "关闭", accelerator: "CmdOrCtrl+W", role: "close" },
      { label: "最小化", accelerator: "CmdOrCtrl+M", role: "minimize" },
      { label: "缩放", role: "zoom" },
      { type: "separator" },
      { label: "前置所有窗口", role: "front" },
    ];
  }

  const menu = Menu.buildFromTemplate(template);
  Menu.setApplicationMenu(menu);
}

// 证书验证错误处理（修复 "unknown certificate verification error"）
// 开发环境下信任本地自签名证书，生产环境保持严格验证
app.on(
  "certificate-error",
  (event, webContents, url, error, certificate, callback) => {
    const isLocalhost =
      url.startsWith("https://localhost") ||
      url.startsWith("https://127.0.0.1");
    if (isDev || isLocalhost) {
      // 开发环境或本地地址：信任证书，防止白屏/请求失败
      event.preventDefault();
      callback(true);
      console.warn(`[Certificate] 信任本地证书: ${url}`);
    } else {
      // 生产环境：保持严格验证
      callback(false);
      console.error(`[Certificate] 证书验证失败: ${url} - ${error}`);
    }
  },
);

// 应用事件处理
app.whenReady().then(() => {
  console.log("Electron app is ready, isDev:", isDev);

  // 直接创建主窗口，不使用启动画面
  createMainWindow();
  // 隐藏菜单栏
  // createMenu()

  // macOS特殊处理
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createMainWindow();
    } else if (mainWindow) {
      mainWindow.show();
    }
  });

  // 设置应用用户模型ID (Windows)
  if (process.platform === "win32") {
    app.setAppUserModelId(APP_CONFIG.name);
  }
});

// 当所有窗口都被关闭时退出应用
app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});

// 阻止多个实例
const gotTheLock = app.requestSingleInstanceLock();

if (!gotTheLock) {
  app.quit();
} else {
  app.on("second-instance", () => {
    // 当运行第二个实例时，将焦点放在主窗口上
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
}

// 安全设置
app.on("web-contents-created", (event, contents) => {
  contents.on("new-window", (event, navigationUrl) => {
    event.preventDefault();
    shell.openExternal(navigationUrl);
  });
});

// IPC事件处理
ipcMain.handle("app-version", () => {
  try {
    return app.getVersion();
  } catch (error) {
    console.error("获取应用版本失败:", error);
    return "未知版本";
  }
});

ipcMain.handle("app-name", () => {
  try {
    return APP_CONFIG.name;
  } catch (error) {
    console.error("获取应用名称失败:", error);
    return "Autograph.ai";
  }
});

ipcMain.handle("platform", () => {
  try {
    return process.platform;
  } catch (error) {
    console.error("获取平台信息失败:", error);
    return "unknown";
  }
});

// OAuth相关处理器
ipcMain.handle("start-oauth-server", async () => {
  try {
    if (!oauthServer) {
      oauthServer = new OAuthServer();

      // 监听OAuth成功事件
      oauthServer.on("oauth-success", (data) => {
        console.log("OAuth success:", data);
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.webContents.send("oauth-success", data);
        }
      });

      // 监听OAuth错误事件
      oauthServer.on("oauth-error", (data) => {
        console.error("OAuth error:", data);
        if (mainWindow && !mainWindow.isDestroyed()) {
          mainWindow.webContents.send("oauth-error", data);
        }
      });
    }

    const port = await oauthServer.start();
    return { success: true, port };
  } catch (error) {
    console.error("Failed to start OAuth server:", error);
    return { success: false, error: error.message };
  }
});

ipcMain.handle("stop-oauth-server", () => {
  if (oauthServer) {
    oauthServer.stop();
    oauthServer = null;
  }
  return { success: true };
});

ipcMain.handle("get-oauth-callback-url", (event, provider) => {
  if (!oauthServer) {
    return { success: false, error: "OAuth server not started" };
  }

  try {
    const callbackUrl = oauthServer.getCallbackUrl(provider);
    return { success: true, callbackUrl };
  } catch (error) {
    return { success: false, error: error.message };
  }
});

ipcMain.handle("show-message-box", async (event, options) => {
  try {
    const result = await dialog.showMessageBox(mainWindow, options || {});
    return result;
  } catch (error) {
    console.error("显示消息框失败:", error);
    return { canceled: true, response: 0 };
  }
});

ipcMain.handle("show-open-dialog", async (event, options) => {
  try {
    const result = await dialog.showOpenDialog(mainWindow, options || {});
    return result;
  } catch (error) {
    console.error("打开文件对话框失败:", error);
    return { canceled: true, filePaths: [] };
  }
});

ipcMain.handle("show-save-dialog", async (event, options) => {
  try {
    const result = await dialog.showSaveDialog(mainWindow, options || {});
    return result;
  } catch (error) {
    console.error("保存文件对话框失败:", error);
    return { canceled: true, filePath: "" };
  }
});

ipcMain.handle("open-external", async (event, url) => {
  await shell.openExternal(url);
});

// 处理内部导航请求
ipcMain.on("navigate", (event, route) => {
  if (mainWindow) {
    // 加载指定路由
    mainWindow.loadURL(
      isDev
        ? `${process.env.VITE_DEV_SERVER_URL || "http://localhost:6655"}${route}`
        : `file://${path.join(__dirname, "../dist/index.html")}${route}`,
    );
  }
});

ipcMain.handle("toggle-theme", () => {
  nativeTheme.themeSource = nativeTheme.shouldUseDarkColors ? "light" : "dark";
  return nativeTheme.shouldUseDarkColors;
});

ipcMain.handle("get-theme", () => {
  return nativeTheme.shouldUseDarkColors;
});

// 窗口控制IPC处理程序
ipcMain.handle("minimize-window", () => {
  if (mainWindow) {
    mainWindow.minimize();
  }
});

ipcMain.handle("maximize-window", () => {
  if (mainWindow) {
    mainWindow.maximize();
  }
});

ipcMain.handle("unmaximize-window", () => {
  if (mainWindow) {
    mainWindow.unmaximize();
  }
});

ipcMain.handle("close-window", () => {
  if (mainWindow) {
    mainWindow.close();
  }
});

ipcMain.handle("toggle-maximize", () => {
  if (mainWindow) {
    if (mainWindow.isMaximized()) {
      mainWindow.unmaximize();
    } else {
      mainWindow.maximize();
    }
    const isMaximized = mainWindow.isMaximized();

    // 发送窗口状态变化事件
    mainWindow.webContents.send("window-state-changed", isMaximized);

    return isMaximized;
  }
  return false;
});

ipcMain.handle("is-maximized", () => {
  return mainWindow ? mainWindow.isMaximized() : false;
});

// 自动更新处理
if (!isDev) {
  autoUpdater.checkForUpdatesAndNotify();

  autoUpdater.on("update-available", () => {
    dialog.showMessageBox(mainWindow, {
      type: "info",
      title: "更新可用",
      message: "发现新版本，正在后台下载...",
      buttons: ["确定"],
    });
  });

  autoUpdater.on("update-downloaded", () => {
    dialog
      .showMessageBox(mainWindow, {
        type: "info",
        title: "更新就绪",
        message: "更新已下载完成，重启应用以应用更新。",
        buttons: ["立即重启", "稍后"],
      })
      .then((result) => {
        if (result.response === 0) {
          autoUpdater.quitAndInstall();
        }
      });
  });
}

// 文件操作
ipcMain.handle("read-file", async (event, filePath, options) => {
  if (!filePath || typeof filePath !== "string") {
    console.error("无效的文件路径:", filePath);
    return "";
  }

  try {
    const fs = require("fs").promises;
    const content = await fs.readFile(
      filePath,
      options || { encoding: "utf8" },
    );
    return content;
  } catch (error) {
    console.error(`读取文件失败: ${error.message}`);
    return "";
  }
});

ipcMain.handle("write-file", async (event, filePath, data, options) => {
  if (!filePath || typeof filePath !== "string") {
    console.error("无效的文件路径:", filePath);
    return false;
  }

  try {
    const fs = require("fs").promises;
    await fs.writeFile(filePath, data || "", options);
    return true;
  } catch (error) {
    console.error(`写入文件失败: ${error.message}`);
    return false;
  }
});

// 系统信息
ipcMain.handle("get-system-info", () => {
  try {
    const os = require("os");
    // 安全获取CPU信息
    let cpuInfo = [];
    try {
      cpuInfo = os.cpus() || [];
    } catch (cpuErr) {
      console.error("获取CPU信息失败:", cpuErr);
      cpuInfo = [];
    }

    // 安全获取用户信息
    let userInfo = {};
    try {
      const osUserInfo = os.userInfo();
      userInfo = {
        username: String(osUserInfo.username || "unknown"),
        uid: Number(osUserInfo.uid || 0),
        gid: Number(osUserInfo.gid || 0),
        shell: String(osUserInfo.shell || ""),
        homedir: String(osUserInfo.homedir || ""),
      };
    } catch (userErr) {
      console.error("获取用户信息失败:", userErr);
      userInfo = {
        username: "unknown",
        uid: 0,
        gid: 0,
        shell: "",
        homedir: "",
      };
    }

    return {
      platform: String(process.platform || "unknown"),
      arch: String(process.arch || "unknown"),
      nodeVersion: String(process.version || "unknown"),
      electronVersion: String(
        (process.versions && process.versions.electron) || "unknown",
      ),
      chromeVersion: String(
        (process.versions && process.versions.chrome) || "unknown",
      ),
      totalMemory: Number(os.totalmem() || 0),
      freeMemory: Number(os.freemem() || 0),
      cpus: Number(cpuInfo.length || 0),
      cpuModel: String(cpuInfo.length > 0 ? cpuInfo[0].model : "unknown"),
      hostname: String(os.hostname() || "unknown"),
      userInfo: userInfo,
    };
  } catch (error) {
    console.error("获取系统信息失败:", error);
    return {
      platform: String(process.platform || "unknown"),
      arch: String(process.arch || "unknown"),
      nodeVersion: String(process.version || "unknown"),
      electronVersion: "unknown",
      chromeVersion: "unknown",
      totalMemory: 0,
      freeMemory: 0,
      cpus: 0,
      cpuModel: "unknown",
      hostname: "unknown",
      userInfo: {
        username: "unknown",
        uid: 0,
        gid: 0,
        shell: "",
        homedir: "",
      },
    };
  }
});

// 路径操作
ipcMain.handle("app-path", () => {
  try {
    const path = app.getAppPath();
    return path ? String(path) : "";
  } catch (error) {
    console.error("获取应用路径失败:", error);
    return "";
  }
});

ipcMain.handle("get-path", (event, name) => {
  try {
    // 验证参数
    if (!name || typeof name !== "string") {
      console.error("无效的路径名称:", name);
      return "";
    }

    // 验证路径名称是否有效
    const validPathNames = [
      "home",
      "appData",
      "userData",
      "cache",
      "temp",
      "exe",
      "module",
      "desktop",
      "documents",
      "downloads",
      "music",
      "pictures",
      "videos",
      "logs",
      "pepperFlashSystemPlugin",
    ];

    if (!validPathNames.includes(name)) {
      console.error("未知的路径名称:", name);
      return "";
    }

    const path = app.getPath(name);
    return path ? String(path) : "";
  } catch (error) {
    console.error("获取路径失败:", error);
    return "";
  }
});

// 错误处理
process.on("uncaughtException", (error) => {
  console.error("Uncaught Exception:", error);
  dialog.showErrorBox("应用错误", error.message);
});

// 增强错误处理和日志输出
process.on("unhandledRejection", (reason, promise) => {
  console.error("=== Unhandled Promise Rejection ===");
  console.error("Promise:", promise);
  console.error("Reason:", reason);
  console.error("Stack:", reason?.stack || "No stack trace");
  console.error("=====================================");
});

process.on("uncaughtException", (error) => {
  console.error("=== Uncaught Exception ===");
  console.error("Error:", error);
  console.error("Stack:", error.stack);
  console.error("==========================");
});

// 导出主窗口引用（用于测试）
module.exports = { mainWindow };
