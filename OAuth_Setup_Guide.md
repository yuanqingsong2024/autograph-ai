# OAuth登录配置指南

本指南将帮助您配置GitHub和Google OAuth登录功能。

## 1. GitHub OAuth应用配置

### 步骤1：创建GitHub OAuth应用

1. 登录到您的GitHub账户
2. 访问 [GitHub Developer Settings](https://github.com/settings/developers)
3. 点击 "New OAuth App"
4. 填写应用信息：
   - **Application name**: `Autograph.ai`
   - **Homepage URL**: `http://localhost:5173`
   - **Application description**: `智能内容创作与发布平台`
   - **Authorization callback URL**: `http://localhost:8000/api/auth/callback/github`

### 步骤2：获取GitHub客户端凭据

1. 创建应用后，您将看到 **Client ID**
2. 点击 "Generate a new client secret" 生成 **Client Secret**
3. 保存这两个值，稍后需要配置到环境变量中

## 2. Google OAuth应用配置

### 步骤1：创建Google Cloud项目

1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建新项目或选择现有项目
3. 项目名称建议：`Autograph AI`

### 步骤2：配置OAuth同意屏幕

1. 在Google Cloud Console中，导航到 "APIs & Services" > "OAuth consent screen"
2. 选择 "External" 用户类型（如果是个人开发者）
3. 填写必要信息：
   - 应用名称：`Autograph.ai`
   - 用户支持邮箱：您的邮箱地址
   - 开发者联系信息：您的邮箱地址
4. 在 "Authorized domains" 中添加：`localhost`（用于本地开发）
5. 保存并继续

### 步骤3：创建OAuth 2.0凭据

1. 导航到 "APIs & Services" > "Credentials"
2. 点击 "Create Credentials" > "OAuth 2.0 Client IDs"
3. 选择应用类型和填写信息：
   - **Application type**: Web application
   - **Name**: `Autograph.ai Web Client`
   - **Authorized JavaScript origins**: `http://localhost:5173`
   - **Authorized redirect URIs**: `http://localhost:8000/api/auth/callback/google`

### 步骤4：获取Google客户端凭据

1. 创建完成后，您将获得 **Client ID** 和 **Client Secret**
2. 保存这两个值

## 3. 环境变量配置

### 后端配置

在 `backend` 目录下创建 `.env` 文件（如果不存在），添加以下配置：

```env
# JWT配置
JWT_SECRET_KEY=your-super-secret-jwt-key-here-please-change-this

# GitHub OAuth配置
GITHUB_CLIENT_ID=your-github-client-id
GITHUB_CLIENT_SECRET=your-github-client-secret

# Google OAuth配置
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret

# 重定向URI配置
REDIRECT_URI=http://localhost:8000/api/auth/callback

# 数据库配置
DATABASE_URL=sqlite:///./autograph.db
```

### 配置说明

- 将 `your-github-client-id` 替换为您的GitHub Client ID
- 将 `your-github-client-secret` 替换为您的GitHub Client Secret
- 将 `your-google-client-id` 替换为您的Google Client ID
- 将 `your-google-client-secret` 替换为您的Google Client Secret
- 将 `your-super-secret-jwt-key-here-please-change-this` 替换为一个强密码（用于JWT签名）

## 4. 测试配置

### 启动应用

1. 启动后端服务：
   ```bash
   cd backend
   python main.py
   ```

2. 启动前端应用：
   ```bash
   cd frontend
   npm run electron-dev
   ```

### 测试OAuth登录

1. 打开应用，进入登录页面
2. 点击 "使用 GitHub 登录" 按钮
3. 应该会打开GitHub授权页面
4. 授权后应该会自动跳转回应用并完成登录
5. 同样测试Google登录功能

## 5. 生产环境配置

在生产环境中，您需要：

1. 更新OAuth应用的回调URL为您的生产域名
2. 使用HTTPS协议
3. 更新环境变量中的URL配置
4. 确保JWT密钥足够安全且唯一

### 生产环境URL示例

```env
# 生产环境配置示例
REDIRECT_URI=https://yourdomain.com/api/auth/callback
```

对应的OAuth应用回调URL也需要更新为：
- GitHub: `https://yourdomain.com/api/auth/callback/github`
- Google: `https://yourdomain.com/api/auth/callback/google`

## 6. 故障排除

### 常见问题

1. **"redirect_uri_mismatch" 错误**
   - 检查OAuth应用配置中的回调URL是否与代码中的一致
   - 确保URL格式正确（包括协议、端口等）

2. **"invalid_client" 错误**
   - 检查Client ID和Client Secret是否正确
   - 确保环境变量已正确加载

3. **CORS错误**
   - 检查后端CORS配置是否包含前端域名
   - 确保前后端端口配置正确

4. **JWT验证失败**
   - 检查JWT_SECRET_KEY是否配置
   - 确保前后端使用相同的密钥

### 调试技巧

1. 检查浏览器开发者工具的网络面板
2. 查看后端控制台日志
3. 验证环境变量是否正确加载：
   ```python
   import os
   print("GitHub Client ID:", os.getenv("GITHUB_CLIENT_ID"))
   ```

## 7. 安全注意事项

1. **永远不要将Client Secret提交到版本控制系统**
2. **使用强密码作为JWT密钥**
3. **在生产环境中使用HTTPS**
4. **定期轮换OAuth密钥**
5. **限制OAuth应用的权限范围**

---

配置完成后，您的应用就支持GitHub和Google OAuth登录了！如果遇到问题，请参考故障排除部分或查看应用日志。