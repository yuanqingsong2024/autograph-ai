<template>
  <div class="geo-monitor page-background">
    <div class="page-track page-track--wide">
      <div class="page-container">
        <div class="main-content-area">
          <PageHeader
            title="AI 搜索监控"
            subtitle="追踪品牌在各 AI 搜索平台的引用情况"
            :icon="Aim"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 检查工具 -->
          <el-card class="check-card" shadow="never">
            <template #header>
              <span>快速检查</span>
            </template>
            <el-form inline>
              <el-form-item label="品牌名称">
                <!-- C-G6：品牌与「品牌档案」打通 —— 从品牌档案下拉选择，不再自由输入 -->
                <el-select
                  v-if="hasBrandProfiles"
                  v-model="checkForm.brand"
                  placeholder="选择品牌档案"
                  style="width: 220px"
                  data-testid="brand-select"
                  @keyup.enter="checkBrand"
                >
                  <el-option
                    v-for="b in activeBrandOptions"
                    :key="b.id"
                    :label="b.name"
                    :value="b.name"
                  />
                </el-select>
                <el-input
                  v-else
                  v-model="checkForm.brand"
                  placeholder="暂无品牌档案，可先输入名称"
                  style="width: 220px"
                  data-testid="brand-input-fallback"
                  @keyup.enter="checkBrand"
                />
              </el-form-item>
              <el-form-item label="平台">
                <el-select
                  v-model="checkForm.platform"
                  placeholder="选择平台"
                  style="width: 150px"
                >
                  <el-option label="全部平台" value="all" />
                  <el-option
                    v-for="p in selectablePlatformOptions"
                    :key="p.id"
                    :label="p.label"
                    :value="p.id"
                  />
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-tooltip
                  :disabled="!!checkForm.brand.trim()"
                  content="请先输入品牌名称"
                  placement="top"
                >
                  <span>
                    <el-button
                      type="primary"
                      :loading="checking"
                      :disabled="!checkForm.brand.trim()"
                      @click="checkBrand"
                    >
                      <el-icon><Search /></el-icon>
                      检查引用
                    </el-button>
                  </span>
                </el-tooltip>
              </el-form-item>
            </el-form>
            <!-- C-G8：空品牌禁用必须给可见原因，不能只靠 title/tooltip -->
            <div v-if="!checkForm.brand.trim()" class="check-hint">
              请先输入品牌名称，再点击「检查引用」。
            </div>
            <!-- C-G6：明确说明「监控页品牌」与「品牌档案 / 品牌追踪」的关系，避免两处各说一套 -->
            <div class="brand-source-note" data-testid="brand-source-note">
              <template v-if="loadingBrands">正在加载品牌档案…</template>
              <template v-else-if="hasBrandProfiles">
                品牌名称来自「品牌档案」（设置 ›
                品牌档案）。在这里选定品牌后即可快速检查其 AI 引用情况；
                如需长期趋势追踪，请到「品牌追踪」页面添加追踪项。
              </template>
              <template v-else>
                还没有可选的品牌档案。监控页的品牌来自「品牌档案」，请先到「设置
                › 品牌档案」新建一个品牌档案，
                之后即可在此下拉选择；也可直接输入品牌名称做一次性检查。
              </template>
            </div>
          </el-card>

          <!-- 平台配置 -->
          <el-card class="platforms-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>AI 平台配置</span>
                <el-button size="small" @click="loadPlatforms">
                  <el-icon><Refresh /></el-icon>
                  刷新状态
                </el-button>
              </div>
            </template>
            <!-- C-S8：平台清单加载失败/为空时必须有可见文案，不能留白 -->
            <el-empty
              v-if="displayPlatforms.length === 0 && !loadingPlatforms"
              description="暂无可用 AI 平台"
              :image-size="60"
            >
              <el-button size="small" type="primary" @click="loadPlatforms"
                >重新加载</el-button
              >
            </el-empty>
            <div v-else-if="loadingPlatforms" class="loading-placeholder">
              <el-icon class="is-loading"><Loading /></el-icon> 加载中...
            </div>
            <div v-else class="platforms-grid">
              <div
                v-for="p in displayPlatforms"
                :key="p.id"
                class="platform-card"
                :class="{ disabled: p.status === 'coming_soon' }"
                :data-platform-id="p.id"
              >
                <div class="platform-icon">{{ getPlatformIcon(p.id) }}</div>
                <div class="platform-info">
                  <span class="platform-name">{{ p.name }}</span>
                  <!-- N15：归属方可见标注，Claude 只显示 Anthropic；字节跳动只挂在豆包上 -->
                  <span class="platform-provider"
                    >归属：{{ p.provider || "未标注" }}</span
                  >
                </div>
                <div class="platform-status">
                  <el-tag :type="getStatusType(p.status)" size="small">
                    {{ getStatusLabel(p.status) }}
                  </el-tag>
                </div>
              </div>
            </div>
          </el-card>

          <!-- 检查结果 -->
          <el-card v-if="checkResult" class="result-card" shadow="never">
            <template #header>
              <span>检查结果</span>
            </template>
            <div class="result-content">
              <div class="result-summary">
                <el-tag
                  :type="checkResult.mentioned ? 'success' : 'info'"
                  size="large"
                >
                  {{ checkResult.mentioned ? "✓ 发现引用" : "✗ 未发现引用" }}
                </el-tag>
                <span class="result-count">
                  共发现 {{ checkResult.total_mentions }} 次提及
                </span>
              </div>
              <div v-if="checkResult.mentions?.length" class="mentions-list">
                <div
                  v-for="(m, index) in checkResult.mentions"
                  :key="index"
                  class="mention-item"
                >
                  <div class="mention-header">
                    <el-tag size="small" type="info">{{ m.query }}</el-tag>
                    <el-tag
                      :type="
                        m.sentiment === 'positive'
                          ? 'success'
                          : m.sentiment === 'negative'
                            ? 'danger'
                            : 'info'
                      "
                      size="small"
                    >
                      {{ m.sentiment }}
                    </el-tag>
                  </div>
                  <div class="mention-detail">
                    <span>位置: {{ m.position }}</span>
                    <a
                      v-if="m.url"
                      :href="m.url"
                      target="_blank"
                      class="mention-link"
                    >
                      查看原文
                    </a>
                  </div>
                </div>
              </div>
            </div>
          </el-card>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from "vue";
