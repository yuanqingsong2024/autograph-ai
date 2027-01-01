<template>
  <el-drawer
    :model-value="open"
    :size="isMobile ? '100%' : '560px'"
    :with-header="false"
    append-to-body
    class="ai-tracker-drawer"
    data-testid="ai-tracker-drawer"
    @update:model-value="emit('update:open', $event)"
  >
    <div class="ai-tracker-drawer__wrap">
      <div class="ai-tracker-drawer__header">
        <h3 class="ai-tracker-drawer__title">
          {{ isEdit ? "编辑追踪器" : "新建追踪器" }}
        </h3>
        <el-button
          text
          circle
          aria-label="关闭"
          @click="emit('update:open', false)"
        >
          <el-icon><Close /></el-icon>
        </el-button>
      </div>

      <div class="ai-tracker-drawer__body" data-testid="tracker-form">
        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          @submit.prevent
        >
          <el-form-item label="追踪器名称" prop="name">
            <el-input
              v-model="form.name"
              :maxlength="200"
              placeholder="主推问题集跟踪"
              data-testid="field-name"
            />
            <span
              v-if="nameConflict"
              class="ai-tracker-drawer__inline-error"
              data-testid="name-conflict"
            >
              该名称在此 Campaign 下已存在
            </span>
          </el-form-item>

          <el-form-item label="Campaign" prop="campaign_id">
            <el-select
              v-model="form.campaign_id"
              placeholder="请选择 campaign"
              style="width: 100%"
              data-testid="field-campaign"
              :disabled="isEdit"
              @change="onCampaignChange"
            >
              <el-option
                v-for="c in campaignOptions"
                :key="c.id"
                :label="c.name"
                :value="c.id"
              />
            </el-select>
            <div
              v-if="campaignOptions.length === 0"
              class="ai-tracker-drawer__asset-missing"
              data-testid="no-campaign"
            >
              <span
                >追踪器需要绑定一个 Campaign。请先在「GEO 推广工作台」创建
                Campaign 与品牌档案。</span
              >
              <router-link
                to="/geo/promotion"
                class="ai-tracker-drawer__action-link"
                >前往创建</router-link
              >
            </div>
            <span
              v-if="campaignNotFound"
              class="ai-tracker-drawer__inline-error"
              data-testid="campaign-not-found"
            >
              所选资产不存在或已被删除，请重新选择
            </span>
          </el-form-item>

          <el-form-item label="品牌档案（可选）" prop="brand_profile_id">
            <el-select
              v-model="form.brand_profile_id"
              placeholder="关联品牌（随 Campaign 带出建议值）"
              style="width: 100%"
              clearable
              data-testid="field-brand"
              :disabled="isEdit"
            >
              <el-option
                v-for="b in brandOptions"
                :key="b.id"
                :label="b.label"
                :value="b.id"
              />
            </el-select>
            <div
              v-if="!isEdit && !form.brand_profile_id"
              class="ai-tracker-drawer__asset-hint"
              data-testid="no-brand-hint"
            >
              未关联品牌档案时，将无法判定「品牌被提及」与来源归属。
            </div>
          </el-form-item>

          <el-form-item label="问题集" prop="question_set_id">
            <el-select
              v-model="form.question_set_id"
              placeholder="请选择问题集"
              style="width: 100%"
              filterable
              data-testid="field-question-set"
              :disabled="isEdit"
            >
              <el-option
                v-for="q in questionSetOptions"
                :key="q.id"
                :label="q.label"
                :value="q.id"
                :disabled="q.disabled"
                :title="q.disabled ? '未冻结，需先冻结问题集' : ''"
                :data-testid="`question-set-option-${q.id}`"
                :data-frozen="String(!q.disabled)"
              />
            </el-select>
            <div
              v-if="
                !isEdit && unfrozenQuestionSetPresent && frozenQuestionSetExists
              "
              class="ai-tracker-drawer__asset-hint"
              data-testid="question-set-unfrozen-disabled"
            >
              <span
                >未冻结的问题集需先冻结后才能用于创建追踪器，请先完成问题集冻结。</span
              >
            </div>
            <div
              v-if="!isEdit && questionSetMissing"
              class="ai-tracker-drawer__asset-missing"
              :data-testid="
                props.questionSets.length === 0
                  ? 'no-question-set'
                  : 'question-set-none-frozen'
              "
            >
              <span>{{ questionSetMissingText }}</span>
              <router-link
                to="/geo/promotion"
                class="ai-tracker-drawer__action-link"
                >前往问题集</router-link
              >
            </div>
            <span
              v-if="questionSetNotFound"
              class="ai-tracker-drawer__inline-error"
              data-testid="question-set-not-found"
            >
              所选资产不存在或已被删除，请重新选择
            </span>
          </el-form-item>

          <el-form-item label="引擎">
            <div
              class="ai-tracker-drawer__engine-group"
              data-testid="field-engines"
            >
              <label
                class="ai-tracker-drawer__engine-option ai-tracker-drawer__engine-option--selected"
              >
                <span class="ai-tracker-drawer__radio" aria-hidden="true"
                  >●</span
                >
                <span>
                  <span class="ai-tracker-drawer__engine-name"
                    >自有模型 API</span
                  >
                  <span class="ai-tracker-drawer__engine-desc">{{
                    ENGINE_DESCRIPTIONS[ENGINE_OWN_MODEL_API]
                  }}</span>
                </span>
              </label>
              <div
                class="ai-tracker-drawer__reserved"
                data-testid="engines-reserved"
              >
                <span
                  >ChatGPT / Gemini / Claude / Perplexity / Google AI
                  Overview</span
                >
                <span class="ai-tracker-drawer__reserved-tag">P1 预留</span>
              </div>
            </div>
          </el-form-item>

          <el-form-item label="追踪周期">
            <div
              class="ai-tracker-drawer__schedule-group"
              data-testid="field-schedule"
            >
              <label
                v-for="opt in SCHEDULE_OPTIONS"
                :key="opt.value"
                class="ai-tracker-drawer__schedule-option"
                :class="{
                  'ai-tracker-drawer__schedule-option--selected':
                    form.schedule_interval === opt.value,
                }"
              >
                <input
                  v-model="form.schedule_interval"
                  type="radio"
                  name="schedule"
                  :value="opt.value"
                  class="ai-tracker-drawer__radio-input"
                  data-testid="schedule-radio"
                />
                <span class="ai-tracker-drawer__radio" aria-hidden="true">{{
                  form.schedule_interval === opt.value ? "●" : "○"
                }}</span>
                <span>
                  <span class="ai-tracker-drawer__schedule-name">{{
                    opt.label
                  }}</span>
                  <span class="ai-tracker-drawer__schedule-hint">{{
                    opt.hint
                  }}</span>
                </span>
              </label>
            </div>
          </el-form-item>

          <el-form-item v-if="!isEdit" label="创建后立即启用">
            <el-switch
              v-model="form.enabled"
              :aria-label="
                form.enabled
                  ? '创建后立即启用：已开启'
                  : '创建后立即启用：已关闭'
              "
              data-testid="field-enabled"
            />
            <span
              class="ai-tracker-drawer__switch-hint"
              data-testid="field-enabled-status"
              >{{
                form.enabled ? "已开启" : "已关闭"
              }}，创建后按周期自动运行</span
            >
          </el-form-item>

          <!-- 编辑模式：已跟踪问题 -->
          <div
            v-if="isEdit"
            class="ai-tracker-drawer__prompts"
            data-testid="prompts-section"
          >
            <h4 class="ai-tracker-drawer__prompts-title">
              已跟踪问题（{{ prompts.length }} 个）
            </h4>
            <div
              v-if="prompts.length === 0"
              class="ai-tracker-drawer__prompts-empty"
            >
              暂无可展示的问题
            </div>
            <div v-else class="ai-tracker-drawer__prompts-list">
              <div
                v-for="p in prompts"
                :key="p.question_id"
                class="ai-tracker-drawer__prompt-row"
                data-testid="prompt-row"
              >
                <el-checkbox
                  :model-value="!p.archived"
                  @update:model-value="(v: boolean) => togglePrompt(p, v)"
                />
                <div class="ai-tracker-drawer__prompt-info">
                  <span class="ai-tracker-drawer__prompt-text">{{
                    p.text
                  }}</span>
                  <span class="ai-tracker-drawer__prompt-meta">
                    topic: {{ p.topic
                    }}<template v-if="p.branded"> · 品牌型</template>
                    <template v-if="p.paused">
                      · 已暂停（不参与常规运行）</template
                    >
                    <template v-if="p.archived"> · 已归档</template>
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- 引擎告警（模型供应商未配置 → 提示可先建后配） -->
          <el-alert
            v-if="providerAlert"
            :title="providerAlert"
            type="warning"
            :closable="false"
            show-icon
            class="ai-tracker-drawer__provider-alert"
            data-testid="provider-alert"
          />
        </el-form>
      </div>

      <div class="ai-tracker-drawer__footer">
        <el-button @click="emit('update:open', false)">取消</el-button>
        <el-button
          type="primary"
          :loading="saving"
          data-testid="tracker-submit"
          @click="submit()"
        >
          {{ isEdit ? "保存" : "创建" }}
        </el-button>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { Close } from "@element-plus/icons-vue";
