<template>
  <div class="ai-visibility-tracker page-background">
    <div class="page-track">
      <div class="ai-visibility-tracker__container">
        <div class="ai-visibility-tracker__header-row">
          <PageHeader
            title="AI 可见度追踪"
            subtitle="跟踪品牌在 AI 答案中的提及与来源表现，按周期自动采样并沉淀结果。"
            :icon="DataAnalysis"
            :compact="true"
          />
          <el-button
            type="primary"
            class="ai-visibility-tracker__create-btn"
            data-testid="create-tracker"
            @click="openCreate"
          >
            <el-icon><Plus /></el-icon>
            新建追踪器
          </el-button>
        </div>

        <!-- 错误卡 -->
        <el-alert
          v-if="listError"
          :title="listError"
          type="error"
          show-icon
          closable
          class="ai-visibility-tracker__list-error"
          data-testid="list-error"
        >
          <template #default>
            <el-button size="small" @click="loadTrackers">重试</el-button>
          </template>
        </el-alert>

        <!-- 列表 -->
        <el-card shadow="never" class="ai-visibility-tracker__card">
          <template #header>
            <div class="ai-visibility-tracker__card-header">
              <span>追踪器列表</span>
              <div class="ai-visibility-tracker__card-tools">
                <el-input
                  :model-value="keyword"
                  placeholder="搜索名称"
                  clearable
                  style="width: 180px"
                  data-testid="search-input"
                  @update:model-value="keyword = $event"
                />
                <el-select
                  :model-value="statusFilter"
                  style="width: 120px"
                  data-testid="status-filter"
                  @update:model-value="statusFilter = $event"
                >
                  <el-option label="全部状态" value="all" />
                  <el-option label="启用中" value="enabled" />
                  <el-option label="已暂停" value="paused" />
                </el-select>
              </div>
            </div>
          </template>

          <el-skeleton
            v-if="loading"
            :rows="8"
            animated
            data-testid="list-loading"
          />

          <div
            v-else-if="
              filteredTrackers.length === 0 &&
              !keyword &&
              statusFilter === 'all'
            "
            class="ai-visibility-tracker__empty"
            data-testid="list-empty"
          >
            <p class="ai-visibility-tracker__empty-title">还没有追踪器</p>
            <p class="ai-visibility-tracker__empty-desc">
              创建追踪器后，Autograph 会按周期向配置的模型引擎提问，并记录品牌在
              AI 答案中的提及与来源表现。
            </p>
            <el-button type="primary" @click="openCreate">
              <el-icon><Plus /></el-icon>
              新建追踪器
            </el-button>
          </div>

          <div
            v-else-if="filteredTrackers.length === 0"
            class="ai-visibility-tracker__empty"
            data-testid="list-empty-filtered"
          >
            <p class="ai-visibility-tracker__empty-title">
              未找到匹配的追踪器，试试更换关键词或筛选条件
            </p>
          </div>

          <el-table
            v-else
            :data="filteredTrackers"
            size="default"
            v-loading="togglingId !== null"
            data-testid="tracker-table"
          >
            <el-table-column label="名称" min-width="200">
              <template #default="{ row }">
                <el-link
                  type="primary"
                  :underline="false"
                  data-testid="tracker-name"
                  @click="goResults(row.id)"
                >
                  {{ row.name }}
                </el-link>
              </template>
            </el-table-column>
            <el-table-column label="Campaign" min-width="140">
              <template #default="{ row }">{{
                campaignName(row.campaign_id)
              }}</template>
            </el-table-column>
            <el-table-column label="引擎" min-width="140">
              <template #default="{ row }">
                <span v-if="row.engines.length">{{
                  row.engines.map(engineLabel).join(", ")
                }}</span>
                <el-tooltip
                  v-else
                  content="未配置引擎，无法运行"
                  placement="top"
                >
                  <span>—</span>
                </el-tooltip>
              </template>
            </el-table-column>
            <el-table-column label="周期" width="90">
              <template #default="{ row }">{{
                SCHEDULE_LABELS[
                  row.schedule_interval as keyof typeof SCHEDULE_LABELS
                ] ?? row.schedule_interval
              }}</template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <span
                  class="ai-visibility-tracker__status"
                  :class="row.enabled ? 'is-enabled' : 'is-paused'"
                  data-testid="row-status"
                >
                  {{ row.enabled ? "启用中" : "已暂停" }}
                </span>
                <el-tooltip
                  v-if="row.last_skip_reason"
                  :content="skipReasonText(row.last_skip_reason)"
                  placement="top"
                >
                  <el-icon class="ai-visibility-tracker__skip-icon"
                    ><WarningFilled
                  /></el-icon>
                </el-tooltip>
              </template>
            </el-table-column>
            <el-table-column label="最近运行" width="120">
              <template #default="{ row }">
                <!-- N6：最近运行时间按行懒加载，加载中显示骨架条（不显示「…」占位） -->
                <span
                  v-if="isLastRunPending(row)"
                  class="ai-visibility-tracker__last-run-skeleton"
                  data-testid="last-run-loading"
                  aria-label="最近运行加载中"
                />
                <span
                  v-else
                  class="ai-visibility-tracker__last-run"
                  data-testid="last-run"
                  >{{ lastRunText(row) }}</span
                >
              </template>
            </el-table-column>
            <el-table-column label="操作" width="300" fixed="right">
              <template #default="{ row }">
                <div class="ai-visibility-tracker__actions">
                  <el-button
                    size="small"
                    type="primary"
                    link
                    data-testid="view-results"
                    @click="goResults(row.id)"
                    >查看结果</el-button
                  >
                  <el-button
                    size="small"
                    link
                    data-testid="run-once"
                    @click="confirmRunOnce(row)"
                    >运行一次</el-button
                  >
                  <el-button
                    size="small"
                    link
                    data-testid="edit-tracker"
                    @click="openEdit(row.id)"
                    >编辑</el-button
                  >
                  <el-switch
                    :model-value="row.enabled"
                    size="small"
                    :loading="togglingId === row.id"
                    :aria-label="row.enabled ? '暂停追踪器' : '启用追踪器'"
                    data-testid="toggle-enabled"
                    @update:model-value="toggleEnabled(row, $event)"
                  />
                  <!-- C-G7：开关旁必须有可见文字标签（不能只靠 aria-label / tooltip）。
                       走查看到的是「编辑」旁一个蓝色开关，用户不知道它是「启用」还是「暂停」。 -->
                  <span
                    class="ai-visibility-tracker__switch-label"
                    :class="row.enabled ? 'is-enabled' : 'is-paused'"
                    data-testid="toggle-enabled-label"
                  >{{ row.enabled ? "启用中" : "已暂停" }}</span>
                </div>
              </template>
            </el-table-column>
          </el-table>

          <!-- N1：计数块跟随列表显示——有行就显示「共 N 个追踪器」，不再因 total 漏算而整块消失 -->
          <div
            v-if="trackers.length > 0"
            class="ai-visibility-tracker__pagination"
          >
            <span class="ai-visibility-tracker__total"
              >共 {{ total }} 个追踪器</span
            >
            <el-pagination
              layout="prev, pager, next"
              :page-size="PAGE_SIZE"
              :total="total"
              :current-page="page"
              data-testid="pagination"
              @current-change="onPageChange"
            />
          </div>
        </el-card>
      </div>
    </div>

    <!-- 新建 / 编辑抽屉 -->
    <AITrackerDrawer
      :open="drawerOpen"
      :detail="editingDetail"
      :campaigns="campaigns"
      :brands="brands"
      :question-sets="questionSets"
      :question-sets-loading="questionSetsLoading"
      :provider-configured="providerConfigured"
      @update:open="drawerOpen = $event"
      @created="onCreated"
      @saved="onSaved"
      @campaign-change="loadQuestionSets"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { DataAnalysis, Plus, WarningFilled } from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import AITrackerDrawer from "./components/AITrackerDrawer.vue";
