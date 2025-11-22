# Settings 组件

## 概述

Settings是系统设置页面，提供AI模型配置、平台配置、系统参数配置和数据采集API配置功能。

## 组件结构

```
Settings/
├── index.vue                           # 主容器组件
├── components/
│   ├── AIModelConfig.vue              # AI模型配置
│   ├── PlatformConfig.vue             # 平台配置
│   ├── SystemConfig.vue               # 系统配置
│   └── DataCollectionAPIConfig.vue    # 数据采集API配置
└── composables/
    └── useSettingsData.js             # 数据管理
```

## 使用示例

```vue
<template>
  <Settings />
</template>

<script setup>
import Settings from '@/views/Settings/index.vue'
</script>
```

## 子组件

### AIModelConfig

管理AI模型配置。

**功能:**
- 添加/编辑/删除AI模型
- 测试模型连接
- 设置默认模型
- 启用/禁用模型

**Events:**
- `update:model` - 更新模型配置
- `delete:model` - 删除模型
- `test:model` - 测试模型连接

**使用示例:**
```vue
<AIModelConfig 
  @update:model="handleUpdateModel"
  @delete:model="handleDeleteModel"
  @test:model="handleTestModel"
/>
```

### PlatformConfig

管理发布平台配置。

**功能:**
- 配置平台认证信息
- 测试平台连接
- 启用/禁用平台

**Events:**
- `update:platform` - 更新平台配置
- `test:connection` - 测试连接

**使用示例:**
```vue
<PlatformConfig 
  @update:platform="handleUpdatePlatform"
  @test:connection="handleTestConnection"
/>
```

### SystemConfig

管理系统参数配置。

**功能:**
- 配置系统参数
- 设置默认值
- 导入/导出配置

**Events:**
- `update:config` - 更新系统配置

**使用示例:**
```vue
<SystemConfig 
  @update:config="handleUpdateConfig"
/>
```

### DataCollectionAPIConfig

管理数据采集API配置。

**功能:**
- 配置Jina、Juhe、Dify等API
- 测试API连接
- 管理API密钥

**Events:**
- `update:api` - 更新API配置
- `test:api` - 测试API连接

**使用示例:**
```vue
<DataCollectionAPIConfig 
  @update:api="handleUpdateAPI"
  @test:api="handleTestAPI"
/>
```

## Composable

### useSettingsData

管理设置数据的获取和更新。

**返回值:**
```typescript
{
  loading: Ref<boolean>
  aiModels: Ref<Array<AIModel>>
  platforms: Ref<Array<Platform>>
  systemConfig: Ref<SystemConfig>
  apiConfigs: Ref<Array<APIConfig>>
  
  loadAIModels: () => Promise<void>
  updateAIModel: (model: AIModel) => Promise<void>
  deleteAIModel: (id: number) => Promise<void>
  testAIModel: (id: number) => Promise<boolean>
  
  loadPlatforms: () => Promise<void>
  updatePlatform: (platform: Platform) => Promise<void>
  testPlatform: (id: number) => Promise<boolean>
  
  loadSystemConfig: () => Promise<void>
  updateSystemConfig: (config: SystemConfig) => Promise<void>
  
  loadAPIConfigs: () => Promise<void>
  updateAPIConfig: (config: APIConfig) => Promise<void>
  testAPIConfig: (id: number) => Promise<boolean>
}
```

**使用示例:**
```javascript
import { useSettingsData } from './composables/useSettingsData'

const {
  loading,
  aiModels,
  loadAIModels,
  updateAIModel,
  testAIModel
} = useSettingsData()

// 加载AI模型
await loadAIModels()

// 更新模型
await updateAIModel({
  id: 1,
  name: 'GPT-4',
  apiKey: 'sk-xxx',
  enabled: true
})

// 测试模型
const isConnected = await testAIModel(1)
```

## API

### 数据接口

**AI模型:**
- `GET /api/ai-models` - 获取AI模型列表
- `POST /api/ai-models` - 创建AI模型
- `PUT /api/ai-models/:id` - 更新AI模型
- `DELETE /api/ai-models/:id` - 删除AI模型
- `POST /api/ai-models/:id/test` - 测试AI模型

**平台配置:**
- `GET /api/platforms` - 获取平台列表
- `PUT /api/platforms/:id` - 更新平台配置
- `POST /api/platforms/:id/test` - 测试平台连接

**系统配置:**
- `GET /api/system-config` - 获取系统配置
- `PUT /api/system-config` - 更新系统配置

**API配置:**
- `GET /api/api-configs` - 获取API配置列表
- `PUT /api/api-configs/:id` - 更新API配置
- `POST /api/api-configs/:id/test` - 测试API连接

## 测试

运行测试:
```bash
npm run test -- Settings
```

测试文件位置:
- `frontend/tests/unit/Settings.integration.spec.js`
- `frontend/tests/unit/useSettingsData.spec.js`
- `frontend/tests/unit/PlatformConfig.spec.js`

## 安全注意事项

- API密钥在前端显示时应脱敏（显示为`***`）
- 密钥传输使用HTTPS
- 敏感配置存储在后端，前端只显示必要信息

## 相关文档

- [组件文档](../../../docs/frontend/components-documentation.md)
- [AI模型配置指南](../../../docs/guides/ai-model-configuration-guide.md)
- [Vue 3最佳实践](../../../docs/frontend/vue3-best-practices.md)
