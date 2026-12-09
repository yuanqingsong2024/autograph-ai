<template>
  <div class="platform-button-group" :class="{ 'is-disabled': disabled }">
    <button
      v-for="platform in platforms"
      :key="platform.value"
      type="button"
      class="platform-button"
      :class="{
        'platform-button--selected': isSelected(platform.value),
        'platform-button--disabled': disabled,
      }"
      :disabled="disabled"
      @click="toggle(platform.value)"
    >
      <!-- A-M2：平台图标改用项目图标集（Element Plus），⛔ 不再用 emoji（🔥💡🔍 等） -->
      <el-icon class="platform-icon"><component :is="iconOf(platform)" /></el-icon>
      <span class="platform-name">{{ platform.label }}</span>
    </button>
  </div>
</template>

<script setup>
import {
  ChatDotRound,
  Reading,
  Search,
  Cellphone,
  Compass,
  Promotion,
  Monitor,
  TrendCharts,
  DataLine,
  ChatLineSquare,
  Document,
  Notebook,
  VideoCamera,
  Film,
  VideoPlay,
  Platform,
} from "@element-plus/icons-vue";

// A-M2：每个平台映射到一个 Element Plus 图标组件，替代原 emoji。
// 取值仍优先 platform.icon（若上游显式给出），否则按 value 兜底，最后回落到 Platform。
// ⚠️ 原兜底用的是 Globe —— @element-plus/icons-vue 并无该导出，import 得到 undefined，
// 未知平台会渲染成空白图标。改用真实存在且已登记的 Platform。
const PLATFORM_ICON = {
  weibo: ChatDotRound,
  zhihu: Reading,
  baidu: Search,
  "36kr": Cellphone,
  huxiu: Compass,
  sspai: Promotion,
  ithome: Monitor,
  wallstreetcn: TrendCharts,
  cls: DataLine,
  wechat: ChatLineSquare,
  toutiao: Document,
  xiaohongshu: Notebook,
  douyin: VideoCamera,
  bilibili: Film,
  kuaishou: VideoPlay,
};

const props = defineProps({
  platforms: { type: Array, required: true },
  modelValue: { type: Array, default: () => [] },
  disabled: { type: Boolean, default: false },
});

const emit = defineEmits(["update:modelValue"]);

function iconOf(platform) {
  return PLATFORM_ICON[platform.value] || Platform;
}

function isSelected(value) {
  return (props.modelValue || []).includes(value);
}

function toggle(value) {
  const current = props.modelValue || [];
  if (current.includes(value)) {
    emit("update:modelValue", current.filter((p) => p !== value));
  } else {
    emit("update:modelValue", [...current, value]);
  }
}
</script>

<style scoped>
.platform-button-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.platform-button-group.is-disabled {
  opacity: 0.7;
  pointer-events: none;
}

.platform-button {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid var(--el-border-color);
  border-radius: 16px;
  background: var(--el-bg-color);
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: 12px;
  color: var(--el-text-color-regular);
  white-space: nowrap;
}

.platform-button:hover {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

.platform-button--selected {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
  font-weight: 500;
}

.platform-button--disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.platform-emoji {
  font-size: 14px;
  line-height: 1;
}
</style>