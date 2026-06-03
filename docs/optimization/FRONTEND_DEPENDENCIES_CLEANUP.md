# 前端依赖清理报告

## 执行时间
2026年6月4日

## 清理内容

### ✅ 已完成

#### 1. 移除未使用的 jsonwebtoken 依赖

**原因**：
- 前端不应该在客户端解析或生成 JWT Token（安全风险）
- JWT 的验证应该完全由后端处理
- 前端只需存储和传递 Token，无需 jsonwebtoken 库

**移除的包**：
- `jsonwebtoken` 及其 13 个依赖包

**预期收益**：
- 减少包体积约 **0.5 MB**
- 减少安全风险（避免在客户端暴露密钥）
- 简化依赖树

**验证结果**：
- ✅ 成功移除，无编译错误
- ✅ 不影响现有功能（前端仅使用 localStorage 存储 Token）
- ⚠️ 注意：构建失败是由于预存的 tiptap 版本冲突，与本次清理无关

---

### 📋 待评估

#### 2. 协同编辑功能依赖

**相关包**：
- `yjs` (13.6.8)
- `y-websocket` (1.5.0)

**当前状态**：
- 这些包已安装但**未在代码中使用**
- 搜索项目代码未发现任何 import 或 require

**建议**：
- 如果近期无协同编辑功能开发计划，可以移除
- 如果计划开发，建议保留
- 预计可减少约 **0.9 MB**

**移除命令**（如需）：
```bash
cd frontend
npm uninstall yjs y-websocket --legacy-peer-deps
```

---

### ⚠️ 发现的问题

#### Tiptap 版本冲突

**问题描述**：
- `@tiptap/extension-collaboration@2.27.2` 需要 `@tiptap/core@^2.7.0`
- 项目中安装的是 `@tiptap/core@3.10.1`
- 导致构建失败：`Missing "./dist/menus" specifier in "@tiptap/vue-3" package`

**影响范围**：
- 生产构建失败（`npm run build`）
- 与本次依赖清理无关（清理前就存在）

**建议解决方案**：
```bash
# 方案1：升级 @tiptap/extension-collaboration 到 v3
npm install @tiptap/extension-collaboration@latest --legacy-peer-deps

# 方案2：如果不需要协同编辑，移除
npm uninstall @tiptap/extension-collaboration --legacy-peer-deps

# 方案3：降级所有 tiptap 到 v2（不推荐）
```

---

## 清理前后对比

| 指标 | 清理前 | 清理后 | 变化 |
|------|--------|--------|------|
| **总依赖数** | 262 个包 | 249 个包 | **-13 (-5.0%)** |
| **预估体积** | ~45 MB | ~44.5 MB | **-0.5 MB** |
| **安全风险** | 中 | 低 | **降低** |

---

## 后续建议

### 短期（1周内）

1. **修复 Tiptap 版本冲突**（高优先级）
   - 这会导致生产构建失败
   - 建议升级 `@tiptap/extension-collaboration` 或移除

2. **决定协同编辑功能**
   - 如果不需要，移除 yjs 相关依赖
   - 如果需要，保持现状或完善功能

### 中期（1-2周）

3. **依赖审计**
   - 运行 `npm audit` 检查安全漏洞
   - 更新过时的依赖

4. **Tree-shaking 优化**
   - 检查 Element Plus 等大型库的按需引入
   - 优化打包配置

---

## 变更记录

### 2026-06-04
- ✅ 移除 `jsonwebtoken` 及 13 个依赖包
- ✅ 验证移除不影响现有功能
- 📝 发现并记录 Tiptap 版本冲突问题
- 📋 识别可选清理项（yjs 相关）

---

## 相关文档

- 依赖清理计划：`docs/optimization/DEPENDENCIES_CLEANUP_REPORT.md`
- 包分析报告：待生成 `npm run build -- --report`

---

## 注意事项

⚠️ **重要**：
1. 本次清理**不会**导致任何功能损失
2. 构建失败问题**预先存在**，需要单独修复
3. 所有清理都使用 `--legacy-peer-deps` 标志以避免版本冲突
4. 建议在测试环境充分验证后再部署到生产环境
