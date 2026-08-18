<template>
  <div class="geo-preview page-background">
    <div class="geo-preview-container">
      <!-- 页面标题 -->
      <div class="page-header page-header-compact">
        <div class="header-background">
          <div class="header-gradient"></div>
          <div class="header-pattern"></div>
        </div>
        <div class="header-content header-content-compact">
          <div class="header-text header-text-compact">
            <h1 class="header-title header-title-compact">
              <el-icon class="title-icon title-icon-compact"><Monitor /></el-icon>
              多平台预览
            </h1>
            <p class="header-subtitle header-subtitle-compact">
              模拟内容在各大 AI 平台的展示效果，对比适配度
            </p>
          </div>
        </div>
      </div>

      <!-- 主内容区域 -->
      <div class="main-content">
        <!-- 左侧：输入区域 -->
        <div class="input-section">
          <el-card class="input-card" shadow="never">
            <el-form :model="form" label-position="top">
              <el-form-item label="标题（可选）">
                <el-input
                  v-model="form.title"
                  placeholder="输入内容标题"
                  clearable
                />
              </el-form-item>
              <el-form-item label="内容文本">
                <el-input
                  v-model="form.content"
                  type="textarea"
                  :rows="10"
                  placeholder="粘贴或输入要预览的内容..."
                  resize="vertical"
                />
              </el-form-item>
              <el-form-item label="选择对比平台">
                <el-checkbox-group v-model="form.selectedPlatforms">
                  <el-checkbox
                    v-for="p in availablePlatforms"
                    :key="p.id"
                    :value="p.id"
                    :disabled="form.selectedPlatforms.length >= 5 && !form.selectedPlatforms.includes(p.id)"
                  >
                    {{ p.name }}
                  </el-checkbox>
                </el-checkbox-group>
              </el-form-item>
              <el-form-item>
                <el-button
                  type="primary"
                  :loading="loading"
                  :disabled="!form.content.trim() || form.selectedPlatforms.length === 0"
                  @click="handlePreview"
                >
                  <el-icon><Monitor /></el-icon>
                  生成对比预览
                </el-button>
                <el-button @click="handleReset">重置</el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- 平台说明 -->
          <el-card class="info-card" shadow="never">
            <template #header>
              <span class="info-title">平台说明</span>
            </template>
            <div class="platform-info-list">
              <div
                v-for="p in availablePlatforms"
                :key="p.id"
                class="platform-info-item"
              >
                <div class="platform-info-header">
                  <span class="platform-name">{{ p.name }}</span>
                  <el-tag size="small" :type="p.category === '国内' ? 'success' : 'primary'">
                    {{ p.category }}
                  </el-tag>
                </div>
                <div class="platform-provider">{{ p.provider }}</div>
                <div class="platform-desc">{{ p.description }}</div>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 右侧：预览结果 -->
        <div class="result-section">
          <!-- 骨架屏 -->
          <SkeletonGrid
            v-if="loading && !compareResults.length"
            :count="3"
            :columns="1"
            :lines="5"
            show-header
          />

          <!-- 空状态 -->
          <el-empty
            v-else-if="!compareResults.length"
            description="选择平台后点击「生成对比预览」查看结果"
          />

          <!-- 预览结果 -->
          <div v-else class="preview-results">
            <!-- 对比概览 -->
            <el-card class="overview-card" shadow="hover">
              <template #header>
                <div class="card-header">
                  <span class="card-title">对比概览</span>
                  <span class="word-count">{{ wordCount }} 字</span>
                </div>
              </template>
              <div class="overview-chart">
                <div
                  v-for="(result, index) in sortedResults"
                  :key="result.platform"
                  class="overview-row"
                >
                  <div class="overview-name">{{ result.name }}</div>
                  <div class="overview-bar-container">
                    <div
                      class="overview-bar"
                      :class="`fit-${result.fit_level}`"
                      :style="{ width: `${result.fit_score}%` }"
                    ></div>
                  </div>
                  <div class="overview-score">{{ result.fit_score }}分</div>
                  <div class="overview-rank">
                    <el-tag size="small" :type="index === 0 ? 'success' : index < 3 ? 'warning' : 'info'">
                      TOP {{ index + 1 }}
                    </el-tag>
                  </div>
                </div>
              </div>
            </el-card>

            <!-- 平台详情 Tabs -->
            <el-card class="detail-card" shadow="hover">
              <template #header>
                <div class="card-header">
                  <span class="card-title">平台详情</span>
                </div>
              </template>
              <el-tabs v-model="activeTab">
                <el-tab-pane
                  v-for="result in sortedResults"
                  :key="result.platform"
                  :label="result.name"
                  :name="result.platform"
                >
                  <div class="platform-detail">
                    <!-- 得分概览 -->
                    <div class="detail-score">
                      <div class="score-ring" :style="scoreRingStyle(result.fit_score)">
                        <span class="score-value">{{ result.fit_score }}</span>
                      </div>
                      <div class="score-label">
                        <el-tag :type="fitTagType(result.fit_level)" size="large">
                          {{ fitLabel(result.fit_level) }}
                        </el-tag>
                      </div>
                    </div>

                    <!-- 问题列表 -->
                    <div v-if="result.issues && result.issues.length" class="detail-issues">
                      <h4>需要优化的问题</h4>
                      <ul>
                        <li v-for="(issue, i) in result.issues" :key="i">{{ issue }}</li>
                      </ul>
                    </div>

                    <!-- 平台特点 -->
                    <div class="detail-tips">
                      <h4>平台适配建议</h4>
                      <ul>
                        <li v-for="(tip, i) in getPlatformTips(result.platform)" :key="i">{{ tip }}</li>
                      </ul>
                    </div>

                    <!-- 预览片段 -->
                    <div class="detail-preview">
                      <h4>预览片段</h4>
                      <div class="preview-text">{{ result.preview }}</div>
                    </div>
                  </div>
                </el-tab-pane>
              </el-tabs>
            </el-card>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { Monitor } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { useGeoStore } from "@/stores/geo";