import type { FormInstance, FormRules } from "element-plus";
import {
  createTracker,
  newIdempotencyKey,
  patchTracker,
  parseApiError,
  type TrackerDetail,
  type TrackerPrompt,
} from "@/api/modules/aiVisibility";
import {
  ENGINE_DESCRIPTIONS,
  ENGINE_OWN_MODEL_API,
  SCHEDULE_OPTIONS,
  type ScheduleInterval,
} from "@/views/GEO/aiVisibilityConstants";
import { useAppStore } from "@/stores/app";

const props = defineProps<{
  open: boolean;
  /** 编辑模式详情（null = 新建） */
  detail: TrackerDetail | null;
  campaigns: Array<{ id: number; name: string }>;
  brands: Array<{ id: number; label: string; campaignId: number }>;
  questionSets: Array<{ id: number; label: string; frozen: boolean }>;
  /** 问题集是否正在加载（加载期不判缺失，避免误报「暂无」） */
  questionSetsLoading?: boolean;
  /** 模型供应商是否已配置（契约暂无检测接口 ⇒ 默认 true，见交接文档降级项） */
  providerConfigured?: boolean;
}>();

const emit = defineEmits<{
  "update:open": [value: boolean];
  created: [trackerId: number];
  saved: [];
  "campaign-change": [campaignId: number];
}>();

