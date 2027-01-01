<template>
  <div class="workspace page-background">
    <div class="page-track page-track--wide">
      <div class="workspace-container">
        <div class="main-content-area">
          <!-- 页面头部 -->
          <PageHeader
            title="内容工作台"
            subtitle="一站式内容生成、审核与发布"
            :icon="Target"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 来源选择标签 -->
          <div class="source-tabs">
            <div
              v-for="tab in sourceTabs"
              :key="tab.value"
              class="source-tab"
              :class="{ active: currentSource === tab.value }"
              @click="currentSource = tab.value"
            >
              <el-icon class="tab-icon"><component :is="tab.icon" /></el-icon>
              <span class="tab-label">{{ tab.label }}</span>
              <span class="tab-desc">{{ tab.desc }}</span>
            </div>
          </div>

          <!-- 主内容区域 -->
          <div class="workspace-main">
            <!-- 左侧：输入区域 -->
            <div class="input-section">
              <el-card class="input-card">
                <template #header>
                  <div class="card-header">
                    <span>内容输入</span>
                    <el-tag
                      v-if="currentSource !== 'manual'"
                      size="small"
                      type="info"
                    >
                      {{ getSourceLabel(currentSource) }}
                    </el-tag>
                  </div>
                </template>

                <!-- 手动输入 -->
                <div v-if="currentSource === 'manual'" class="manual-input">
                  <el-input
                    v-model="contentForm.title"
                    placeholder="输入标题（可选）"
                    clearable
                    class="title-input"
                  />
                  <el-input
                    v-model="contentForm.content"
                    type="textarea"
                    :rows="12"
                    placeholder="输入正文内容..."
                    resize="vertical"
                  />
                  <div class="input-hint">支持粘贴或输入要处理的内容文本</div>
                </div>

                <!-- 文件上传 -->
                <div v-else-if="currentSource === 'file'" class="file-upload">
                  <el-upload
                    drag
                    :action="uploadUrl"
                    :headers="uploadHeaders"
                    :show-file-list="false"
                    :on-success="handleUploadSuccess"
                    :on-error="handleUploadError"
                    accept=".txt,.md,.docx,.pdf"
                    multiple
                  >
                    <el-icon class="upload-icon"><UploadFilled /></el-icon>
                    <div class="upload-text">
                      拖拽文件到此处，或<em>点击上传</em>
                    </div>
                    <template #tip>
                      <div class="upload-tip">
                        支持 TXT、Markdown、DOCX、PDF 格式
                      </div>
                    </template>
                  </el-upload>

                  <!-- A-S5：上传成功后必须把文件正文回显出来。
                     原先只把 contentForm.content 写进内存，正文框在 file 分支根本没渲染，
                     导致「上传成功」但看不到任何文本、点文件名无反应。 -->
                  <div v-if="uploadedFileName" class="uploaded-file-row">
                    <el-icon><Document /></el-icon>
                    <span class="uploaded-file-name">{{
                      uploadedFileName
                    }}</span>
                    <el-tag size="small" type="success">已载入正文</el-tag>
                    <el-button text size="small" @click="clearUploadedFile"
                      >移除</el-button
                    >
                  </div>
                  <el-input
                    v-if="currentSource === 'file'"
                    v-model="contentForm.content"
                    type="textarea"
                    :rows="10"
                    placeholder="文件正文将自动载入此处，可编辑后处理"
                    resize="vertical"
                    class="file-content-area"
                  />
                  <div v-if="!uploadedFileName" class="input-hint">
                    上传文件后，正文会自动载入上方文本框
                  </div>
                </div>

                <!-- SEO 导入 -->
                <div v-else-if="currentSource === 'seo'" class="seo-import">
                  <el-empty description="从 SEO 分析页面导入" :image-size="80">
                    <template #image>
                      <div class="import-illustration">
                        <el-icon><DataLine /></el-icon>
                      </div>
                    </template>
                    <el-button type="primary" @click="importFromSeo">
                      从 SEO 分析导入
                    </el-button>
                  </el-empty>
                  <div v-if="seoData" class="imported-data">
                    <el-descriptions :column="1" border size="small">
                      <el-descriptions-item label="关键词">
                        {{ seoData.keywords?.join(", ") || "-" }}
                      </el-descriptions-item>
                      <el-descriptions-item label="SEO 评分">
                        {{ seoData.seoScore || "-" }}
                      </el-descriptions-item>
                      <el-descriptions-item label="优化建议">
                        {{ seoData.suggestions?.slice(0, 2).join("；") || "-" }}
                      </el-descriptions-item>
                    </el-descriptions>
                  </div>
                </div>

                <!-- GEO 导入 -->
                <div v-else-if="currentSource === 'geo'" class="geo-import">
                  <el-empty description="从 GEO 分析页面导入" :image-size="80">
                    <template #image>
                      <div class="import-illustration">
                        <el-icon><Monitor /></el-icon>
                      </div>
                    </template>
                    <el-button type="primary" @click="importFromGeo">
                      从 GEO 分析导入
                    </el-button>
                  </el-empty>
                  <div v-if="geoData" class="imported-data">
                    <el-descriptions :column="1" border size="small">
                      <el-descriptions-item label="实体信息">
                        {{ geoData.entities?.length || 0 }} 个
                      </el-descriptions-item>
                      <el-descriptions-item label="GEO 评分">
                        {{ geoData.score || "-" }}
                      </el-descriptions-item>
                      <el-descriptions-item label="引用建议">
                        {{
                          geoData.citationSuggestions?.slice(0, 2).join("；") ||
                          "-"
                        }}
                      </el-descriptions-item>
                    </el-descriptions>
                  </div>
                </div>
              </el-card>
            </div>

            <!-- 右侧：配置区域 -->
            <div class="config-section">
              <!-- 品牌选择 -->
              <BrandSelector v-model="selectedBrand" />

              <!-- 平台选择 -->
              <PlatformSelector v-model="selectedPlatforms" />

              <!-- 审核模式 -->
              <AuditModeSelector v-model="auditMode" />

              <!-- 操作按钮 -->
              <div class="action-buttons">
                <el-button
                  type="primary"
                  size="large"
                  :loading="processing"
                  @click="handleProcess"
                >
                  <el-icon><MagicStick /></el-icon>
                  开始处理
                </el-button>
                <el-button size="large" @click="handleReset">
                  <el-icon><RefreshLeft /></el-icon>
                  重置
                </el-button>
              </div>
            </div>
          </div>

          <!-- 处理结果区域 -->
          <div v-if="result" class="result-section">
            <el-card class="result-card">
              <template #header>
                <div class="card-header">
                  <span>处理结果</span>
                  <el-tag
                    :type="result.status === 'success' ? 'success' : 'warning'"
                    size="small"
                  >
                    {{ result.status === "success" ? "已完成" : "待处理" }}
                  </el-tag>
                </div>
              </template>

              <!-- AI 审核结果 -->
              <div v-if="result.audit" class="audit-result">
                <!--
                A-S5：分数为 null 时**不显示分数**（接口没给真实分数）。
                绝不回落成 85 之类的常量，也不编一个假分数糊弄。
              -->
                <div class="audit-score">
                  <el-progress
                    v-if="result.audit.score !== null"
                    type="circle"
                    :percentage="result.audit.score"
                    :color="getScoreColor(result.audit.score)"
                    :width="100"
                  >
                    <template #default>
                      <span class="score-value">{{ result.audit.score }}</span>
                      <span class="score-label">内容质量分</span>
                    </template>
                  </el-progress>
                  <div v-else class="score-pending">
                    <span class="score-label">内容质量分</span>
                    <span class="score-pending-text">待审核接口返回</span>
                  </div>
                </div>

                <div class="audit-issues">
                  <div
                    v-for="issue in result.audit.issues"
                    :key="issue.id"
                    class="issue-item"
                    :class="`priority-${issue.priority}`"
                  >
                    <el-icon :class="getIssueIcon(issue.priority)">
                      <component :is="getIssueIcon(issue.priority)" />
                    </el-icon>
                    <span class="issue-text">{{ issue.message }}</span>
                  </div>
                </div>
              </div>

              <!-- 平台适配预览 -->
              <div v-if="result.adapted" class="adapted-preview">
                <el-tabs>
                  <el-tab-pane
                    v-for="platform in selectedPlatforms"
                    :key="platform"
                    :label="getPlatformLabel(platform)"
                    :name="platform"
                  >
                    <div class="preview-content">
                      <pre>{{ result.adapted[platform] }}</pre>
                    </div>
                  </el-tab-pane>
                </el-tabs>
              </div>
            </el-card>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * Workspace - 内容工作台主页面
 *
 * 功能：
 * - 多来源内容输入（手动/文件/SEO导入/GEO导入）
 * - 品牌选择
 * - 平台选择
 * - AI 审核模式
 * - 处理结果展示
 */
