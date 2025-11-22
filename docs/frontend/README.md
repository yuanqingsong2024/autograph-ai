# 前端文档

## 概述

本目录包含前端开发的完整文档，涵盖组件重构、Vue 3最佳实践、Composable使用和组件API文档。

## 文档索引

### 📚 核心指南

#### [组件重构指南](./component-refactoring-guide.md)
学习如何将大型Vue组件拆分为小型、可维护的组件。

**适用场景:**
- 重构超过500行的大组件
- 提高代码可维护性
- 改善团队协作

**主要内容:**
- 重构原则和方法
- 步骤详解
- 常见模式
- 检查清单

---

#### [Vue 3最佳实践](./vue3-best-practices.md)
Vue 3开发的最佳实践，包括Composition API使用规范和性能优化技巧。

**适用场景:**
- 学习Vue 3 Composition API
- 优化应用性能
- 编写高质量代码

**主要内容:**
- Composition API使用规范
- ref vs reactive
- computed和watch
- 性能优化技巧
- 常见陷阱和解决方案

---

#### [Composable使用指南](./composables-guide.md)
详细说明如何创建、使用和测试Composable（组合式函数）。

**适用场景:**
- 封装可复用逻辑
- 跨组件共享状态
- 组织复杂业务逻辑

**主要内容:**
- Composable基本概念
- 常见模式
- 组合Composable
- 测试方法
- 最佳实践

---

#### [组件文档](./components-documentation.md)
项目中所有重构后组件的详细API文档和使用示例。

**适用场景:**
- 查找组件使用方法
- 了解组件API
- 查看使用示例

**主要内容:**
- 页面组件文档
- 全局组件文档
- Composable API文档
- 使用示例

---

## 快速开始

### 新手入门

如果你是第一次接触项目的前端代码，建议按以下顺序阅读：

1. **[Vue 3最佳实践](./vue3-best-practices.md)** - 了解Vue 3基础
2. **[Composable使用指南](./composables-guide.md)** - 学习Composable概念
3. **[组件文档](./components-documentation.md)** - 熟悉项目组件

### 重构现有代码

如果你需要重构大型组件，建议：

1. **[组件重构指南](./component-refactoring-guide.md)** - 学习重构方法
2. **[组件文档](./components-documentation.md)** - 参考已重构的组件
3. **[Vue 3最佳实践](./vue3-best-practices.md)** - 应用最佳实践

### 开发新功能

如果你要开发新功能，建议：

1. **[组件文档](./components-documentation.md)** - 查看可复用的组件
2. **[Composable使用指南](./composables-guide.md)** - 创建业务逻辑
3. **[Vue 3最佳实践](./vue3-best-practices.md)** - 优化代码质量

---

## 文档结构

```
docs/frontend/
├── README.md                          # 本文件
├── component-refactoring-guide.md     # 组件重构指南
├── vue3-best-practices.md             # Vue 3最佳实践
├── composables-guide.md               # Composable使用指南
└── components-documentation.md        # 组件API文档
```

---

## 组件目录结构

```
frontend/src/
├── views/                    # 页面级组件
│   ├── Dashboard/           # 仪表板
│   │   ├── README.md       # 组件说明
│   │   ├── index.vue       # 主容器
│   │   ├── components/     # 子组件
│   │   └── composables/    # 页面逻辑
│   ├── Settings/           # 设置
│   ├── DataCollection/     # 数据采集
│   ├── AIGeneration/       # AI生成
│   └── Publishing/         # 内容发布
│
├── components/              # 全局组件
│   ├── APIConfig/          # API配置
│   └── ...
│
├── composables/            # 全局Composable
│   ├── useDataCollection.js
│   ├── useAIGeneration.js
│   └── usePublishing.js
│
└── utils/                  # 工具函数
    ├── api/
    ├── format/
    └── validation/
```

---

## 代码规范

### 组件大小限制

