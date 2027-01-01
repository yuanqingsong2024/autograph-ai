<template>
  <div class="report-export">
    <el-dropdown trigger="click" @command="handleExport">
      <el-button type="primary">
        <el-icon><Download /></el-icon>
        导出报告
        <el-icon class="el-icon--right"><ArrowDown /></el-icon>
      </el-button>
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item command="pdf">
            <el-icon><Document /></el-icon>
            PDF 格式
          </el-dropdown-item>
          <el-dropdown-item command="excel">
            <el-icon><Grid /></el-icon>
            Excel 格式
          </el-dropdown-item>
          <el-dropdown-item command="markdown">
            <el-icon><DocumentCopy /></el-icon>
            Markdown 格式
          </el-dropdown-item>
          <el-dropdown-item command="json">
            <el-icon><List /></el-icon>
            JSON 格式
          </el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>

    <!-- 加载状态 -->
    <el-dialog
      v-model="loadingDialog"
      title="正在导出..."
      width="200"
      :close-on-click-modal="false"
      show-close
    >
      <div class="export-loading">
        <el-icon class="is-loading"><Loading /></el-icon>
        <p>正在生成 {{ exportFormatLabel }} 报告...</p>
      </div>
    </el-dialog>

    <!-- 摘要预览 -->
    <el-dialog v-model="summaryDialogVisible" title="报告摘要" width="600">
      <div v-if="summary" class="summary-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="网站">{{
            summary.report_info?.url
          }}</el-descriptions-item>
          <el-descriptions-item label="域名">{{
            summary.report_info?.domain
          }}</el-descriptions-item>
          <el-descriptions-item label="总页面数">{{
            summary.report_info?.total_pages
          }}</el-descriptions-item>
          <el-descriptions-item label="已分析页面">{{
            summary.report_info?.analyzed_pages
          }}</el-descriptions-item>
          <el-descriptions-item label="SEO 平均分">
            <el-tag :type="getScoreType(summary.scores?.seo_avg)">{{
              summary.scores?.seo_avg?.toFixed(1)
            }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="GEO 平均分">
            <el-tag type="success">{{
              summary.scores?.geo_avg?.toFixed(1)
            }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="严重问题">
            <el-tag type="danger">{{ summary.issues?.critical || 0 }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="警告问题">
            <el-tag type="warning">{{ summary.issues?.warning || 0 }}</el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div v-if="summary.top_issues?.length" class="top-issues">
          <h4>主要问题</h4>
          <ul>
            <li v-for="(issue, index) in summary.top_issues" :key="index">
              <el-tag size="small" :type="getIssueType(issue.severity)">{{
                issue.severity
              }}</el-tag>
              {{ issue.message }}
            </li>
          </ul>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";
import { ElMessage } from "element-plus";
import {
  Download,
  ArrowDown,
  Document,
  Grid,
  DocumentCopy,
  List,
  Loading,
} from "@element-plus/icons-vue";
import { reportExportApi, getReportSummary } from "@/api/modules/reportExport";

const props = defineProps<{
  reportId?: number;
  reportUrl?: string;
}>();

const loadingDialog = ref(false);
const summaryDialogVisible = ref(false);
const summary = ref<any>(null);

const exportFormatLabel = computed(() => {
  const formats: Record<string, string> = {
    pdf: "PDF",
    excel: "Excel",
    markdown: "Markdown",
    json: "JSON",
  };
  return formats[currentFormat.value] || "文件";
});

const currentFormat = ref("");

// 获取报告摘要
async function loadSummary() {
  try {
    const response = await getReportSummary(props.reportId || 0);
    summary.value = response.data;
    summaryDialogVisible.value = true;
  } catch (error) {
    ElMessage.error("获取报告摘要失败");
  }
}

// 处理导出
async function handleExport(format: string) {
  currentFormat.value = format;

  try {
    switch (format) {
      case "pdf":
        await exportPdf();
        break;
      case "excel":
        await exportExcel();
        break;
      case "markdown":
        await exportMarkdown();
        break;
      case "json":
        await exportJson();
        break;
    }
  } catch (error) {
    console.error("Export failed:", error);
  }
}

async function exportPdf() {
  loadingDialog.value = true;
  try {
    const blob = await reportExportApi.exportPdf(props.reportId || 0);
    const filename = `seo_audit_report_${props.reportId}_${Date.now()}.pdf`;
    reportExportApi.downloadBlob(blob, filename);
    ElMessage.success("PDF 报告导出成功");
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || "PDF 导出失败");
  } finally {
    loadingDialog.value = false;
  }
}

async function exportExcel() {
  loadingDialog.value = true;
  try {
    const blob = await reportExportApi.exportExcel(props.reportId || 0);
    const filename = `seo_audit_report_${props.reportId}_${Date.now()}.xlsx`;
    reportExportApi.downloadBlob(blob, filename);
    ElMessage.success("Excel 报告导出成功");
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || "Excel 导出失败");
  } finally {
    loadingDialog.value = false;
  }
}

async function exportMarkdown() {
  try {
    const response = await reportExportApi.exportMarkdown(props.reportId || 0);
    const content = response.data?.content || "";
    const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
    const filename = `seo_audit_report_${props.reportId}_${Date.now()}.md`;
    reportExportApi.downloadBlob(blob, filename);
    ElMessage.success("Markdown 报告导出成功");
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || "Markdown 导出失败");
  }
}

async function exportJson() {
  try {
    const response = await reportExportApi.exportJson(props.reportId || 0);
    const content = JSON.stringify(response.data, null, 2);
    const blob = new Blob([content], {
      type: "application/json;charset=utf-8",
    });
    const filename = `seo_audit_report_${props.reportId}_${Date.now()}.json`;
    reportExportApi.downloadBlob(blob, filename);
    ElMessage.success("JSON 报告导出成功");
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || "JSON 导出失败");
  }
}

// 工具函数
function getScoreType(score: number): string {
  if (!score) return "info";
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "danger";
}

function getIssueType(severity: string): string {
  const types: Record<string, string> = {
    critical: "danger",
    warning: "warning",
    suggestion: "info",
  };
  return types[severity] || "info";
}

// 暴露方法
defineExpose({
  loadSummary,
});
</script>

<style scoped>
.export-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px;
}

.export-loading .el-icon {
  font-size: 32px;
  color: #667eea;
  margin-bottom: 16px;
}

.export-loading p {
  margin: 0;
  color: #666;
}

.summary-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.top-issues {
  margin-top: 16px;
}

.top-issues h4 {
  margin: 0 0 12px 0;
}

.top-issues ul {
  margin: 0;
  padding-left: 20px;
}

.top-issues li {
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
