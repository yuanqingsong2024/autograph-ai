<template>
  <div class="import-selector">
    <el-card class="selector-card">
      <template #header>
        <div class="card-header">
          <span>从分析结果导入</span>
          <el-tag size="small" type="info">{{
            currentType === "seo" ? "SEO" : "GEO"
          }}</el-tag>
        </div>
      </template>

      <!-- 类型切换 -->
      <el-tabs v-model="currentType" class="type-tabs">
        <el-tab-pane label="SEO 分析" name="seo">
          <template #label>
            <span class="tab-label">
              <el-icon><Search /></el-icon>
              SEO 分析
            </span>
          </template>
        </el-tab-pane>
        <el-tab-pane label="GEO 分析" name="geo">
          <template #label>
            <span class="tab-label">
              <el-icon><Monitor /></el-icon>
              GEO 分析
            </span>
          </template>
        </el-tab-pane>
      </el-tabs>

      <!-- SEO 导入内容 -->
      <div v-if="currentType === 'seo'" class="import-content">
        <el-skeleton :loading="seoLoading" animated>
          <template #default>
            <div v-if="seoData" class="data-preview">
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item label="SEO 评分">
                  <el-tag :type="getScoreType(seoData.seo_score)" size="small">
                    {{ seoData.seo_score || "-" }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="关键词">
                  <div class="keyword-tags">
                    <el-tag
                      v-for="kw in (seoData.keywords || []).slice(0, 5)"
                      :key="kw"
                      size="small"
                      effect="plain"
                    >
                      {{ kw }}
                    </el-tag>
                    <span
                      v-if="(seoData.keywords || []).length > 5"
                      class="more"
                    >
                      +{{ seoData.keywords.length - 5 }}
                    </span>
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="优化建议">
                  <div class="suggestions">
                    <div
                      v-for="(s, i) in (seoData.suggestions || []).slice(0, 2)"
                      :key="i"
                      class="suggestion-item"
                    >
                      {{ Number(i) + 1 }}. {{ s }}
                    </div>
                    <span
                      v-if="(seoData.suggestions || []).length > 2"
                      class="more"
                    >
                      还有 {{ seoData.suggestions.length - 2 }} 条建议...
                    </span>
                  </div>
                </el-descriptions-item>
                <el-descriptions-item v-if="seoData.title_tag" label="标题">
                  {{ seoData.title_tag }}
                </el-descriptions-item>
              </el-descriptions>

              <div class="action-buttons">
                <el-button type="primary" @click="importSeoData">
                  <el-icon><Download /></el-icon>
                  导入到工作台
                </el-button>
                <el-button @click="refreshSeo">
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
              </div>
            </div>

            <el-empty v-else description="暂无 SEO 分析数据">
              <el-button type="primary" @click="goToSeo">
                去进行 SEO 分析
              </el-button>
            </el-empty>
          </template>
        </el-skeleton>
      </div>

      <!-- GEO 导入内容 -->
      <div v-if="currentType === 'geo'" class="import-content">
        <el-skeleton :loading="geoLoading" animated>
          <template #default>
            <div v-if="geoData" class="data-preview">
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item label="GEO 评分">
                  <el-tag :type="getScoreType(geoData.score)" size="small">
                    {{ geoData.score || "-" }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="实体数量">
                  {{ (geoData.entities || []).length }} 个
                </el-descriptions-item>
                <el-descriptions-item label="E-E-A-T 评分">
                  <div v-if="geoData.eeat_score" class="eeat-scores">
                    <span class="eeat-item"
                      >经验: {{ geoData.eeat_score.experience }}%</span
                    >
                    <span class="eeat-item"
                      >专业: {{ geoData.eeat_score.expertise }}%</span
                    >
                    <span class="eeat-item"
                      >权威: {{ geoData.eeat_score.authoritativeness }}%</span
                    >
                    <span class="eeat-item"
                      >可信: {{ geoData.eeat_score.trustworthiness }}%</span
                    >
                  </div>
                  <span v-else>-</span>
                </el-descriptions-item>
                <el-descriptions-item label="引用建议">
                  <div class="suggestions">
                    <div
                      v-for="(s, i) in (
                        geoData.citation_suggestions || []
                      ).slice(0, 2)"
                      :key="i"
                      class="suggestion-item"
                    >
                      {{ Number(i) + 1 }}. {{ s }}
                    </div>
                  </div>
                </el-descriptions-item>
              </el-descriptions>

              <div class="action-buttons">
                <el-button type="primary" @click="importGeoData">
                  <el-icon><Download /></el-icon>
                  导入到工作台
                </el-button>
                <el-button @click="refreshGeo">
                  <el-icon><Refresh /></el-icon>
                  刷新
                </el-button>
              </div>
            </div>

            <el-empty v-else description="暂无 GEO 分析数据">
              <el-button type="primary" @click="goToGeo">
                去进行 GEO 分析
              </el-button>
            </el-empty>
          </template>
        </el-skeleton>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { Search, Monitor, Download, Refresh } from "@element-plus/icons-vue";
import {
  getLatestSeoAnalysis,
  getLatestGeoAnalysis,
} from "@/api/modules/workspace";

const emit = defineEmits<{
  import: [data: { type: string; data: any }];
}>();

// 当前类型
const currentType = ref<"seo" | "geo">("seo");

// 加载状态
const seoLoading = ref(false);
const geoLoading = ref(false);

// 数据
const seoData = ref<any>(null);
const geoData = ref<any>(null);

// 获取评分类型
function getScoreType(score?: number): string {
  if (!score) return "info";
  if (score >= 80) return "success";
  if (score >= 60) return "warning";
  return "danger";
}

// 加载 SEO 数据
async function loadSeoData() {
  seoLoading.value = true;
  try {
    const res = await getLatestSeoAnalysis();
    // 后端 BaseResponse 成功字段是 status（code 是业务错误码），判 code===200 永远不进 success 分支
    if (res.status === "success" || res.success) {
      seoData.value = res.data;
    }
  } catch (error) {
    console.error("加载 SEO 数据失败:", error);
  } finally {
    seoLoading.value = false;
  }
}

// 加载 GEO 数据
async function loadGeoData() {
  geoLoading.value = true;
  try {
    const res = await getLatestGeoAnalysis();
    // 后端 BaseResponse 成功字段是 status（code 是业务错误码）
    if (res.status === "success" || res.success) {
      geoData.value = res.data;
    }
  } catch (error) {
    console.error("加载 GEO 数据失败:", error);
  } finally {
    geoLoading.value = false;
  }
}

// 刷新 SEO
function refreshSeo() {
  loadSeoData();
  ElMessage.success("已刷新");
}

// 刷新 GEO
function refreshGeo() {
  loadGeoData();
  ElMessage.success("已刷新");
}

// 导入 SEO 数据
function importSeoData() {
  if (seoData.value) {
    emit("import", { type: "seo", data: seoData.value });
    ElMessage.success("SEO 数据已导入");
  }
}

// 导入 GEO 数据
function importGeoData() {
  if (geoData.value) {
    emit("import", { type: "geo", data: geoData.value });
    ElMessage.success("GEO 数据已导入");
  }
}

// 跳转到 SEO 页面
function goToSeo() {
  window.location.href = "/seo/analyze";
}

// 跳转到 GEO 页面
function goToGeo() {
  window.location.href = "/geo/analyze";
}

// 初始化
onMounted(() => {
  loadSeoData();
  loadGeoData();
});
</script>

<style scoped>
.import-selector {
  width: 100%;
}

.selector-card {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.type-tabs {
  margin-bottom: 16px;
}

.tab-label {
  display: flex;
  align-items: center;
  gap: 6px;
}

.import-content {
  min-height: 200px;
}

.data-preview {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.keyword-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.more {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.suggestions {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.suggestion-item {
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.eeat-scores {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.eeat-item {
  font-size: 12px;
  padding: 2px 8px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
}

.action-buttons {
  display: flex;
  gap: 12px;
  margin-top: 8px;
}
</style>
