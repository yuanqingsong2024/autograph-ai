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
        <!-- D-S3 同源：明细合计与上方「使用统计」用同一份 files 数据算，
             汇总口径不一致时（如汇总 0 MB 而明细有值）这里会直接暴露。 -->
        <div v-if="fileSummary" class="file-summary">
          <span>本页文件数 {{ fileSummary.fileCount }}</span>
          <span>合计占用 {{ fileSummary.totalSizeText }}</span>
        </div>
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
// D-S3 同源：占用空间优先用后端 total_size_human（与文件明细同一 format_size 口径），
// 其次由 total_size_bytes 本地格式化。⛔ 不再直接取 total_size_mb —— 1462 字节会被
// round 成 0.0 →「0 MB」，与明细「1.43 KB」对不上。
const statRows = computed(() => {
  const rows = [];
  const storages = statData.value?.stats?.storages || {};
  for (const [name, s] of Object.entries(storages)) {
    rows.push({
      storage: name,
      files: s.total_files ?? '-',
      size: sizeTextOf(s),
      path: s.endpoint || s.base_path || '-',
    });
  }
  return rows;
});

// 文件列表行：后端返回 { name, size(已带单位字符串), size_bytes, storage }，
// 与表格绑定的 name/storage/size 字段名一致。
// D-S3：`size` 后端已是 "1.43 KB" 这类带单位文案，直接透传；仅在缺失时用 size_bytes 兜底格式化。
// 早前把 `f.size`（字符串）喂给 formatBytes ⇒ Number("1.43 KB")=NaN ⇒ 大小列退化成「-」。
const fileRows = computed(() => {
  const files = fileData.value?.files || [];
  return files.slice(0, 20).map((f, idx) => {
    const path = f.file_path ?? f.name ?? f.filename ?? '';
    const fileName = String(path).split('/').pop() || path || `未命名文件 ${idx + 1}`;
    return {
      name: fileName,
      fullPath: path,
      // 后端 normalized 记录里 `storage` 已是可读中文标签（本地存储 / MinIO 对象存储），
      // `storage_type` 是技术码（local/minio）。优先标签，避免存储列出现裸 "local"。
      storage: f.storage || _storageTypeLabel(f.storage_type) || '-',
      size: sizeTextOf(f),
    };
  });
});

// 明细合计（D-S3 同源）
// 后端 /api/v1/storage/files 返回的 `summary` 就是由同一组 normalized 记录算出来的
// （file_count / total_size_bytes / total_size_human），因此**优先直接用它**——
// 这样「文件数 / 占用空间」与下方文件清单天然对账，不会出现「汇总 0 MB 而明细有值」。
// 只有后端未给 summary（旧版本/降级响应）时才按同一批 files 本地累加兜底。
const fileSummary = computed(() => {
  const data = fileData.value;
  const files = data?.files || [];
  if (!files.length) return null;
  const backend = data?.summary;
  if (backend) {
    const count = backend.file_count ?? files.length;
    const bytes = backend.total_size_bytes;
    const sizeText =
      backend.total_size_human != null
        ? String(backend.total_size_human)
        : formatBytes(bytes);
    return { fileCount: count, totalSizeText: sizeText };
  }
  const totalBytes = files.reduce((sum, f) => sum + (toBytes(f) ?? 0), 0);
  return { fileCount: files.length, totalSizeText: formatBytes(totalBytes) };
});

// 存储后端技术码 → 可读标签（与 backend/routers/storage.py 的 _STORAGE_TYPE_LABELS 同口径）
function _storageTypeLabel(storageType) {
  const labels = { local: '本地存储', minio: 'MinIO 对象存储' };
  if (!storageType) return '';
  return labels[storageType] || String(storageType);
}

// 单条记录的带单位大小：优先用后端已格式化的字符串，其次用字节数格式化
function sizeTextOf(record) {
  const raw = record?.size;
  // 形如 "1.43 KB"：字符串且不是纯数字 ⇒ 已带单位，直接透传
  if (typeof raw === 'string' && raw.trim() && isNaN(Number(raw))) {
    return raw.trim();
  }
  if (record?.total_size_human) return String(record.total_size_human);
  const bytes = toBytes(record);
  return formatBytes(bytes);
}

// 从记录里取字节数（后端字段名有 size_bytes / total_size_bytes / size 三种历史写法）
function toBytes(record) {
  const candidates = [
    record?.size_bytes,
    record?.total_size_bytes,
    record?.file_size,
    // 后端把裸字节数放在 `size`（数字）里；若 `size` 已是「1.43 KB」这类文案则跳过
    typeof record?.size === 'number' ? record.size : null,
  ];
  for (const value of candidates) {
    const n = Number(value);
    if (value != null && value !== '' && !isNaN(n)) return n;
  }
  return null;
}

// 字节 → 带单位可读大小
// D-S3：单位与位数必须与后端 backend/services/storage/size_utils.format_size 一致
// （<1024 →「N B」；其余保留 2 位小数），否则汇总与明细会出现「1.4 KB vs 1.43 KB」
// 这种同源却不同字的假不一致。
function formatBytes(bytes) {
  if (bytes == null || isNaN(Number(bytes))) return '-';
  const n = Number(bytes);
  if (n < 1024) return `${Math.trunc(n)} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(2)} KB`;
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

/* D-S3：明细合计行（与上方「使用统计」同源口径） */
.file-summary {
  display: flex;
  gap: 16px;
  margin-top: 8px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
</style>