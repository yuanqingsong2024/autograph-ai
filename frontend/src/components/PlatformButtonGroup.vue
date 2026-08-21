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
      <span class="platform-emoji">{{ emojiOf(platform) }}</span>
      <span class="platform-name">{{ platform.label }}</span>
    </button>
  </div>
</template>

<script setup>
const PLATFORM_EMOJI = {
  weibo: "🔥",
  zhihu: "💡",
  baidu: "🔍",
  "36kr": "📱",
  huxiu: "🐯",
  sspai: "📲",
  ithome: "💻",
  wallstreetcn: "📈",
  cls: "💹",
  wechat: "💬",
  toutiao: "📰",
  xiaohongshu: "📕",
  douyin: "🎵",
  bilibili: "📺",
  kuaishou: "🎬",
};

const props = defineProps({
  platforms: { type: Array, required: true },
  modelValue: { type: Array, default: () => [] },
  disabled: { type: Boolean, default: false },
});

const emit = defineEmits(["update:modelValue"]);

function emojiOf(platform) {
  if (platform.emoji) return platform.emoji;
  return PLATFORM_EMOJI[platform.value] || "🌐";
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