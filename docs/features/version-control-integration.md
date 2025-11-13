# 版本控制集成指南

## 在内容编辑页面中集成版本控制

### 1. 导入组件

```vue
<script setup>
import VersionHistory from '@/components/VersionHistory.vue'
import { ref } from 'vue'

const contentId = ref(1) // 当前编辑的内容ID
const versionHistoryRef = ref(null)
</script>
```

### 2. 添加版本历史按钮

```vue
<template>
  <div class="content-editor">
    <!-- 编辑器工具栏 -->
    <div class="toolbar">
      <el-button @click="showVersionHistory">
        <el-icon><Clock /></el-icon>
        版本历史
      </el-button>
      <el-button @click="saveVersion" type="primary">
        <el-icon><DocumentAdd /></el-icon>
        保存版本
      </el-button>
    </div>

    <!-- 编辑器内容 -->
    <div class="editor-content">
      <!-- 你的编辑器组件 -->
    </div>

    <!-- 版本历史抽屉 -->
    <el-drawer
      v-model="versionDrawerVisible"
      title="版本历史"
      size="60%"
      direction="rtl"
    >
      <VersionHistory
        ref="versionHistoryRef"
        :content-id="contentId"
      />
    </el-drawer>
  </div>
</template>
```

### 3. 实现保存版本功能

```vue
<script setup>
import axios from 'axios'
import { ElMessage } from 'element-plus'

const versionDrawerVisible = ref(false)
const title = ref('')
const content = ref('')

// 保存新版本
const saveVersion = async () => {
  try {
    await axios.post('/api/versions/create', {
      content_id: contentId.value,
      title: title.value,
      content: content.value,
      change_summary: '手动保存',
      change_type: 'edited'
    })
    
    ElMessage.success('版本保存成功')
    
    // 刷新版本历史
    if (versionHistoryRef.value) {
      versionHistoryRef.value.refreshHistory()
    }
  } catch (error) {
    ElMessage.error('保存失败：' + error.message)
  }
}

// 显示版本历史
const showVersionHistory = () => {
  versionDrawerVisible.value = true
}
</script>
```

### 4. 自动保存功能

```vue
<script setup>
import { watch, onUnmounted } from 'vue'

let autoSaveTimer = null

// 监听内容变化，自动保存
watch([title, content], () => {
  // 清除之前的定时器
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer)
  }
  
  // 5秒后自动保存
  autoSaveTimer = setTimeout(async () => {
    try {
      await axios.post('/api/versions/create', {
        content_id: contentId.value,
        title: title.value,
        content: content.value,
        change_summary: '自动保存',
        change_type: 'auto_saved'
      })
      
      console.log('自动保存成功')
    } catch (error) {
      console.error('自动保存失败：', error)
    }
  }, 5000)
}, { deep: true })

// 组件卸载时清除定时器
onUnmounted(() => {
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer)
  }
})
</script>
```

### 5. 完整示例

```vue
<template>
  <div class="content-editor-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>内容编辑</span>
          <div class="header-actions">
            <el-button @click="showVersionHistory">
              <el-icon><Clock /></el-icon>
              版本历史
            </el-button>
            <el-button @click="saveVersion" type="primary">
              <el-icon><DocumentAdd /></el-icon>
              保存版本
            </el-button>
          </div>
        </div>
      </template>

      <el-form :model="form" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="form.title" placeholder="请输入标题" />
        </el-form-item>
        
        <el-form-item label="内容">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="15"
            placeholder="请输入内容"
          />
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 版本历史抽屉 -->
    <el-drawer
      v-model="versionDrawerVisible"
      title="版本历史"
      size="60%"
      direction="rtl"
    >
      <VersionHistory
        ref="versionHistoryRef"
        :content-id="contentId"
        @version-restored="handleVersionRestored"
      />
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, watch, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Clock, DocumentAdd } from '@element-plus/icons-vue'
import axios from 'axios'
import VersionHistory from '@/components/VersionHistory.vue'

const contentId = ref(1)
const versionDrawerVisible = ref(false)
const versionHistoryRef = ref(null)

const form = ref({
  title: '',
  content: ''
})

let autoSaveTimer = null

// 保存版本
const saveVersion = async () => {
  try {
    await axios.post('/api/versions/create', {
      content_id: contentId.value,
      title: form.value.title,
      content: form.value.content,
      change_summary: '手动保存',
      change_type: 'edited'
    })
    
    ElMessage.success('版本保存成功')
    
    if (versionHistoryRef.value) {
      versionHistoryRef.value.refreshHistory()
    }
  } catch (error) {
    ElMessage.error('保存失败：' + error.message)
  }
}

// 显示版本历史
const showVersionHistory = () => {
  versionDrawerVisible.value = true
}

// 处理版本回滚
const handleVersionRestored = (version) => {
  form.value.title = version.title
  form.value.content = version.content
  ElMessage.success('已回滚到版本 ' + version.version)
}

// 自动保存
watch(form, () => {
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer)
  }
  
  autoSaveTimer = setTimeout(async () => {
    try {
      await axios.post('/api/versions/create', {
        content_id: contentId.value,
        title: form.value.title,
        content: form.value.content,
        change_summary: '自动保存',
        change_type: 'auto_saved'
      })
    } catch (error) {
      console.error('自动保存失败：', error)
    }
  }, 5000)
}, { deep: true })

onUnmounted(() => {
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer)
  }
})
</script>

<style scoped lang="scss">
.content-editor-page {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;

    .header-actions {
      display: flex;
      gap: 8px;
    }
  }
}
</style>
```

