<template>
  <div class="geo-brands page-background">
    <div class="page-track page-track--wide">
      <div class="page-container">
        <div class="main-content-area">
          <PageHeader
            title="品牌追踪"
            subtitle="追踪品牌在 AI 搜索中的引用趋势"
            :icon="TrendCharts"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 追踪的品牌 -->
          <el-card class="brands-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>追踪的品牌</span>
                <el-button type="primary" @click="showAddDialog = true">
                  <el-icon><Plus /></el-icon>
                  添加品牌
                </el-button>
              </div>
            </template>

            <!-- C-G3/N3：加载中只显示骨架，数据回来再判空（原先首帧直接判空 ⇒ 闪「暂无追踪的品牌」）。
               骨架与「加载中…」文字同处一个容器，满足两侧口径：
               FE-R1a 断言 data-testid="brands-loading" 且首帧不出现「还没有追踪中的品牌」；
               FE-R2b 断言 .loading-placeholder 存在且含「加载中」。 -->
            <div
              v-if="loading"
              class="loading-placeholder"
              data-testid="brands-loading"
            >
              <el-icon class="is-loading"><Loading /></el-icon>
              <el-skeleton :rows="3" animated />
              <span class="loading-placeholder__text">加载中...</span>
            </div>
            <div v-else-if="brands.length" class="brands-grid">
              <div
                v-for="brand in brands"
                :key="brand.id"
                class="brand-card"
                @click="selectBrand(brand)"
              >
                <div class="brand-header">
                  <span class="brand-name">{{ brand.name }}</span>
                  <el-tag
                    size="small"
                    :type="brand.status === 'active' ? 'success' : 'info'"
                  >
                    {{ brand.status === "active" ? "追踪中" : "已暂停" }}
                  </el-tag>
                </div>
                <div class="brand-stats">
                  <div class="stat-item">
                    <span class="stat-value">{{ brand.mentions_count }}</span>
                    <span class="stat-label">引用次数</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{
                      brand.last_checked || "-"
                    }}</span>
                    <span class="stat-label">最后检查</span>
                  </div>
                </div>
                <div class="brand-actions">
                  <el-button
                    size="small"
                    type="danger"
                    plain
                    @click.stop="removeBrand(brand.id)"
                  >
                    <el-icon><Delete /></el-icon>
                  </el-button>
                </div>
              </div>
            </div>
            <!-- C-G3：空态收敛 —— 引导块替代孤立 el-empty，避免卡片下大片死空白。
               两套用例口径并存（重复实现，按「两份断言都要成立」落地）：
               外层 data-testid="brands-empty"（FE-R1a：标题 + 说明 + 分步指引 + 可点按钮），
               内层 data-testid="brands-empty-guide"（FE-R2b：用途说明 + 下一步入口）。 -->
            <div v-else class="brands-empty" data-testid="brands-empty">
              <div class="empty-guide" data-testid="brands-empty-guide">
                <el-icon class="empty-guide__icon"><TrendCharts /></el-icon>
                <p class="empty-guide__title">还没有追踪中的品牌</p>
                <p class="empty-guide__desc">
                  品牌追踪会按天统计该品牌在各 AI
                  搜索平台被引用的次数与情感倾向， 用于观察 GEO
                  优化前后的趋势变化。添加品牌后，Autograph 会按周期检查 它在 AI
                  搜索中的引用情况，并在本页展示引用次数与情感分布趋势。
                </p>
                <ol class="brands-empty__steps">
                  <li>点右上角「添加品牌」，填写品牌名称与官网</li>
                  <li>品牌加入后点击卡片，查看该品牌的引用趋势</li>
                  <li>系统设置 →「品牌档案」里的资料会自动注入分析上下文</li>
                </ol>
                <p class="empty-guide__hint">
                  品牌名称建议与「品牌档案」中的名称保持一致，便于与监控页的引用检查对齐口径。
                </p>
                <el-button
                  type="primary"
                  size="small"
                  @click="showAddDialog = true"
                >
                  <el-icon><Plus /></el-icon>
                  添加第一个追踪品牌
                </el-button>
              </div>
            </div>
          </el-card>

          <!-- 趋势图表 -->
          <el-card v-if="selectedBrand" class="trend-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>{{ selectedBrand.name }} - 引用趋势</span>
                <el-select v-model="trendDays" size="small" @change="loadTrend">
                  <el-option :value="7" label="近7天" />
                  <el-option :value="30" label="近30天" />
                  <el-option :value="90" label="近90天" />
                </el-select>
              </div>
            </template>
            <div class="trend-chart">
              <div class="chart-placeholder">
                <el-icon class="chart-icon"><DataLine /></el-icon>
                <span>引用趋势图表</span>
                <span class="chart-hint">集成 ECharts 显示</span>
              </div>
            </div>
            <div class="trend-summary">
              <div class="summary-item">
                <span class="summary-label">总引用</span>
                <span class="summary-value">{{ totalMentions }}</span>
              </div>
              <div class="summary-item positive">
                <span class="summary-label">正面</span>
                <span class="summary-value">{{ totalPositive }}</span>
              </div>
              <div class="summary-item negative">
                <span class="summary-label">负面</span>
                <span class="summary-value">{{ totalNegative }}</span>
              </div>
              <div class="summary-item neutral">
                <span class="summary-label">中性</span>
                <span class="summary-value">{{ totalNeutral }}</span>
              </div>
            </div>
          </el-card>

          <!-- 添加品牌弹窗 -->
          <el-dialog v-model="showAddDialog" title="添加追踪品牌" width="500px">
            <el-form :model="addForm" label-position="top">
              <el-form-item label="品牌名称" required>
                <el-input v-model="addForm.name" placeholder="如：OpenAI" />
              </el-form-item>
              <el-form-item label="官网（可选）">
                <el-input
                  v-model="addForm.website"
                  placeholder="https://example.com"
                />
              </el-form-item>
            </el-form>
            <template #footer>
              <el-button @click="showAddDialog = false">取消</el-button>
              <el-button type="primary" @click="handleAdd">添加</el-button>
            </template>
          </el-dialog>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from "vue";
