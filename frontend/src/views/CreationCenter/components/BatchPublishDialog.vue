<template>
  <el-dialog
    v-model="dialogVisible"
    title="批量发布"
    width="680px"
    destroy-on-close
    append-to-body
    align-center
    class="batch-publish-dialog"
    @closed="handleClosed"
  >
    <div class="bp-root">
      <!-- ========== 配置阶段 ========== -->
      <template v-if="phase === 'config'">
        <div class="bp-loading" v-if="platformsLoading">
          <el-icon class="is-loading"><Loading /></el-icon>
          <span>正在加载平台列表...</span>
        </div>

        <template v-else>
          <!-- 内容信息 -->
          <section class="bp-section">
            <div class="bp-section-title">
              <el-icon><Document /></el-icon>
              内容信息
            </div>
            <el-form label-position="top" class="bp-form">
              <el-form-item label="标题">
                <el-input v-model="form.title" placeholder="请输入内容标题" />
              </el-form-item>
              <el-form-item label="摘要">
                <el-input
                  v-model="form.summary"
                  type="textarea"
                  :rows="3"
                  maxlength="200"
                  show-word-limit
                  placeholder="请输入内容摘要"
                />
              </el-form-item>
              <el-form-item label="正文预览">
                <div class="bp-content-preview">{{ form.content || "（暂无正文内容）" }}</div>
              </el-form-item>
            </el-form>
          </section>

          <!-- 平台选择 -->
          <section class="bp-section">
            <div class="bp-section-title">
              <el-icon><Share /></el-icon>
              发布平台
              <el-tag v-if="form.platforms.length" size="small" class="bp-count">
                已选 {{ form.platforms.length }}
              </el-tag>
            </div>
            <el-checkbox-group v-model="form.platforms" class="bp-platforms">
              <el-checkbox
                v-for="p in platforms"
                :key="p.id"
                :value="p.id"
                :disabled="p.configured === false"
                class="bp-platform"
              >
                <span class="bp-platform-inner">
                  <i class="bp-dot" :style="{ background: platformColor(p.id) }"></i>
                  <span>{{ p.name }}</span>
                  <el-tag
                    v-if="p.configured === false"
                    size="small"
                    type="info"
                    class="bp-unconfigured"
                  >
                    未配置
                  </el-tag>
                </span>
              </el-checkbox>
            </el-checkbox-group>
            <div v-if="!form.platforms.length" class="bp-hint">
              请至少选择一个发布平台
            </div>
          </section>

          <!-- 发布选项 -->
          <section class="bp-section">
            <div class="bp-section-title">
              <el-icon><Setting /></el-icon>
              发布选项
            </div>
            <div class="bp-options">
              <div class="bp-option">
                <div class="bp-option-text">
                  <span class="bp-option-label">设为草稿</span>
                  <span class="bp-option-desc">发布为草稿，不公开显示</span>
                </div>
                <el-switch v-model="form.publishDraft" />
              </div>
              <div class="bp-option">
                <div class="bp-option-text">
                  <span class="bp-option-label">定时发布</span>
                  <span class="bp-option-desc">指定发布时间，届时自动发布</span>
                </div>
                <el-switch v-model="scheduleEnabled" />
              </div>
              <div v-if="scheduleEnabled" class="bp-schedule">
                <el-date-picker
                  v-model="form.scheduledTime"
                  type="datetime"
                  placeholder="选择发布时间"
                  :disabled-date="disablePast"
                  value-format="YYYY-MM-DD HH:mm:ss"
                  class="bp-date-picker"
                />
              </div>
            </div>
          </section>

          <!-- 各平台适配预览 -->
          <section v-if="previews.length" class="bp-section">
            <div class="bp-section-title">
              <el-icon><View /></el-icon>
              平台适配预览
            </div>
            <div class="bp-previews">
              <div v-for="pv in previews" :key="pv.platform" class="bp-preview-card">
                <div class="bp-preview-head">
                  <i class="bp-dot" :style="{ background: platformColor(pv.platform) }"></i>
                  <span class="bp-preview-platform">{{ platformName(pv.platform) }}</span>
                  <el-tooltip
                    v-if="pv.warnings.length"
                    :content="pv.warnings.join('；')"
                    placement="top"
                  >
                    <el-icon class="bp-warn"><Warning /></el-icon>
                  </el-tooltip>
                </div>
                <div class="bp-preview-title">{{ pv.title || "（无标题）" }}</div>
                <div class="bp-preview-content">{{ pv.content || "（无内容）" }}</div>
              </div>
            </div>
          </section>
        </template>
      </template>

      <!-- ========== 结果阶段 ========== -->
      <template v-else-if="phase === 'result' && result">
        <div class="bp-result-head" :class="allSuccess ? 'ok' : 'partial'">
          <el-icon class="bp-result-icon">
            <CircleCheck v-if="allSuccess" />
            <Warning v-else />
          </el-icon>
          <div class="bp-result-meta">
            <span class="bp-result-title">
              {{ allSuccess ? "全部发布成功" : "部分平台发布失败" }}
            </span>
            <span class="bp-result-sub">
              批次 {{ result.batch_id }} · 成功
              <b class="ok-text">{{ result.success_count }}</b>
              / {{ result.total }}
            </span>
          </div>
        </div>

        <div class="bp-result-list">
          <div
            v-for="r in result.results"
            :key="r.platform"
            class="bp-result-item"
          >
            <i class="bp-dot" :style="{ background: platformColor(r.platform) }"></i>
            <span class="bp-result-platform">{{ platformName(r.platform) }}</span>
            <el-tag :type="r.success ? 'success' : 'danger'" size="small">
              {{ r.success ? "成功" : "失败" }}
            </el-tag>
            <el-link
              v-if="r.url"
              :href="r.url"
              target="_blank"
              type="primary"
              :underline="false"
              class="bp-result-link"
            >
              查看
            </el-link>
            <span v-else-if="r.error" class="bp-result-error">{{ r.error }}</span>
          </div>
        </div>

        <div v-if="result.errors.length" class="bp-global-errors">
          <div v-for="(e, i) in result.errors" :key="i" class="bp-global-error">
            <el-icon><Warning /></el-icon>
            {{ e }}
          </div>
        </div>
      </template>
    </div>

    <template #footer>
      <div class="bp-footer">
        <template v-if="phase === 'config'">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button
            :loading="previewing"
            :disabled="!canPreview"
            @click="handlePreview"
          >
            <el-icon v-if="!previewing"><View /></el-icon>
            预览
          </el-button>
          <el-button
            type="primary"
            :loading="publishing"
            :disabled="!canPublish"
            @click="handlePublish"
          >
            <el-icon v-if="!publishing"><Promotion /></el-icon>
            发布
          </el-button>
        </template>
        <template v-else-if="phase === 'result'">
          <el-button @click="dialogVisible = false">关闭</el-button>
          <el-button type="primary" @click="resetToConfig">再次发布</el-button>
        </template>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import {
  CircleCheck,
  Document,
  Loading,
  Promotion,
  Setting,
  Share,
  View,
  Warning,
} from "@element-plus/icons-vue";
import api from "@/api";
import type {
  BatchPublishResult,
  ContentPreview,
  PlatformInfo,
} from "@/api/modules/batchPublish";