import { ref, reactive, computed, watch, onBeforeUnmount } from "vue";
import { ElMessage } from "element-plus";
import {
  EditPen,
  UploadFilled,
  DataLine,
  Monitor,
  MagicStick,
  RefreshLeft,
  Warning,
  CircleCheck,
  InfoFilled,
  Document,
  Aim as Target,
} from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import type { BrandProfileDetail } from "@/api/modules/brandProfiles";
import BrandSelector from "./components/BrandSelector.vue";
import PlatformSelector from "./components/PlatformSelector.vue";
import AuditModeSelector from "./components/AuditModeSelector.vue";
import {
  getLatestSeoAnalysis,
  getLatestGeoAnalysis,
  processContent,
} from "@/api/modules/workspace";
import { mapAuditResponseToQuality } from "@/utils/content-quality";
import { useUserStore } from "@/stores/user";

// 来源选项
const sourceTabs = [
  { value: "manual", label: "手动输入", desc: "直接输入内容", icon: EditPen },
  {
    value: "file",
    label: "文件上传",
    desc: "支持多种格式",
    icon: UploadFilled,
  },
  { value: "seo", label: "SEO 导入", desc: "从分析结果导入", icon: DataLine },
  { value: "geo", label: "GEO 导入", desc: "从分析结果导入", icon: Monitor },
];