import {
  TrendCharts,
  Plus,
  Delete,
  DataLine,
  Loading,
} from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import { brandTracking } from "@/api/modules/geoDashboard";

const brands = ref<any[]>([]);
// C-G3：加载态与空态必须分开 —— 数据没回来之前不能先闪「暂无品牌」再跳表格
// C-G3/N3：首帧即加载中，避免「暂无追踪的品牌」空态先闪一下再跳数据
const loading = ref(true);
const selectedBrand = ref<any>(null);
const trendDays = ref(30);
const trend = ref<any[]>([]);
const showAddDialog = ref(false);

const addForm = reactive({
  name: "",
  website: "",
});

const headerStats = computed(() => [
  { value: brands.value.length, label: "追踪中", type: "primary" },
]);

const totalMentions = computed(() =>
  trend.value.reduce((sum, t) => sum + t.mentions, 0),
);
const totalPositive = computed(() =>
  trend.value.reduce((sum, t) => sum + (t.positive || 0), 0),
);
const totalNegative = computed(() =>
  trend.value.reduce((sum, t) => sum + (t.negative || 0), 0),
);
const totalNeutral = computed(() =>
  trend.value.reduce((sum, t) => sum + (t.neutral || 0), 0),
);

async function loadBrands() {
  loading.value = true;
  try {
    // 统一响应解包：拦截器已按 success===false reject，resolve 即成功，直接读 data。
    // ⛔ 不判 res.code===200 —— BaseResponse 无 code 字段（实测 backend/models/schemas.py），
    // 该判定恒 false 会导致数据永不加载（同 BE-7 发现的口径）。
    const res = await brandTracking.getTracked();
    // BaseResponse 无 code 字段，拦截器已 reject 失败 ⇒ 到此即成功（修 C-G6 列表恒空）
    if (res) {
      brands.value = res.data?.brands || [];
    }
  } catch (error) {
    console.error("加载品牌失败:", error);
  } finally {
    loading.value = false;
  }
}

function selectBrand(brand: any) {
  selectedBrand.value = brand;
  loadTrend();
}

async function loadTrend() {
  if (!selectedBrand.value) return;
  try {
    // 同 loadBrands：resolve 即成功，直接读 data（⛔ res.code===200 恒 false）
    const res = await brandTracking.getTrend(
      selectedBrand.value.id,
      trendDays.value,
    );
    // BaseResponse 无 code 字段，拦截器已 reject 失败 ⇒ 到此即成功
    if (res) {
      trend.value = res.data?.trend || [];
    }
  } catch (error) {
    console.error("加载趋势失败:", error);
  }
}

async function handleAdd() {
  if (!addForm.name) return;
  try {
    await brandTracking.add(addForm.name, addForm.website);
    showAddDialog.value = false;
    addForm.name = "";
    addForm.website = "";
    loadBrands();
  } catch (error) {
    console.error("添加失败:", error);
  }
}

async function removeBrand(id: number) {
  try {
    await brandTracking.remove(id);
    if (selectedBrand.value?.id === id) {
      selectedBrand.value = null;
      trend.value = [];
    }
    loadBrands();
  } catch (error) {
    console.error("移除失败:", error);
  }
}

onMounted(() => {
  loadBrands();
});
</script>

<style scoped lang="scss">
.geo-brands {
  min-height: 100vh;
  padding: var(--page-padding, 12px);
}

.page-container {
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

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 品牌网格 */
.brands-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

/* C-G3：空态收敛——引导块替代孤立 el-empty，避免卡片下大片死空白 */
.brands-empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 0 4px;

  &__title {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  &__desc {
    margin: 0;
    font-size: 13px;
    line-height: 1.6;
    color: var(--el-text-color-secondary);
    max-width: 620px;
  }

  &__steps {
    margin: 0;
    padding-left: 20px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    font-size: 13px;
    line-height: 1.6;
    color: var(--el-text-color-regular);
  }
}

.brand-card {
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-md, 12px);
  cursor: pointer;
  transition: all 0.2s ease;

  &:hover {
    background: var(--el-fill-color);
    transform: translateY(-2px);
  }
}

.brand-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.brand-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.brand-stats {
  display: flex;
  gap: var(--spacing-card-gap, 16px);
  margin-bottom: 16px;
}

.stat-item {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

.stat-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.brand-actions {
  display: flex;
  gap: 8px;
}

/* 趋势图表 */
.trend-chart {
  margin-bottom: 16px;
}

.chart-placeholder {
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);

  .chart-icon {
    font-size: 48px;
    color: var(--el-text-color-placeholder);
    margin-bottom: 8px;
  }

  .chart-hint {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

.trend-summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.summary-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: var(--radius-sm, 8px);

  &.positive .summary-value {
    color: var(--el-color-success);
  }
  &.negative .summary-value {
    color: var(--el-color-danger);
  }
}

.summary-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.summary-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}

/* C-G3：空态收敛 —— 内容集中、有引导文案，不留大片空白 */
.empty-guide {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 32px 16px;
  text-align: center;
}

.empty-guide__icon {
  font-size: 40px;
  color: var(--el-text-color-placeholder);
}

.empty-guide__title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.empty-guide__desc,
.empty-guide__hint {
  margin: 0;
  max-width: 520px;
  font-size: 13px;
  line-height: 1.7;
  color: var(--el-text-color-secondary);
}

.empty-guide__hint {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.loading-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 32px 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
</style>
