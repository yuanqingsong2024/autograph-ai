# ADR-005: 前端状态管理

## 状态

已接受

## 日期

2024-01-18

## 背景

Vue.js 3 应用需要选择合适的状态管理方案来管理全局状态，包括：
- 用户认证信息
- 应用配置
- 共享数据
- 跨组件通信

需要考虑：
- 与 Vue 3 Composition API 的兼容性
- 开发体验和学习曲线
- 性能和包体积
- TypeScript 支持
- DevTools 支持

## 决策

选择 **Pinia** 作为状态管理库。

## 考虑的方案

### 方案 1: Vuex 4

**优点:**
- Vue 官方状态管理库
- 成熟稳定
- 丰富的生态系统
- 完善的文档

**缺点:**
- API 相对复杂（mutations, actions, getters）
- 与 Composition API 集成不够自然
- TypeScript 支持较弱
- 模块化配置繁琐

### 方案 2: Pinia (选中)

**优点:**
- Vue 官方推荐（Vuex 5 的实验性实现）
- 完美支持 Composition API
- 优秀的 TypeScript 支持
- 简洁的 API，无需 mutations
- 更小的包体积
- 模块化设计，自动代码分割
- 优秀的 DevTools 支持

**缺点:**
- 相对较新
- 社区资源较少
- 某些 Vuex 插件不兼容

### 方案 3: 原生 Composition API (provide/inject)

**优点:**
- 无需额外依赖
- 简单直接
- 完全类型安全

**缺点:**
- 缺少 DevTools 支持
- 缺少持久化等高级功能
- 大型应用难以管理
- 缺少时间旅行调试

### 方案 4: 第三方库 (Zustand, Jotai)

**优点:**
- 现代化设计
- 简洁的 API

**缺点:**
- 非 Vue 生态
- 集成复杂
- 社区支持有限

## 后果

### 正面影响

1. **开发体验优秀**
   - API 简洁直观
   - 与 Composition API 完美集成
   - 无需 mutations，直接修改状态
   - 自动类型推导

2. **性能优秀**
   - 更小的包体积（~1KB）
   - 按需加载 store
   - 优化的响应式系统

3. **TypeScript 支持**
   - 完整的类型推导
   - 无需手动定义类型
   - IDE 智能提示

4. **模块化**
   - 每个 store 独立
   - 自动代码分割
   - 易于组织和维护

### 负面影响

1. **生态系统**
   - 插件相对较少
   - 某些 Vuex 插件不兼容
   - 社区资源有限

2. **学习资源**
   - 文档相对较少
   - 示例代码较少
   - 最佳实践还在形成

3. **迁移成本**
   - 从 Vuex 迁移需要重写
   - 团队需要学习新 API

### 风险

1. **API 变更**
   - 作为较新的库，API 可能变更
   - 需要关注版本更新

2. **兼容性**
   - 某些第三方库可能不兼容
   - 需要自己实现某些功能

### 缓解措施

1. **建立最佳实践**
   - 制定 store 组织规范
   - 编写使用指南
   - 建立代码模板

2. **持续学习**
   - 关注官方文档更新
   - 参与社区讨论
   - 分享使用经验

3. **渐进式采用**
   - 先在小模块试用
   - 逐步推广到整个项目
   - 保留回退方案

## 技术实现

### Store 定义

```typescript
// stores/user.ts
import { defineStore } from 'pinia'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: '',
    userInfo: {},
    isLoggedIn: false
  }),
  
  getters: {
    userId: (state) => state.userInfo.id,
    username: (state) => state.userInfo.username
  },
  
  actions: {
    setUserInfo(data) {
      this.token = data.token
      this.userInfo = data.userInfo
      this.isLoggedIn = true
    },
    
    logout() {
      this.token = ''
      this.userInfo = {}
      this.isLoggedIn = false
    }
  }
})
```

### 使用 Store

```vue
<script setup>
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

// 访问状态
console.log(userStore.username)

// 修改状态
userStore.setUserInfo({ token: 'xxx', userInfo: {...} })

// 使用 getter
console.log(userStore.userId)
</script>
```

### 持久化

```typescript
import { createPinia } from 'pinia'
import piniaPluginPersistedstate from 'pinia-plugin-persistedstate'

const pinia = createPinia()
pinia.use(piniaPluginPersistedstate)

export const useUserStore = defineStore('user', {
  state: () => ({...}),
  persist: {
    key: 'user',
    storage: localStorage
  }
})
```

## Store 组织规范

### 目录结构

```
stores/
├── index.ts          # 导出所有 stores
├── user.ts           # 用户状态
├── app.ts            # 应用状态
└── modules/          # 功能模块 stores
    ├── content.ts
    └── publishing.ts
```

### 命名规范

- Store 文件: 小写，连字符分隔 (user-profile.ts)
- Store ID: 小写，连字符分隔 ('user-profile')
- Composable: use + PascalCase (useUserStore)

### 最佳实践

1. **单一职责**: 每个 store 只管理相关的状态
2. **避免嵌套**: 保持状态扁平化
3. **使用 actions**: 复杂逻辑放在 actions 中
4. **类型安全**: 充分利用 TypeScript
5. **持久化**: 敏感信息加密存储

## 相关决策

- ADR-001: 前端框架选择 (Vue 3)
- ADR-004: 认证机制选择 (用户状态管理)

## 参考资料

- [Pinia 官方文档](https://pinia.vuejs.org/)
- [Vue 3 状态管理指南](https://vuejs.org/guide/scaling-up/state-management.html)
- [Pinia vs Vuex 对比](https://pinia.vuejs.org/introduction.html#comparison-with-vuex)