## API 调用示例

### 创建版本

```javascript
import axios from 'axios'

const createVersion = async (contentId, title, content, changeSummary = '') => {
  try {
    const response = await axios.post('/api/versions/create', {
      content_id: contentId,
      title: title,
      content: content,
      change_summary: changeSummary,
      change_type: 'edited'
    })
    return response.data
  } catch (error) {
    console.error('创建版本失败：', error)
    throw error
  }
}
```

### 获取版本历史

```javascript
const getVersionHistory = async (contentId, limit = 20, offset = 0) => {
  try {
    const response = await axios.get(`/api/versions/history/${contentId}`, {
      params: { limit, offset }
    })
    return response.data.data
  } catch (error) {
    console.error('获取版本历史失败：', error)
    throw error
  }
}
```

### 对比版本

```javascript
const compareVersions = async (contentId, versionFrom, versionTo) => {
  try {
    const response = await axios.get(`/api/versions/compare/${contentId}`, {
      params: {
        version_from: versionFrom,
        version_to: versionTo
      }
    })
    return response.data.data
  } catch (error) {
    console.error('对比版本失败：', error)
    throw error
  }
}
```

### 回滚版本

```javascript
const restoreVersion = async (contentId, version) => {
  try {
    const response = await axios.post('/api/versions/restore', {
      content_id: contentId,
      version: version
    })
    return response.data
  } catch (error) {
    console.error('回滚版本失败：', error)
    throw error
  }
}
```

## 最佳实践

### 1. 自动保存策略

- 建议每 5-10 秒自动保存一次
- 使用防抖（debounce）避免频繁保存
- 自动保存失败时不要打断用户操作

### 2. 版本清理

- 定期清理旧版本，保留最近 10-20 个版本
- 重要版本可以添加标记，避免被清理
- 提供手动清理功能

### 3. 用户体验

- 版本保存成功后给予明确反馈
- 版本回滚前要求用户确认
- 提供版本对比的可视化界面
- 支持键盘快捷键（如 Ctrl+S 保存）

### 4. 性能优化

- 版本历史列表使用分页加载
- 版本对比结果使用缓存
- 大文件内容对比限制返回行数

## 注意事项

1. **数据一致性**：确保版本数据与主表数据同步
2. **存储空间**：版本数据会占用额外空间，需要定期清理
3. **并发控制**：多人编辑时要处理版本冲突
4. **权限控制**：确保用户只能访问自己的版本历史

## 故障排查

### 问题：版本保存失败

**可能原因：**
- 网络连接问题
- 数据库连接失败
- 内容过大超出限制

**解决方案：**
- 检查网络连接
- 查看后端日志
- 限制单次保存的内容大小

### 问题：版本对比显示不正确

**可能原因：**
- 缓存数据过期
- 版本数据损坏

**解决方案：**
- 清除对比缓存
- 重新获取版本数据
- 检查数据库完整性

## 扩展功能

### 1. 版本标签

为重要版本添加标签，方便快速定位：

```javascript
const addVersionTag = async (versionId, tag) => {
  // 实现版本标签功能
}
```

### 2. 版本导出

导出特定版本的内容：

```javascript
const exportVersion = async (contentId, version) => {
  // 实现版本导出功能
}
```

### 3. 版本合并

合并多个版本的内容：

```javascript
const mergeVersions = async (contentId, versions) => {
  // 实现版本合并功能
}
```
