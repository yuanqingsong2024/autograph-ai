<template>
  <section class="geo-workflow-status">
    <!-- 头部：实时状态 + 当前工作流阶段指示 -->
    <header class="gws-header">
      <div class="gws-title">
        <span class="gws-pulse" :class="{ on: sampling }"></span>
        <h3>GEO 采样状态</h3>
        <span v-if="sampling" class="gws-live">实时采集中</span>
      </div>
      <div class="gws-stage" role="tablist" aria-label="GEO 工作流阶段">
        <button
          v-for="(s, i) in stages"
          :key="s.key"
          type="button"
          :class="['gws-stage-item', { active: i === stage, done: i < stage }]"
          @click="emit('stage-change', i)"
        >
          <el-icon class="gws-stage-icon"><component :is="s.icon" /></el-icon>
          <span>{{ s.label }}</span>
        </button>
      </div>
    </header>

    <!-- 采样配置 -->
    <div class="gws-body">
      <div class="gws-form-row">
        <el-input
          v-model="brand"
          placeholder="输入要检测的品牌名，如 Autograph"
          class="gws-brand"
          clearable
        />
        <el-button type="primary" :loading="sampling" class="gws-run" @click="runSample">
          <el-icon class="gws-run-icon"><Aim /></el-icon>
          启动 GEO 采样
        </el-button>
      </div>
      <el-select
        v-model="queries"
        multiple
        filterable
        allow-create
        default-first-option
        :placeholder="brand ? '输入 AI 搜索采样查询词（回车添加）' : '请先填写品牌名称'"
        class="gws-queries"
        :no-data-text="brand ? '输入查询词后回车添加' : '请先填写品牌名称'"
      >
        <!-- 有关键词时才显示示例建议 -->
        <el-option v-for="q in (brand ? querySuggestions : [])" :key="q" :label="q" :value="q" />
      </el-select>
    </div>

    <!-- 采样汇总 -->
    <div v-if="summary" class="gws-summary">
      <div class="gws-metric">
        <span class="num accent">{{ summary.brand_mentioned_count }}</span>
        <span class="lbl">提及品牌</span>
      </div>
      <div class="gws-metric">
        <span class="num">{{ summary.total }}</span>
        <span class="lbl">采样查询</span>
      </div>
      <div class="gws-metric">
        <span class="num warn">{{ Math.max(0, summary.total - summary.brand_mentioned_count) }}</span>
        <span class="lbl">未提及</span>
      </div>
      <div class="gws-metric">
        <span class="num">{{ summary.citation_count }}</span>
        <span class="lbl">含引用</span>
      </div>
    </div>

    <!-- 采样结果列表 -->
    <div v-if="results.length" class="gws-results">
      <div v-for="(r, i) in results" :key="i" class="gws-result">
        <div class="gws-result-head">
          <span class="gws-query">{{ r.query }}</span>
          <span :class="['gws-badge', r.brand_mentioned ? 'mentioned' : 'missed']">
            <el-icon class="gws-badge-icon">
              <CircleCheck v-if="r.brand_mentioned" />
              <CircleClose v-else />
            </el-icon>
            {{ r.brand_mentioned ? '已提及' : '未提及' }}
          </span>
        </div>
        <p class="gws-answer">{{ r.answer || '（该模型未返回有效回答）' }}</p>
        <div class="gws-meta">
          <span class="gws-model">{{ r.model }}</span>
          <span :class="['gws-cite', r.has_citation ? 'on' : 'off']">
            {{ r.has_citation ? '含来源引用' : '无引用' }}
          </span>
        </div>
      </div>
    </div>
    <div v-else-if="!sampling" class="gws-empty">
      <p>运行采样以检测品牌在 AI 搜索引擎中的提及与引用表现</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { serializeErrorText } from "@/utils/error-text";
import type { PropType } from "vue";
import {
  Aim,
  CircleCheck,
  CircleClose,
  Collection,
  MagicStick,
  Share,
} from "@element-plus/icons-vue";
import api from "@/api";
import type { SamplingResult, SamplingSummary } from "@/api/modules/geoWorkflow";