const appStore = useAppStore();
const isMobile = computed(() => appStore.isMobile);

const isEdit = computed(() => props.detail !== null);

const formRef = ref<FormInstance | null>(null);
const saving = ref(false);
const nameConflict = ref(false);
const campaignNotFound = ref(false);
const questionSetNotFound = ref(false);

const form = reactive<{
  name: string;
  campaign_id: number | null;
  brand_profile_id: number | null;
  question_set_id: number | null;
  schedule_interval: ScheduleInterval;
  enabled: boolean;
}>({
  name: "",
  campaign_id: null,
  brand_profile_id: null,
  question_set_id: null,
  schedule_interval: "weekly",
  enabled: true,
});

const rules: FormRules = {
  name: [{ required: true, message: "请输入追踪器名称", trigger: "blur" }],
  campaign_id: [
    { required: true, message: "请选择 Campaign", trigger: "change" },
  ],
  question_set_id: [
    { required: true, message: "请选择问题集", trigger: "change" },
    {
      validator: (
        _rule: unknown,
        value: number | null,
        callback: (_error?: Error) => void,
      ): void => {
        if (value === null || value === undefined) {
          callback(new Error("请选择问题集"));
          return;
        }
        // ⛔ 编辑态不在此卡范围：保持原有提交流程（详情回显 id 可能不在当前列表）
        if (isEdit.value) {
          callback();
          return;
        }
        // 新建态：所选问题集若在当前列表中且未冻结 → 拦截（与下拉置灰口径一致）
        const target = props.questionSets.find((q) => q.id === value);
        if (target && !target.frozen) {
          callback(new Error("该问题集未冻结，请先冻结后再选择"));
          return;
        }
        callback();
      },
      trigger: "change",
    },
  ],
};