import {
  createRun,
  listTrackers,
  listRuns as listRunsInner,
  patchTracker,
  parseApiError,
  getTrackerDetail,
  type AITracker,
  type TrackerDetail,
} from "@/api/modules/aiVisibility";
import { listBrands, listQuestionSets } from "@/api/modules/geo_trusted";
import { resolveTrackerTotal } from "@/utils/tracker-count";
import {
  ENABLED_LABELS,
  ENGINE_LABELS,
  SCHEDULE_LABELS,
  formatShortTime,
} from "@/views/GEO/aiVisibilityConstants";

const PAGE_SIZE = 10;

const router = useRouter();

// C-M3：首屏 loading 初值必须是 true。loadTrackers 在 onMounted 里才触发，
// 初值 false ⇒ 首帧先命中 v-else 分支闪一下空态（「还没有追踪器」）再跳骨架屏，
// 就是走查里看到的「骨架闪烁」。
const loading = ref(true);
const listError = ref<string | null>(null);
const trackers = ref<AITracker[]>([]);
const total = ref(0);
const page = ref(1);
const keyword = ref("");
const statusFilter = ref<"all" | "enabled" | "paused">("all");
const togglingId = ref<number | null>(null);

const drawerOpen = ref(false);
const editingDetail = ref<TrackerDetail | null>(null);

