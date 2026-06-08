# JWT 安全配置指南

## 概述

JWT（JSON Web Token）是 Autograph.ai 用户认证的核心机制。正确配置 JWT 密钥对系统安全至关重要。

---

## 🔒 安全等级

### 开发环境（Development）
- ⚠️ 可以使用默认密钥（仅用于测试）
- 系统会发出警告提示
- **不影响功能**

### 生产环境（Production）
- 🚨 **禁止使用默认密钥**
- 必须设置强随机密钥
- 使用默认密钥会导致启动失败

---

## 🛠️ 配置步骤

### 1. 生成强密钥

**推荐方法（Python）**：
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**输出示例**：
```
Xq7pK9mN2vB8cZ1wY3tA6sR5jH4gF7dL0eU9iO8pQ2
```

**备选方法（OpenSSL）**：
```bash
openssl rand -base64 32
```

**备选方法（在线生成器）**：
- https://generate-secret.now.sh/32

### 2. 设置环境变量

**Linux/Mac**：
```bash
export JWT_SECRET_KEY='你生成的强密钥'
```

**Windows PowerShell**：
```powershell
$env:JWT_SECRET_KEY='你生成的强密钥'
```

**Windows CMD**：
```cmd
set JWT_SECRET_KEY=你生成的强密钥
```

### 3. 配置文件方式

编辑 `backend/.env` 文件：
```ini
JWT_SECRET_KEY=你生成的强密钥
```

---

## ✅ 密钥强度要求

| 要求 | 说明 |
|------|------|
| **最小长度** | 32 字符（推荐） |
| **字符集** | 大小写字母 + 数字 + 特殊字符 |
| **随机性** | 使用密码学安全的随机生成器 |
| **唯一性** | 每个环境使用不同的密钥 |

### 强密钥示例 ✅
```
Xq7pK9mN2vB8cZ1wY3tA6sR5jH4gF7dL0eU9iO8pQ2
```

### 弱密钥示例 ❌
```
password123                          # 太简单
dev-only-insecure-key-change-me      # 默认值
my-secret-key                        # 太短
```

---

## 🔍 验证配置

### 启动时检查

**开发环境**：
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8888
```

**预期输出**：
- 使用默认密钥会看到 ⚠️ 警告信息
- 使用强密钥启动正常，无警告

**生产环境**：
```bash
ENVIRONMENT=production uvicorn main:app --host 0.0.0.0 --port 8888
```

**预期输出**：
- 使用默认密钥 → 🚨 启动失败
- 使用强密钥 → ✅ 启动成功

### 运行测试验证

```bash
cd backend
pytest tests/unit/test_jwt_security.py -v
```

**测试覆盖**：
- ✅ 开发环境允许默认密钥（带警告）
- ✅ 生产环境拒绝默认密钥
- ✅ 生产环境接受强密钥
- ✅ 生产环境对短密钥发出警告

---

## 🚨 常见错误

### 错误 1：生产环境使用默认密钥

**错误信息**：
```
ValueError: 🚨 生产环境禁止使用默认 JWT_SECRET_KEY！
请通过环境变量设置强密钥:
  export JWT_SECRET_KEY='your-strong-random-key-here'
```

**解决方法**：
1. 生成强密钥（参考上文）
2. 设置环境变量或修改 `.env` 文件
3. 重启应用

### 错误 2：密钥太短

**警告信息**：
```
⚠️ JWT_SECRET_KEY 长度仅为 20 字符，建议至少 32 字符以确保安全性
```

**解决方法**：
- 生成更长的密钥（至少 32 字符）
- 使用 `secrets.token_urlsafe(32)` 生成

### 错误 3：密钥包含特殊字符导致解析错误

**症状**：
- 环境变量读取失败
- JWT 验证失败

**解决方法**：
```bash
# ❌ 错误：包含未转义的引号
JWT_SECRET_KEY="abc"def"ghi"

