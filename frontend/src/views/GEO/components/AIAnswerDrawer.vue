<template>
  <el-drawer
    :model-value="open"
    size="720px"
    :with-header="false"
    class="ai-answer-drawer"
    data-testid="ai-answer-drawer"
    @update:model-value="emit('update:open', $event)"
  >
    <div class="ai-answer-drawer__wrap">
      <!-- 头部 -->
      <div class="ai-answer-drawer__header">
        <div class="ai-answer-drawer__header-title-row">
          <h3 class="ai-answer-drawer__title">答案回看</h3>
          <el-button
            text
            circle
            aria-label="关闭"
            @click="emit('update:open', false)"
          >
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
        <p class="ai-answer-drawer__prompt">{{ observation?.prompt || "" }}</p>
        <div
          v-if="observation"
          class="ai-answer-drawer__chips"
          data-testid="answer-chips"
        >
          <span class="ai-chip ai-chip--topic">{{
            observation.topic || "General"
          }}</span>
          <el-tooltip
            v-if="observation.branded"
            content="该问题包含品牌名，不计入趋势对比"
            placement="top"
          >
            <span class="ai-chip ai-chip--branded">品牌型</span>
          </el-tooltip>
          <span class="ai-chip ai-chip--engine">{{ engineLabel }}</span>
          <el-tag size="small" :type="statusType" effect="light">{{
            statusLabel
          }}</el-tag>
          <span
            v-if="observation.collected_at"
            class="ai-answer-drawer__time"
            >{{ collectedAtText }}</span
          >
        </div>
      </div>

      <!-- 正文 -->
      <div class="ai-answer-drawer__body">
        <el-skeleton
          v-if="loading"
          :rows="8"
          animated
          data-testid="answer-loading"
        />
        <el-alert
          v-else-if="error"
          :title="error"
          type="error"
          class="ai-answer-drawer__error"
        >
          <template #default>
            <el-button size="small" @click="load()">重试</el-button>
          </template>
        </el-alert>

        <template v-else-if="answer">
          <!-- no_answer 空态 -->
          <div
            v-if="observation?.answer_status === 'no_answer'"
            class="ai-answer-drawer__empty"
            data-testid="answer-no-answer"
          >
            <p class="ai-answer-drawer__empty-text">该次提问未获得回答</p>
          </div>

          <!-- failed 空态 -->
          <div
            v-else-if="observation?.status === 'failed'"
            class="ai-answer-drawer__empty"
            data-testid="answer-failed"
          >
            <p class="ai-answer-drawer__empty-text">
              {{ observation?.error || "采样失败" }}
            </p>
            <el-tooltip content="单问题重试将在后续版本提供" placement="top">
              <span
                ><el-button size="small" disabled>重试此问题</el-button></span
              >
            </el-tooltip>
          </div>

          <template v-else>
            <!-- spans 缺失提示 -->
            <div
              v-if="spansMissingHint"
              class="ai-answer-drawer__span-missing"
              data-testid="answer-spans-missing"
            >
              {{ spansMissingHint }}
            </div>

            <!-- 回答全文（品牌命中高亮） -->
            <div
              ref="answerBodyRef"
              class="ai-answer-drawer__answer"
              data-testid="answer-text"
            >
              <template v-for="(part, index) in renderedParts" :key="index">
                <span
                  v-if="part.highlight"
                  ref="highlightRefs"
                  class="ai-answer-drawer__highlight"
                  :class="{
                    'ai-answer-drawer__highlight--first': part.isFirst,
                  }"
                  :data-testid="
                    part.isFirst ? 'first-mention' : 'mention-highlight'
                  "
                >
                  <span
                    v-if="part.isFirst"
                    class="ai-answer-drawer__first-badge"
                    >首次提及</span
                  >
                  {{ part.text }}
                </span>
                <template v-else>{{ part.text }}</template>
              </template>
            </div>
          </template>

          <!-- 来源 -->
          <div class="ai-answer-drawer__section">
            <h4 class="ai-answer-drawer__section-title">
              来源（{{ answer.sources.length }}）
            </h4>
            <div
              v-if="answer.sources.length === 0"
              class="ai-answer-drawer__section-empty"
            >
              该观测没有来源
            </div>
            <ul v-else class="ai-answer-drawer__source-list">
              <li
                v-for="s in answer.sources"
                :key="s.id"
                class="ai-answer-drawer__source-item"
              >
                <a
                  :href="s.url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="ai-answer-drawer__source-link"
                >
                  <span class="ai-answer-drawer__source-domain">{{
                    s.domain
                  }}</span>
                  <span v-if="s.title" class="ai-answer-drawer__source-title">{{
                    s.title
                  }}</span>
                </a>
                <span
                  class="ai-ownership-badge"
                  :class="ownershipClass(s.ownership)"
                >
                  {{ OWNERSHIP_LABELS[s.ownership] ?? "其他" }}
                </span>
              </li>
            </ul>
          </div>
        </template>
      </div>

      <!-- 底部操作栏 -->
      <div class="ai-answer-drawer__footer">
        <el-tooltip
          :content="evidenceDisabled ? '该观测无原始证据附件' : ''"
          placement="top"
          :disabled="!evidenceDisabled"
        >
          <span>
            <el-button
              :disabled="evidenceDisabled"
              :loading="downloading"
              data-testid="evidence-download"
              @click="downloadEvidence()"
            >
              <el-icon v-if="!downloading"><Download /></el-icon>
              下载原始证据
            </el-button>
          </span>
        </el-tooltip>
      </div>
    </div>
  </el-drawer>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { Close, Download } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import {
  aiVisibilityService,
  getAnswer,
  getEvidenceDownloadUrl,
  parseApiError,
  type AnswerData,
  type AnswerSpan,
  type ObservationRow,
} from "@/api/modules/aiVisibility";
import {
  ENGINE_LABELS,
  OWNERSHIP_LABELS,
  RUN_STATUS_LABELS,
  formatFullTime,
} from "@/views/GEO/aiVisibilityConstants";

