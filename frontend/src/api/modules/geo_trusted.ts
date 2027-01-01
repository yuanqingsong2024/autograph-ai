/**
 * 可信 GEO 闭环 API 客户端
 *
 * 对应后端 /api/v1/geo-promotion 全部端点。
 * 所有 DTO 使用 snake_case，与后端 Pydantic schema 保持一致。
 * 统一使用 client.ts 的 service 实例（自动附带 JWT + 错误处理）。
 */
import { request } from "@/api/client";

// ============================================================================
// 通用类型
// ============================================================================

/** 统一响应包装（对应后端 BaseResponse） */
export interface BaseResponse<T = unknown> {
  success: boolean;
  message: string;
  data: T | null;
  error_code?: string | null;
  request_id?: string | null;
}

/** 分页列表 */
export interface Paginated<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

// ============================================================================
// 品牌与 Campaign
// ============================================================================

export interface CampaignBrief {
  client_name?: string | null;
  id: number;
  name: string;
  status: string;
  locale: string;
  created_at: string;
}

export interface BrandProfile {
  id: number;
  user_id: number;
  canonical_name: string;
  website_url: string | null;
  locale: string;
  aliases: string[] | null;
  industry: string | null;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface BrandDetail {
  campaign: CampaignBrief;
  brand: BrandProfile;
}

export interface BrandCreatePayload {
  campaign_name: string;
  canonical_name: string;
  website_url?: string;
  locale?: string;
  aliases?: string[];
}

// ============================================================================
// 知识库
// ============================================================================

export interface KnowledgeBase {
  id: number;
  campaign_id: number;
  brand_profile_id: number;
  name: string;
  locale: string;
  status: string;
  created_at: string;
}

// ============================================================================
// 知识条目 / 修订 / 来源 / 快照
// ============================================================================

export type EntryType =
  | "brand_fact"
  | "product"
  | "service"
  | "case"
  | "qualification"
  | "prohibited_claim"
  | "competitor";

export type ReviewStatus =
  "draft" | "pending_review" | "approved" | "rejected" | "expired";

export interface KnowledgeEntry {
  id: number;
  knowledge_base_id: number;
  entry_key: string;
  entry_type: EntryType;
  title: string;
  is_active: boolean;
  created_at: string;
}

export interface KnowledgeRevision {
  id: number;
  entry_id: number;
  revision_no: number;
  content_hash: string;
  review_status: ReviewStatus;
  valid_from: string | null;
  expires_at: string | null;
  submitted_by?: number | null;
  reviewed_by?: number | null;
  submitted_at?: string | null;
  reviewed_at?: string | null;
  review_reason?: string | null;
  created_by: number;
  created_at: string;
}

export interface KnowledgeSource {
  id: number;
  knowledge_base_id: number;
  source_type: "url" | "file" | "manual_record";
  title: string;
  publisher: string | null;
  source_url: string | null;
  content_hash: string;
  created_at: string;
}

export interface KnowledgeSnapshot {
  id: number;
  campaign_id: number;
  knowledge_base_id: number;
  snapshot_hash: string;
  member_count: number;
  created_by: number;
  created_at: string;
}

// ============================================================================
// 问题集 / 问题
// ============================================================================

export type QuestionSetStatus = "draft" | "frozen" | "archived";

export interface QuestionSet {
  id: number;
  campaign_id: number;
  brand_profile_id: number;
  name: string;
  locale: string;
  version: number;
  status: QuestionSetStatus;
  set_hash: string | null;
  created_at: string;
}

export interface GeoQuestion {
  id: number;
  question_set_id: number;
  position: number;
  question_text: string;
  question_hash: string;
  locale: string;
  intent: string;
  target_entity: string | null;
  is_active: boolean;
  created_at: string;
}

// ============================================================================
// 采样 Run / Result / Evidence
// ============================================================================

export type SourceType =
  "model_api" | "manual_import" | "browser_automation" | "generic_web_search";

export const SOURCE_LABELS: Record<SourceType, string> = {
  // C-M2：文案映射唯一出口在 views/GEO/geoCopyLabels.ts（SAMPLE_SOURCE_LABELS）。
  // 这里保持与之一致，避免含英文 token 的旧写法回流。
  model_api: "模型接口采样",
  manual_import: "人工导入采样",
  browser_automation: "受控浏览器采样",
  generic_web_search: "通用网页搜索采样",
};

export type SamplingRunStatus =
  | "queued"
  | "running"
  | "succeeded"
  | "partial_failed"
  | "failed"
  | "cancelled"
  | "needs_user_action";

export type SamplingResultStatus =
  "succeeded" | "failed" | "cancelled" | "needs_user_action" | "unparseable";

export interface SamplingRun {
  baseline_run_id?: number | null;
  id: number;
  campaign_id: number;
  question_set_id: number;
  question_set_version: number;
  set_hash: string;
  source_type: SourceType;
  provider: string | null;
  platform: string | null;
  model: string | null;
  sample_label: string;
  purpose: string;
  status: SamplingRunStatus;
  window_start: string;
  window_end: string;
  total_count: number;
  succeeded_count: number;
  failed_count: number;
  error_code?: string | null;
  error_summary?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface EvidenceRef {
  id: number;
  evidence_type: string;
  content_hash: string;
  size_bytes: number;
  mime_type: string;
  retention_until: string;
}

export interface SamplingResult {
  id: number;
  run_id: number;
  question_id: number;
  source_type: SourceType;
  provider: string | null;
  platform: string | null;
  model: string | null;
  status: SamplingResultStatus;
  answer_text?: string | null;
  answer_hash?: string | null;
  brand_mentioned?: boolean | null;
  brand_rank?: number | null;
  has_parseable_citation?: boolean | null;
  verified_fact_correct: number;
  verified_fact_total: number;
  error_code?: string | null;
  error_summary?: string | null;
  sampled_at: string;
  created_at: string;
  evidence?: EvidenceRef[];
}

// ============================================================================
// 生成 Job / 资产 / 版本
// ============================================================================

export type GenerationType =
  "article" | "faq" | "product_comparison" | "video_script";

export const GENERATION_TYPE_LABELS: Record<GenerationType, string> = {
  article: "文章",
  faq: "FAQ",
  product_comparison: "产品对比",
  video_script: "视频脚本",
};

export type GenerationJobStatus =
  | "queued"
  | "running"
  | "succeeded"
  | "failed"
  | "cancelled"
  | "needs_user_action";

export interface GenerationJob {
  id: number;
  campaign_id: number;
  knowledge_snapshot_id: number;
  question_set_id: number;
  question_ids: number[];
  generation_type: GenerationType;
  status: GenerationJobStatus;
  quality_report: QualityReport | null;
  asset_id?: number | null;
  asset_version_id?: number | null;
  error_code?: string | null;
  error_summary?: string | null;
  created_at: string;
}

export interface QualityGate {
  passed: boolean;
  hits: Array<{
    paragraph?: string;
    revision_id?: number;
    source_id?: number;
    reason: string;
  }>;
}

// ============================================================================
// CORE-EEAT 审计结论（quality_report.core_eeat）
// 字段契约：architecture-core-eeat-接入方案.md §6.1 + backend-core-eeat-实现报告.md §B
// raw_score / final_score 仅在 scorer 实际输出时出现（缺省即缺省，禁止 0 冒充）
// ============================================================================

export type CoreEeatVerdict = "SHIP" | "FIX" | "BLOCK" | "UNDECIDED";

export type CoreEeatStatus =
  "DONE" | "DONE_WITH_CONCERNS" | "NEEDS_INPUT" | "BLOCKED";

export type CoreEeatScoreState = "SCORED" | "NOT_SCORED";

/** 否决项白名单（上游契约限定，白名单外由后端过滤） */
export type CoreEeatVetoItemId =
  "CORE-EEAT-C01" | "CORE-EEAT-R10" | "CORE-EEAT-T04";

/** 修复项（后端派生：run.items 中 state ∈ {fail, partial}，含否决项） */
export interface CoreEeatFixItem {
  id: string;
  state: "fail" | "partial";
  reason: string;
  source?: string | null;
}

/** 证据缺口（scorer 输出 gaps：unknown/na 项） */
export interface CoreEeatGap {
  id: string;
  reason: string;
}

/** 用户确认跳过 unknown 项的留痕（仅人审参考，不改变 run/scorer 输出） */
export interface CoreEeatSkipConfirmation {
  item_id: string;
  reason: string;
  confirmed_by: number | null;
  confirmed_at: string;
}

export interface CoreEeatReport {
  verdict: CoreEeatVerdict;
  status: CoreEeatStatus;
  score_state: CoreEeatScoreState;
  /** 仅在 scorer 输出 raw_overall_score 时出现；缺省=未出分，禁止 0 冒充 */
  raw_score?: number | null;
  /** 仅在 scorer 输出 final_overall_score 时出现；BLOCK/NOT_SCORED 无此键 */
  final_score?: number | null;
  cap_applied?: boolean | null;
  veto_items_failed: CoreEeatVetoItemId[];
  veto_count: number;
  fix_items: CoreEeatFixItem[];
  /** evidence_coverage 0–100 */
  coverage?: number | null;
  score_confidence: "high" | "medium" | "low" | "not_scored";
  score_interval?: [number, number] | null;
  dimension_coverage?: Record<string, number> | null;
  dimension_scores?: Record<string, number> | null;
  gaps?: CoreEeatGap[] | null;
  confidence_caveat?: string | null;
  /** 仅 #3（runtime 不可用）场景出现 */
  runtime_error?: string | null;
  skip_confirmations?: CoreEeatSkipConfirmation[] | null;
  profile: string;
  content_type: string;
  market: string;
  target: string;
  observed_at: string;
  run?: Record<string, unknown> | null;
  scorer_output?: Record<string, unknown> | null;
  /** 钉死上游版本与许可证（vendored v20.2.0, Apache-2.0） */
  upstream_version: string;
  license: string;
  catalog_version: string;
  schema_version: string;
}

export interface QualityReport {
  schema_version: number;
  rule_version: string;
  checked_at: string;
  overall_passed: boolean;
  gates: {
    fact_consistency: QualityGate;
    source_coverage: QualityGate;
    prohibited_claim: QualityGate;
    geo_structure: QualityGate;
  };
  /** CORE-EEAT 发布门禁结论（独立字段，不覆盖 gates）；未审计时为 null/缺省 */
  core_eeat?: CoreEeatReport | null;
}

export type AssetStatus =
  "draft" | "pending_review" | "approved" | "published" | "monitoring";

export interface AssetVersion {
  id: number;
  asset_id: number;
  version: number;
  title: string;
  content_hash: string;
  approval_status: string;
  knowledge_snapshot_hash?: string | null;
  quality_report?: QualityReport | null;
  approved_by?: number | null;
  approved_at?: string | null;
  review_reason?: string | null;
  created_at: string;
}

export interface ContentAsset {
  id: number;
  campaign_id: number;
  title: string;
  status: AssetStatus;
  current_version_id?: number | null;
  created_at: string;
  updated_at: string;
  versions?: AssetVersion[];
}

// ============================================================================
// 发布执行 / 监测 / 指标 / 报告
// ============================================================================

export type PublicationStatus =
  | "queued"
  | "publishing"
  | "published"
  | "failed"
  | "awaiting_manual_confirmation"
  | "recorded_only";

export interface PublicationExecution {
  id: number;
  asset_version_id: number;
  channel: string;
  status: PublicationStatus;
  platform_post_id?: string | null;
  publish_url?: string | null;
  attempt_count: number;
  next_attempt_at?: string | null;
  error_code?: string | null;
  error_summary?: string | null;
  published_at?: string | null;
  created_at: string;
}

export interface MonthlyIssue {
  id: number;
  period: string;
  schedule_id: number;
  run_id: number;
  status: string;
  reason?: string;
  attempts: number;
  report_id?: number;
  report_status?: string;
}

export interface MonitoringSchedule {
  interval_rule?: string;
  monthly_scope?: {
    url: string;
    modified_on: string;
    model: string;
    parser: string;
    set_version: number;
  } | null;
  id: number;
  asset_version_id: number;
  baseline_run_id: number;
  status: "active" | "paused" | "completed";
  next_run_at?: string | null;
  created_at: string;
}

export interface MetricValue {
  value: number | null;
  measured: boolean;
  numerator: number;
  denominator: number;
  excluded: number;
}

export interface GEOMetrics {
  campaign_id: number;
  baseline_run_id: number;
  retest_run_id?: number | null;
  source_type?: string | null;
  provider?: string | null;
  platform?: string | null;
  model?: string | null;
  window_start: string;
  window_end: string;
  question_set_hash: string;
  metrics: Record<string, MetricValue>;
  delta?: Record<string, number | null> | null;
}

export interface CostTotals {
  requests: number;
  runs: number;
  retests: number;
  retries: number;
  worker_retries: number;
  valid: number;
  failed: number;
  blocked_calls: number;
  unpriced: number;
  cost_usd: string | null;
  known_usd: string | null;
  per_valid_usd: string | null;
}

export interface SamplingCosts {
  campaign_id: number;
  brand_id: number;
  period: string;
  total: CostTotals;
  engines: Array<CostTotals & { name: string }>;
  budget: {
    month_usd: string | null;
    unit_usd: string | null;
    committed_usd: string;
    warning: boolean;
    blocked: boolean;
    overrun: boolean;
  };
}

export interface Outcomes {
  first_delivery_seconds: number | null;
  coverage: number | null;
  expected: number;
  valid: number;
  runs: number;
  downloads: number;
  reports: number;
  adoptions: number;
  paid_reports: number;
  next_month_cny_minor: number | null;
  cost_usd: string | null;
  known_cost_usd: string | null;
  unpriced_results: number;
}

export interface ReportDetail {
  downloaded?: boolean;
  adopted?: boolean;
  id: number;
  status: string;
  format: string;
  download_url?: string | null;
  error_code?: string | null;
  error_summary?: string | null;
  created_at: string;
}

// ============================================================================
// 品牌 API
// ============================================================================

export async function createBrand(
  payload: BrandCreatePayload,
): Promise<BrandDetail> {
  const res = await request.post<BaseResponse<BrandDetail>>(
    "/geo-promotion/brands",
    payload,
  );
  return res.data as BrandDetail;
}

export async function listBrands(params?: {
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<Paginated<BrandDetail>> {
  const res = await request.get<BaseResponse<Paginated<BrandDetail>>>(
    "/geo-promotion/brands",
    { params },
  );
  return res.data as Paginated<BrandDetail>;
}

export async function getBrand(brandId: number): Promise<BrandDetail> {
  const res = await request.get<BaseResponse<BrandDetail>>(
    `/geo-promotion/brands/${brandId}`,
  );
  return res.data as BrandDetail;
}

export async function updateBrand(
  brandId: number,
  payload: Record<string, unknown>,
  ifMatch?: string,
): Promise<BrandDetail> {
  const headers = ifMatch ? { "If-Match": ifMatch } : {};
  const res = await request.patch<BaseResponse<BrandDetail>>(
    `/geo-promotion/brands/${brandId}`,
    payload,
    { headers },
  );
  return res.data as BrandDetail;
}

// ============================================================================
// 知识库 API
// ============================================================================

export async function createKnowledgeBase(
  brandId: number,
  payload: { name: string; locale?: string },
): Promise<KnowledgeBase> {
  const res = await request.post<BaseResponse<KnowledgeBase>>(
    `/geo-promotion/brands/${brandId}/knowledge-bases`,
    payload,
  );
  return res.data as KnowledgeBase;
}

export async function listKnowledgeBases(
  brandId: number,
  params?: { status?: string; locale?: string },
): Promise<Paginated<KnowledgeBase>> {
  const res = await request.get<BaseResponse<Paginated<KnowledgeBase>>>(
    `/geo-promotion/brands/${brandId}/knowledge-bases`,
    { params },
  );
  return res.data as Paginated<KnowledgeBase>;
}

// ============================================================================
// 知识条目 API
// ============================================================================

export async function createEntry(
  baseId: number,
  payload: { entry_key: string; entry_type: EntryType; title: string },
): Promise<KnowledgeEntry> {
  const res = await request.post<BaseResponse<KnowledgeEntry>>(
    `/geo-promotion/knowledge-bases/${baseId}/entries`,
    payload,
  );
  return res.data as KnowledgeEntry;
}

export async function listEntries(
  baseId: number,
  params?: {
    entry_type?: EntryType;
    review_status?: ReviewStatus;
    limit?: number;
    offset?: number;
  },
): Promise<Paginated<KnowledgeEntry>> {
  const res = await request.get<BaseResponse<Paginated<KnowledgeEntry>>>(
    `/geo-promotion/knowledge-bases/${baseId}/entries`,
    { params },
  );
  return res.data as Paginated<KnowledgeEntry>;
}

export async function getEntry(
  entryId: number,
): Promise<{ entry: KnowledgeEntry; revisions: KnowledgeRevision[] }> {
  const res = await request.get<
    BaseResponse<{ entry: KnowledgeEntry; revisions: KnowledgeRevision[] }>
  >(`/geo-promotion/knowledge/entries/${entryId}`);
  return res.data as { entry: KnowledgeEntry; revisions: KnowledgeRevision[] };
}

export async function updateEntry(
  entryId: number,
  payload: Record<string, unknown>,
  ifMatch?: string,
): Promise<KnowledgeEntry> {
  const headers = ifMatch ? { "If-Match": ifMatch } : {};
  const res = await request.patch<BaseResponse<KnowledgeEntry>>(
    `/geo-promotion/knowledge/entries/${entryId}`,
    payload,
    { headers },
  );
  return res.data as KnowledgeEntry;
}

// ============================================================================
// 修订 API
// ============================================================================

export async function createRevision(
  entryId: number,
  payload: {
    content: string;
    valid_from?: string;
    expires_at?: string;
    source_ids?: number[];
  },
): Promise<KnowledgeRevision> {
  const res = await request.post<BaseResponse<KnowledgeRevision>>(
    `/geo-promotion/knowledge/entries/${entryId}/revisions`,
    payload,
  );
  return res.data as KnowledgeRevision;
}

export async function getRevision(
  revisionId: number,
): Promise<KnowledgeRevision> {
  const res = await request.get<BaseResponse<KnowledgeRevision>>(
    `/geo-promotion/knowledge/revisions/${revisionId}`,
  );
  return res.data as KnowledgeRevision;
}

export async function submitRevision(
  revisionId: number,
): Promise<KnowledgeRevision> {
  const res = await request.post<BaseResponse<KnowledgeRevision>>(
    `/geo-promotion/knowledge/revisions/${revisionId}/submit`,
    {},
  );
  return res.data as KnowledgeRevision;
}

export async function reviewRevision(
  revisionId: number,
  decision: "approve" | "reject",
  reason: string,
): Promise<KnowledgeRevision> {
  const res = await request.post<BaseResponse<KnowledgeRevision>>(
    `/geo-promotion/knowledge/revisions/${revisionId}/review`,
    { decision, reason },
  );
  return res.data as KnowledgeRevision;
}

export async function expireRevision(
  revisionId: number,
  reason: string,
): Promise<KnowledgeRevision> {
  const res = await request.post<BaseResponse<KnowledgeRevision>>(
    `/geo-promotion/knowledge/revisions/${revisionId}/expire`,
    { reason },
  );
  return res.data as KnowledgeRevision;
}

// ============================================================================
// 来源 API
// ============================================================================

export async function createSource(
  baseId: number,
  payload: {
    source_type: "url" | "file" | "manual_record";
    title: string;
    publisher?: string;
    source_url?: string;
    content_hash: string;
  },
): Promise<KnowledgeSource> {
  const res = await request.post<BaseResponse<KnowledgeSource>>(
    `/geo-promotion/knowledge-bases/${baseId}/sources`,
    payload,
  );
  return res.data as KnowledgeSource;
}

export async function listSources(
  baseId: number,
  params?: { source_type?: string; limit?: number; offset?: number },
): Promise<Paginated<KnowledgeSource>> {
  const res = await request.get<BaseResponse<Paginated<KnowledgeSource>>>(
    `/geo-promotion/knowledge-bases/${baseId}/sources`,
    { params },
  );
  return res.data as Paginated<KnowledgeSource>;
}

// ============================================================================
// 快照 API
// ============================================================================

export async function createSnapshot(
  baseId: number,
  revisionIds: number[],
): Promise<KnowledgeSnapshot> {
  const res = await request.post<BaseResponse<KnowledgeSnapshot>>(
    `/geo-promotion/knowledge-bases/${baseId}/snapshots`,
    { revision_ids: revisionIds },
  );
  return res.data as KnowledgeSnapshot;
}

export async function getSnapshot(
  snapshotId: number,
): Promise<KnowledgeSnapshot> {
  const res = await request.get<BaseResponse<KnowledgeSnapshot>>(
    `/geo-promotion/knowledge/snapshots/${snapshotId}`,
  );
  return res.data as KnowledgeSnapshot;
}

// ============================================================================
// 问题集 API
// ============================================================================

export async function createQuestionSet(
  brandId: number,
  payload: { name: string; locale?: string },
): Promise<QuestionSet> {
  const res = await request.post<BaseResponse<QuestionSet>>(
    `/geo-promotion/brands/${brandId}/question-sets`,
    payload,
  );
  return res.data as QuestionSet;
}

export async function listQuestionSets(
  brandId: number,
  params?: { status?: string; limit?: number; offset?: number },
): Promise<Paginated<QuestionSet>> {
  const res = await request.get<BaseResponse<Paginated<QuestionSet>>>(
    `/geo-promotion/brands/${brandId}/question-sets`,
    { params },
  );
  return res.data as Paginated<QuestionSet>;
}

export async function getQuestionSet(
  setId: number,
): Promise<QuestionSet & { questions: GeoQuestion[] }> {
  const res = await request.get<
    BaseResponse<QuestionSet & { questions: GeoQuestion[] }>
  >(`/geo-promotion/question-sets/${setId}`);
  return res.data as QuestionSet & { questions: GeoQuestion[] };
}

export async function createQuestion(
  setId: number,
  payload: {
    text: string;
    locale?: string;
    intent: string;
    target_entity?: string;
    position: number;
  },
): Promise<GeoQuestion> {
  const res = await request.post<BaseResponse<GeoQuestion>>(
    `/geo-promotion/question-sets/${setId}/questions`,
    payload,
  );
  return res.data as GeoQuestion;
}

export async function updateQuestion(
  questionId: number,
  payload: Record<string, unknown>,
): Promise<GeoQuestion> {
  const res = await request.patch<BaseResponse<GeoQuestion>>(
    `/geo-promotion/questions/${questionId}`,
    payload,
  );
  return res.data as GeoQuestion;
}

export async function freezeQuestionSet(setId: number): Promise<QuestionSet> {
  const res = await request.post<BaseResponse<QuestionSet>>(
    `/geo-promotion/question-sets/${setId}/freeze`,
    {},
  );
  return res.data as QuestionSet;
}

/**
 * 删除草稿问题集（C-G2 入口）。
 *
 * 后端 `DELETE /geo-promotion/question-sets/{setId}` 按状态分派：
 * - draft  → 硬删，返回 200 + `{ id, status: "deleted" }`
 * - frozen → 归档（软删），返回 200 + `status=archived`（页面用 archiveQuestionSet）
 * - archived → 409（已归档无需重复操作）
 *
 * 因此本函数只应由「草稿」行的删除按钮调用，两个按钮的语义与后端接口一一对应，
 * ⛔ 不存在点了报 405 / 409 的路径。
 */
export async function deleteQuestionSet(setId: number): Promise<void> {
  await request.delete<BaseResponse<{ id: number; status: string }>>(
    `/geo-promotion/question-sets/${setId}`,
  );
}

/**
 * 归档已冻结的问题集（C-G2：已冻结集补删除入口）。
 *
 * 同一个后端端点，frozen 状态走归档分支（frozen→archived）；
 * 归档后该集不再出现在新建追踪器/采样的可选冻结集里，但历史运行与结果保留。
 */
export async function archiveQuestionSet(setId: number): Promise<QuestionSet> {
  const res = await request.delete<BaseResponse<QuestionSet>>(
    `/geo-promotion/question-sets/${setId}`,
  );
  return res.data as QuestionSet;
}

/**
 * 删除采样运行（C-G2 入口）。
 *
 * 仅终态（cancelled / failed / succeeded）可在界面发起删除；排队中/运行中由后端 409 拒绝。
 * 后端契约：DELETE /geo-promotion/sampling/runs/{runId}
 */
export async function deleteSamplingRun(runId: number): Promise<void> {
  await request.delete<BaseResponse<null>>(
    `/geo-promotion/sampling/runs/${runId}`,
  );
}

// ============================================================================
// 采样 API
// ============================================================================

export async function createSamplingRun(payload: {
  campaign_id: number;
  question_set_id: number;
  source_type: SourceType;
  adapter_config_ref: string;
  purpose?: string;
}): Promise<SamplingRun> {
  const res = await request.post<BaseResponse<SamplingRun>>(
    "/geo-promotion/sampling/runs",
    payload,
  );
  return res.data as SamplingRun;
}

export async function getSamplingRun(runId: number): Promise<SamplingRun> {
  const res = await request.get<BaseResponse<SamplingRun>>(
    `/geo-promotion/sampling/runs/${runId}`,
  );
  return res.data as SamplingRun;
}

export async function listSamplingRuns(params?: {
  campaign_id?: number;
  status?: SamplingRunStatus;
  source_type?: SourceType;
  purpose?: string;
  limit?: number;
  offset?: number;
}): Promise<Paginated<SamplingRun>> {
  const res = await request.get<BaseResponse<Paginated<SamplingRun>>>(
    "/geo-promotion/sampling/runs",
    { params },
  );
  return res.data as Paginated<SamplingRun>;
}

export async function cancelSamplingRun(runId: number): Promise<SamplingRun> {
  const res = await request.post<BaseResponse<SamplingRun>>(
    `/geo-promotion/sampling/runs/${runId}/cancel`,
    {},
  );
  return res.data as SamplingRun;
}

export async function listSamplingResults(
  runId: number,
  params?: {
    status?: SamplingResultStatus;
    question_id?: number;
    limit?: number;
    offset?: number;
  },
): Promise<Paginated<SamplingResult>> {
  const res = await request.get<BaseResponse<Paginated<SamplingResult>>>(
    `/geo-promotion/sampling/runs/${runId}/results`,
    { params },
  );
  return res.data as Paginated<SamplingResult>;
}

export async function getSamplingResult(
  resultId: number,
): Promise<SamplingResult> {
  const res = await request.get<BaseResponse<SamplingResult>>(
    `/geo-promotion/sampling/results/${resultId}`,
  );
  return res.data as SamplingResult;
}

// ============================================================================
// 生成 / 资产 API
// ============================================================================

export async function createGenerationJob(payload: {
  campaign_id: number;
  knowledge_snapshot_id: number;
  question_ids: number[];
  generation_type: GenerationType;
  input_params?: Record<string, unknown>;
}): Promise<GenerationJob> {
  const res = await request.post<BaseResponse<GenerationJob>>(
    "/geo-promotion/generation/jobs",
    payload,
  );
  return res.data as GenerationJob;
}

export async function getGenerationJob(jobId: number): Promise<GenerationJob> {
  const res = await request.get<BaseResponse<GenerationJob>>(
    `/geo-promotion/generation/jobs/${jobId}`,
  );
  return res.data as GenerationJob;
}

export async function listGenerationJobs(params?: {
  campaign_id?: number;
  status?: GenerationJobStatus;
  limit?: number;
  offset?: number;
}): Promise<Paginated<GenerationJob>> {
  const res = await request.get<BaseResponse<Paginated<GenerationJob>>>(
    "/geo-promotion/generation/jobs",
    { params },
  );
  return res.data as Paginated<GenerationJob>;
}

export async function listAssets(params?: {
  campaign_id?: number;
  status?: AssetStatus;
  limit?: number;
  offset?: number;
}): Promise<Paginated<ContentAsset>> {
  const res = await request.get<BaseResponse<Paginated<ContentAsset>>>(
    "/geo-promotion/assets",
    { params },
  );
  return res.data as Paginated<ContentAsset>;
}

export async function getAsset(assetId: number): Promise<ContentAsset> {
  const res = await request.get<BaseResponse<ContentAsset>>(
    `/geo-promotion/assets/${assetId}`,
  );
  return res.data as ContentAsset;
}

export async function submitAssetForReview(
  assetId: number,
  versionId: number,
): Promise<ContentAsset> {
  const res = await request.post<BaseResponse<ContentAsset>>(
    `/geo-promotion/assets/${assetId}/review-submissions`,
    { version_id: versionId },
  );
  return res.data as ContentAsset;
}

export async function reviewAssetVersion(
  versionId: number,
  decision: "approve" | "reject",
  reason: string,
): Promise<AssetVersion> {
  const res = await request.post<BaseResponse<AssetVersion>>(
    `/geo-promotion/asset-versions/${versionId}/reviews`,
    { decision, reason },
  );
  return res.data as AssetVersion;
}

// ============================================================================
// 发布 API
// ============================================================================

export async function createPublication(payload: {
  asset_version_id: number;
  channel: string;
  config_ref?: string;
}): Promise<PublicationExecution> {
  const res = await request.post<BaseResponse<PublicationExecution>>(
    "/geo-promotion/publication-executions",
    payload,
  );
  return res.data as PublicationExecution;
}

export async function getPublication(
  executionId: number,
): Promise<PublicationExecution> {
  const res = await request.get<BaseResponse<PublicationExecution>>(
    `/geo-promotion/publication-executions/${executionId}`,
  );
  return res.data as PublicationExecution;
}

export async function confirmPublication(
  executionId: number,
  payload: { url?: string; evidence_id?: number; modified_on?: string },
): Promise<PublicationExecution> {
  const res = await request.post<BaseResponse<PublicationExecution>>(
    `/geo-promotion/publication-executions/${executionId}/confirm`,
    payload,
  );
  return res.data as PublicationExecution;
}

// ============================================================================
// 监测 / 指标 / 报告 API
// ============================================================================

export async function createMonitoringSchedule(payload: {
  asset_version_id: number;
  baseline_run_id: number;
  source_types: SourceType[];
  interval_rule: string;
  modified_on?: string;
  timezone?: string;
}): Promise<MonitoringSchedule> {
  const res = await request.post<BaseResponse<MonitoringSchedule>>(
    "/geo-promotion/monitoring/schedules",
    payload,
  );
  return res.data as MonitoringSchedule;
}

export async function listMonitoringSchedules(
  campaignId: number,
  params?: { status?: string; limit?: number; offset?: number },
): Promise<Paginated<MonitoringSchedule>> {
  const res = await request.get<BaseResponse<Paginated<MonitoringSchedule>>>(
    "/geo-promotion/monitoring/schedules",
    { params: { campaign_id: campaignId, ...params } },
  );
  return res.data as Paginated<MonitoringSchedule>;
}

export async function triggerRetest(scheduleId: number): Promise<SamplingRun> {
  const res = await request.post<BaseResponse<SamplingRun>>(
    `/geo-promotion/monitoring/schedules/${scheduleId}/run`,
    {},
  );
  return res.data as SamplingRun;
}

export async function getMetrics(
  campaignId: number,
  params: {
    baseline_run_id: number;
    retest_run_id?: number;
    source_type?: SourceType;
    provider?: string;
    platform?: string;
    model?: string;
  },
): Promise<GEOMetrics> {
  const res = await request.get<BaseResponse<GEOMetrics>>(
    `/geo-promotion/campaigns/${campaignId}/metrics`,
    { params },
  );
  return res.data as GEOMetrics;
}

export async function createReport(
  campaignId: number,
  payload: {
    run_ids: number[];
    filters?: Record<string, unknown>;
    format: "csv" | "json" | "html";
    competitors?: string[];
  },
): Promise<ReportDetail> {
  type ReportJob = Pick<ReportDetail, "id" | "status" | "created_at">;
  const res = await request.post<BaseResponse<ReportJob>>(
    `/geo-promotion/campaigns/${campaignId}/reports`,
    payload,
  );
  // 创建接口只返回任务摘要；详情轮询前也要能渲染格式列。
  return { ...res.data, format: payload.format };
}

export async function listSnapshots(id: number): Promise<KnowledgeSnapshot[]> {
  const res = await request.get<BaseResponse<KnowledgeSnapshot[]>>(
    `/geo-promotion/campaigns/${id}/snapshots`,
  );
  return res.data ?? [];
}

export async function listPublications(
  id: number,
): Promise<PublicationExecution[]> {
  const res = await request.get<BaseResponse<PublicationExecution[]>>(
    `/geo-promotion/campaigns/${id}/publications`,
  );
  return res.data ?? [];
}

export async function saveClient(id: number, client_name: string) {
  await request.patch(`/geo-promotion/campaigns/${id}/client`, { client_name });
}

export async function samplingCosts(id: number) {
  const res = await request.get<BaseResponse<SamplingCosts>>(
    `/geo-promotion/campaigns/${id}/costs`,
  );
  return res.data;
}

export async function setBudget(
  id: number,
  month_usd: string,
  unit_usd: string,
) {
  const res = await request.put<BaseResponse<SamplingCosts>>(
    `/geo-promotion/campaigns/${id}/budget`,
    { month_usd, unit_usd },
  );
  return res.data;
}

export async function outcomes(id: number) {
  const res = await request.get<BaseResponse<Outcomes>>(
    `/geo-promotion/campaigns/${id}/outcomes`,
  );
  return res.data;
}

export async function confirmOutcome(
  id: number,
  report: number,
  action: "adopt" | "payment",
  receipt?: string,
) {
  await request.post(
    `/geo-promotion/campaigns/${id}/reports/${report}/${action}`,
    receipt ? { receipt } : {},
  );
}

export async function listMonthly(id: number): Promise<MonthlyIssue[]> {
  const res = await request.get<BaseResponse<MonthlyIssue[]>>(
    `/geo-promotion/campaigns/${id}/monthly`,
  );
  return res.data ?? [];
}

export async function updateMonthly(
  id: number,
  issue: number,
  action: "retry" | "renew",
) {
  await request.post(
    `/geo-promotion/campaigns/${id}/monthly/${issue}/${action}`,
  );
}

export async function listReports(campaignId: number): Promise<ReportDetail[]> {
  const res = await request.get<BaseResponse<ReportDetail[]>>(
    `/geo-promotion/campaigns/${campaignId}/reports`,
  );
  return res.data ?? [];
}

export async function revokeReport(reportId: number): Promise<void> {
  await request.post(`/geo-promotion/reports/${reportId}/revoke`);
}

export async function downloadReport(report: ReportDetail): Promise<Blob> {
  const token = new URL(
    report.download_url || "",
    window.location.origin,
  ).searchParams.get("token");
  if (!token) throw new Error("报告下载授权已失效");
  return request.get<Blob>(`/geo-promotion/reports/${report.id}/download`, {
    params: { token },
    responseType: "blob",
  });
}

export async function getReport(reportId: number): Promise<ReportDetail> {
  const res = await request.get<BaseResponse<ReportDetail>>(
    `/geo-promotion/reports/${reportId}`,
  );
  return res.data as ReportDetail;
}

// ============================================================================
// 导出
// ============================================================================

export const geoTrustedApi = {
  // 品牌
  createBrand,
  listBrands,
  getBrand,
  updateBrand,
  // 知识库
  createKnowledgeBase,
  listKnowledgeBases,
  // 条目
  createEntry,
  listEntries,
  getEntry,
  updateEntry,
  // 修订
  createRevision,
  getRevision,
  submitRevision,
  reviewRevision,
  expireRevision,
  // 来源
  createSource,
  listSources,
  // 快照
  createSnapshot,
  getSnapshot,
  // 问题集
  createQuestionSet,
  listQuestionSets,
  getQuestionSet,
  createQuestion,
  updateQuestion,
  freezeQuestionSet,
  deleteQuestionSet,
  archiveQuestionSet,
  // 采样
  createSamplingRun,
  getSamplingRun,
  listSamplingRuns,
  cancelSamplingRun,
  deleteSamplingRun,
  listSamplingResults,
  getSamplingResult,
  // 生成与资产
  createGenerationJob,
  getGenerationJob,
  listGenerationJobs,
  listAssets,
  getAsset,
  submitAssetForReview,
  reviewAssetVersion,
  // 发布
  createPublication,
  getPublication,
  confirmPublication,
  // 监测
  createMonitoringSchedule,
  listMonitoringSchedules,
  triggerRetest,
  // 指标与报告
  getMetrics,
  createReport,
  listSnapshots,
  listPublications,
  saveClient,
  outcomes,
  samplingCosts,
  setBudget,
  confirmOutcome,
  listMonthly,
  updateMonthly,
  listReports,
  revokeReport,
  getReport,
  downloadReport,
};
