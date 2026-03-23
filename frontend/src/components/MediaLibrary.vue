<template>
  <div class="media-library-panel">
    <div class="header">
      <span class="title">
        <el-icon><Picture /></el-icon>
        媒体资产库
      </span>
      <div class="header-actions">
        <el-upload
          class="upload-btn"
          action="#"
          :auto-upload="false"
          :show-file-list="false"
          :on-change="handleFileSelected"
          accept="image/*"
        >
          <el-button type="primary" size="small">
            <el-icon><Upload /></el-icon>
            上传素材
          </el-button>
        </el-upload>
      </div>
    </div>
    
    <div class="tools-bar">
      <el-input
        v-model="searchQuery"
        placeholder="搜索图片名称..."
        size="small"
        clearable
        class="search-input"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      <el-button-group class="view-switch">
        <el-button size="small" :type="viewMode === 'grid' ? 'primary' : ''" @click="viewMode = 'grid'">
          <el-icon><Menu /></el-icon>
        </el-button>
        <el-button size="small" :type="viewMode === 'list' ? 'primary' : ''" @click="viewMode = 'list'">
          <el-icon><List /></el-icon>
        </el-button>
      </el-button-group>
    </div>

    <div class="media-container" v-loading="loading">
      <!-- 空状态 -->
      <el-empty v-if="!filteredMediaList.length" description="暂无媒体素材" :image-size="80">
        <el-upload
          action="#"
          :auto-upload="false"
          :show-file-list="false"
          :on-change="handleFileSelected"
          accept="image/*"
        >
          <el-button type="primary" plain>立即上传</el-button>
        </el-upload>
      </el-empty>

      <!-- 网格视图 -->
      <div v-else-if="viewMode === 'grid'" class="media-grid">
        <div 
          v-for="item in filteredMediaList" 
          :key="item.id" 
          class="media-item-grid"
          @click="selectImage(item)"
        >
          <el-image 
            :src="item.url" 
            fit="cover" 
            class="media-cover"
            loading="lazy"
          >
            <template #error>
              <div class="image-slot error">
                <el-icon><Picture /></el-icon>
              </div>
            </template>
          </el-image>
          <div class="media-info">
            <span class="media-name" :title="item.filename">{{ item.filename }}</span>
          </div>
          <!-- 悬浮操作 -->
          <div class="item-overlay">
            <el-tooltip content="插入文章" placement="top">
              <el-button type="primary" circle size="small" @click.stop="insertToEditor(item)">
                <el-icon><Plus /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="删除" placement="top">
              <el-button type="danger" circle size="small" @click.stop="deleteMedia(item)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>
      </div>

      <!-- 列表视图 -->
      <div v-else class="media-list">
        <div 
          v-for="item in filteredMediaList" 
          :key="item.id" 
          class="media-item-row"
        >
          <el-image :src="item.url" fit="cover" class="list-thumbnail" />
          <div class="list-info">
            <div class="list-name">{{ item.filename }}</div>
            <div class="list-meta">{{ formatBytes(item.size) }} • {{ formatDate(item.created_at) }}</div>
          </div>
          <div class="list-actions">
            <el-button text type="primary" size="small" @click="insertToEditor(item)">插入</el-button>
            <el-button text type="danger" size="small" @click="deleteMedia(item)">删除</el-button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import { 
  Picture, Upload, Search, Menu, List, 
  Plus, Delete, View 
} from '@element-plus/icons-vue';
// 假设这里在后续的重构中会有专用的媒体接口
// import { mediaApi } from '@/api/media';

const emit = defineEmits(['insert']);

// UI 状态
const loading = ref(false);
const viewMode = ref('grid'); // 'grid' | 'list'
const searchQuery = ref('');

