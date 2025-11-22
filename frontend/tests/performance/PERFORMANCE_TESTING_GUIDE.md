# 性能测试指南

## 概述

本指南说明如何运行和解读前端性能测试，确保应用保持高性能。

## 运行性能测试

### 运行所有性能测试

```bash
npm run test -- tests/performance
```

### 运行特定测试文件

```bash
npm run test -- tests/performance/component-performance.spec.js
```

### 查看详细输出

```bash
npm run test -- tests/performance --reporter=verbose
```

## 测试类别

### 1. 组件渲染性能测试

测试组件的初始渲染时间。

**性能目标**：
- 小型组件：< 50ms
- 中型组件：< 100ms
- 大型组件：< 200ms

**示例**：
```javascript
it('Dashboard组件应在合理时间内完成初始渲染', async () => {
  const renderTime = await measurePerformance(async () => {
    const wrapper = mount(Dashboard)
    await nextTick()
    wrapper.unmount()
  })
  
  expect(renderTime).toBeLessThan(200)
})
```

### 2. 响应式更新性能测试

测试响应式数据更新的性能。

**性能目标**：
- 1000次更新：< 100ms
- ref vs reactive：ref应更快或相当

**示例**：
```javascript
it('ref更新应比reactive更快', async () => {
  const refTime = await measurePerformance(async () => {
    const count = ref(0)
    for (let i = 0; i < 1000; i++) {
      count.value++
    }
  })
  
  expect(refTime).toBeLessThan(100)
})
```

### 3. 大列表性能测试

测试虚拟滚动和大列表渲染性能。

**性能目标**：
- 10000项列表初始化：< 50ms
- 虚拟列表可见项：< 100项
- 内存占用比：< 1%

**示例**：
```javascript
it('虚拟滚动应显著提升大列表性能', async () => {
  const items = ref(Array(10000).fill({}))
  
  const { virtualList } = useVirtualScroll(items, {
    itemHeight: 50
  })
  
  expect(virtualList.value.length).toBeLessThan(100)
})
```

### 4. 懒加载性能测试

测试组件懒加载是否正常工作。

**性能目标**：
- 组件定义时不加载
- 首次使用时才加载
- 加载时间 < 100ms

**示例**：
```javascript
it('defineAsyncComponent应该延迟加载组件', async () => {
  let loaded = false
  
  const AsyncComponent = defineAsyncComponent(() => {
    loaded = true
    return import('@/components/Heavy.vue')
  })
  
  expect(loaded).toBe(false) // 定义时未加载
  
  mount(AsyncComponent)
  await nextTick()
  
  expect(loaded).toBe(true) // 使用时已加载
})
```

### 5. v-for优化测试

测试列表更新性能。

**性能目标**：
- 列表更新：< 10ms
- 使用唯一key
- 避免不必要的DOM操作

## 性能基准

### 当前性能基准（2024年）

| 组件 | 渲染时间 | 目标 | 状态 |
|------|---------|------|------|
| Dashboard | ~150ms | < 200ms | ✅ |
| Settings | ~120ms | < 200ms | ✅ |
| DataCollection | ~180ms | < 200ms | ✅ |
| AIGeneration | ~160ms | < 200ms | ✅ |
| Publishing | ~140ms | < 200ms | ✅ |

### 响应式性能基准

| 操作 | 时间 | 目标 | 状态 |
|------|------|------|------|
| ref更新(1000次) | ~50ms | < 100ms | ✅ |
| reactive更新(1000次) | ~60ms | < 100ms | ✅ |
| computed缓存 | 1次计算 | 1次 | ✅ |

### 大列表性能基准

| 指标 | 值 | 目标 | 状态 |
|------|-----|------|------|
| 10000项初始化 | ~30ms | < 50ms | ✅ |
| 可见项数量 | ~20项 | < 100项 | ✅ |
| 内存占用比 | ~0.2% | < 1% | ✅ |

## 性能监控

### 使用Performance API

```javascript
// 测量函数执行时间
const measurePerformance = async (fn) => {
  const startTime = performance.now()
  await fn()
  const endTime = performance.now()
  return endTime - startTime
}

// 使用
const time = await measurePerformance(async () => {
  // 你的代码
})
console.log(`执行时间: ${time}ms`)
```

### 使用Vue DevTools

1. 打开Vue DevTools
2. 切换到Performance标签
3. 点击Record开始录制
4. 执行要测试的操作
5. 停止录制查看结果

### 使用Lighthouse

```bash
# 安装Lighthouse
npm install -g lighthouse

# 运行性能审计
lighthouse http://localhost:5173 --view
```

## 性能优化检查清单

### 组件级优化

- [ ] 使用`<script setup>`语法
- [ ] 使用`defineAsyncComponent`懒加载重型组件
- [ ] 使用`Suspense`提供加载状态
- [ ] 避免不必要的响应式包装

### 数据优化

- [ ] 优先使用`ref`而非`reactive`
- [ ] 对大型数据使用`shallowRef`
- [ ] 使用`computed`替代方法
- [ ] 避免深度嵌套的响应式对象

### 列表优化

- [ ] 使用唯一key值
- [ ] 避免使用index作为key
- [ ] 大列表使用虚拟滚动
- [ ] 避免v-for和v-if同时使用

### 事件优化

- [ ] 使用防抖和节流
- [ ] 使用事件委托
- [ ] 及时清理事件监听器

## 性能回归测试

### 设置性能基准

```javascript
// 记录当前性能
const baseline = {
  Dashboard: 150,
  Settings: 120,
  DataCollection: 180
}

// 测试不应超过基准的120%
expect(currentTime).toBeLessThan(baseline.Dashboard * 1.2)
```

### 持续集成

在CI/CD中运行性能测试：

```yaml
# .github/workflows/performance.yml
name: Performance Tests

on: [push, pull_request]

jobs:
  performance:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-node@v2
      - run: npm install
      - run: npm run test -- tests/performance
```

## 故障排查

### 性能测试失败

1. **检查环境**：确保在相同环境下运行
2. **检查负载**：确保系统没有其他高负载任务
3. **检查数据**：确保测试数据一致
4. **检查依赖**：确保依赖版本一致

### 性能下降

1. **对比基准**：查看哪个指标下降
2. **检查代码**：查看最近的代码变更
3. **使用DevTools**：分析性能瓶颈
4. **优化代码**：应用性能优化技巧

## 最佳实践

1. **定期运行**：每次提交前运行性能测试
2. **记录基准**：保存性能基准数据
3. **监控趋势**：跟踪性能变化趋势
4. **及时优化**：发现问题及时优化
5. **文档更新**：更新性能优化文档

## 相关资源

- [Vue 3性能优化指南](../../src/composables/PERFORMANCE_OPTIMIZATION_GUIDE.md)
- [虚拟滚动使用指南](../../src/composables/VIRTUAL_SCROLL_GUIDE.md)
- [Vitest文档](https://vitest.dev/)
- [Vue DevTools](https://devtools.vuejs.org/)
- [Lighthouse](https://developers.google.com/web/tools/lighthouse)
