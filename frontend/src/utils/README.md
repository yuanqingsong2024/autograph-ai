# 工具函数模块

本目录包含项目中所有的工具函数，按功能域组织为多个子模块。

## 目录结构

```
utils/
├── api/              # API相关工具
│   ├── request.js    # HTTP请求封装
│   └── index.js      # 统一导出
├── format/           # 格式化工具
│   ├── date.js       # 日期格式化
│   ├── number.js     # 数字格式化
│   └── index.js      # 统一导出
├── validation/       # 验证工具
│   ├── validators.js # 基础验证器
│   ├── rules.js      # 表单验证规则
│   └── index.js      # 统一导出
├── helpers/          # 辅助函数
│   ├── common.js     # 通用辅助函数
│   ├── file.js       # 文件相关
│   ├── browser.js    # 浏览器相关
│   └── index.js      # 统一导出
├── index.js          # 主入口（向后兼容）
└── README.md         # 本文档
```

## 使用指南

### 推荐用法（从子模块导入）

```javascript
// 格式化工具
import { formatDate, formatNumber } from '@/utils/format';

// 验证工具
import { isValidEmail, baseRules } from '@/utils/validation';

// 辅助函数
import { debounce, copyToClipboard } from '@/utils/helpers';

// API工具
import { request } from '@/utils/api';
```

### 向后兼容用法（从主入口导入）

```javascript
// 仍然支持从主入口导入
import { formatDate, isValidEmail, debounce } from '@/utils';
```

## 模块说明

### 1. API模块 (`api/`)

HTTP请求相关的工具函数。

**主要功能：**
- `request(config)` - 统一的HTTP请求函数
- `service` - Axios实例

**示例：**
```javascript
import { request } from '@/utils/api';

const data = await request({
  url: '/api/users',
  method: 'GET'
});
```

### 2. 格式化模块 (`format/`)

各种数据格式化工具。

**日期格式化 (`date.js`)：**
- `formatDate(date, format)` - 格式化日期时间
- `formatRelativeTime(date)` - 相对时间（如"3分钟前"）
- `formatChineseDate(date)` - 中文日期格式
- `formatShortDate(date)` - 简短日期（YYYY-MM-DD）
- `formatTime(date)` - 时间格式（HH:mm:ss）

**数字格式化 (`number.js`)：**
- `formatFileSize(bytes, decimals)` - 文件大小格式化
- `formatNumber(num, decimals)` - 数字格式化（千分位）
- `formatPercentage(num, decimals)` - 百分比格式化

**示例：**
```javascript
import { formatDate, formatFileSize } from '@/utils/format';

const dateStr = formatDate(new Date(), 'YYYY-MM-DD');
const sizeStr = formatFileSize(1024 * 1024); // "1.00 MB"
```

### 3. 验证模块 (`validation/`)

表单验证和数据验证工具。

**验证器 (`validators.js`)：**
- `isValidEmail(email)` - 验证邮箱格式
- `isValidUrl(url)` - 验证URL格式
- `isValidPhone(phone)` - 验证手机号格式
- `validatePasswordStrength(password)` - 验证密码强度

**验证规则 (`rules.js`)：**
- `baseRules` - 基础验证规则
- `commonRules` - 常用组合验证规则
- `platformRules` - 平台相关验证规则
- `customValidators` - 自定义验证器

**示例：**
```javascript
import { isValidEmail, commonRules } from '@/utils/validation';

// 基础验证
if (isValidEmail('test@example.com')) {
  // 邮箱有效
}

// 表单验证规则
const formRules = {
  email: commonRules.email,
  password: commonRules.password
};
```

### 4. 辅助函数模块 (`helpers/`)

各种通用辅助函数。

**通用函数 (`common.js`)：**
- `debounce(func, wait, immediate)` - 防抖函数
- `throttle(func, limit)` - 节流函数
- `deepClone(obj)` - 深拷贝对象
- `generateId(length)` - 生成唯一ID
- `getRandomColor()` - 获取随机颜色

**文件相关 (`file.js`)：**
- `getFileExtension(filename)` - 获取文件扩展名
- `getFileIcon(filename)` - 获取文件类型图标
- `downloadFile(url, filename)` - 下载文件

**浏览器相关 (`browser.js`)：**
- `isMobile()` - 检查是否为移动设备
- `getBrowserInfo()` - 获取浏览器信息
- `copyToClipboard(text)` - 复制到剪贴板
- `confirmDialog(message, title, type)` - 确认对话框
- `getQueryParam(name)` - 获取URL查询参数
- `setQueryParams(params)` - 设置URL查询参数
- `scrollToTop(duration)` - 滚动到顶部

**示例：**
```javascript
import { debounce, copyToClipboard, isMobile } from '@/utils/helpers';

// 防抖搜索
const debouncedSearch = debounce((query) => {
  // 搜索逻辑
}, 300);

// 复制文本
await copyToClipboard('Hello World');

// 检测移动设备
if (isMobile()) {
  // 移动端逻辑
}
```

## 最佳实践

### 1. 按需导入

只导入需要的函数，减少打包体积：

```javascript
// ✅ 推荐
import { formatDate } from '@/utils/format';

// ❌ 不推荐
import utils from '@/utils';
const dateStr = utils.formatDate(new Date());
```

### 2. 使用具体的子模块

直接从子模块导入，路径更清晰：

```javascript
// ✅ 推荐
import { formatDate } from '@/utils/format/date';

// ✅ 也可以
import { formatDate } from '@/utils/format';

// ⚠️ 向后兼容，但不推荐新代码使用
import { formatDate } from '@/utils';
```

### 3. 类型提示

所有函数都有完整的JSDoc注释，IDE会提供类型提示和文档。

### 4. 错误处理

工具函数内部已包含基本的错误处理，但建议在调用时也添加try-catch：

```javascript
try {
  await copyToClipboard(text);
} catch (error) {
  console.error('复制失败', error);
}
```

## 迁移指南

如果你的代码使用旧的导入方式，不需要立即修改。新的结构完全向后兼容：

```javascript
// 旧代码（仍然有效）
import { formatDate, isValidEmail } from '@/utils';

// 新代码（推荐）
import { formatDate } from '@/utils/format';
import { isValidEmail } from '@/utils/validation';
```

## 添加新工具函数

1. 确定函数所属的功能域（api/format/validation/helpers）
2. 在对应的子模块中添加函数
3. 在子模块的index.js中导出
4. 如果需要向后兼容，在主index.js中也导出
5. 添加完整的JSDoc注释
6. 编写单元测试

## 测试

每个模块都应该有对应的测试文件：

```
tests/unit/utils/
├── format.spec.js
├── validation.spec.js
├── helpers.spec.js
└── api.spec.js
```

运行测试：
```bash
npm run test
```

## 注意事项

1. **不要在工具函数中引入业务逻辑**
2. **保持函数的纯粹性**（相同输入总是产生相同输出）
3. **添加完整的JSDoc注释**
4. **编写单元测试**
5. **考虑性能影响**（特别是在循环中使用的函数）

## 维护者

前端开发团队

## 更新日志

### 2024-01-XX
- 重构工具函数目录结构
- 按功能域分组
- 添加完整的文档和类型注释
- 保持向后兼容性
