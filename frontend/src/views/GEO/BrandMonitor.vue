<template>
  <div class="brand-monitor page-background">
    <div class="brand-monitor-container">
      <!-- 页面标题 -->
      <div class="page-header page-header-compact">
        <div class="header-background">
          <div class="header-gradient"></div>
          <div class="header-pattern"></div>
        </div>
        <div class="header-content header-content-compact">
          <div class="header-text header-text-compact">
            <h1 class="header-title header-title-compact">
              <el-icon class="title-icon title-icon-compact"><TrendCharts /></el-icon>
              品牌监控
            </h1>
            <p class="header-subtitle header-subtitle-compact">
              追踪品牌在各大 AI 平台中的提及情况，分析舆情趋势
            </p>
          </div>
        </div>
      </div>

      <!-- 主内容区域 -->
      <div class="main-content">
        <!-- 左侧：品牌列表 -->
        <div class="brand-list-section">
          <el-card class="brand-list-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>监控的品牌</span>
                <el-button type="primary" size="small" @click="showAddDialog = true">
                  <el-icon><Plus /></el-icon>
                  添加记录
                </el-button>
              </div>
            </template>

            <!-- 品牌列表 -->
            <div v-if="geoStore.monitoredBrands.length > 0" class="brand-list">
              <div
                v-for="brand in geoStore.monitoredBrands"
                :key="brand.brand_name"
                class="brand-item"
                :class="{ active: selectedBrand === brand.brand_name }"
                @click="selectBrand(brand.brand_name)"
              >
                <div class="brand-name">{{ brand.brand_name }}</div>
                <div class="brand-meta">
                  <span class="mention-count">{{ brand.mention_count }} 次提及</span>
                </div>
              </div>
            </div>

            <el-empty v-else description="暂无监控的品牌" />
          </el-card>
        </div>

        <!-- 右侧：品牌详情 -->
        <div class="brand-detail-section">
          <!-- 未选择品牌 -->
          <el-empty
            v-if="!selectedBrand"
            description="选择一个品牌查看详情"
          />

          <!-- 品牌详情 -->
          <div v-else class="brand-detail">
            <!-- 统计卡片 -->
            <div class="stats-grid">
              <el-card class="stat-card" shadow="hover">
                <div class="stat-icon total"><TrendCharts /></div>
                <div class="stat-value">{{ totalMentions }}</div>
                <div class="stat-label">总提及次数</div>
              </el-card>
              <el-card class="stat-card" shadow="hover">
                <div class="stat-icon platforms"><Monitor /></div>
                <div class="stat-value">{{ platformCount }}</div>
                <div class="stat-label">覆盖平台</div>
              </el-card>
              <el-card class="stat-card" shadow="hover">
                <div class="stat-icon positive"><CircleCheck /></div>
                <div class="stat-value">{{ positiveCount }}</div>
                <div class="stat-label">正面评价</div>
              </el-card>
              <el-card class="stat-card" shadow="hover">
                <div class="stat-icon negative"><Warning /></div>
                <div class="stat-value">{{ negativeCount }}</div>
                <div class="stat-label">负面评价</div>
              </el-card>
            </div>

            <!-- 提及记录列表 -->
            <el-card class="mentions-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>提及记录</span>
                  <el-select
                    v-model="filterPlatform"
                    placeholder="筛选平台"
                    clearable
                    size="small"
                    style="width: 120px"
                  >
                    <el-option
                      v-for="p in geoStore.platforms"
                      :key="p.id"
                      :label="p.name"
                      :value="p.id"
                    />
                  </el-select>
                </div>
              </template>

              <el-table
                :data="filteredMentions"
                style="width: 100%"
                v-loading="geoStore.loadingMentions"
              >
                <el-table-column prop="platform" label="平台" width="100">
                  <template #default="{ row }">
                    <el-tag size="small">{{ getPlatformName(row.platform) }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="mention_type" label="类型" width="100">
                  <template #default="{ row }">
                    <el-tag
                      size="small"
                      :type="mentionTypeTag(row.mention_type)"
                    >
                      {{ mentionTypeLabel(row.mention_type) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="context" label="内容摘要" min-width="200">
                  <template #default="{ row }">
                    <div class="context-preview">{{ row.context || '无内容' }}</div>
                  </template>
                </el-table-column>
                <el-table-column prop="sentiment" label="情感" width="80">
                  <template #default="{ row }">
                    <el-tag
                      size="small"
                      :type="sentimentTag(row.sentiment)"
                    >
                      {{ sentimentLabel(row.sentiment) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="created_at" label="时间" width="160">
                  <template #default="{ row }">
                    {{ formatDate(row.created_at) }}
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="80" fixed="right">
                  <template #default="{ row }">
                    <el-button
                      type="danger"
                      size="small"
                      text
                      @click="handleDelete(row.id)"
                    >
                      删除
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </div>
        </div>
      </div>

      <!-- 添加记录对话框 -->
      <el-dialog
        v-model="showAddDialog"
        title="添加品牌提及记录"
        width="500px"
      >
        <el-form :model="addForm" label-width="100px">
          <el-form-item label="品牌名称" required>
            <el-input v-model="addForm.brand_name" placeholder="输入品牌名称" />
          </el-form-item>
          <el-form-item label="平台" required>
            <el-select v-model="addForm.platform" placeholder="选择平台">
              <el-option
                v-for="p in geoStore.platforms"
                :key="p.id"
                :label="`${p.name} (${p.provider})`"
                :value="p.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="提及类型">
            <el-radio-group v-model="addForm.mention_type">
              <el-radio value="direct">直接提及</el-radio>
              <el-radio value="indirect">间接提及</el-radio>
              <el-radio value="related">相关提及</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="情感倾向">
            <el-radio-group v-model="addForm.sentiment">
              <el-radio value="positive">正面</el-radio>
              <el-radio value="neutral">中性</el-radio>
              <el-radio value="negative">负面</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="内容摘要">
            <el-input
              v-model="addForm.context"
              type="textarea"
              :rows="3"
              placeholder="输入提及内容的摘要"
            />
          </el-form-item>
          <el-form-item label="来源链接">
            <el-input v-model="addForm.source_url" placeholder="输入来源 URL" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showAddDialog = false">取消</el-button>
          <el-button type="primary" @click="handleAdd">添加</el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { TrendCharts, Plus, Monitor, CircleCheck, Warning } from "@element-plus/icons-vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { useGeoStore } from "@/stores/geo";

const geoStore = useGeoStore();

const selectedBrand = ref<string>("");
const filterPlatform = ref("");
const showAddDialog = ref(false);

const addForm = ref({
  brand_name: "",
  platform: "",
  mention_type: "direct",
  sentiment: "neutral",
  context: "",
  source_url: "",
});

const totalMentions = computed(() => geoStore.currentBrandMentions.length);

const platformCount = computed(() => {
  const platforms = new Set(geoStore.currentBrandMentions.map(m => m.platform));
  return platforms.size;
});

const positiveCount = computed(() =>
  geoStore.currentBrandMentions.filter(m => m.sentiment === "positive").length
);

const negativeCount = computed(() =>
  geoStore.currentBrandMentions.filter(m => m.sentiment === "negative").length
);

const filteredMentions = computed(() => {
  if (!filterPlatform.value) return geoStore.currentBrandMentions;
  return geoStore.currentBrandMentions.filter(m => m.platform === filterPlatform.value);
});

onMounted(async () => {
  await geoStore.fetchPlatforms();
  await geoStore.fetchMonitoredBrands();
});

async function selectBrand(brandName: string) {
  selectedBrand.value = brandName;
  await Promise.all([
    geoStore.fetchBrandMentions(brandName),
    geoStore.fetchBrandStats(brandName),
  ]);
}

async function handleAdd() {
  if (!addForm.value.brand_name || !addForm.value.platform) {
    ElMessage.warning("请填写必填项");
    return;
  }

  const success = await geoStore.addBrandMention({
    brand_name: addForm.value.brand_name,
    platform: addForm.value.platform,
    mention_type: addForm.value.mention_type,
    sentiment: addForm.value.sentiment,
    context: addForm.value.context,
    source_url: addForm.value.source_url,
  });

  if (success) {
    showAddDialog.value = false;
    addForm.value = {
      brand_name: "",
      platform: "",
      mention_type: "direct",
      sentiment: "neutral",
      context: "",
      source_url: "",
    };
    // 如果没有选择品牌，自动选择新添加的品牌
    if (!selectedBrand.value) {
      selectedBrand.value = addForm.value.brand_name;
    }
  }
}

async function handleDelete(mentionId: number) {
  try {
    await ElMessageBox.confirm("确定要删除这条记录吗？", "确认删除", {
      confirmButtonText: "删除",
      cancelButtonText: "取消",
      type: "warning",
    });

    if (selectedBrand.value) {
      await geoStore.deleteBrandMention(mentionId, selectedBrand.value);
    }
  } catch {
    // 用户取消
  }
}

function getPlatformName(platformId: string): string {
  const platform = geoStore.platforms.find(p => p.id === platformId);
  return platform?.name || platformId;
}

function mentionTypeTag(type: string): "" | "success" | "warning" | "info" {
  switch (type) {
    case "direct": return "success";
    case "indirect": return "warning";
    case "related": return "info";
    default: return "";
  }
}

function mentionTypeLabel(type: string): string {
  switch (type) {
    case "direct": return "直接";
    case "indirect": return "间接";
    case "related": return "相关";
    default: return type;
  }
}

function sentimentTag(sentiment: string): "" | "success" | "warning" | "danger" {
  switch (sentiment) {
    case "positive": return "success";
    case "neutral": return "warning";
    case "negative": return "danger";
    default: return "";
  }
}

function sentimentLabel(sentiment: string): string {
  switch (sentiment) {
    case "positive": return "正面";
    case "neutral": return "中性";
    case "negative": return "负面";
    default: return sentiment;
  }
}

function formatDate(dateStr: string): string {
  if (!dateStr) return "-";
  const date = new Date(dateStr);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}
</script>

<style scoped>
.brand-monitor {
  min-height: 100vh;
  padding: 20px;
}

.brand-monitor-container {
  max-width: 1600px;
  margin: 0 auto;
}

.page-header-compact {
  margin-bottom: 20px;
}

.header-title-compact {
  font-size: 24px;
}

.title-icon-compact {
  font-size: 24px;
}

.header-subtitle-compact {
  font-size: 14px;
}

.main-content {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 20px;
}

@media (max-width: 1000px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}

/* 品牌列表 */
.brand-list-card {
  position: sticky;
  top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.brand-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.brand-item {
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  background: #f5f7fa;
}

.brand-item:hover {
  background: #ecf5ff;
}

.brand-item.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.brand-item.active .brand-meta {
  color: rgba(255, 255, 255, 0.8);
}

.brand-name {
  font-weight: 600;
  margin-bottom: 4px;
}

.brand-meta {
  font-size: 12px;
  color: #909399;
}

/* 品牌详情 */
.brand-detail {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 统计卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

@media (max-width: 800px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.stat-card {
  text-align: center;
  padding: 16px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 12px;
  font-size: 24px;
  color: white;
}

.stat-icon.total {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-icon.platforms {
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
}

.stat-icon.positive {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
}

.stat-icon.negative {
  background: linear-gradient(135deg, #f56c6c 0%, #f78989 100%);
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #303133;
  line-height: 1;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

/* 提及记录 */
.mentions-card {
  margin-top: 0;
}

.context-preview {
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  color: #606266;
}
</style>