// 当前来源
const currentSource = ref("manual");

// 内容表单
const contentForm = reactive({
  title: "",
  content: "",
});

// 选中的品牌
const selectedBrand = ref<(BrandProfileDetail & { words: string[] }) | null>(
  null,
);

// 选中的平台
const selectedPlatforms = ref<string[]>([]);

// 审核模式
const auditMode = ref<"strict" | "standard" | "lenient">("standard");

// 处理状态
const processing = ref(false);

// 处理结果
const result = ref<any>(null);

// SEO 导入数据
const seoData = ref<any>(null);

// GEO 导入数据
const geoData = ref<any>(null);

// 上传配置
const uploadUrl = "/api/v1/workspace/upload";
const userStore = useUserStore();
const uploadHeaders = computed(() => ({
  Authorization: userStore.token ? `Bearer ${userStore.token}` : "",
}));

// A-S5：记录已上传文件名，配合正文框回显文件内容
const uploadedFileName = ref("");
function clearUploadedFile() {
  uploadedFileName.value = "";
  contentForm.content = "";
}

// 头部统计
const headerStats = computed(() => [
  { value: "4", label: "来源类型", type: "primary" },
  { value: "3", label: "支持平台", type: "success" },
  { value: "3", label: "审核模式", type: "warning" },
]);

// 获取来源标签
function getSourceLabel(source: string): string {
  const labels: Record<string, string> = {
    manual: "手动输入",
    file: "文件上传",
    seo: "SEO 导入",
    geo: "GEO 导入",
  };
  return labels[source] || source;
}

// 获取平台标签
function getPlatformLabel(platform: string): string {
  const labels: Record<string, string> = {
    weibo: "微博",
    zhihu: "知乎",
    xiaohongshu: "小红书",
    douyin: "抖音",
    wechat: "微信公众号",
  };
  return labels[platform] || platform;
}

// 获取分数颜色
function getScoreColor(score: number): string {
  if (score >= 80) return "var(--color-success)";
  if (score >= 60) return "var(--color-warning)";
  return "var(--color-danger)";
}

// 获取问题图标
function getIssueIcon(priority: string) {
  const icons: Record<string, any> = {
    high: Warning,
    medium: InfoFilled,
    low: CircleCheck,
  };
  return icons[priority] || InfoFilled;
}

