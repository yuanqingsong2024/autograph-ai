import { ref, watch, onMounted, onUnmounted } from "vue";

/**
 * useNumberAnimation - 数字动画Hook（从 0 计数到目标值）
 *
 * **为什么 `endVal` 支持 getter**：
 * 旧签名只有「数字」一种形态，而调用方（StatsCards）传的是
 * `props.stats.totalCollectedData` —— 那是一个**在 setup 时求值一次**的数字快照。
 * 于是 `watch(() => endVal)` 监视的是常量，数据异步到达后永远不触发，
 * 卡片数字永久停在挂载时的 0（真实数据再多也显示 0）。
 * 传入 getter（`() => props.stats.x`）才能让动画跟随真实数据变化。
 *
 * @param {number} startVal - 起始值
 * @param {number | (() => number)} endVal - 结束值，或返回结束值的 getter
 * @param {number} duration - 动画时长(ms)
 * @returns {Object} { currentVal, play }
 */
export function useNumberAnimation(
  startVal = 0,
  endVal: number | (() => number) = 0,
  duration = 1500,
): {
  currentVal: import("vue").Ref<number>;
  play: () => void;
} {
  const readEnd = typeof endVal === "function" ? endVal : () => endVal;

  /** 安全取数：非数字（undefined/null/NaN）一律按 0，避免动画输出 NaN */
  const target = (): number => {
    const value = Number(readEnd());
    return Number.isFinite(value) ? value : 0;
  };

  const currentVal = ref(startVal);
  let startTime: number | null = null;
  let animationFrameId: number | null = null;
  let from = startVal;

  const animate = (timestamp: number): void => {
    if (!startTime) startTime = timestamp;
    const progress = timestamp - startTime;
    const percentage = Math.min(progress / duration, 1);

    // EaseOutQuart 缓动函数
    const ease = 1 - Math.pow(1 - percentage, 4);

    const to = target();
    currentVal.value = from + (to - from) * ease;

    if (progress < duration) {
      animationFrameId = requestAnimationFrame(animate);
    } else {
      currentVal.value = to;
      animationFrameId = null;
    }
  };

  const play = (): void => {
    if (animationFrameId) cancelAnimationFrame(animationFrameId);
    startTime = null;
    from = Number(currentVal.value) || 0;
    animationFrameId = requestAnimationFrame(animate);
  };

  // 监听目标值变化，自动重新播放（getter 形态下才能真正跟着 props 更新）
  watch(readEnd, (newVal) => {
    const next = Number(newVal);
    if (next !== currentVal.value) play();
  });

  onMounted(() => {
    play();
  });

  onUnmounted(() => {
    if (animationFrameId) cancelAnimationFrame(animationFrameId);
    animationFrameId = null;
  });

  return {
    currentVal,
    play,
  };
}