import { Aim, Search, Refresh, Loading } from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import { ElMessage } from "element-plus";
import { geoDashboard } from "@/api/modules/geoDashboard";
import {
  brandProfiles,
  type BrandProfileListItem,
} from "@/api/modules/brandProfiles";
import { extractApiErrorMessage } from "@/utils/api-error";
import { normalizePlatformAttribution } from "./platformAttribution";

const checking = ref(false);
const loadingPlatforms = ref(false);
const checkResult = ref<any>(null);
const platforms = ref<any[]>([]);
const loadingBrands = ref(false);
const brandOptions = ref<BrandProfileListItem[]>([]);
// C-S8：后端不可用/未配置时的兜底平台清单（与后端 /geo-dashboard/platforms 同源，
// 修 C-S8：原下拉硬编码 doubao/wenxin/qwen，而后端 id 为 wenxinyiyan/tongyi —— id 不匹配）
const platformFallback = [
  { id: "doubao", name: "豆包", provider: "字节跳动", status: "active" },
  { id: "wenxinyiyan", name: "文心一言", provider: "百度", status: "active" },
  { id: "tongyi", name: "通义千问", provider: "阿里云", status: "active" },
  { id: "kimi", name: "Kimi", provider: "月之暗面", status: "coming_soon" },
];

/**
 * N15：展示层统一走归属规范化 —— Claude 只归 Anthropic，字节跳动只归豆包。
 * 后端 `hailuoai`（name=Claude, provider=字节跳动）这类错标重复项在此被纠正/去重，
 * 保证页面不再出现「Claude 字节跳动 即将上线」与「Claude Anthropic 可用」并列。
 */
const displayPlatforms = computed(() =>
  normalizePlatformAttribution(platforms.value),
);

// 下拉可选项：优先用后端返回（id+name），失败/为空时用兜底清单
const selectablePlatformOptions = computed(() => {
  const fromApi = displayPlatforms.value
    .filter((p: any) => p && p.id)
    .map((p: any) => ({ id: p.id, label: p.name || p.id }));
  if (fromApi.length > 0) return fromApi;
  return platformFallback.map((p) => ({ id: p.id, label: p.name }));
});

// C-G6：监控页品牌下拉候选来自「品牌档案」（/brand-profiles），不再自由输入
const activeBrandOptions = computed(() =>
  brandOptions.value.filter((b) => b.status !== "archived"),
);
const hasBrandProfiles = computed(() => activeBrandOptions.value.length > 0);

const checkForm = reactive({
  brand: "Autograph",
  platform: "all",
});

const headerStats = computed(() => {
  const normalized = displayPlatforms.value.length
    ? displayPlatforms.value
    : platformFallback;
  return [
    {
      value: normalized.filter((p: any) => p.status === "active").length,
      label: "可用平台",
      type: "success",
    },
    {
      value: normalized.filter((p: any) => p.status === "coming_soon").length,
      label: "即将上线",
      type: "warning",
    },
  ];
});

