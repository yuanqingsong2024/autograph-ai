<template>
  <div class="geo-promotion page-background">
    <div class="page-track">
      <div class="geo-promotion__header">
        <div class="geo-promotion__title-wrapper">
          <h2 class="geo-promotion__title">GEO 推广工作台</h2>
          <el-tag
            v-if="store.hasActiveBrand"
            type="success"
            size="small"
            effect="light"
          >
            {{ store.currentBrand?.brand.canonical_name ?? "" }}
          </el-tag>
        </div>
        <div class="geo-promotion__header-actions">
          <el-select
            v-model="selectedCampaignId"
            placeholder="选择客户项目"
            filterable
            class="geo-promotion__campaign-select"
            data-testid="campaign-select"
            @change="onCampaignChange"
          >
            <el-option
              v-for="brand in store.brands"
              :key="brand.campaign.id"
              :label="
                (brand.campaign.client_name || brand.campaign.name) +
                ' · ' +
                brand.brand.canonical_name
              "
              :value="brand.campaign.id"
            />
            <template #empty>
              <div
                class="geo-promotion__campaign-empty"
                data-testid="campaign-empty"
              >
                <span>暂无客户项目</span>
                <el-button
                  link
                  type="primary"
                  size="small"
                  data-testid="campaign-empty-create"
                  @click="brandDrawerOpen = true"
                  >新建品牌档案</el-button
                >
              </div>
            </template>
          </el-select>
          <BrandHub
            v-if="ready && store.currentBrand"
            :key="store.currentBrand.campaign.id"
            :campaign="store.currentBrand.campaign.id"
            :brand="store.currentBrand.brand.canonical_name"
            @open="openHubItem"
          />
          <BrandPortfolio
            :ready="ready"
            @jump="jump"
            @create="brandDrawerOpen = true"
          />
          <el-button v-if="store.currentBrand" @click="editClient"
            >客户资料</el-button
          >
          <el-button
            type="primary"
            data-testid="create-brand-btn"
            @click="brandDrawerOpen = true"
            >新建品牌档案</el-button
          >
        </div>
      </div>

      <p v-if="!ready" class="starter" role="status">正在加载项目…</p>
      <el-alert
        v-if="store.error"
        :title="store.error"
        type="error"
        show-icon
        closable
        class="geo-promotion__error"
      />

      <el-button
        v-if="ready && store.error && !store.currentBrand"
        @click="loadProjects"
        >重试加载项目</el-button
      >
      <p v-if="store.currentBrand" class="project-context">
        {{
          store.currentBrand.campaign.client_name ||
          store.currentBrand.campaign.name
        }}
        · 项目 #{{ store.currentCampaignId }} ·
        {{ store.currentBrand.brand.website_url || "未填官网" }}
      </p>
      <section
        v-if="ready && !store.currentBrand && !store.error"
        class="starter"
      >
        <strong>第一次使用？先准备一个品牌和一份可核实的资料。</strong>
        <p>先建立品牌，下一步将引导你添加来源和两条可核实的事实。</p>
        请点击上方「新建品牌档案」开始。
      </section>
      <div v-else-if="ready && store.currentBrand" class="starter">
        <button type="button" :aria-expanded="guide" @click="toggleGuide">
          {{ guide ? "收起" : "展开" }}操作指引
        </button>
        <div v-if="guide">
          <progress aria-label="首篇创作进度" :value="guideStep" max="3" />
          <p v-if="loadingGuide" role="status">正在核对创作进度…</p>
          <template v-else>
            <p>首篇创作 · {{ guideStep }} / 3 · {{ guideHints[guideStep] }}</p>
            <button
              type="button"
              @click="
                activeTab = tabs[guideStep];
                onTabChange();
              "
            >
              下一步：{{ guideLabels[guideStep] }}
            </button>
            <button type="button" @click="refreshGuide">刷新进度</button>
          </template>
          <p v-if="activeTab !== tabs[guideStep]">
            当前页：{{ guideHints[tabs.indexOf(activeTab)] }}
          </p>
        </div>
      </div>
      <el-tabs
        v-if="ready && store.currentBrand"
        :key="store.currentCampaignId ?? 'empty'"
        v-model="activeTab"
        class="geo-promotion__tabs"
        @tab-change="onTabChange"
      >
        <el-tab-pane label="品牌知识" name="knowledge">
          <KnowledgeWorkspace
            v-if="activeTab === 'knowledge'"
            @snapshot="refreshGuide"
          />
        </el-tab-pane>
        <el-tab-pane label="可见度诊断" name="diagnosis">
          <DiagnosisWorkspace v-if="activeTab === 'diagnosis'" />
        </el-tab-pane>
        <el-tab-pane label="内容生产" name="generation">
          <GenerationWorkspace
            v-if="activeTab === 'generation'"
            :key="
              String(route?.query?.batch ?? '') +
              ':' +
              String(route?.query?.repair ?? '') +
              ':' +
              hubVisit
            "
            @prepare="jump(store.currentBrand.campaign.id, $event)"
          />
        </el-tab-pane>
        <el-tab-pane label="内容资产" name="assets">
          <AssetWorkspace v-if="activeTab === 'assets'" />
        </el-tab-pane>
        <el-tab-pane label="效果监测" name="monitoring">
          <MonitoringWorkspace v-if="activeTab === 'monitoring'" />
        </el-tab-pane>
      </el-tabs>

      <BrandDrawer
        v-model:open="brandDrawerOpen"
        :brand="editingBrand"
        @saved="onBrandSaved"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  onMounted,
  onUnmounted,
  ref,
  watch,
} from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { geoTrustedApi } from "@/api/modules/geo_trusted";
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import type { BrandDetail } from "@/api/modules/geo_trusted";
import KnowledgeWorkspace from "./components/KnowledgeWorkspace.vue";
const DiagnosisWorkspace = defineAsyncComponent(
  () => import("./components/DiagnosisWorkspace.vue"),
);
const GenerationWorkspace = defineAsyncComponent(
  () => import("./components/GenerationWorkspace.vue"),
);
const AssetWorkspace = defineAsyncComponent(
  () => import("./components/AssetWorkspace.vue"),
);
const MonitoringWorkspace = defineAsyncComponent(
  () => import("./components/MonitoringWorkspace.vue"),
);
import BrandHub from "./components/BrandHub.vue";
import BrandPortfolio from "./components/BrandPortfolio.vue";
import BrandDrawer from "./components/BrandDrawer.vue";

