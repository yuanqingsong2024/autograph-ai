<template>
  <div class="report-card">
    <el-card shadow="hover" class="report-action-card">
      <template #header>
        <div class="report-header">
          <div class="report-title">
            <el-icon><Document /></el-icon>
            <span>生成报告</span>
          </div>
        </div>
      </template>

      <div class="report-actions">
        <!-- PDF 报告 -->
        <div class="report-action-item">
          <el-button
            type="primary"
            :loading="loadingReport"
            :disabled="!hasResult"
            @click="handleGeneratePdf"
          >
            <el-icon><Document /></el-icon>
            生成 PDF 报告
          </el-button>
          <p class="action-hint">完整的分析报告，适合分享和存档</p>
        </div>

        <!-- JSON 报告 -->
        <div class="report-action-item">
          <el-button
            :loading="loadingReport"
            :disabled="!hasResult"
            @click="handleGenerateJson"
          >
            <el-icon><Download /></el-icon>
            导出 JSON
          </el-button>
          <p class="action-hint">原始数据，便于程序处理</p>
        </div>
      </div>

      <!-- 报告选项 -->
      <el-collapse v-if="hasResult" class="report-options">
        <el-collapse-item title="报告选项" name="options">
          <el-form label-position="left" label-width="100px">
            <el-form-item label="内容类型">
              <el-select
                v-model="reportOptions.content_type"
                placeholder="选择内容类型"
                clearable
              >
                <el-option label="博客文章" value="blog" />
                <el-option label="产品文档" value="documentation" />
                <el-option label="技术教程" value="tutorial" />
                <el-option label="新闻报道" value="news" />
                <el-option label="社交媒体" value="social" />
              </el-select>
            </el-form-item>
            <el-form-item label="目标平台">
              <el-select
                v-model="reportOptions.platform"
                placeholder="选择平台"
                clearable
              >
                <el-option
                  v-for="p in platforms"
                  :key="p.id"
                  :label="p.name"
                  :value="p.id"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="标题">
              <el-input
                v-model="reportOptions.title"
                placeholder="报告标题（可选）"
              />
            </el-form-item>
          </el-form>
        </el-collapse-item>
      </el-collapse>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";
import { Document, Download } from "@element-plus/icons-vue";
import { useGeoStore } from "@/stores/geo";
import { downloadJson } from "@/utils/download";

const geoStore = useGeoStore();

const reportOptions = ref({
  content_type: "",
  platform: "",
  title: "",
});

const hasResult = computed(() => geoStore.hasAnalyzeResult);
const loadingReport = computed(() => geoStore.loadingReport);
const platforms = computed(() => geoStore.platforms);

async function handleGeneratePdf() {
  const content = geoStore.analyzeResult?.platform_scores
    ? JSON.stringify(geoStore.analyzeResult)
    : "";

  await geoStore.generatePdfReport({
    content,
    title: reportOptions.value.title || "GEO 分析报告",
    content_type: reportOptions.value.content_type || undefined,
    platform: reportOptions.value.platform || undefined,
  });
}

async function handleGenerateJson() {
  if (geoStore.analyzeResult) {
    downloadJson(geoStore.analyzeResult, `geo_report_${Date.now()}.json`);
  }
}
</script>

<style scoped>
.report-card {
  margin-top: 16px;
}

.report-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.report-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.report-actions {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.report-action-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.action-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin: 0;
}

.report-options {
  margin-top: 16px;
}
</style>