function getPlatformIcon(id: string): string {
  const icons: Record<string, string> = {
    doubao: "🍅",
    wenxin: "🖌️",
    kimi: "🌙",
    claude: "🔮",
    yuanbao: "💎",
    spark: "✨",
    tiangong: "🏛️",
    metaso: "🔍",
    perplexity: "🔭",
  };
  return icons[id] || "🤖";
}

function getStatusType(status: string): string {
  const types: Record<string, string> = {
    active: "success",
    inactive: "warning",
    coming_soon: "info",
  };
  return types[status] || "info";
}

function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    active: "可用",
    inactive: "停用",
    coming_soon: "即将上线",
  };
  return labels[status] || status;
}

async function loadPlatforms() {
  loadingPlatforms.value = true;
  try {
    const res = await geoDashboard.getPlatforms();
    // 后端 BaseResponse 无 code 字段（仅 success/message/data），拦截器已在
    // success===false 时 reject ⇒ 走到此处即成功。原 `res.code === 200` 恒为 false。
    if (res) {
      platforms.value = res.data?.platforms || [];
    } else {
      // 非业务码：保留空态并提示，不留白
      platforms.value = [];
      ElMessage.warning("平台状态加载失败，展示兜底平台清单");
    }
  } catch {
    // C-S8：失败时降级到兜底清单，卡片仍有内容；错误提示由拦截器统一弹可读文案
    platforms.value = [];
  } finally {
    loadingPlatforms.value = false;
  }
}

/**
 * C-G6：加载「品牌档案」作为监控页品牌下拉的候选来源。
 *
 * 之前监控页品牌是自由文本输入，与 /geo/brands（品牌追踪）无任何关联说明，
 * 用户不知道两处品牌是不是一回事。现在改为从品牌档案下拉选择；
 * 加载失败时置空并让模板给出可见说明 + 手动重试入口（不留白、不静默）。
 */
async function loadBrandOptions() {
  loadingBrands.value = true;
  try {
    const res = await brandProfiles.list();
    brandOptions.value = res?.data || [];
    // 已有品牌档案时，默认选中第一个，避免用户还要多点一次
    if (!checkForm.brand || checkForm.brand === "Autograph") {
      const first = brandOptions.value.find((b) => b.status !== "archived");
      if (first) checkForm.brand = first.name;
    }
  } catch {
    brandOptions.value = [];
  } finally {
    loadingBrands.value = false;
  }
}

async function checkBrand() {
  if (!checkForm.brand.trim()) {
    ElMessage.warning("请先输入品牌名称");
    return;
  }
  checking.value = true;
  try {
    const res = await geoDashboard.checkBrand(
      checkForm.brand.trim(),
      checkForm.platform,
    );
    // 拦截器已在 success===false / 501 时 reject ⇒ 走到此处即成功（无 code 字段）
    if (res) {
      checkResult.value = res.data;
      if (!res.data?.mentioned) {
        ElMessage.info(`未发现「${checkForm.brand.trim()}」的引用`);
      }
    } else {
      // 兜底：拦截器之外的非 200 业务码也给出可读提示
      ElMessage.error(extractApiErrorMessage(res, "检查引用失败"));
    }
  } catch (error) {
    // 错误提示由拦截器 showFriendlyError 弹出；此处只确保 loading 复位
    console.error("检查失败:", error);
  } finally {
    checking.value = false;
  }
}

onMounted(() => {
  loadPlatforms();
  loadBrandOptions();
});
</script>

<style scoped lang="scss">
.geo-monitor {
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

/* C-G6：品牌来源说明 —— 用可见文字讲清「监控页品牌 ↔ 品牌档案 ↔ 品牌追踪」的关系 */
.brand-source-note {
  margin-top: 8px;
  padding: 8px 12px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-light);
  border-left: 3px solid var(--el-color-primary);
  border-radius: 4px;
}

.check-hint {
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-color-warning);
}

.loading-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

/* 平台网格 */
.platforms-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}

.platform-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: var(--el-fill-color-light);
  border-radius: 12px;
  transition: all 0.2s ease;

  &:hover:not(.disabled) {
    background: var(--el-fill-color);
  }

  &.disabled {
    opacity: 0.6;
  }
}

.platform-icon {
  font-size: 28px;
}

.platform-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.platform-name {
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.platform-provider {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 检查结果 */
.result-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.result-summary {
  display: flex;
  align-items: center;
  gap: 16px;
}

.result-count {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.mentions-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.mention-item {
  padding: 12px 16px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.mention-header {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.mention-detail {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.mention-link {
  color: var(--el-color-primary);
  text-decoration: none;

  &:hover {
    text-decoration: underline;
  }
}
</style>