// 编辑模式回显（名称 / Campaign / 品牌 / 问题集不可编辑）
function applyDetail(): void {
  const d = props.detail;
  if (!d) return;
  form.name = d.tracker.name;
  form.campaign_id = d.tracker.campaign_id;
  form.brand_profile_id = d.tracker.brand_profile_id;
  form.question_set_id = d.prompts[0]?.question_id ?? null;
  form.schedule_interval =
    (d.tracker.schedule_interval as ScheduleInterval) || "weekly";
  form.enabled = d.tracker.enabled;
}

function resetForm(): void {
  form.name = "";
  form.campaign_id = null;
  form.brand_profile_id = null;
  form.question_set_id = null;
  form.schedule_interval = "weekly";
  form.enabled = true;
  nameConflict.value = false;
  campaignNotFound.value = false;
  questionSetNotFound.value = false;
}

watch(
  () => props.open,
  (open) => {
    if (open) {
      if (props.detail) {
        applyDetail();
      } else {
        resetForm();
        // 默认带出第一个 campaign 的建议品牌（仅单 campaign 时自动选中；
        // 多 campaign 保持让用户手动选，避免改变既有交互）
        if (props.campaigns.length === 1) {
          const autoCampaignId = props.campaigns[0].id;
          form.campaign_id = autoCampaignId;
          const firstBrand = props.brands.find(
            (b) => b.campaignId === autoCampaignId,
          );
          form.brand_profile_id = firstBrand?.id ?? null;
          // BUG-AIVIS-02：程序化自动选中不会触发 el-select change，
          // 必须补发 campaign-change，父组件才能 loadQuestionSets。
          // 二次打开抽屉时父组件据此重新拉取问题集（且父组件改为原子替换
          // 不清空 + loading 保护），保证下拉与「暂无已冻结」提示口径一致（R5-1）。
          emit("campaign-change", autoCampaignId);
        }
      }
    }
  },
);

const campaignOptions = computed(() => props.campaigns);
const brandOptions = computed(() =>
  props.brands.filter((b) => b.campaignId === form.campaign_id),
);
/**
 * 问题集下拉选项（仅新建态生效）：
 * - 已冻结项 → 可选，label 带「（已冻结）」标注；
 * - 未冻结项 → 保留展示但 disabled 置灰，label 带「（未冻结）」并追加「需先冻结」原因，
 *   避免用户误选未冻结集（后端会在保存时以 409 拒绝），同时保留 R5-1 的
 *   「均未冻结」缺失提示判据（frozenQuestionSetExists 用的是原始 props，不受影响）。
 * Why：相比直接过滤（方案 A），置灰 + 原因文案能让用户看到「集存在但暂不可用」，
 * 不会误以为 Campaign 下没有任何问题集；编辑态整个下拉由 :disabled="isEdit" 禁用，行为不变。
 */
