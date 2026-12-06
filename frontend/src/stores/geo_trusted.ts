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
    // Why：fetchQuestionSets 需先由 fetchBrands 建立 campaign→brand 映射才能解析
    // brand_id，二者有依赖，必须串行；不能塞进同一个 Promise.all（首次选择时
    // brands 仍为空 ⇒ fetchQuestionSets 解析不到品牌档案而空转）。
    await fetchBrands();
    await Promise.all([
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

  /**
   * 按 Campaign 拉取问题集。
   *
   * Why：后端 list 接口是 /geo-promotion/brands/{brand_id}/question-sets，
   * 形参是 **brand_id**；而所有调用方（setCampaign / DiagnosisWorkspace 冻结后刷新）
   * 手上只有 campaignId。此前直接把 campaignId 当 brand_id 传入，
   * 导致请求打到 /brands/{campaignId}/question-sets——
   * campaignId 恰好不等于 brandId 时命中「品牌不存在」(404)，
   * catch 静默吞掉，questionSets 被清空或保持旧值 ⇒ 冻结后表格不刷新（N5）。
   * 这里统一按 campaignId 解析出真实 brandId 再请求。
   */
  async function fetchQuestionSets(campaignId: number): Promise<void> {
    // 先解析该 Campaign 下的品牌档案 id（list 接口形参是 brand_id）
    const matchedBrand = brands.value.find(
      (b: BrandDetail) => b.campaign.id === campaignId
    );
    if (!matchedBrand) {
      log.warn(
        "[GeoTrustedStore] 未找到 Campaign 对应的品牌档案，跳过问题集拉取:",
        campaignId
      );
      questionSets.value = [];
      return;
    }
    try {
      const res = await geoTrustedApi.listQuestionSets(matchedBrand.brand.id);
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