// 媒体列表数据
const mediaList = ref([
  // mock 数据展示
  { 
    id: '1', 
    filename: 'demo-hero-banner.jpg',
    url: 'https://images.unsplash.com/photo-1579546929518-9e396f3cc809?q=80&w=600&auto=format&fit=crop',
    size: 245000,
    created_at: new Date().toISOString()
  },
  { 
    id: '2', 
    filename: 'ai-generated-astronaut.png',
    url: 'https://images.unsplash.com/photo-1614730321146-b6fa6a46bcb4?q=80&w=600&auto=format&fit=crop',
    size: 1048576,
    created_at: new Date(Date.now() - 86400000).toISOString()
  }
]);

// 过滤后的列表
const filteredMediaList = computed(() => {
  if (!searchQuery.value) return mediaList.value;
  const q = searchQuery.value.toLowerCase();
  return mediaList.value.filter(item => 
    item.filename.toLowerCase().includes(q)
  );
});

// 加载资源库 (Mock)
const fetchMediaStorage = async () => {
  loading.value = true;
  try {
    // const res = await mediaApi.getList();
    // mediaList.value = res.data;
    
    // 假装网络请求
    await new Promise(resolve => setTimeout(resolve, 800));
  } catch (e) {
    ElMessage.error('无法加载媒体库');
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  fetchMediaStorage();
});

// 处理上传选择
const handleFileSelected = async (file) => {
  if (!file || !file.raw) return;
  const isImage = file.raw.type.startsWith('image/');
  if (!isImage) {
    ElMessage.error('只能上传图片文件!');
    return;
  }
  
  // Fake upload
  const mockUrl = URL.createObjectURL(file.raw);
  const newMedia = {
    id: Date.now().toString(),
    filename: file.name,
    url: mockUrl,
    size: file.size,
    created_at: new Date().toISOString()
  };
  
  mediaList.value.unshift(newMedia);
  ElMessage.success('上传成功');
};

// 插入图片到富文本
const insertToEditor = (item) => {
  emit('insert', item);
};

// 删除图片
const deleteMedia = async (item) => {
  try {
    await ElMessageBox.confirm(`确定要删除 ${item.filename} 吗？`, '提示', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    });
    
    mediaList.value = mediaList.value.filter(m => m.id !== item.id);
    ElMessage.success('删除成功');
  } catch (e) {
    // cancelled
  }
};

// 工具方法
const formatBytes = (bytes, decimals = 1) => {
  if (!+bytes) return '0 Bytes';
  const k = 1024, dm = decimals < 0 ? 0 : decimals, sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
};

const formatDate = (isoString) => {
  if (!isoString) return '';
  const date = new Date(isoString);
  return date.toLocaleDateString();
};
</script>

<style scoped>
.media-library-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--el-bg-color);
  border-left: 1px solid var(--el-border-color-light);
}

.header {
  padding: 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.title {
  font-size: 16px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}

.tools-bar {
  padding: 12px 16px;
  display: flex;
  gap: 12px;
  align-items: center;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.search-input {
  flex: 1;
}

.media-container {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.media-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 16px;
}

.media-item-grid {
  position: relative;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-light);
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
}

.media-item-grid:hover {
  border-color: var(--el-color-primary);
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}

.media-item-grid:hover .item-overlay {
  opacity: 1;
}

.media-cover {
  width: 100%;
  aspect-ratio: 1;
  background-color: var(--el-fill-color-light);
}

.image-slot {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 100%;
  color: var(--el-text-color-secondary);
  font-size: 24px;
}

.media-info {
  padding: 6px 8px;
  background: var(--el-bg-color);
}

.media-name {
  font-size: 12px;
  color: var(--el-text-color-regular);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: block;
}

.item-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  opacity: 0;
  transition: opacity 0.2s;
  backdrop-filter: blur(2px);
}

/* 列表视图样式 */
.media-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.media-item-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-light);
  transition: background-color 0.2s;
}

.media-item-row:hover {
  background-color: var(--el-fill-color-light);
}

.list-thumbnail {
  width: 48px;
  height: 48px;
  border-radius: 4px;
  flex-shrink: 0;
}

.list-info {
  flex: 1;
  min-width: 0;
}

.list-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-bottom: 4px;
}

.list-meta {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.list-actions {
  display: flex;
  gap: 4px;
}
</style>
