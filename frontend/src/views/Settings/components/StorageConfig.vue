<template>
  <div class="storage-config-component">
    <!-- 统一配置头部 -->
    <div class="settings-config-header">
      <div class="config-header-left">
        <div class="config-header-icon">💾</div>
        <div class="config-header-info">
          <h3 class="config-header-title">存储管理</h3>
          <p class="config-header-subtitle">查看存储健康状态、使用统计与文件信息</p>
        </div>
      </div>
      <div class="config-header-actions">
        <el-button type="success" :loading="loading" @click="loadAll">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div v-loading="loading" class="config-sections">
      <!-- 健康状态 -->
      <el-card v-if="health" class="config-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span class="card-title">健康状态</span>
            <el-tag
              :type="health.health_status?.overall_healthy ? 'success' : 'danger'"
              size="small"
            >
              {{ health.health_status?.overall_healthy ? '正常' : '异常' }}
            </el-tag>
          </div>
        </template>
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="存储策略">
            {{ health.health_status?.strategy || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="活跃存储">
            {{ health.health_status?.active_storage || '-' }}
          </el-descriptions-item>
        </el-descriptions>
        <div v-if="backends.length" class="backend-grid">
          <div
            v-for="(bk, name) in backends"
            :key="name"
            class="backend-item"
            :class="{ healthy: bk.healthy }"
          >
            <div class="backend-name">
              <span class="backend-dot" />
              {{ name }}
            </div>
            <el-tag :type="bk.healthy ? 'success' : 'danger'" size="small">
              {{ bk.healthy ? '健康' : '异常' }}
            </el-tag>
          </div>
        </div>
      </el-card>

      <!-- 使用统计 -->
      <el-card v-if="statData" class="config-card" shadow="hover">
        <template #header>
          <span class="card-title">使用统计</span>
        </template>
        <el-table :data="statRows" size="small" border>
          <el-table-column prop="storage" label="存储后端" width="140" />
          <el-table-column prop="files" label="文件数" width="120" />
          <el-table-column prop="size" label="占用空间" />
          <el-table-column prop="path" label="路径/端点" />
        </el-table>
      </el-card>

      <!-- 配置信息 -->
      <el-card v-if="info" class="config-card" shadow="hover">
        <template #header>
          <span class="card-title">配置信息</span>
        </template>
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="存储策略">
            {{ info.info?.strategy || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="活跃存储">
            {{ info.info?.active_storage || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="可用后端">
            {{ (info.info?.available_storages || []).join(', ') || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="健康检查间隔">
            {{ info.info?.health_check_config?.check_interval || '-' }}s
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 文件列表 -->
      <el-card v-if="fileData" class="config-card" shadow="hover">
        <template #header>
          <span class="card-title">文件列表（前 20）</span>
        </template>
        <el-empty
          v-if="!fileData.files || fileData.files.length === 0"
          description="暂无文件"
          :image-size="60"
        />
        <el-table v-else :data="fileRows" size="small" border>
          <el-table-column prop="name" label="文件名" min-width="200" show-overflow-tooltip />
          <el-table-column prop="storage" label="存储" width="120" />
          <el-table-column prop="size" label="大小" width="110" />
        </el-table>
      </el-card>

      <el-empty
        v-if="!loading && !health && !statData && !info && !fileData"
        description="无法加载存储信息"
      />
    </div>
  </div>
</template>

<script setup>
/**
 * StorageConfig - 存储管理组件
 *
 * @description 展示存储健康状态、使用统计、配置信息与文件列表
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("StorageConfig");
import { ref, computed, onMounted } from "vue";
import { Refresh } from "@element-plus/icons-vue";
import { storage } from "@/api/modules/storage";

const loading = ref(false);
const health = ref(null);
const statData = ref(null);
const info = ref(null);
const fileData = ref(null);

// 健康后端的键值对数组
const backends = computed(() => health.value?.health_status?.storages || {});

// 统计表格行
const statRows = computed(() => {
  const rows = [];
  const storages = statData.value?.stats?.storages || {};
  for (const [name, s] of Object.entries(storages)) {
    rows.push({
      storage: name,
      files: s.total_files ?? '-',
      size: s.total_size_mb != null ? `${s.total_size_mb} MB` : '-',
      path: s.endpoint || s.base_path || '-',
    });
  }
  return rows;
});

// 文件列表行：后端返回 { file_path, size(字节), storage_type }，
// 与表格绑定的 name/storage/size 字段名不一致且 size 无单位（D-S3）。
// 这里做显式映射 + 带单位格式化，与上方「使用统计」同源（同一份 files/stats）。
const fileRows = computed(() => {
  const files = fileData.value?.files || [];
  return files.slice(0, 20).map((f, idx) => {
    const path = f.file_path ?? f.name ?? f.filename ?? '';
    const fileName = String(path).split('/').pop() || path || `未命名文件 ${idx + 1}`;
    return {
      name: fileName,
      fullPath: path,
      storage: f.storage_type || f.storage || f.backend || '-',
      size: formatBytes(f.size ?? f.size_bytes ?? f.file_size),
    };
  });
});

// 字节 → 带单位可读大小
function formatBytes(bytes) {
  if (bytes == null || isNaN(Number(bytes))) return '-';
  const n = Number(bytes);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1024 * 1024 * 1024) return `${(n / (1024 * 1024)).toFixed(2)} MB`;
  return `${(n / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

async function loadAll() {
  loading.value = true;
  try {
    const [h, s, i, f] = await Promise.all([
      storage.health(),
      storage.stats(),
      storage.info(),
      storage.files(),
    ]);
    if (h?.success) health.value = h;
    if (s?.success) statData.value = s;
    if (i?.success) info.value = i;
    if (f?.success) fileData.value = f;
  } catch (err) {
    log.error("加载存储信息失败:", err);
  } finally {
    loading.value = false;
  }
}

onMounted(loadAll);
</script>

<style scoped>
.storage-config-component {
  width: 100%;
}

.config-sections {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 16px;
}

.backend-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.backend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-sm, 8px);
  font-size: 13px;
}

.backend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--color-danger);
  display: inline-block;
}

.backend-item.healthy .backend-dot {
  background: var(--color-success);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>