const questionSetOptions = computed(() =>
  props.questionSets.map((q) => ({
    id: q.id,
    label: q.frozen ? `${q.label}（已冻结）` : `${q.label}（未冻结）· 需先冻结`,
    disabled: !q.frozen,
  })),
);
/** 下拉里是否存在「已冻结」的问题集（判缺失的核心判据，非条数） */
const frozenQuestionSetExists = computed(() =>
  props.questionSets.some((q) => q.frozen),
);
/** 下拉里是否存在「未冻结」的问题集（用于提示灰选项原因） */
const unfrozenQuestionSetPresent = computed(() =>
  props.questionSets.some((q) => !q.frozen),
);
/**
 * 是否应提示「问题集缺失」。
 *
 * Why：原判据只看 `questionSetOptions.length === 0`，会误报——
 * 下拉里明明有「已冻结」项（length>0）时不提示是对的，但若只有「未冻结」项
 * （length>0）它也不提示，可一旦下拉为空（含二次打开清空列表的瞬间）就报
 * 「暂无已冻结的问题集」，与下拉内容矛盾。现改为：**按是否存在已冻结项**判定，
 * 且加载期（questionSetsLoading）不判，彻底消除时序误报。
 */
const questionSetMissing = computed(
  () =>
    !isEdit.value &&
    form.campaign_id !== null &&
    !props.questionSetsLoading &&
    !frozenQuestionSetExists.value,
);
/** 缺失提示文案：区分「完全没有问题集」与「有问题集但都未冻结」，避免误导重复建集 */
const questionSetMissingText = computed(() =>
  props.questionSets.length === 0
    ? "当前 Campaign 下暂无问题集。请先创建问题集并添加问题。"
    : "当前 Campaign 下的问题集均未冻结。追踪器需要已冻结的问题集，请先完成问题集冻结。",
);

const prompts = computed<TrackerPrompt[]>(() => props.detail?.prompts ?? []);

const providerAlert = computed(() =>
  props.providerConfigured === false
    ? "尚未配置模型供应商，创建后无法执行采样。请先在「模型设置」中完成供应商配置。"
    : "",
);

function onCampaignChange(campaignId: number | null | undefined): void {
  form.question_set_id = null;
  const firstBrand = props.brands.find((b) => b.campaignId === campaignId);
  form.brand_profile_id = firstBrand?.id ?? null;
  // BUG-AIVIS-02：手动重选 campaign 也要补发 campaign-change，
  // 否则父组件不会加载该 campaign 的问题集（多 campaign 路径同样受影响）
  if (typeof campaignId === "number") {
    emit("campaign-change", campaignId);
  }
}

/** 编辑模式：可编辑项 = enabled / engines / schedule_interval；其余只读 */
function togglePrompt(p: TrackerPrompt, checked: boolean): void {
  // P0：仅支持取消勾选（归档语义）与恢复；topic/暂停编辑不在本轮范围
  void p;
  void checked;
}

async function submit(): Promise<void> {
  const valid = await formRef.value?.validate().catch(() => false);
  if (valid === false) return;

  saving.value = true;
  nameConflict.value = false;
  campaignNotFound.value = false;
  questionSetNotFound.value = false;
  try {
    if (isEdit.value && props.detail) {
      const trackerId = props.detail.tracker.id;
      await patchTracker(trackerId, {
        enabled: form.enabled,
        engines: [ENGINE_OWN_MODEL_API],
        schedule_interval: form.schedule_interval,
        prompt_patches: [],
      });
      ElMessage.success("已保存");
      emit("saved");
      emit("update:open", false);
    } else {
      if (form.campaign_id === null || form.question_set_id === null) return;
      const { tracker: createdTracker } = await createTracker(
        {
          campaign_id: form.campaign_id,
          brand_profile_id: form.brand_profile_id,
          name: form.name.trim(),
          question_set_id: form.question_set_id,
          engines: [ENGINE_OWN_MODEL_API],
          schedule_interval: form.schedule_interval,
        },
        newIdempotencyKey(),
      );
      ElMessage.success("追踪器已创建");
      emit("created", createdTracker.id);
      emit("update:open", false);
    }
  } catch (err) {
    const parsed = parseApiError(err);
    if (parsed.status === 409) {
      nameConflict.value = true;
      return;
    }
    if (parsed.status === 404) {
      // campaign / 问题集 不存在
      campaignNotFound.value = true;
      questionSetNotFound.value = true;
      return;
    }
    ElMessage.error(parsed.message || "保存失败，请重试");
  } finally {
    saving.value = false;
  }
}
</script>