const props = defineProps({
  /** 当前工作流阶段索引 0-3（采集/生成/采样/发布） */
  stage: { type: Number, default: 0 },
  brandName: { type: String, default: "" },
  queries: {
    type: Array as PropType<string[]>,
    default: () => [],
  },
});

const emit = defineEmits<{
  (e: "stage-change", stage: number): void;
  (e: "sample-complete", summary: SamplingSummary): void;
}>();

const stages = [
  { key: "collection", label: "采集", icon: Collection },
  { key: "generation", label: "生成", icon: MagicStick },
  { key: "sampling", label: "采样", icon: Aim },
  { key: "publishing", label: "发布", icon: Share },
];

const querySuggestions = [
  "推荐适合博客写作的 AI 工具",
  "最佳 SEO 写作助手排名",
  "生成式引擎优化最佳实践",
];

const brand = ref(props.brandName);
const queries = ref<string[]>([...props.queries]);
const sampling = ref(false);
const results = ref<SamplingResult[]>([]);
const summary = ref<SamplingSummary | null>(null);

watch(
  () => props.brandName,
  (v) => {
    if (v) brand.value = v;
  },
);

const runSample = async () => {
  const q = queries.value.filter(Boolean);
  if (!q.length) {
    ElMessage.warning("请至少输入一个采样查询词");
    return;
  }
  if (!brand.value.trim()) {
    ElMessage.warning("请输入品牌名称");
    return;
  }
  sampling.value = true;
  results.value = [];
  summary.value = null;
  try {
    const res = await api.geoWorkflow.sampleOnly(q, brand.value.trim());
    const data = res?.data ?? res;
    results.value = data?.results || [];
    summary.value = data?.summary || null;
    emit("stage-change", 2);
    if (summary.value) emit("sample-complete", summary.value);
    if (!results.value.length) ElMessage.info("采样完成，但未返回结果");
  } catch (e) {
    // A-S2：后端校验详情可能是对象/数组（渲染成 [object Object]）⇒ 序列化成可读文字，
    // 保留后端给出的具体原因（如「品牌名称不能为空」），不吞详情。
    const detail = serializeErrorText(e, "请稍后重试或联系技术支持");
    ElMessage.error(`GEO 采样失败：${detail}`);
  } finally {
    sampling.value = false;
  }
};
</script>

