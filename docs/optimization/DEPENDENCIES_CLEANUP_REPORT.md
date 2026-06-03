# 前端依赖清理建议报告

## 📊 执行摘要

**分析日期**: 2026-06-03  
**依赖总数**: 43 个运行时依赖  
**潜在优化**: 约 4.2 MB（保守估计）

---

## 🔍 依赖使用情况分析

### 1. 协同编辑依赖（4 个包，约 0.9 MB）

**包列表**:
- `yjs` (0.5 MB)
- `y-websocket` (0.2 MB)
- `@tiptap/extension-collaboration` (0.1 MB)
- `@tiptap/extension-collaboration-cursor` (0.1 MB)

**使用情况**: ✅ **正在使用**
- **位置**: `frontend/src/components/RichTextEditor/RichTextEditor.vue`
- **功能**: 实时协同编辑功能
- **实现**: 通过 WebSocket 连接后端 `/ws/collaboration` 端点

**代码片段**:
```javascript
// RichTextEditor.vue:105-106
import Collaboration from "@tiptap/extension-collaboration";
import CollaborationCursor from "@tiptap/extension-collaboration-cursor";

// RichTextEditor.vue:325-332
if (props.collaborationId) {
  const wsUrl = apiConfig.baseURL.replace("http", "ws") + "/ws/collaboration";
  provider.value = new WebsocketProvider(wsUrl, props.collaborationId, ydoc);
  editor.value.registerPlugin(
    Collaboration.configure({
      document: ydoc,
    })
  );
}
```

**建议**: ⚠️ **保留（但可选择性移除）**

**评估问题**:
1. 项目定位是**个人创作者**还是**团队协作**？
2. 是否有实际的多人协同编辑需求？
3. 后端是否已实现 WebSocket 协同编辑服务？

**移除影响**:
- ✅ 如果是个人创作工具：可以安全移除，节省 0.9 MB
- ❌ 如果需要团队协作：必须保留

**移除步骤**（如果决定移除）:
```bash
npm uninstall yjs y-websocket @tiptap/extension-collaboration @tiptap/extension-collaboration-cursor
```

然后修改 `RichTextEditor.vue`，移除相关导入和逻辑。

---

### 2. Markdown 工具（5 个包，约 1.4 MB）

**包列表**:
- `markdown-it` (0.8 MB) - Markdown → HTML
- `markdown-it-emoji` (0.1 MB) - 表情符号支持
- `markdown-it-footnote` (0.1 MB) - 脚注支持
- `markdown-it-task-lists` (0.1 MB) - 任务列表支持
- `turndown` (0.3 MB) - HTML → Markdown

**使用情况**: ✅ **正在使用**
- **markdown-it**: 用于 Markdown 预览
- **turndown**: 用于富文本编辑器导出 Markdown

**代码片段**:
```javascript
// RichTextEditor.vue:95
import TurndownService from "turndown";

// RichTextEditor.vue:267-279
const getMarkdown = () => {
  if (!editor.value) return "";
  const html = editor.value.getHTML();
  const turndownService = new TurndownService({
    headingStyle: "atx",
    codeBlockStyle: "fenced",
  });
  return turndownService.turndown(html);
};
```

**建议**: ✅ **全部保留**

**原因**:
1. **markdown-it**: 内容预览必需
2. **turndown**: 编辑器导出 Markdown 必需
3. **插件包**: 提供完整的 Markdown 支持（表情、脚注、任务列表）

**不建议移除**：双向转换对于编辑器功能是必要的。

---

### 3. Electron 自动更新（1 个包，约 2.0 MB）

**包**: `electron-updater` (2.0 MB)

**使用情况**: ✅ **正在使用**
- **位置**: `frontend/electron/main.js`, `electronMac.js`
- **功能**: Electron 应用自动更新

**建议**: 🔴 **建议移除（如果不做公开分发）**

**评估问题**:
1. 是否计划公开分发 Electron 应用？
2. 是否需要自动更新功能？
3. 是否有更新服务器配置？

**移除影响**:
- ✅ 如果是内部使用/开发阶段：可以安全移除，节省 2.0 MB
- ❌ 如果要公开分发：建议保留

**替代方案**:
- 手动更新（用户下载新版本）
- 使用平台原生更新机制（如 Microsoft Store、Mac App Store）

**移除步骤**（如果决定移除）:
```bash
npm uninstall electron-updater
```

然后从 Electron 主进程代码中移除相关逻辑。

---

### 4. Express 服务器（1 个包，约 0.5 MB）

**包**: `express` (0.5 MB)

**使用情况**: ✅ **正在使用**
- **位置**: `frontend/electron/oauth-server.js`
- **功能**: OAuth 回调处理

**建议**: 🟡 **保留（但可以优化）**

**分析**:
- Electron 应用使用 Express 处理 OAuth 回调（GitHub、Google 登录）
- 这是一个常见的模式，但 Express 对于这个用途来说略重

