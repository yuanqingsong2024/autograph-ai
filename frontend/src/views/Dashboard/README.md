# Dashboard 组件

## 概述

Dashboard是系统的仪表板页面，提供系统统计数据、图表可视化和最近活动的概览。

## 组件结构

```
Dashboard/
├── index.vue                    # 主容器组件
├── components/
│   ├── StatsCards.vue          # 统计卡片
│   ├── ChartsSection.vue       # 图表区域
│   └── RecentActivity.vue      # 最近活动
└── composables/
    └── useDashboardData.js     # 数据管理
```

## 使用示例

```vue
<template>
  <Dashboard />
</template>

<script setup>
import Dashboard from '@/views/Dashboard/index.vue'
</script>
```

## 子组件

### StatsCards

展示统计数据卡片。

**Props:**
```typescript
interface StatsCardsProps {
  stats: {
    totalCollections: number
    totalGenerations: number
    totalPublications: number
    successRate: number
  }
}
```

**使用示例:**
```vue
<StatsCards :stats="dashboardStats" />
```

### ChartsSection

展示图表数据。

**Props:**
```typescript
interface ChartsSectionProps {
  chartData: {
    collections: Array<number>
    generations: Array<number>
    dates: Array<string>
  }
}
```

**使用示例:**
```vue
<ChartsSection :chart-data="chartData" />
```

### RecentActivity

展示最近的系统活动。

**Props:**
```typescript
interface RecentActivityProps {
  activities: Array<{
    id: number
    type: string
    description: string
    timestamp: string
  }>
}
```

**Events:**
- `refresh` - 刷新活动列表

**使用示例:**
```vue
<RecentActivity 
  :activities="recentActivities"
  @refresh="handleRefresh"
/>
```

## Composable

### useDashboardData

管理仪表板数据的获取和状态。

**返回值:**
```typescript
{
  loading: Ref<boolean>
  stats: Ref<DashboardStats>
  chartData: Ref<ChartData>
  recentActivity: Ref<Array<Activity>>
  loadStats: () => Promise<void>
  loadChartData: () => Promise<void>
  loadRecentActivity: () => Promise<void>
  refresh: () => Promise<void>
}
```

**使用示例:**
```javascript
import { useDashboardData } from './composables/useDashboardData'

const {
  loading,
  stats,
  chartData,
  recentActivity,
  refresh
} = useDashboardData()

// 刷新所有数据
await refresh()
```

## API

### 数据接口

- `GET /api/dashboard/stats` - 获取统计数据
- `GET /api/dashboard/chart-data` - 获取图表数据
- `GET /api/dashboard/recent-activity` - 获取最近活动

## 测试

运行测试:
```bash
npm run test -- Dashboard
```

测试文件位置:
- `frontend/tests/unit/Dashboard.integration.spec.js`
- `frontend/tests/unit/useDashboardData.spec.js`

## 性能优化

- 使用`computed`缓存计算属性
- 图表数据使用`shallowRef`避免深层响应式
- 活动列表支持虚拟滚动（超过100条时）

## 相关文档

- [组件文档](../../../docs/frontend/components-documentation.md)
- [Vue 3最佳实践](../../../docs/frontend/vue3-best-practices.md)
