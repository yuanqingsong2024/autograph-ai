// 动画调试工具 - 仅在开发环境启用
export function debugAnimations() {
  if (import.meta.env.DEV) {
    console.log("=== 动画调试信息 ===");

    // 检查是否启用了 prefers-reduced-motion
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    console.log("prefers-reduced-motion:", prefersReducedMotion);

    // 检查关键元素的动画状态
    const selectors = {
      logo: ".app-logo",
      logoGlow: ".logo-glow",
      ringOuter: ".logo-ring-outer",
      ringInner: ".logo-ring-inner",
      featureIcon: ".feature-icon",
    };

    Object.entries(selectors).forEach(([name, selector]) => {
      const element = document.querySelector(selector);
      if (element && element instanceof Element) {
        try {
          const computedStyle = window.getComputedStyle(element);
          console.log(`${name} (${selector}):`, {
            animation: computedStyle.animation,
            animationName: computedStyle.animationName,
            animationDuration: computedStyle.animationDuration,
            animationPlayState: computedStyle.animationPlayState,
            display: computedStyle.display,
            visibility: computedStyle.visibility,
          });
        } catch (error) {
          console.error(`获取 ${name} 样式时出错:`, error);
        }
      } else {
        console.warn(`${name} (${selector}): 元素未找到或不是有效的DOM元素`);
      }
    });

    console.log("=== 调试信息结束 ===");
  }
}

// 在开发环境下自动运行
if (import.meta.env.DEV) {
  window.debugAnimations = debugAnimations;
}