import SkeletonGrid from "@/components/SkeletonGrid.vue";

const geoStore = useGeoStore();

const form = ref({
  title: "",
  content: "",
  selectedPlatforms: ["doubao", "chatgpt", "claude", "gemini", "perplexity"],
});

const loading = ref(false);
const compareResults = ref<any[]>([]);
const activeTab = ref("doubao");

const availablePlatforms = computed(() => geoStore.platforms);
const wordCount = computed(() => form.value.content.split(/\s+/).filter(Boolean).length);
const sortedResults = computed(() =>
  [...compareResults.value].sort((a, b) => b.fit_score - a.fit_score)
);

onMounted(async () => {
  await geoStore.fetchPlatforms();
});

async function handlePreview() {
  loading.value = true;
  try {
    const success = await geoStore.runCompare(
      form.value.content,
      form.value.selectedPlatforms
    );
    if (success) {
      compareResults.value = geoStore.compareResults;
      if (compareResults.value.length > 0) {
        activeTab.value = compareResults.value[0].platform;
      }
      ElMessage.success("对比预览生成完成");
    }
  } finally {
    loading.value = false;
  }
}

function handleReset() {
  form.value = {
    title: "",
    content: "",
    selectedPlatforms: ["doubao", "chatgpt", "claude", "gemini", "perplexity"],
  };
  compareResults.value = [];
  activeTab.value = "doubao";
}

function getPlatformTips(platform: string): string[] {
  const tips: Record<string, string[]> = {
    doubao: ["使用简洁的列表结构", "强调数据支撑", "层次分明"],
    chatgpt: ["结构化输出", "添加引用标注", "专业术语解释"],
    claude: ["详细阐述观点", "完整的上下文", "逻辑清晰", "技术深度", "引用丰富"],
    gemini: ["多媒体内容", "最新信息", "结构化展示"],
    perplexity: ["实时数据", "来源透明", "事实准确"],
    kimi: ["长文本支持", "详细分析", "案例丰富"],
    wenxin: ["中文语境", "专业知识", "结构清晰"],
    yuanbao: ["生态联动", "时效性强", "互动性好"],
  };
  return tips[platform] || ["结构化内容", "数据支撑", "清晰层次"];
}