interface Part {
  text: string;
  highlight: boolean;
  isFirst: boolean;
}

const props = defineProps<{
  open: boolean;
  trackerId: number;
  runId: number;
  observation?: ObservationRow | null;
}>();

const emit = defineEmits<{
  (e: "update:open", value: boolean): void;
}>();

const loading = ref(false);
const error = ref<string | null>(null);
const answer = ref<AnswerData | null>(null);
const downloading = ref(false);
const answerBodyRef = ref<HTMLElement | null>(null);
const highlightRefs = ref<HTMLElement[]>([]);

const observation = computed(
  () => answer.value?.observation ?? props.observation ?? null,
);
const engineLabel = computed(
  () =>
    ENGINE_LABELS[observation.value?.engine ?? ""] ??
    observation.value?.engine ??
    "",
);
const statusLabel = computed(
  () =>
    RUN_STATUS_LABELS[observation.value?.status ?? ""] ??
    observation.value?.status ??
    "",
);
const statusType = computed(() => {
  const map: Record<string, "info" | "success" | "warning" | "danger"> = {
    succeeded: "success",
    completed: "success",
    running: "info",
    queued: "info",
    pending: "info",
    failed: "danger",
    partial_failed: "warning",
  };
  return map[observation.value?.status ?? ""] ?? "info";
});
const collectedAtText = computed(() =>
  observation.value?.collected_at
    ? formatFullTime(observation.value.collected_at)
    : "",
);

/** spans 缺失但判定被提及 → 中性提示（不伪造高亮） */
const spansMissingHint = computed(() => {
  const obs = observation.value;
  if (!answer.value || !obs || obs.answer_status !== "answered") return "";
  const mentioned = obs.brands.some((b) => b.mentioned);
  const hasSpans = (answer.value.brand_mentions_spans ?? []).length > 0;
  if (mentioned && !hasSpans) {
    return "已判定品牌被提及，但未定位到命中位置（spans 缺失）";
  }
  return "";
});

/** 按 spans 切分正文（range 越界自动忽略，避免渲染异常） */
function splitParts(text: string, spans: AnswerSpan[]): Part[] {
  if (!text) return [];
  const safeSpans = (spans ?? [])
    .filter((s) => s.start >= 0 && s.end >= s.start && s.end <= text.length)
    .sort((a, b) => a.start - b.start);
  if (safeSpans.length === 0)
    return [{ text, highlight: false, isFirst: false }];

  const parts: Part[] = [];
  let cursor = 0;
  let firstDone = false;
  for (const span of safeSpans) {
    if (span.start > cursor)
      parts.push({
        text: text.slice(cursor, span.start),
        highlight: false,
        isFirst: false,
      });
    parts.push({
      text: text.slice(span.start, span.end),
      highlight: true,
      isFirst: !firstDone,
    });
    firstDone = true;
    cursor = span.end;
  }
  if (cursor < text.length)
    parts.push({ text: text.slice(cursor), highlight: false, isFirst: false });
  return parts;
}

const renderedParts = computed(() =>
  splitParts(
    answer.value?.answer_text ?? "",
    answer.value?.brand_mentions_spans ?? [],
  ),
);

const evidenceDisabled = computed(() => {
  const evidence = answer.value?.evidence;
  return !(
    Array.isArray(evidence) &&
    evidence.length > 0 &&
    evidence[0]?.id != null
  );
});