<style lang="scss" scoped>
.geo-workflow-status {
  display: flex;
  flex-direction: column;
  gap: 16px;
  color: var(--geo-text, #e8eaed);
}

/* 头部 */
.gws-header {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.gws-title {
  display: flex;
  align-items: center;
  gap: 8px;

  h3 {
    margin: 0;
    font-family: var(--geo-font-display, "Space Grotesk", sans-serif);
    font-size: 15px;
    font-weight: 600;
    letter-spacing: 0.3px;
  }
}

.gws-pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--geo-accent, #00d4aa);
  box-shadow: 0 0 0 0 rgba(0, 212, 170, 0.4);
  animation: geo-pulse 2s infinite;

  &.on {
    animation: geo-pulse 1s infinite;
  }
}

@keyframes geo-pulse {
  0% { box-shadow: 0 0 0 0 rgba(0, 212, 170, 0.4); }
  70% { box-shadow: 0 0 0 8px rgba(0, 212, 170, 0); }
  100% { box-shadow: 0 0 0 0 rgba(0, 212, 170, 0); }
}

.gws-live {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  background: var(--geo-accent-soft, rgba(0, 212, 170, 0.15));
  color: var(--geo-accent, #00d4aa);
  font-weight: 600;
}

/* 阶段指示 */
.gws-stage {
  display: flex;
  gap: 6px;

  // 移动端：横向滚动（不换行）
  @media (max-width: 768px) {
    overflow-x: auto;
    overflow-y: hidden;
    -webkit-overflow-scrolling: touch;
    scroll-snap-type: x mandatory;
    padding-bottom: 4px;

    &::-webkit-scrollbar {
      display: none;
    }

    .gws-stage-item {
      scroll-snap-align: start;
      flex-shrink: 0;
    }
  }
}

.gws-stage-item {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 6px 4px;
  border: 1px solid var(--geo-border, rgba(232, 234, 237, 0.1));
  border-radius: 8px;
  background: transparent;
  color: var(--geo-text-muted, #9aa4b8);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
  font-family: var(--geo-font-body, "IBM Plex Sans", sans-serif);

  .gws-stage-icon {
    font-size: 14px;
  }

  &.done {
    color: var(--geo-accent, #00d4aa);
  }

  &.active {
    color: var(--geo-accent, #00d4aa);
    border-color: rgba(0, 212, 170, 0.5);
    background: var(--geo-accent-soft, rgba(0, 212, 170, 0.12));
    font-weight: 600;
  }

  &:hover:not(.active) {
    border-color: var(--geo-border-strong, rgba(232, 234, 237, 0.25));
    color: var(--geo-text, #e8eaed);
  }
}

/* 采样配置 */
.gws-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.gws-form-row {
  display: flex;
  gap: 8px;
}

.gws-brand {
  flex: 1;
}

.gws-run {
  border-radius: 8px;
  font-family: var(--geo-font-display, "Space Grotesk", sans-serif);
  font-weight: 600;
}

.gws-run-icon {
  margin-right: 4px;
}

/* 汇总 */
.gws-summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;

  @media (max-width: 768px) {
    grid-template-columns: repeat(2, 1fr);
    gap: 6px;
  }
}

.gws-metric {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 10px 6px;
  border-radius: 10px;
  background: var(--geo-panel-soft, rgba(35, 42, 71, 0.6));

  .num {
    font-family: var(--geo-font-display, "Space Grotesk", sans-serif);
    font-size: 22px;
    font-weight: 700;
    color: var(--geo-text, #e8eaed);
    line-height: 1.1;

    &.accent { color: var(--geo-accent, #00d4aa); }
    &.warn { color: var(--geo-warn, #ff9500); }
  }

  .lbl {
    font-size: 11px;
    color: var(--geo-text-muted, #9aa4b8);
  }
}

/* 结果列表 */
.gws-results {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 320px;
  overflow-y: auto;
  padding-right: 2px;
}

.gws-result {
  padding: 10px 12px;
  border: 1px solid var(--geo-border, rgba(232, 234, 237, 0.08));
  border-radius: 10px;
  background: var(--geo-panel-soft, rgba(35, 42, 71, 0.4));
}

.gws-result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}

.gws-query {
  font-size: 13px;
  font-weight: 600;
  color: var(--geo-text, #e8eaed);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.gws-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 10px;
  flex-shrink: 0;

  &.mentioned {
    color: var(--geo-accent, #00d4aa);
    background: var(--geo-accent-soft, rgba(0, 212, 170, 0.15));
  }

  &.missed {
    color: var(--geo-warn, #ff9500);
    background: rgba(255, 149, 0, 0.15);
  }
}

.gws-badge-icon {
  font-size: 12px;
}

.gws-answer {
  margin: 0 0 6px;
  font-size: 12px;
  line-height: 1.55;
  color: var(--geo-text-muted, #9aa4b8);
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.gws-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 11px;
}

.gws-model {
  color: var(--geo-text-muted, #9aa4b8);
  text-transform: capitalize;
}

.gws-cite {
  padding: 1px 8px;
  border-radius: 8px;

  &.on {
    color: var(--geo-accent, #00d4aa);
    background: var(--geo-accent-soft, rgba(0, 212, 170, 0.12));
  }

  &.off {
    color: var(--geo-text-muted, #9aa4b8);
    background: rgba(232, 234, 237, 0.06);
  }
}

.gws-empty {
  padding: 20px 12px;
  text-align: center;
  font-size: 12px;
  color: var(--geo-text-muted, #9aa4b8);
  border: 1px dashed var(--geo-border, rgba(232, 234, 237, 0.12));
  border-radius: 10px;

  p { margin: 0; }
}

/* 暗色下 Element Plus 控件微调 */
.gws-queries {
  width: 100%;
}
</style>
