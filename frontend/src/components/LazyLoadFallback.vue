<template>
  <!--
    动态 import 重试全部失败后的降级 UI（FRONTEND-CHUNK-RETRY-01）。
    ⛔ 刻意与 index.html 的 SPA 兜底块区分：不同文案、不同 DOM 结构。
    兜底块是「整页只剩一张错误卡」，本组件是挂载在应用内的局部/整页占位，
    用户点「重新加载」只会重新拉取模块，不会丢失 SPA 状态。
  -->
  <div
    class="lazy-load-fallback"
    :class="`lazy-load-fallback--${variant}`"
    data-testid="lazy-load-fallback"
    role="alert"
    aria-live="assertive"
  >
    <div class="lazy-load-fallback__card">
      <div class="lazy-load-fallback__icon" aria-hidden="true">📶</div>
      <h2
        class="lazy-load-fallback__title"
        data-testid="lazy-load-fallback-title"
      >
        {{ title }}
      </h2>
      <p class="lazy-load-fallback__desc" data-testid="lazy-load-fallback-desc">
        网络加载失败，请稍后重试。部分页面资源在传输中未能完整下载。
      </p>
      <p
        v-if="retrying"
        class="lazy-load-fallback__hint"
        data-testid="lazy-load-fallback-retrying"
      >
        正在重新加载…
      </p>
      <p
        v-else-if="attempts > 0"
        class="lazy-load-fallback__hint"
        data-testid="lazy-load-fallback-attempts"
      >
        已自动重试 {{ attempts }} 次仍未成功
      </p>
      <div class="lazy-load-fallback__actions">
        <button
          type="button"
          class="lazy-load-fallback__button"
          data-testid="lazy-load-fallback-retry"
          :disabled="retrying"
          @click="emit('retry')"
        >
          重新加载
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * 降级 UI 只负责呈现与派发事件，重试动作由外层懒加载边界（utils/lazy-view.ts）持有，
 * 这样按钮可以重新触发模块加载而不是整页刷新（整页刷新会丢 SPA 状态）。
 */
withDefaults(
  defineProps<{
    /** page：整页占位（路由级）；inline：区块占位（页面内组件级） */
    variant?: "page" | "inline";
    /** 标题，允许调用方按场景定制 */
    title?: string;
    /** 已自动重试次数（>0 时才提示） */
    attempts?: number;
    /** 用户点击「重新加载」后的加载中态 */
    retrying?: boolean;
  }>(),
  {
    variant: "page",
    title: "页面资源加载失败",
    attempts: 0,
    retrying: false,
  },
);

const emit = defineEmits<{ retry: [] }>();
</script>

<style scoped>
.lazy-load-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  box-sizing: border-box;
}

.lazy-load-fallback--page {
  min-height: 60vh;
  padding: 32px 16px;
}

.lazy-load-fallback--inline {
  min-height: 180px;
  padding: 16px 8px;
}

.lazy-load-fallback__card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  max-width: 420px;
  padding: 28px 24px;
  border: 1px solid var(--theme-border-primary, #e4e7ed);
  border-radius: 16px;
  background: var(--theme-bg-primary, #ffffff);
  box-shadow: 0 8px 24px rgb(31 45 61 / 8%);
  text-align: center;
}

.lazy-load-fallback__icon {
  font-size: 28px;
  line-height: 1;
}

.lazy-load-fallback__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--theme-text-primary, #1f2d3d);
}

.lazy-load-fallback__desc {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
  color: var(--theme-text-secondary, #606266);
}

.lazy-load-fallback__hint {
  margin: 0;
  font-size: 12px;
  color: var(--theme-text-tertiary, #909399);
}

.lazy-load-fallback__actions {
  margin-top: 6px;
}

.lazy-load-fallback__button {
  padding: 8px 20px;
  border: none;
  border-radius: 999px;
  background: var(--action-primary, #6d5ce7);
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.2s ease;
}

.lazy-load-fallback__button:hover:not(:disabled) {
  opacity: 0.88;
}

.lazy-load-fallback__button:disabled {
  cursor: progress;
  opacity: 0.6;
}
</style>