// A-G7：提示「一次只显示一条」+「切换来源时清除旧提示」。
// 根因：切到 SEO/GEO 标签会自动触发导入，各自弹 warning；ElMessage 默认堆叠且
// 切换不清除旧提示，于是「SEO 导入」黄条 + 「GEO 导入」黄条同时叠在页底。
// 做法：维护单个提示实例句柄，弹新提示前先 close 旧实例，保证任一时刻只有一条。
let sourceMessageHandler: { close: () => void } | null = null;
function showSingleMessage(
  type: "success" | "warning" | "info" | "error",
  message: string,
) {
  if (sourceMessageHandler) {
    sourceMessageHandler.close();
    sourceMessageHandler = null;
  }
  sourceMessageHandler = ElMessage({ type, message, grouping: false });
}
// 卸载时兜底关闭，避免离开页面后残留
onBeforeUnmount(() => {
  if (sourceMessageHandler) {
    sourceMessageHandler.close();
    sourceMessageHandler = null;
  }
});

// 文件上传成功：回显文件名 + 把正文载入文本框（A-S5）
function handleUploadSuccess(response: any) {
  uploadedFileName.value =
    response.data?.fileName || response.data?.filename || "已上传文件";
  contentForm.content = response.data?.content || "";
  showSingleMessage("success", "文件上传成功，正文已载入");
}

// 文件上传失败
function handleUploadError(error: any) {
  showSingleMessage("error", "文件上传失败：" + (error.message || "未知错误"));
}

// 从 SEO 导入
async function importFromSeo() {
  try {
    const res = await getLatestSeoAnalysis();
    const data = res?.data;
    if (!data) {
      showSingleMessage(
        "warning",
        "暂无 SEO 分析数据，请先到 SEO 分析页面完成分析",
      );
      return;
    }
    contentForm.title = data.title_tag || contentForm.title;
    contentForm.content = data.optimized_content || contentForm.content;
    seoData.value = {
      keywords: data.keywords || [],
      seoScore: data.seo_score,
      suggestions: data.suggestions || [],
    };
    if (!contentForm.content) {
      showSingleMessage("info", "已导入 SEO 分析数据，请补充正文内容");
    } else {
      showSingleMessage("success", "SEO 分析数据已导入");
    }
  } catch (error: any) {
    showSingleMessage("error", "导入失败：" + (error?.message || "未知错误"));
  }
}

// 从 GEO 导入
async function importFromGeo() {
  try {
    const res = await getLatestGeoAnalysis();
    const data = res?.data;
    if (!data) {
      showSingleMessage(
        "warning",
        "暂无 GEO 分析数据，请先到 GEO 分析页面完成分析",
      );
      return;
    }
    const suggestions =
      data.citationSuggestions ?? data.citation_suggestions ?? [];
    if (data.optimized_content) {
      contentForm.content = data.optimized_content;
    }
    geoData.value = {
      entities: data.entities || [],
      score: data.score,
      citationSuggestions: suggestions,
    };
    showSingleMessage("success", "GEO 分析数据已导入");
  } catch (error: any) {
    showSingleMessage("error", "导入失败：" + (error?.message || "未知错误"));
  }
}

// 处理内容
async function handleProcess() {
  if (!contentForm.content.trim()) {
    ElMessage.warning("请输入内容");
    return;
  }
  if (selectedPlatforms.value.length === 0) {
    ElMessage.warning("请选择至少一个发布平台");
    return;
  }

  processing.value = true;
  try {
    /**
     * A-S5 / A-G6：处理结果必须来自**真实接口**。
     *
     * 缺陷：score 原来写死 85 —— 4 段全文和 1 行短文本都返回 85，
     * 是常量而不是任何打分结果（红线：写死常量/恒定分数算不通过）。
     *
     * 现改为调用 POST /workspace/process（真实审核 + 适配），
     * 分数只取接口返回的 score 字段（见 utils/content-quality.ts）。
     * 接口没给分或给脏值 ⇒ score 为 null，页面隐藏分数而不是回落成常量；
     * 前端**不自行实现打分算法**——那只是把假分换个地方放。
     */
    const payload = {
      content: contentForm.content.trim(),
      title: contentForm.title || undefined,
      brand_id: selectedBrand.value?.id,
      forbidden_words: selectedBrand.value?.words,
      platforms: selectedPlatforms.value,
      audit_mode: auditMode.value,
    };
    const res: any = await processContent(payload);
    const data = res?.data ?? res;
    const quality = mapAuditResponseToQuality(data?.audit ?? data);

    result.value = {
      status: "success",
      audit: {
        score: quality.score,
        issues: quality.issues,
      },
      adapted: data?.adapted ?? {},
    };
    ElMessage.success("处理完成");
  } catch (error) {
    ElMessage.error("处理失败");
  } finally {
    processing.value = false;
  }
}