// 平台显示名与品牌色（与 config/theme.ts PLATFORM_COLORS 保持一致）
const PLATFORM_META: Record<string, { name: string; color: string }> = {
  wechat: { name: "微信公众号", color: "#07C160" },
  weibo: { name: "微博", color: "#E6162D" },
  xiaohongshu: { name: "小红书", color: "#FF2442" },
  toutiao: { name: "今日头条", color: "#FF6B35" },
};

const props = defineProps({
  /** 控制弹窗显示/隐藏 */
  visible: { type: Boolean, default: false },
  /** 内容标题 */
  title: { type: String, default: "" },
  /** 内容正文 */
  content: { type: String, default: "" },
  /** 内容摘要 */
  summary: { type: String, default: "" },
  /** 关联内容 ID */
  contentId: { type: Number, default: null },
});

const emit = defineEmits<{
  (e: "update:visible", value: boolean): void;
  (e: "published", result: BatchPublishResult): void;
}>();

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit("update:visible", val),
});

const phase = ref<"config" | "result">("config");
const platforms = ref<PlatformInfo[]>([]);
const platformsLoading = ref(false);
const previewing = ref(false);
const publishing = ref(false);
const previews = ref<ContentPreview[]>([]);
const result = ref<BatchPublishResult | null>(null);
const scheduleEnabled = ref(false);

const form = ref({
  title: "",
  summary: "",
  content: "",
  platforms: [] as string[],
  publishDraft: false,
  scheduledTime: null as string | null,
});

// 弹窗打开时加载平台列表并回填内容
watch(
  () => props.visible,
  (val) => {
    if (val) {
      resetToConfig();
      form.value.title = props.title;
      form.value.summary = props.summary;
      form.value.content = props.content;
      loadPlatforms();
    }
  },
);

