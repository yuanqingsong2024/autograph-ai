import { ref, watch, onMounted } from "vue";

/**
 * useNumberAnimation - 数字动画Hook
 * @param {number} startVal - 起始值
 * @param {number} endVal - 结束值
 * @param {number} duration - 动画时长(ms)
 * @returns {Object} { currentVal, play }
 */
export function useNumberAnimation(startVal = 0, endVal = 0, duration = 1500) {
    const currentVal = ref(startVal);
    let startTime = null;
    let animationFrameId = null;

    const animate = (timestamp) => {
        if (!startTime) startTime = timestamp;
        const progress = timestamp - startTime;
        const percentage = Math.min(progress / duration, 1);

        // EaseOutQuart 缓动函数
        const ease = 1 - Math.pow(1 - percentage, 4);

        currentVal.value = startVal + (endVal - startVal) * ease;

        if (progress < duration) {
            animationFrameId = requestAnimationFrame(animate);
        } else {
            currentVal.value = endVal;
        }
    };

    const play = () => {
        if (animationFrameId) cancelAnimationFrame(animationFrameId);
        startTime = null;
        animationFrameId = requestAnimationFrame(animate);
    };

    // 监听目标值变化，自动重新播放
    watch(() => endVal, (newVal) => {
        // 如果数值变化，从当前值过渡到新值
        startVal = currentVal.value;
        endVal = newVal;
        play();
    });

    onMounted(() => {
        play();
    });

    return {
        currentVal,
        play
    };
}