// 切换来源时自动加载对应分析数据
watch(currentSource, (source) => {
  if (source === "seo" && !seoData.value) {
    importFromSeo();
  } else if (source === "geo" && !geoData.value) {
    importFromGeo();
  }
});

// 重置
function handleReset() {
  contentForm.title = "";
  contentForm.content = "";
  uploadedFileName.value = "";
  selectedBrand.value = null;
  selectedPlatforms.value = [];
  auditMode.value = "standard";
  result.value = null;
  seoData.value = null;
  geoData.value = null;
}
</script>

<style scoped lang="scss">
.workspace {
  min-height: 100vh;
  /* width/padding owned by .page-track */
  padding: 0;
}

.workspace-container {
  /* width/padding owned by .page-track--wide */
  width: 100%;
  max-width: none;
  margin: 0;
}

.main-content-area {
  max-width: none;
  margin-left: 0;
  margin-right: 0;
  padding-left: 0;
  padding-right: 0;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: var(--page-gap, 12px);
}

/* 来源选择标签 */
.source-tabs {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.source-tab {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--radius-md, 12px);
  cursor: pointer;
  transition: all 0.25s ease;

  &:hover {
    border-color: var(--el-color-primary-light-7);
    transform: translateY(-2px);
  }

  &.active {
    border-color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }
}

.tab-icon {
  font-size: 28px;
  color: var(--el-color-primary);
  margin-bottom: 8px;
}

.tab-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 4px;
}

.tab-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 主内容区域 */
.workspace-main {
  display: grid;
  grid-template-columns: 1fr 400px;
  gap: 20px;
}

.input-section,
.config-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

/* 手动输入 */
.manual-input {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.title-input {
  margin-bottom: 8px;
}

.input-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: center;
}

/* 文件上传 */
.file-upload {
  padding: 20px;
}

.upload-icon {
  font-size: 48px;
  color: var(--el-color-primary);
  margin-bottom: 12px;
}

.upload-text {
  font-size: 14px;
  color: var(--el-text-color-regular);

  em {
    color: var(--el-color-primary);
    font-style: normal;
  }
}

.upload-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 8px;
}

/* 导入区域 */
.import-illustration {
  width: 80px;
  height: 80px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-color-primary-light-9);
  border-radius: 50%;

  .el-icon {
    font-size: 32px;
    color: var(--el-color-primary);
  }
}

.imported-data {
  margin-top: 16px;
}

/* 操作按钮 */
.action-buttons {
  display: flex;
  gap: 12px;

  .el-button {
    flex: 1;
  }
}

/* 结果区域 */
.result-section {
  margin-top: 20px;
}

.audit-result {
  display: flex;
  gap: 24px;
  align-items: flex-start;
}

.audit-score {
  flex-shrink: 0;
}

.score-value {
  font-size: 24px;
  font-weight: 700;
  display: block;
}

.score-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.audit-issues {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.issue-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: var(--radius-xs, 6px);
  font-size: 13px;

  &.priority-high {
    background: var(--el-color-danger-light-9);
    color: var(--el-color-danger);
  }

  &.priority-medium {
    background: var(--el-color-warning-light-9);
    color: var(--el-color-warning);
  }

  &.priority-low {
    background: var(--el-color-success-light-9);
    color: var(--el-color-success);
  }
}

.adapted-preview {
  margin-top: 16px;
}

.preview-content {
  max-height: 400px;
  overflow-y: auto;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);
  padding: 16px;

  pre {
    white-space: pre-wrap;
    word-wrap: break-word;
    font-family: inherit;
    font-size: 13px;
    line-height: 1.6;
    margin: 0;
  }
}

/* 响应式 */
@media (max-width: 1200px) {
  .workspace-main {
    grid-template-columns: 1fr;
  }

  .source-tabs {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .source-tabs {
    grid-template-columns: 1fr;
  }

  .audit-result {
    flex-direction: column;
    align-items: center;
  }
}
</style>