async function load(): Promise<void> {
  if (props.trackerId <= 0 || props.runId <= 0 || !props.observation) return;
  loading.value = true;
  error.value = null;
  try {
    answer.value = await getAnswer(
      props.trackerId,
      props.runId,
      props.observation.id,
    );
  } catch (err) {
    error.value = parseApiError(err).message || "答案加载失败";
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.open,
  async (open) => {
    if (open) {
      await load();
    } else {
      answer.value = null;
      error.value = null;
    }
  },
);

/** 首次渲染后滚动到首个命中位置（first_mention_offset 对应第一个 span） */
watch(
  () => renderedParts.value,
  async () => {
    if (!props.open || loading.value) return;
    await nextTick();
    if (highlightRefs.value.length > 0) {
      highlightRefs.value[0].scrollIntoView({ block: "center" });
    }
  },
);

async function downloadEvidence(): Promise<void> {
  const evidence = answer.value?.evidence;
  if (
    !Array.isArray(evidence) ||
    evidence.length === 0 ||
    evidence[0]?.id == null
  )
    return;
  downloading.value = true;
  try {
    const { download_url } = await getEvidenceDownloadUrl(
      evidence[0].id as number,
    );
    const blobRes = (await aiVisibilityService.get(download_url, {
      responseType: "blob",
    })) as unknown as Blob;
    const blob =
      blobRes instanceof Blob
        ? blobRes
        : new Blob([blobRes as unknown as ArrayBuffer]);
    const objectUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = objectUrl;
    a.download = `evidence-${props.runId}-${props.observation?.id ?? "obs"}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(objectUrl);
  } catch (err) {
    ElMessage.error(parseApiError(err).message || "下载失败，请重试");
  } finally {
    downloading.value = false;
  }
}

function ownershipClass(ownership: string): string {
  const map: Record<string, string> = {
    own: "ai-ownership-badge--own",
    competitor: "ai-ownership-badge--competitor",
    other: "ai-ownership-badge--other",
  };
  return map[ownership] ?? "ai-ownership-badge--other";
}
</script>

<style scoped lang="scss">
.ai-answer-drawer__wrap {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.ai-answer-drawer__header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.ai-answer-drawer__header-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.ai-answer-drawer__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.ai-answer-drawer__prompt {
  margin: 8px 0 0;
  font-size: 14px;
  line-height: 1.6;
  color: var(--text-primary, var(--el-text-color-primary));
  word-break: break-all;
}

.ai-answer-drawer__chips {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
}

.ai-chip {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;

  &--topic {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
  }

  &--branded {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
    border: 1px dashed var(--el-border-color);
  }

  &--engine {
    background: rgba(102, 126, 234, 0.12);
    color: #667eea;
  }
}

.ai-answer-drawer__time {
  margin-left: auto;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.ai-answer-drawer__body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ai-answer-drawer__error {
  margin: 0;
}

.ai-answer-drawer__empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 40px 16px;
  border: 1px dashed var(--el-border-color-lighter);
  border-radius: 12px;
}

.ai-answer-drawer__empty-text {
  margin: 0;
  color: var(--el-text-color-secondary);
}

.ai-answer-drawer__span-missing {
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-answer-drawer__answer {
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-primary, var(--el-text-color-primary));
  white-space: pre-wrap;
  word-break: break-word;
}

.ai-answer-drawer__highlight {
  background: rgba(102, 126, 234, 0.18);
  border-bottom: 2px solid #667eea;
  border-radius: 2px;
  padding: 0 1px;
  position: relative;
}

.ai-answer-drawer__highlight--first .ai-answer-drawer__first-badge {
  position: absolute;
  top: -14px;
  left: 0;
  background: #667eea;
  color: #fff;
  font-size: 11px;
  line-height: 1.4;
  padding: 0 4px;
  border-radius: 4px;
  white-space: nowrap;
}

.ai-answer-drawer__section {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 8px;
}

.ai-answer-drawer__section-title {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.ai-answer-drawer__section-empty {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.ai-answer-drawer__source-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ai-answer-drawer__source-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.ai-answer-drawer__source-link {
  display: flex;
  flex-direction: column;
  gap: 2px;
  text-decoration: none;
  color: #667eea;
  min-width: 0;

  &:hover {
    text-decoration: underline;
  }
}

.ai-answer-drawer__source-domain {
  font-weight: 600;
  font-size: 13px;
}

.ai-answer-drawer__source-title {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 360px;
}

.ai-ownership-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 4px;
  font-size: 12px;
  flex-shrink: 0;

  &--own {
    background: rgba(102, 126, 234, 0.14);
    color: #667eea;
  }

  &--competitor {
    background: rgba(245, 158, 11, 0.14);
    color: #b45309;
  }

  &--other {
    background: var(--el-fill-color-light);
    color: var(--el-text-color-secondary);
  }
}

.ai-answer-drawer__footer {
  padding: 12px 20px;
  border-top: 1px solid var(--el-border-color-lighter);
  display: flex;
  justify-content: flex-end;
}
</style>