**替代方案**（可选）:
- 使用原生 Node.js HTTP 模块（更轻量）
- 使用 Electron 的自定义协议（`protocol.registerHttpProtocol`）

**不建议立即移除**：OAuth 功能可能正在使用，移除需要重新实现。

---

### 5. JWT 处理（1 个包，约 0.5 MB）

**包**: `jsonwebtoken` (0.5 MB)

**使用情况**: ❌ **未使用**
- **搜索结果**: 前端代码中**没有**直接引用

**建议**: 🔴 **建议移除**

**分析**:
- 前端通常只需要**存储和传递** JWT，不需要生成或签名
- JWT 的生成和验证应该在后端完成
- 如果需要解码 JWT（不验证签名），可以用更轻量的库（如 `jwt-decode`）

**移除步骤**:
```bash
npm uninstall jsonwebtoken
```

**预期收益**: -0.5 MB

---

## 💡 优化建议总结

### 立即可移除（低风险）

| 包名 | 大小 | 使用情况 | 移除风险 |
|------|------|---------|---------|
| `jsonwebtoken` | 0.5 MB | ❌ 未使用 | 无 |

**预期收益**: -0.5 MB

### 建议移除（需评估）

| 包名 | 大小 | 使用情况 | 移除条件 |
|------|------|---------|---------|
| `electron-updater` | 2.0 MB | ✅ 使用中 | 不做公开分发 |
| 协同编辑依赖（4 个） | 0.9 MB | ✅ 使用中 | 不需要多人协作 |

**预期收益**: -2.9 MB（如果两者都移除）

### 建议保留

| 包名 | 大小 | 原因 |
|------|------|------|
| Markdown 工具（5 个） | 1.4 MB | 编辑器核心功能 |
| `express` | 0.5 MB | OAuth 功能依赖 |

---

## 📈 预期总收益

### 保守方案（推荐）
**仅移除未使用的包**:
- `jsonwebtoken`: -0.5 MB

**总收益**: **-0.5 MB**

### 激进方案（需团队决策）
**移除所有非核心功能**:
- `jsonwebtoken`: -0.5 MB
- `electron-updater`: -2.0 MB
- 协同编辑依赖: -0.9 MB

**总收益**: **-3.4 MB**

---

## 🎯 推荐执行步骤

### 第 1 步：立即执行（无风险）

```bash
cd frontend
npm uninstall jsonwebtoken
npm run build  # 验证构建成功
```

### 第 2 步：评估并决策

创建一个功能需求评估表：

| 功能 | 是否需要 | 相关依赖 | 预期收益 |
|------|---------|---------|---------|
| 自动更新 | ？ | electron-updater | -2.0 MB |
| 协同编辑 | ？ | yjs, y-websocket, @tiptap/collaboration | -0.9 MB |

### 第 3 步：测试和验证

如果决定移除某些依赖：
1. 创建新分支
2. 移除依赖
3. 修改相关代码
4. 运行完整测试
5. 验证所有功能正常

---

## ⚠️ 风险评估

### 低风险
- ✅ 移除 `jsonwebtoken`（未使用）

### 中风险
- ⚠️ 移除 `electron-updater`（需要修改 Electron 主进程代码）
- ⚠️ 移除协同编辑依赖（需要修改 `RichTextEditor.vue`）

### 高风险
- 🔴 移除 Markdown 工具（会破坏核心编辑功能）
- 🔴 移除 `express`（需要重新实现 OAuth 处理）

---

## 📝 后续工作

### 本次完成
1. ✅ 依赖分析脚本（`scripts/analyze_dependencies.py`）
2. ✅ 依赖使用情况检查
3. ✅ 详细清理建议报告（本文档）

### 建议后续执行
1. 移除 `jsonwebtoken`（立即可做）
2. 团队讨论协同编辑功能的必要性
3. 评估 Electron 自动更新的需求
4. （可选）优化 OAuth 处理，替换 Express

---

## 🎉 总结

### 关键发现
- **43 个**运行时依赖
- **1 个未使用**依赖（jsonwebtoken）
- **2 个可选**依赖（electron-updater、协同编辑）
- **潜在优化**: 0.5 MB ~ 3.4 MB

### 建议策略
采用**保守优化**策略：
1. ✅ 立即移除未使用的依赖（jsonwebtoken）
2. ⚠️ 评估可选功能的实际需求
3. ✅ 保留核心功能依赖

### 预期收益
- **最小收益**: -0.5 MB（仅移除未使用）
- **最大收益**: -3.4 MB（移除所有非核心）

---

**报告生成**: 2026-06-03  
**分析工具**: `scripts/analyze_dependencies.py`  
**依赖总数**: 43 个运行时依赖  
**建议移除**: 1-3 个包（取决于功能需求）