const campaigns = ref<Array<{ id: number; name: string }>>([]);
const brands = ref<Array<{ id: number; label: string; campaignId: number }>>(
  [],
);
const questionSets = ref<Array<{ id: number; label: string; frozen: boolean }>>(
  [],
);
/** V-02 不带 campaign_name ⇒ 用 listBrands 的 campaign 映射补齐 */
const campaignNameMap = ref<Record<number, string>>({});
/** last_run_id → created_at 懒加载缓存 */
const lastRunTimeMap = ref<Record<number, string>>({});
/**
 * N6：最近运行时间的按行懒加载在途标记（last_run_id → 是否仍在加载）。
 *
 * Why：原先加载中直接渲染「…」，用户看到的是「数据缺失」而不是「正在加载」。
 * 改为在途期间渲染骨架条、回来后才渲染真实时间；取不到时显示「—」（未知），
 * 不再把「未知」和「加载中」混成同一个「…」。
 */
const lastRunPending = ref<Record<number, boolean>>({});
/** 模型供应商配置：契约无检测接口 ⇒ 默认已配置（见交接文档降级项） */
const providerConfigured = ref(true);

const filteredTrackers = computed(() => {
  let list = trackers.value;
  if (statusFilter.value === "enabled") list = list.filter((t) => t.enabled);
  if (statusFilter.value === "paused") list = list.filter((t) => !t.enabled);
  if (keyword.value.trim()) {
    const kw = keyword.value.trim().toLowerCase();
    list = list.filter((t) => t.name.toLowerCase().includes(kw));
  }
  return list;
});

function campaignName(campaignId: number): string {
  return campaignNameMap.value[campaignId] ?? "—";
}

function engineLabel(engine: string): string {
  return ENGINE_LABELS[engine] ?? engine;
}

function skipReasonText(reason: string): string {
  if (reason === "INSUFFICIENT_CREDITS")
    return "最近一次计划运行因配额不足已跳过";
  return reason.length > 80 ? reason.slice(0, 80) : reason;
}

async function loadTrackers(): Promise<void> {
  loading.value = true;
  listError.value = null;
  try {
    const data = await listTrackers({
      limit: 100,
      offset: (page.value - 1) * PAGE_SIZE,
    });
    trackers.value = data.trackers;
    // N1：总数与列表条数同源（见 utils/tracker-count.ts）——
    // 接口 total 漏算时不再出现「列表有 1 行、总数却说 0」的自相矛盾。
    total.value = resolveTrackerTotal(data);
    // 有 last_run_id 的行懒加载最近运行时间
    trackers.value
      .filter(
        (t) =>
          t.last_run_id != null &&
          lastRunTimeMap.value[t.last_run_id] === undefined,
      )
      .forEach((t) => {
        void loadLastRunTime(t);
      });
  } catch (err) {
    listError.value = parseApiError(err).message || "追踪器列表加载失败";
  } finally {
    loading.value = false;
  }
}

async function loadLastRunTime(tracker: AITracker): Promise<void> {
  if (tracker.last_run_id == null) return;
  const runId = tracker.last_run_id;
  lastRunPending.value = { ...lastRunPending.value, [runId]: true };
  try {
    const { runs } = await listRunsInner(tracker.id);
    const run = runs.find((r) => r.id === tracker.last_run_id);
    if (run) {
      lastRunTimeMap.value = {
        ...lastRunTimeMap.value,
        [runId]: run.created_at,
      };
    }
  } catch {
    // 静默：最近运行时间拿不到 ⇒ 渲染层显示「—」（未知），不再用「…」冒充加载中
  } finally {
    lastRunPending.value = { ...lastRunPending.value, [runId]: false };
  }
}

