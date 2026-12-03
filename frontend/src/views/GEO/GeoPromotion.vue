<template>
  <div class="geo-promotion page-background">

    <div class="page-track">

    <div class="geo-promotion__header">
      <div class="geo-promotion__title-wrapper">
        <h2 class="geo-promotion__title">可信 GEO 推广工作台</h2>
        <el-tag v-if="store.hasActiveBrand" type="success" size="small" effect="light">
          {{ store.currentBrand?.brand.canonical_name ?? "" }}
        </el-tag>
      </div>
      <div class="geo-promotion__header-actions">
        <el-select
          v-model="selectedCampaignId"
          placeholder="选择 Campaign"
          clearable
          filterable
          class="geo-promotion__campaign-select"
          data-testid="campaign-select"
          @change="onCampaignChange"
        >
          <el-option
            v-for="brand in store.brands"
            :key="brand.campaign.id"
            :label="brand.campaign.name"
            :value="brand.campaign.id"
          />
          <template #empty>
            <div class="geo-promotion__campaign-empty" data-testid="campaign-empty">
              <span>暂无 Campaign</span>
              <el-button
                link
                type="primary"
                size="small"
                data-testid="campaign-empty-create"
                @click="brandDrawerOpen = true"
              >新建品牌档案</el-button>
            </div>
          </template>
        </el-select>
        <el-button
          type="primary"
          data-testid="create-brand-btn"
          @click="brandDrawerOpen = true"
        >新建品牌档案</el-button>
      </div>
    </div>

    <el-alert
      v-if="store.error"
      :title="store.error"
      type="error"
      show-icon
      closable
      class="geo-promotion__error"
    />

    <el-tabs v-model="activeTab" class="geo-promotion__tabs" @tab-change="onTabChange">
      <el-tab-pane label="品牌知识" name="knowledge">
        <KnowledgeWorkspace v-if="activeTab === 'knowledge'" />
      </el-tab-pane>
      <el-tab-pane label="可见度诊断" name="diagnosis">
        <DiagnosisWorkspace v-if="activeTab === 'diagnosis'" />
      </el-tab-pane>
      <el-tab-pane label="内容生产" name="generation">
        <GenerationWorkspace v-if="activeTab === 'generation'" />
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
import { onMounted, ref, watch } from "vue";
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import type { BrandDetail } from "@/api/modules/geo_trusted";
import KnowledgeWorkspace from "./components/KnowledgeWorkspace.vue";
import DiagnosisWorkspace from "./components/DiagnosisWorkspace.vue";
import GenerationWorkspace from "./components/GenerationWorkspace.vue";
import AssetWorkspace from "./components/AssetWorkspace.vue";
import MonitoringWorkspace from "./components/MonitoringWorkspace.vue";
import BrandDrawer from "./components/BrandDrawer.vue";

const store = useGeoTrustedStore();
const activeTab = ref("knowledge");
const selectedCampaignId = ref<number | null>(null);
const brandDrawerOpen = ref(false);
const editingBrand = ref<BrandDetail | null>(null);

async function onCampaignChange(campaignId: number | null): Promise<void> {
  if (campaignId === null) return;
  await store.setCampaign(campaignId);
}

async function onBrandSaved(detail: BrandDetail): Promise<void> {
  editingBrand.value = null;
  // 刷新顶部 Campaign 下拉与品牌列表，并选中新 Campaign
  await store.fetchBrands();
  selectedCampaignId.value = detail.campaign.id;
  await store.setCampaign(detail.campaign.id);
}

async function onTabChange(): Promise<void> {
  // 切换视图时按需刷新服务端事实
  const campaignId = store.currentCampaignId;
  if (campaignId === null) return;
  if (activeTab.value === "diagnosis") {
    await store.fetchSamplingRuns(campaignId);
  } else if (activeTab.value === "assets") {
    await store.fetchAssets(campaignId);
  } else if (activeTab.value === "generation") {
    await store.fetchGenerationJobs(campaignId);
  }
}

onMounted(async () => {
  if (store.brands.length === 0) {
    await store.fetchBrands();
  }
  if (store.brands.length > 0 && selectedCampaignId.value === null) {
    selectedCampaignId.value = store.brands[0]?.campaign.id ?? null;
    if (selectedCampaignId.value !== null) {
      await store.setCampaign(selectedCampaignId.value);
    }
  }
});

// 外部切换 Campaign 时同步下拉框
watch(
  () => store.currentCampaignId,
  (id) => {
    if (id !== null) selectedCampaignId.value = id;
  }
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