const loadPlatforms = async () => {
  platformsLoading.value = true;
  try {
    const res = await api.batchPublish.getPlatforms();
    const data = res?.data ?? res;
    platforms.value = data?.platforms || [];
  } catch {
    platforms.value = [];
    ElMessage.error("加载平台列表失败");
  } finally {
    platformsLoading.value = false;
  }
};

const canPublish = computed(() => {
  return (
    form.value.title.trim() !== "" &&
    form.value.content.trim() !== "" &&
    form.value.platforms.length > 0 &&
    !publishing.value
  );
});

const canPreview = computed(() => {
  return (
    form.value.title.trim() !== "" &&
    form.value.content.trim() !== "" &&
    form.value.platforms.length > 0 &&
    !previewing.value
  );
});

const disablePast = (date: Date) => date.getTime() < Date.now() - 86400000;

const platformName = (id: string) => PLATFORM_META[id]?.name ?? id;
const platformColor = (id: string) => PLATFORM_META[id]?.color ?? "#667eea";

const allSuccess = computed(() => {
  if (!result.value) return false;
  return (
    result.value.failed_count === 0 &&
    result.value.results.every((r) => r.success)
  );
});

const handlePreview = async () => {
  if (!canPreview.value) return;
  previewing.value = true;
  previews.value = [];
  try {
    const res = await api.batchPublish.preview({
      title: form.value.title,
      content: form.value.content,
      summary: form.value.summary || null,
      platforms: form.value.platforms,
    });
    const data = res?.data ?? res;
    previews.value = data?.previews || [];
    if (!previews.value.length) ElMessage.info("预览完成，但未返回内容");
  } catch {
    ElMessage.error("预览失败");
  } finally {
    previewing.value = false;
  }
};

const handlePublish = async () => {
  if (!canPublish.value) return;
  if (scheduleEnabled.value && !form.value.scheduledTime) {
    ElMessage.warning("请选择定时发布时间");
    return;
  }
  publishing.value = true;
  try {
    const payload = {
      content_id: props.contentId ?? null,
      title: form.value.title,
      content: form.value.content,
      summary: form.value.summary || null,
      platforms: form.value.platforms,
      options: {
        publish_draft: form.value.publishDraft,
        adaptive_content: true,
        scheduled_time: scheduleEnabled.value
          ? form.value.scheduledTime
          : null,
      },
    };
    const res = await api.batchPublish.publish(payload);
    const data = res?.data ?? res;
    result.value = data as BatchPublishResult;
    phase.value = "result";
    emit("published", result.value);
  } catch {
    ElMessage.error("批量发布失败");
  } finally {
    publishing.value = false;
  }
};

const resetToConfig = () => {
  phase.value = "config";
  result.value = null;
  previews.value = [];
  scheduleEnabled.value = false;
  form.value.publishDraft = false;
  form.value.scheduledTime = null;
};

const handleClosed = () => {
  resetToConfig();
};
</script>

<style lang="scss" scoped>
/* 统一 GEO 主题令牌 —— 弹窗 append-to-body，需在本组件根部自持（映射全局语义契约） */
.bp-root {
  --geo-accent: var(--action-primary);
  --geo-accent-soft: rgba(102, 126, 234, 0.12);
  --geo-danger: var(--status-danger);
  --geo-warn: var(--status-warning);
  --geo-text: var(--text-primary);
  --geo-text-muted: var(--text-secondary);
  --geo-border: var(--border-subtle);
  --geo-panel: var(--surface-card);
  --geo-panel-soft: var(--surface-elevated);
  --geo-font-display: "Space Grotesk", "Helvetica Neue", sans-serif;
  --geo-font-body: "IBM Plex Sans", "Helvetica Neue", "PingFang SC", sans-serif;

  /* 让弹窗内 Element Plus 组件跟随品牌紫 */
  --el-color-primary: var(--action-primary);
  --el-color-primary-light-3: #8597ee;
  --el-color-primary-light-5: #a3b0f1;
  --el-color-primary-light-7: #c2caf6;
  --el-color-primary-light-8: #d3d9f9;
  --el-color-primary-light-9: #f1f3fe;
  --el-color-primary-dark-2: #5063d0;
  --el-bg-color: var(--surface-card);
  --el-bg-color-overlay: var(--surface-elevated);
  --el-fill-color-blank: var(--surface-card);
  --el-text-color-primary: var(--text-primary);
  --el-text-color-regular: var(--text-secondary);
  --el-text-color-secondary: var(--text-tertiary);
  --el-border-color: var(--border-default);
  --el-border-color-light: var(--border-subtle);
  --el-border-color-lighter: var(--border-subtle);

  display: flex;
  flex-direction: column;
  gap: 16px;
  color: var(--geo-text);
  font-family: var(--geo-font-body);
}

