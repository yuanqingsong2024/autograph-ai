/**
 * 可信 GEO 闭环 Pinia Store
 *
 * 只缓存服务端事实（Campaign/Brand/Snapshot/QuestionSet/Run/Job/Asset/指标）。
 * 刷新或切换 Campaign 后按 campaign_id 重新拉取，不使用 localStorage 伪造业务状态。
 * 指标为 null 时保持"未测量"，不生成默认随机值。
 */
import { defineStore } from "pinia";
import { ref, computed } from "vue";
import {
  geoTrustedApi,
  type BrandDetail,
  type KnowledgeBase,
  type KnowledgeEntry,
  type KnowledgeRevision,
  type KnowledgeSource,
  type KnowledgeSnapshot,
  type QuestionSet,
  type GeoQuestion,
  type SamplingRun,
  type SamplingResult,
  type GenerationJob,
  type ContentAsset,
  type PublicationExecution,
  type MonitoringSchedule,
  type GEOMetrics,
  type ReportDetail,
} from "@/api/modules/geo_trusted";
import { createLogger } from "@/utils/logger";

const log = createLogger("geo-trusted");

export const useGeoTrustedStore = defineStore("geoTrusted", () => {
  // ==================== State ====================
  const currentCampaignId = ref<number | null>(null);
  const brands = ref<BrandDetail[]>([]);
  const knowledgeBases = ref<KnowledgeBase[]>([]);
  const entries = ref<KnowledgeEntry[]>([]);
  const revisions = ref<Record<number, KnowledgeRevision[]>>({});
  const sources = ref<KnowledgeSource[]>([]);
  const snapshots = ref<KnowledgeSnapshot[]>([]);
  const questionSets = ref<QuestionSet[]>([]);
  const questionSetQuestions = ref<Record<number, GeoQuestion[]>>({});
  const samplingRuns = ref<SamplingRun[]>([]);
  const samplingResults = ref<Record<number, SamplingResult[]>>({});
  const generationJobs = ref<GenerationJob[]>([]);
  const assets = ref<ContentAsset[]>([]);
  const publications = ref<PublicationExecution[]>([]);
  const monitoringSchedules = ref<MonitoringSchedule[]>([]);
  const metrics = ref<GEOMetrics | null>(null);
  const reports = ref<ReportDetail[]>([]);

  const loading = ref(false);
  const error = ref<string | null>(null);

  // ==================== Getters ====================
  const currentBrand = computed(() =>
    brands.value.find((b) => b.campaign.id === currentCampaignId.value) ?? null
  );

  const hasActiveBrand = computed(() => currentBrand.value !== null);

  // ==================== Actions ====================

  /** 切换当前 Campaign 并按 campaign_id 重新拉取服务端事实 */
  async function setCampaign(campaignId: number): Promise<void> {
    if (currentCampaignId.value === campaignId && brands.value.length > 0) {
      return;
    }
    currentCampaignId.value = campaignId;
    await Promise.all([
      fetchBrands(),
      fetchKnowledgeBases(campaignId),
      fetchQuestionSets(campaignId),
    ]);
  }

  async function fetchBrands(): Promise<void> {
    loading.value = true;
    error.value = null;
    try {
      const res = await geoTrustedApi.listBrands();
      brands.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取品牌失败:", err);
      error.value = (err as Error).message || "获取品牌失败";
    } finally {
      loading.value = false;
    }
  }

  async function fetchKnowledgeBases(campaignId: number): Promise<void> {
    try {
      const res = await geoTrustedApi.listKnowledgeBases(campaignId);
      knowledgeBases.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取知识库失败:", err);
    }
  }

  async function fetchEntries(baseId: number): Promise<void> {
    try {
      const res = await geoTrustedApi.listEntries(baseId);
      entries.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取条目失败:", err);
    }
  }

  async function fetchEntryDetail(entryId: number): Promise<KnowledgeRevision[]> {
    try {
      const detail = await geoTrustedApi.getEntry(entryId);
      revisions.value = { ...revisions.value, [entryId]: detail.revisions };
      return detail.revisions;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取条目详情失败:", err);
      return [];
    }
  }

  async function fetchSources(baseId: number): Promise<void> {
    try {
      const res = await geoTrustedApi.listSources(baseId);
      sources.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取来源失败:", err);
    }
  }

  async function fetchSnapshots(campaignId: number): Promise<KnowledgeSnapshot[]> {
    // 快照通过知识库获取；此处由视图按 baseId 调用 getSnapshot 或列表
    return snapshots.value;
  }

  async function fetchQuestionSets(campaignId: number): Promise<void> {
    try {
      const res = await geoTrustedApi.listQuestionSets(campaignId);
      questionSets.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取问题集失败:", err);
    }
  }

  async function fetchQuestionSetDetail(setId: number): Promise<GeoQuestion[]> {
    try {
      const detail = await geoTrustedApi.getQuestionSet(setId);
      questionSetQuestions.value = { ...questionSetQuestions.value, [setId]: detail.questions };
      return detail.questions;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取问题集详情失败:", err);
      return [];
    }
  }

  async function fetchSamplingRuns(campaignId: number): Promise<void> {
    try {
      const res = await geoTrustedApi.listSamplingRuns({ campaign_id: campaignId });
      samplingRuns.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取采样运行失败:", err);
    }
  }

  async function fetchSamplingRunResults(runId: number): Promise<SamplingResult[]> {
    try {
      const res = await geoTrustedApi.listSamplingResults(runId);
      samplingResults.value = { ...samplingResults.value, [runId]: res.items };
      return res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取采样结果失败:", err);
      return [];
    }
  }

  async function fetchGenerationJobs(campaignId: number): Promise<void> {
    try {
      const res = await geoTrustedApi.listGenerationJobs({ campaign_id: campaignId });
      generationJobs.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取生成任务失败:", err);
    }
  }

  async function fetchAssets(campaignId: number): Promise<void> {
    try {
      const res = await geoTrustedApi.listAssets({ campaign_id: campaignId });
      assets.value = res.items;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取资产失败:", err);
    }
  }

  async function fetchMetrics(campaignId: number, params: { baseline_run_id: number }): Promise<GEOMetrics | null> {
    try {
      const m = await geoTrustedApi.getMetrics(campaignId, params);
      metrics.value = m;
      return m;
    } catch (err) {
      log.error("[GeoTrustedStore] 获取指标失败:", err);
      return null;
    }
  }

  /** 清空本地缓存（切换用户/登出时调用） */
  function reset(): void {
    currentCampaignId.value = null;
    brands.value = [];
    knowledgeBases.value = [];
    entries.value = [];
    revisions.value = {};
    sources.value = [];
    snapshots.value = [];
    questionSets.value = [];
    questionSetQuestions.value = {};
    samplingRuns.value = [];
    samplingResults.value = {};
    generationJobs.value = [];
    assets.value = [];
    publications.value = [];
    monitoringSchedules.value = [];
    metrics.value = null;
    reports.value = [];
    error.value = null;
  }

  return {
    // State
    currentCampaignId,
    brands,
    knowledgeBases,
    entries,
    revisions,
    sources,
    snapshots,
    questionSets,
    questionSetQuestions,
    samplingRuns,
    samplingResults,
    generationJobs,
    assets,
    publications,
    monitoringSchedules,
    metrics,
    reports,
    loading,
    error,
    // Getters
    currentBrand,
    hasActiveBrand,
    // Actions
    setCampaign,
    fetchBrands,
    fetchKnowledgeBases,
    fetchEntries,
    fetchEntryDetail,
    fetchSources,
    fetchSnapshots,
    fetchQuestionSets,
    fetchQuestionSetDetail,
    fetchSamplingRuns,
    fetchSamplingRunResults,
    fetchGenerationJobs,
    fetchAssets,
    fetchMetrics,
    reset,
  };
});