const store = useGeoTrustedStore();
const route = useRoute();
const router = useRouter();
const tabs = ["knowledge", "diagnosis", "generation", "assets", "monitoring"];
const routeTab = () =>
  tabs.find((tab) => tab === route?.query?.tab) ?? "knowledge";
const activeTab = ref(routeTab());
const ready = ref(false);
const guide = ref(false);
const preference = "geo.guide.collapsed";
function toggleGuide() {
  guide.value = !guide.value;
  try {
    localStorage.setItem(preference, guide.value ? "0" : "1");
  } catch {
    /* 存储禁用时仅本页有效 */
  }
}
function showGuide() {
  try {
    return localStorage.getItem(preference) !== "1";
  } catch {
    return true;
  }
}
const guideLabels = [
  "核实资料",
  "冻结题集",
  "生成草稿",
  "审稿交付",
  "复测结果",
];
const guideHints = [
  "先创建知识库，添加来源与事实，审核通过后创建知识快照。行业文章需至少两条不同原文。",
  "创建问题集并录入客户真正关心的问题，确认后冻结。需要复盘时先建立基线。",
  "选快照、题集和问题。单篇用生成任务；批量生产和计划使用下方批次工具，不必重复提交。",
  "核对当前版本和引用后提交审核。批量交付请返回内容生产，打开客户交付与审核分工。",
  "选择已发布资产和同口径基线，安排复测。已交付的可比月报可在生产计划与复盘中转成任务。",
];
const loadingGuide = ref(false);
const guideStep = computed(() => {
  if (store.assets?.length) return 3;
  if (!store.snapshots?.length) return 0;
  if (!store.questionSets?.some((s) => s.status === "frozen")) return 1;
  return 2;
});
let guideRequest = 0;
async function refreshGuide() {
  const id = store.currentCampaignId;
  if (id == null || !guide.value || !ready.value || !store.currentBrand) return;
  const request = ++guideRequest;
  loadingGuide.value = true;
  try {
    await Promise.all([
      store.fetchSnapshots(id),
      store.fetchQuestionSets(id),
      store.fetchAssets(id),
    ]);
  } finally {
    if (request === guideRequest) loadingGuide.value = false;
  }
}
watch([guide, ready], () => {
  if (guide.value && ready.value) void refreshGuide();
});
const hubVisit = ref(0);
async function openHubItem(batch?: number, repair?: string) {
  const campaign = store.currentCampaignId;
  if (campaign === null || !active || !ready.value) return;
  const tab = batch ? "generation" : "knowledge";
  const query = {
    ...route.query,
    tab,
    campaign: String(campaign),
    batch: batch ? String(batch) : undefined,
    repair: batch ? repair : undefined,
  };
  if (
    batch &&
    route.query.batch === String(batch) &&
    route.query.repair === repair &&
    activeTab.value === tab
  )
    hubVisit.value++;
  await router.push({ query });
  if (active && campaign === store.currentCampaignId) activeTab.value = tab;
}
async function jump(id: number, tab: string) {
  if (!tabs.includes(tab)) return;
  if (!store.brands.some((b) => b.campaign.id === id))
    await store.fetchBrands();
  if (!active || !store.brands.some((b) => b.campaign.id === id)) {
    if (active) ElMessage.error("该品牌已不可用，请刷新");
    return;
  }
  activeTab.value = tab;
  guide.value = showGuide();
  if (store.currentCampaignId !== id) await onCampaignChange(id);
  else await onTabChange();
}
let active = true;
let change = 0;
onUnmounted(() => {
  active = false;
});