function scoreRingStyle(score: number) {
  const color = scoreColor(score);
  const rotation = (score / 100) * 360;
  return {
    background: `conic-gradient(${color} 0deg ${rotation}deg, #e4e7ed ${rotation}deg 360deg)`,
  };
}

function scoreColor(score: number): string {
  if (score >= 85) return "#67c23a";
  if (score >= 70) return "#e6a23c";
  return "#909399";
}

function fitTagType(fit: string): "" | "success" | "warning" | "info" {
  switch (fit) {
    case "high": return "success";
    case "medium": return "warning";
    case "low": return "info";
    default: return "";
  }
}

function fitLabel(fit: string): string {
  switch (fit) {
    case "high": return "高适配";
    case "medium": return "中适配";
    case "low": return "低适配";
    default: return fit;
  }
}
</script>

<style scoped>
.geo-preview {
  min-height: 100vh;
  padding: 20px;
}

.geo-preview-container {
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
  grid-template-columns: 1fr 1.5fr;
  gap: 20px;
}

@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}

.input-card {
  margin-bottom: 16px;
}

.info-card {
  margin-top: 16px;
}

.info-title {
  font-weight: 600;
}

.platform-info-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.platform-info-item {
  padding: 8px;
  background: #f5f7fa;
  border-radius: 8px;
}

.platform-info-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.platform-name {
  font-weight: 500;
  color: #303133;
}

.platform-provider {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.platform-desc {
  font-size: 12px;
  color: #606266;
}

.result-section {
  min-height: 400px;
}

.preview-results {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 概览卡片 */
.overview-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.overview-card :deep(.el-card__header) {
  background: transparent;
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
}

.overview-card :deep(.el-card__body) {
  background: transparent;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-weight: 600;
  font-size: 16px;
}

.word-count {
  font-size: 12px;
  opacity: 0.8;
}

.overview-chart {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.overview-row {
  display: grid;
  grid-template-columns: 80px 1fr 60px 70px;
  align-items: center;
  gap: 12px;
}

.overview-name {
  font-weight: 500;
  font-size: 14px;
}

.overview-bar-container {
  height: 24px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 12px;
  overflow: hidden;
}

.overview-bar {
  height: 100%;
  border-radius: 12px;
  transition: width 0.5s ease;
}

.overview-bar.fit-high {
  background: linear-gradient(90deg, #67c23a, #85ce61);
}

.overview-bar.fit-medium {
  background: linear-gradient(90deg, #e6a23c, #f56c6c);
}

.overview-bar.fit-low {
  background: linear-gradient(90deg, #909399, #c0c4cc);
}

.overview-score {
  font-weight: bold;
  font-size: 14px;
  text-align: right;
}

.overview-rank {
  text-align: right;
}

/* 详情卡片 */
.platform-detail {
  padding: 16px;
}

.detail-score {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
}

.score-ring {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  flex-shrink: 0;
}

.score-ring::before {
  content: "";
  position: absolute;
  width: 80px;
  height: 80px;
  background: white;
  border-radius: 50%;
}

.score-value {
  position: relative;
  z-index: 1;
  font-size: 28px;
  font-weight: bold;
  color: #303133;
}

.detail-score h3 {
  margin: 0;
  color: #303133;
}

.detail-issues,
.detail-tips,
.detail-preview {
  margin-bottom: 20px;
}

.detail-issues h4,
.detail-tips h4,
.detail-preview h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #606266;
}

.detail-issues ul,
.detail-tips ul {
  margin: 0;
  padding-left: 20px;
  color: #303133;
}

.detail-issues li,
.detail-tips li {
  margin-bottom: 8px;
  line-height: 1.5;
}

.preview-text {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
  white-space: pre-wrap;
  max-height: 300px;
  overflow-y: auto;
}
</style>