<style scoped lang="scss">
.ai-tracker-drawer__wrap {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.ai-tracker-drawer__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);

  .ai-tracker-drawer__title {
    margin: 0;
    font-size: 16px;
    font-weight: 600;
  }
}

.ai-tracker-drawer__body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px 24px;
}

.ai-tracker-drawer__inline-error {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-color-danger);
}

.ai-tracker-drawer__asset-missing,
.ai-tracker-drawer__asset-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 6px;
  padding: 8px 12px;
  background: rgba(245, 158, 11, 0.08);
  border: 1px solid rgba(245, 158, 11, 0.25);
  border-radius: 8px;
  font-size: 12px;
  color: #b45309;
  width: 100%;
  box-sizing: border-box;
}

.ai-tracker-drawer__asset-hint {
  background: var(--el-fill-color-light);
  border-color: transparent;
  color: var(--el-text-color-secondary);
}

.ai-tracker-drawer__action-link {
  color: #667eea;
  font-weight: 500;
  text-decoration: none;

  &:hover {
    text-decoration: underline;
  }
}

.ai-tracker-drawer__engine-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.ai-tracker-drawer__engine-option {
  display: flex;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid rgba(102, 126, 234, 0.5);
  border-radius: 8px;
  background: rgba(102, 126, 234, 0.06);
  cursor: default;

  &--selected {
    border-color: #667eea;
  }
}

.ai-tracker-drawer__radio {
  color: #667eea;
  font-size: 12px;
  line-height: 1.6;
  margin-top: 2px;
}

.ai-tracker-drawer__engine-name,
.ai-tracker-drawer__schedule-name {
  display: block;
  font-size: 14px;
  font-weight: 500;
  color: var(--text-primary, var(--el-text-color-primary));
}

.ai-tracker-drawer__engine-desc,
.ai-tracker-drawer__schedule-hint {
  display: block;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-tracker-drawer__reserved {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border: 1px dashed var(--el-border-color);
  border-radius: 8px;
  font-size: 12px;
  color: var(--el-text-color-disabled);
}

.ai-tracker-drawer__reserved-tag {
  padding: 0 6px;
  border-radius: 4px;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  font-size: 11px;
}

.ai-tracker-drawer__schedule-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.ai-tracker-drawer__schedule-option {
  display: flex;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  cursor: pointer;
  // C-G7：抽屉底部「每月」选项曾被截断——补 box-sizing 让 padding 计入宽度，
  // 并允许文案换行，避免最后一项（每月）在固定高度/宽度下被裁掉。
  box-sizing: border-box;
  width: 100%;

  &--selected {
    border-color: #667eea;
    background: rgba(102, 126, 234, 0.06);
  }
}

.ai-tracker-drawer__radio-input {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.ai-tracker-drawer__switch-hint {
  margin-left: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-tracker-drawer__prompts {
  margin-top: 8px;
}

.ai-tracker-drawer__prompts-title {
  margin: 0 0 8px;
  font-size: 14px;
  font-weight: 600;
}

.ai-tracker-drawer__prompts-empty {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-tracker-drawer__prompts-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ai-tracker-drawer__prompt-row {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 10px 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.ai-tracker-drawer__prompt-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.ai-tracker-drawer__prompt-text {
  font-size: 13px;
  color: var(--text-primary, var(--el-text-color-primary));
}

.ai-tracker-drawer__prompt-meta {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-tracker-drawer__provider-alert {
  margin-top: 8px;
}

.ai-tracker-drawer__footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 20px;
  border-top: 1px solid var(--el-border-color-lighter);
}
</style>