/* ============ 配置阶段 ============ */

.bp-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 32px 0;
  color: var(--geo-text-muted);
  font-size: 13px;

  .el-icon {
    font-size: 18px;
  }
}

.bp-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px;
  border: 1px solid var(--geo-border);
  border-radius: 12px;
  background: var(--geo-panel);
}

.bp-section-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: var(--geo-font-display);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.3px;
  color: var(--geo-text);

  .el-icon {
    color: var(--geo-accent);
    font-size: 15px;
  }
}

.bp-count {
  margin-left: 2px;
}

.bp-form {
  :deep(.el-form-item__label) {
    color: var(--geo-text-muted);
    font-size: 12px;
    padding-bottom: 4px;
  }

  :deep(.el-form-item) {
    margin-bottom: 12px;
  }

  :deep(.el-form-item:last-child) {
    margin-bottom: 0;
  }
}

.bp-content-preview {
  max-height: 120px;
  overflow-y: auto;
  padding: 10px 12px;
  border: 1px solid var(--geo-border);
  border-radius: 8px;
  background: var(--geo-panel-soft);
  font-size: 12px;
  line-height: 1.6;
  color: var(--geo-text-muted);
  white-space: pre-wrap;
  word-break: break-word;
}

/* 平台选择 */
.bp-platforms {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  width: 100%;
}

.bp-platform {
  margin-right: 0;
  height: 100%;

  :deep(.el-checkbox__inner) {
    border-color: var(--geo-border);
  }
}

.bp-platform-inner {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.bp-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.bp-unconfigured {
  margin-left: auto;
  transform: scale(0.9);
}

.bp-hint {
  font-size: 12px;
  color: var(--geo-warn);
}

/* 选项 */
.bp-options {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.bp-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 0;
}

.bp-option-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.bp-option-label {
  font-size: 13px;
  color: var(--geo-text);
}

.bp-option-desc {
  font-size: 11px;
  color: var(--geo-text-muted);
}

.bp-schedule {
  padding-top: 4px;
}

.bp-date-picker {
  width: 100%;
}

/* 各平台预览 */
.bp-previews {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 10px;
  max-height: 260px;
  overflow-y: auto;
  padding-right: 2px;
}

.bp-preview-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 10px 12px;
  border: 1px solid var(--geo-border);
  border-radius: 10px;
  background: var(--geo-panel-soft);
}

.bp-preview-head {
  display: flex;
  align-items: center;
  gap: 6px;
}

.bp-preview-platform {
  font-size: 12px;
  font-weight: 600;
  color: var(--geo-text);
}

.bp-warn {
  margin-left: auto;
  color: var(--geo-warn);
  font-size: 14px;
}

.bp-preview-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--geo-text);
  line-height: 1.4;
}

.bp-preview-content {
  font-size: 12px;
  line-height: 1.55;
  color: var(--geo-text-muted);
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* ============ 结果阶段 ============ */

.bp-result-head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  border-radius: 12px;
  border: 1px solid var(--geo-border);

  &.ok {
    background: rgba(0, 212, 170, 0.1);
    border-color: rgba(0, 212, 170, 0.35);
  }

  &.partial {
    background: rgba(255, 149, 0, 0.1);
    border-color: rgba(255, 149, 0, 0.35);
  }
}

.bp-result-icon {
  font-size: 26px;

  .ok & {
    color: var(--geo-accent);
  }

  .partial & {
    color: var(--geo-warn);
  }
}

.bp-result-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.bp-result-title {
  font-family: var(--geo-font-display);
  font-size: 15px;
  font-weight: 700;
  color: var(--geo-text);
}

.bp-result-sub {
  font-size: 12px;
  color: var(--geo-text-muted);

  .ok-text {
    color: var(--geo-accent);
  }
}

.bp-result-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 280px;
  overflow-y: auto;
}

.bp-result-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid var(--geo-border);
  border-radius: 10px;
  background: var(--geo-panel);
}

.bp-result-platform {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  color: var(--geo-text);
}

.bp-result-link {
  font-size: 12px;
}

.bp-result-error {
  flex: 1;
  min-width: 0;
  font-size: 12px;
  color: var(--geo-danger);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bp-global-errors {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.bp-global-error {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--geo-danger);

  .el-icon {
    font-size: 14px;
  }
}

/* 底部 */
.bp-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

/* ============ 响应式 ============ */

@media (max-width: 560px) {
  .bp-platforms {
    grid-template-columns: 1fr;
  }

  .bp-previews {
    grid-template-columns: 1fr;
  }
}

@media (prefers-reduced-motion: reduce) {
  .bp-root * {
    transition: none !important;
  }
}
</style>