/** N6：该行的最近运行时间是否仍在加载（加载中渲染骨架条） */
function isLastRunPending(tracker: AITracker): boolean {
  if (tracker.last_run_id == null) return false;
  return lastRunPending.value[tracker.last_run_id] === true;
}

function lastRunText(tracker: AITracker): string {
  if (tracker.last_run_id == null) return "尚未运行";
  const created = lastRunTimeMap.value[tracker.last_run_id];
  // 加载中由骨架条占位（见 isLastRunPending）；拿不到时间如实显示「—」
  return created ? formatShortTime(created) : "—";
}

async function loadBrands(): Promise<void> {
  try {
    const paginated = await listBrands({ limit: 100, offset: 0 });
    const items = Array.isArray(paginated)
      ? paginated
      : (paginated?.items ?? []);
    campaigns.value = [];
    brands.value = [];
    campaignNameMap.value = {};
    const seenCampaigns = new Set<number>();
    for (const item of items) {
      const campaignId = item.campaign.id;
      if (!seenCampaigns.has(campaignId)) {
        seenCampaigns.add(campaignId);
        campaigns.value.push({ id: campaignId, name: item.campaign.name });
      }
      campaignNameMap.value[campaignId] = item.campaign.name;
      brands.value.push({
        id: item.brand.id,
        label: item.brand.canonical_name,
        campaignId,
      });
    }
  } catch (err) {
    ElMessage.error(parseApiError(err).message || "资产加载失败");
  }
}

/**
 * 按 Campaign 拉取问题集（供新建追踪器下拉 + 缺失提示用）。
 *
 * Why：不能在请求前先清空 questionSets——二次打开抽屉时会把上一轮已加载的
 * 已冻结项清掉，drawer 在 awaiting 期间命中「暂无已冻结问题集」误报（R5-1）。
 * 改为 await 到结果后再整体替换；并用 questionSetsLoading 让 drawer 在
 * 加载期不判缺失。
 */
const questionSetsLoading = ref(false);

async function loadQuestionSets(campaignId: number): Promise<void> {
  questionSetsLoading.value = true;
  try {
    const brand = brands.value.find((b) => b.campaignId === campaignId);
    if (!brand) {
      // 该 Campaign 无品牌档案：无法按 brand 拉问题集，置空但不闪烁
      questionSets.value = [];
      return;
    }
    const paginated = await listQuestionSets(brand.id, {
      limit: 100,
      offset: 0,
    });
    const items = Array.isArray(paginated)
      ? paginated
      : (paginated?.items ?? []);
    questionSets.value = items.map((q) => ({
      id: q.id,
      label: q.name,
      frozen: q.status === "frozen",
    }));
  } catch (err) {
    ElMessage.error(parseApiError(err).message || "问题集加载失败");
  } finally {
    questionSetsLoading.value = false;
  }
}

function openCreate(): void {
  editingDetail.value = null;
  drawerOpen.value = true;
}

async function openEdit(trackerId: number): Promise<void> {
  try {
    const detail = await getTrackerDetail(trackerId);
    editingDetail.value = detail;
    drawerOpen.value = true;
  } catch (err) {
    ElMessage.error(parseApiError(err).message || "详情加载失败");
  }
}

async function toggleEnabled(
  tracker: AITracker,
  next: boolean | string | number,
): Promise<void> {
  togglingId.value = tracker.id;
  const prev = tracker.enabled;
  try {
    await patchTracker(tracker.id, { enabled: Boolean(next) });
    ElMessage.success(next ? "已启用" : "已暂停");
    await loadTrackers();
  } catch (err) {
    ElMessage.error(parseApiError(err).message || "操作失败，请重试");
    // 回滚（原状态保持不变；loadTrackers 会从服务端重置）
    trackers.value = trackers.value.map((t) =>
      t.id === tracker.id ? { ...t, enabled: prev } : t,
    );
  } finally {
    togglingId.value = null;
  }
}

