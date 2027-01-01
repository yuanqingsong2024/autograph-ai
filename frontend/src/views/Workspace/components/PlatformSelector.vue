<template>
  <el-card class="platform-selector" shadow="never">
    <template #header>
      <div class="card-header">
        <span>发布平台</span>
        <el-tag size="small" type="info" effect="plain" round>
          已选 {{ modelValue.length }} 个平台
        </el-tag>
      </div>
    </template>

    <div class="platform-content">
      <el-checkbox-group v-model="selectedPlatforms" @change="handleChange">
        <div class="platform-grid">
          <el-checkbox
            v-for="platform in platforms"
            :key="platform.value"
            :value="platform.value"
            class="platform-checkbox"
          >
            <div
              class="platform-card"
              :class="{ selected: modelValue.includes(platform.value) }"
            >
              <div class="platform-icon-wrap">
                <div
                  class="platform-icon"
                  :style="{ background: platform.color }"
                >
                  {{ platform.shortLabel.charAt(0) }}
                </div>
                <span
                  v-if="platform.badge"
                  class="platform-badge"
                  :class="`badge-${platform.badgeType || 'info'}`"
                >
                  {{ platform.badge }}
                </span>
              </div>
              <span class="platform-name">{{ platform.shortLabel }}</span>
            </div>
          </el-checkbox>
        </div>
      </el-checkbox-group>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";

interface Platform {
  value: string;
  label: string;
  /** Fixed-width grid label (short, consistent) */
  shortLabel: string;
  color: string;
  badge?: string;
  badgeType?: "success" | "warning" | "danger" | "info" | "primary";
}

const props = defineProps<{
  modelValue: string[];
}>();

const emit = defineEmits<{
  "update:modelValue": [value: string[]];
}>();

const selectedPlatforms = ref<string[]>([...props.modelValue]);

const platforms: Platform[] = [
  {
    value: "weibo",
    label: "微博",
    shortLabel: "微博",
    color: "#ff8200",
    badge: "热门",
    badgeType: "danger",
  },
  {
    value: "zhihu",
    label: "知乎",
    shortLabel: "知乎",
    color: "#0084ff",
    badge: "推荐",
    badgeType: "primary",
  },
  {
    value: "xiaohongshu",
    label: "小红书",
    shortLabel: "小红书",
    color: "#ff2442",
    badge: "年轻",
    badgeType: "warning",
  },
  { value: "douyin", label: "抖音", shortLabel: "抖音", color: "#000000" },
  {
    value: "wechat",
    label: "微信公众号",
    shortLabel: "公众号",
    color: "#07c160",
  },
  { value: "bilibili", label: "B站", shortLabel: "B站", color: "#fb7299" },
  { value: "toutiao", label: "头条", shortLabel: "头条", color: "#f85959" },
  { value: "baidu", label: "百家号", shortLabel: "百家号", color: "#2932e1" },
];

watch(
  () => props.modelValue,
  (newVal) => {
    selectedPlatforms.value = [...newVal];
  },
);

function handleChange(value: string[]) {
  emit("update:modelValue", value);
}
</script>

<style scoped>
.platform-selector {
  border-radius: var(--radius-md, 12px);
  border: 1px solid var(--el-border-color-lighter);
}

.platform-selector :deep(.el-card__header) {
  padding: 12px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.platform-selector :deep(.el-card__body) {
  padding: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary, var(--el-text-color-primary));
}

.platform-content {
  padding: 0;
}

.platform-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-card-gap, 12px);
  align-items: stretch;
}

.platform-checkbox {
  margin: 0 !important;
  height: 100%;
  width: 100%;
}

.platform-checkbox :deep(.el-checkbox__input) {
  display: none;
}

.platform-checkbox :deep(.el-checkbox__label) {
  padding: 0;
  width: 100%;
  height: 100%;
  display: block;
  line-height: normal;
}

.platform-card {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  gap: 8px;
  width: 100%;
  min-height: 88px;
  padding: 12px 4px;
  background: var(--el-fill-color-light);
  border: 2px solid transparent;
  border-radius: var(--radius-sm, 8px);
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    background-color 0.2s ease;
}

.platform-card:hover {
  background: var(--el-fill-color);
}

.platform-card.selected {
  border-color: var(--action-primary, #1a73e8);
  background: var(--color-primary-light-9, #e8f0fe);
  box-shadow: none;
}

.platform-icon-wrap {
  position: relative;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
}

.platform-icon {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-sm, 8px);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 700;
  color: #fff;
  line-height: 1;
}

.platform-badge {
  position: absolute;
  top: -6px;
  right: -10px;
  padding: 0 4px;
  height: 16px;
  line-height: 16px;
  font-size: 10px;
  font-weight: 600;
  border-radius: var(--radius-pill, 100px);
  white-space: nowrap;
  color: #fff;
  background: var(--el-color-info);
}

.platform-badge.badge-danger {
  background: var(--el-color-danger, #ea4335);
}

.platform-badge.badge-warning {
  background: var(--el-color-warning, #f9ab00);
}

.platform-badge.badge-primary {
  background: var(--action-primary, #1a73e8);
}

.platform-badge.badge-success {
  background: var(--el-color-success, #34a853);
}

.platform-badge.badge-info {
  background: var(--el-color-info, #5f6368);
}

.platform-name {
  display: block;
  width: 100%;
  height: 16px;
  font-size: 12px;
  font-weight: 500;
  line-height: 16px;
  text-align: center;
  color: var(--text-primary, var(--el-text-color-primary));
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 768px) {
  .platform-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