async function editClient() {
  const project = store.currentBrand?.campaign;
  if (!project) return;
  try {
    const { value } = await ElMessageBox.prompt(
      "客户名称会出现在新报告中，不改变已锁定的月报。",
      "客户资料",
      {
        inputValue: project.client_name || project.name,
        inputValidator: (v: string) =>
          (!!v?.trim() && v.trim().length <= 100) ||
          "请填写 1–100 字的客户名称",
      },
    );
    if (!active || store.currentCampaignId !== project.id) return;
    await geoTrustedApi.saveClient(project.id, value.trim());
    if (active) await store.fetchBrands();
  } catch (error) {
    if (error !== "cancel" && error !== "close")
      ElMessage.error("客户资料保存失败");
  }
}
const selectedCampaignId = ref<number | null>(null);
const brandDrawerOpen = ref(false);
const editingBrand = ref<BrandDetail | null>(null);

async function onCampaignChange(campaignId: number | null): Promise<void> {
  if (campaignId === null) return;
  const current = ++change;
  ready.value = false;
  selectedCampaignId.value = campaignId;
  await store.setCampaign(campaignId);
  if (!active || current !== change) return;
  ready.value = true;
  await onTabChange();
}

async function onBrandSaved(detail: BrandDetail): Promise<void> {
  if (!editingBrand.value) {
    guide.value = true;
    activeTab.value = "knowledge";
  }
  editingBrand.value = null;
  // 刷新顶部 Campaign 下拉与品牌列表，并选中新 Campaign
  await store.fetchBrands();
  if (active) await onCampaignChange(detail.campaign.id);
}

async function onTabChange(): Promise<void> {
  const campaignId = store.currentCampaignId;
  if (campaignId === null) return;
  if (!ready.value || !active) return;
  if (
    router &&
    (route.query.tab !== activeTab.value ||
      route.query.campaign !== String(campaignId))
  ) {
    void router.replace({
      query: {
        ...route.query,
        repair:
          route.query.campaign === String(campaignId) &&
          activeTab.value === "generation"
            ? route.query.repair
            : undefined,
        batch:
          route.query.campaign === String(campaignId) &&
          activeTab.value === "generation"
            ? route.query.batch
            : undefined,
        tab: activeTab.value,
        campaign: String(campaignId),
      },
    });
  }
}

onMounted(loadProjects);
async function loadProjects() {
  ready.value = false;
  const previous = store.currentCampaignId;
  store.reset?.();
  await store.fetchBrands();
  if (!active) return;
  const requested = Number(route?.query?.campaign ?? previous);
  const target =
    store.brands.find((b) => b.campaign.id === requested) ?? store.brands[0];
  guide.value = showGuide();
  if (target) await onCampaignChange(target.campaign.id);
  else ready.value = true;
}

watch(
  () => [route?.query?.tab, route?.query?.campaign],
  () => {
    if (!active) return;
    activeTab.value = routeTab();
    const id = Number(route?.query?.campaign);
    if (
      store.currentCampaignId !== id &&
      store.brands.some((b) => b.campaign.id === id)
    ) {
      void onCampaignChange(id);
    } else if (
      ready.value &&
      route?.query?.campaign !== String(store.currentCampaignId)
    ) {
      void onTabChange();
    }
  },
);

// 外部切换 Campaign 时同步下拉框
watch(
  () => store.currentCampaignId,
  (id) => {
    if (id !== null) selectedCampaignId.value = id;
  },
);
</script>

<style scoped>
.geo-promotion {
  /* width/padding owned by .page-track */
  width: 100%;
  max-width: none;
  padding: 0;
}
.geo-promotion__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.geo-promotion__title-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
}
.geo-promotion__title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}
.geo-promotion__header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.starter {
  margin: 10px 0;
  padding: 12px;
  border-radius: 8px;
  background: var(--el-fill-color-light);
  line-height: 1.6;
}
.starter button:not(.el-button) {
  background: transparent;
  border: none;
  color: var(--el-color-primary);
  padding: 6px;
  cursor: pointer;
}
.starter button[aria-current="step"] {
  font-weight: 700;
  text-decoration: underline;
}
.starter button:focus-visible {
  outline: 2px solid var(--el-color-primary);
}
.geo-promotion__title-wrapper,
.geo-promotion__header-actions {
  min-width: 0;
  max-width: 100%;
}
.geo-promotion__title-wrapper {
  flex-wrap: wrap;
}
.project-context {
  overflow-wrap: anywhere;
}
@media (max-width: 600px) {
  .geo-promotion__header-actions {
    gap: 8px;
    width: 100%;
  }
  .geo-promotion__header-actions .geo-promotion__campaign-select {
    width: 100%;
  }
  .geo-promotion__header-actions :deep(.el-button) {
    margin-left: 0;
    min-height: 40px;
  }
  .starter button:not(.el-button) {
    min-height: 42px;
  }
}
.geo-promotion__campaign-select {
  width: 260px;
}
.geo-promotion__campaign-empty {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.geo-promotion__error {
  margin-bottom: 16px;
}
.geo-promotion__tabs {
  min-height: calc(100vh - 200px);
}
</style>