async function confirmRunOnce(tracker: AITracker): Promise<void> {
  try {
    await ElMessageBox.confirm(
      "将按当前已启用问题发起一次采样，并消耗模型配额。运行完成后可在结果页查看。",
      "立即运行追踪器？",
      {
        confirmButtonText: "确认运行",
        cancelButtonText: "取消",
        type: "warning",
      },
    );
  } catch {
    return; // 取消
  }
  try {
    await createRun(tracker.id);
    ElMessage.success("已创建运行任务");
    setTimeout(() => void loadTrackers(), 3000);
  } catch (err) {
    const parsed = parseApiError(err);
    if (parsed.errorCode === "GEO_AI_TRACKER_RUN_IN_PROGRESS") {
      ElMessage.warning("已有进行中的运行，请等待完成");
      return;
    }
    if (
      parsed.errorCode === "INSUFFICIENT_CREDITS" ||
      parsed.errorCode === "QUOTA_EXCEEDED"
    ) {
      ElMessage.warning("配额不足，无法启动运行");
      return;
    }
    ElMessage.error(parsed.message || "操作失败，请重试");
  }
}

async function onCreated(trackerId: number | null): Promise<void> {
  await loadTrackers();
  if (trackerId != null) {
    try {
      await ElMessageBox.confirm(
        "是否立即运行一次，获取首批 AI 答案样本？",
        "追踪器已创建",
        {
          confirmButtonText: "立即运行",
          cancelButtonText: "稍后再说",
          type: "info",
          message: "将消耗模型配额",
        },
      );
      await createRun(trackerId);
      ElMessage.success("已创建运行任务");
      router.push(`/geo/ai-visibility/${trackerId}`);
    } catch {
      // 稍后再说
    }
  }
}

async function onSaved(): Promise<void> {
  await loadTrackers();
}

function goResults(trackerId: number): void {
  router.push(`/geo/ai-visibility/${trackerId}`);
}

function onPageChange(next: number): void {
  page.value = next;
  void loadTrackers();
}

onMounted(() => {
  void loadBrands();
  void loadTrackers();
});
</script>

<style scoped lang="scss">
.ai-visibility-tracker {
  width: 100%;
  max-width: none;
  padding: 0;
}

.ai-visibility-tracker__container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ai-visibility-tracker__header-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.ai-visibility-tracker__create-btn {
  margin-top: 4px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;

  &:hover,
  &:focus {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    opacity: 0.9;
  }
}

.ai-visibility-tracker__list-error {
  margin: 0;
}

.ai-visibility-tracker__card {
  border-radius: 12px;
}

.ai-visibility-tracker__card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.ai-visibility-tracker__card-tools {
  display: flex;
  gap: 8px;
}

.ai-visibility-tracker__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 48px 16px;
}

.ai-visibility-tracker__empty-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary, var(--el-text-color-primary));
}

.ai-visibility-tracker__empty-desc {
  margin: 0 0 8px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  text-align: center;
  max-width: 480px;
}

.ai-visibility-tracker__status {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;

  &.is-enabled {
    background: rgba(102, 126, 234, 0.14);
    color: #667eea;
  }

  &.is-paused {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
  }
}

.ai-visibility-tracker__skip-icon {
  margin-left: 4px;
  color: var(--el-color-warning);
  cursor: help;
  vertical-align: middle;
}

.ai-visibility-tracker__last-run {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

/* N6：最近运行时间在途期间的骨架条（替代原先的「…」文字占位） */
.ai-visibility-tracker__last-run-skeleton {
  display: inline-block;
  width: 64px;
  height: 12px;
  vertical-align: middle;
  border-radius: var(--radius-sm, 4px);
  background: var(--el-fill-color-darker, var(--el-fill-color));
  overflow: hidden;
  position: relative;

  &::after {
    content: "";
    position: absolute;
    inset: 0;
    transform: translateX(-100%);
    background: linear-gradient(
      90deg,
      transparent,
      var(--el-fill-color-blank, rgba(255, 255, 255, 0.6)),
      transparent
    );
    animation: last-run-shimmer 1.2s ease-in-out infinite;
  }
}

@keyframes last-run-shimmer {
  100% {
    transform: translateX(100%);
  }
}

.ai-visibility-tracker__actions {
  display: flex;
  align-items: center;
  /* C-G7：列内空间不足时换行而不是裁掉开关标签 */
  flex-wrap: wrap;
  gap: 4px;
}

.ai-visibility-tracker__switch-label {
  margin-left: 2px;
  font-size: 12px;
  /* C-G7：标签必须完整可见，不能被操作列宽度挤掉或换行截断 */
  white-space: nowrap;
  flex-shrink: 0;
  color: var(--el-text-color-secondary);

  &.is-enabled {
    color: var(--el-color-success);
  }
}

.ai-visibility-tracker__pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 12px;
}

.ai-visibility-tracker__total {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
</style>