- 视图组件（Views）: < 300行
- 业务组件（Business Components）: < 500行
- 基础组件（Base Components）: < 200行
- Composable函数: < 200行

### 命名规范

**组件:**
- 使用PascalCase: `UserProfile.vue`
- 多词命名: `UserProfileCard.vue`

**Composable:**
- 使用`use`前缀: `useUser.js`
- 驼峰命名: `useDataCollection.js`

**文件:**
- 组件文件: `ComponentName.vue`
- Composable文件: `useFeature.js`
- 工具文件: `feature-utils.js`

### 目录组织

**页面专属组件:**
```
views/PageName/
├── index.vue
├── components/
└── composables/
```

**全局组件:**
```
components/ComponentName/
├── index.vue
├── components/
└── README.md
```

---

## 测试指南

### 运行测试

```bash
# 运行所有测试
npm run test

# 运行特定测试
npm run test -- ComponentName

# 运行测试并生成覆盖率报告
npm run test:coverage
```

### 测试文件位置

```
frontend/tests/
├── unit/                    # 单元测试
│   ├── ComponentName.spec.js
│   └── useFeature.spec.js
└── helpers/                 # 测试辅助
    ├── test-utils.js
    └── composable-utils.js
```

### 测试覆盖率要求

- 核心组件: ≥ 80%
- Composable: ≥ 80%
- 工具函数: ≥ 90%

---

## 性能优化

### 关键技巧

1. **使用`<script setup>`** - 更好的性能和更简洁的代码
2. **优先使用ref** - 更明确的响应式
3. **使用computed缓存** - 避免重复计算
4. **虚拟滚动** - 处理大列表
5. **组件懒加载** - 减少初始加载时间
6. **使用shallowRef** - 处理大型数据

详见: [Vue 3最佳实践 - 性能优化](./vue3-best-practices.md#性能优化技巧)

---

## 常见问题

### Q: 如何开始重构一个大组件？

**A:** 参考[组件重构指南](./component-refactoring-guide.md)，按以下步骤：
1. 分析组件，识别功能模块
2. 提取子组件
3. 创建Composable
4. 重构主组件
5. 编写测试

### Q: ref和reactive应该用哪个？

**A:** 优先使用ref。详见[Vue 3最佳实践 - ref vs reactive](./vue3-best-practices.md#2-ref-vs-reactive)

### Q: 如何创建Composable？

**A:** 参考[Composable使用指南](./composables-guide.md)，使用标准模板创建。

### Q: 组件测试怎么写？

**A:** 参考[Vue 3最佳实践 - 测试最佳实践](./vue3-best-practices.md#测试最佳实践)

---

## 相关资源

### 项目文档

- [测试设置指南](../../frontend/tests/TEST_SETUP_GUIDE.md)
- [重构快速开始](../../frontend/REFACTORING_QUICK_START.md)
- [工具函数文档](../../frontend/src/utils/README.md)

### 外部资源

- [Vue 3 官方文档](https://vuejs.org/)
- [Vue 3 Composition API](https://vuejs.org/guide/extras/composition-api-faq.html)
- [Element Plus](https://element-plus.org/)
- [VueUse](https://vueuse.org/)
- [Vitest](https://vitest.dev/)

---

## 贡献指南

### 更新文档

如果你发现文档有误或需要补充，请：

1. 直接编辑对应的Markdown文件
2. 确保示例代码可运行
3. 保持文档格式一致
4. 提交Pull Request

### 添加新文档

如果需要添加新的文档：

1. 在`docs/frontend/`目录创建新文件
2. 在本README中添加索引
3. 确保文档结构清晰
4. 提供足够的示例

---

## 更新日志

### 2024-01
- ✅ 创建组件重构指南
- ✅ 创建Vue 3最佳实践文档
- ✅ 创建Composable使用指南
- ✅ 创建组件API文档
- ✅ 为所有重构页面添加README

---

**维护者**: 前端开发团队  
**最后更新**: 2024-01  
**文档版本**: 1.0.0