# ✅ 正确：使用单引号包裹
JWT_SECRET_KEY='abc"def"ghi'

# ✅ 或使用 base64 编码的密钥（无特殊字符）
JWT_SECRET_KEY=Xq7pK9mN2vB8cZ1wY3tA6sR5jH4gF7dL0eU9iO8pQ2
```

---

## 🔐 生产环境最佳实践

### 1. 使用密钥管理服务

**AWS Secrets Manager**：
```python
import boto3

client = boto3.client('secretsmanager')
secret = client.get_secret_value(SecretId='autograph/jwt_secret_key')
os.environ['JWT_SECRET_KEY'] = secret['SecretString']
```

**Azure Key Vault**：
```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

credential = DefaultAzureCredential()
client = SecretClient(vault_url="https://your-vault.vault.azure.net", credential=credential)
secret = client.get_secret("jwt-secret-key")
os.environ['JWT_SECRET_KEY'] = secret.value
```

**HashiCorp Vault**：
```bash
export JWT_SECRET_KEY=$(vault kv get -field=jwt_secret_key secret/autograph)
```

### 2. 定期轮换密钥

**建议周期**：
- 生产环境：每 90 天
- 发生泄露：立即更换

**轮换步骤**：
1. 生成新密钥
2. 配置应用支持双密钥验证（新密钥签发，旧密钥仍可验证）
3. 等待旧 Token 过期（默认 24 小时）
4. 移除旧密钥

### 3. 监控与审计

**记录以下事件**：
- JWT 验证失败（可能是密钥错误或攻击）
- 过期 Token 使用
- 签名不匹配

**告警规则**：
- JWT 验证失败率 > 5%
- 连续多次验证失败（同一用户/IP）

### 4. 环境隔离

**不同环境使用不同密钥**：
```bash
# 开发环境
JWT_SECRET_KEY=dev-key-xxx

# 测试环境
JWT_SECRET_KEY=test-key-yyy

# 生产环境
JWT_SECRET_KEY=prod-key-zzz
```

**永远不要**：
- 跨环境共用密钥
- 在代码中硬编码密钥
- 提交密钥到版本控制

---

## 📋 快速检查清单

部署前确认：

- [ ] 已生成强随机密钥（至少 32 字符）
- [ ] 已设置 `JWT_SECRET_KEY` 环境变量
- [ ] 已验证生产环境启动成功
- [ ] 已确认 `.env` 文件在 `.gitignore` 中
- [ ] 已测试 JWT 签发和验证功能
- [ ] 已配置密钥管理服务（推荐）
- [ ] 已设置密钥轮换计划
- [ ] 已配置监控和告警

---

## 🔗 相关资源

### 内部文档
- `backend/core/settings.py` - 配置验证逻辑
- `backend/tests/unit/test_jwt_security.py` - JWT 安全测试
- `backend/.env.example` - 配置模板

### 外部参考
- [JWT 规范（RFC 7519）](https://tools.ietf.org/html/rfc7519)
- [OWASP JWT 安全最佳实践](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
- [Python secrets 模块文档](https://docs.python.org/3/library/secrets.html)

---

## ❓ 常见问题

**Q: 开发环境必须设置强密钥吗？**  
A: 不必须，但建议设置。使用默认密钥会有警告提示。

**Q: 更换密钥后所有用户需要重新登录吗？**  
A: 是的。旧密钥签发的 Token 将无法验证，用户需重新登录。

**Q: 如何在 Docker 中配置密钥？**  
A: 使用 Docker Secrets 或环境变量：
```bash
docker run -e JWT_SECRET_KEY='your-key' autograph-backend
```

**Q: 忘记生产密钥怎么办？**  
A: 生成新密钥并更新配置。所有用户需重新登录。

---

**文档版本**: v1.0  
**最后更新**: 2025-06-08  
**维护者**: OpenCode AI Agent
