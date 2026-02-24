// 登录页面动画 - 使用 Web Animations API
// 完全绕过CSS，直接通过JavaScript控制动画

export function initLoginAnimations() {
  // 使用 requestAnimationFrame 替代 setTimeout，更快响应
  requestAnimationFrame(() => {
    // Logo 浮动动画
    const logo = document.querySelector(".app-logo");
    if (logo) {
      logo.animate(
        [
          { transform: "translateY(0px)" },
          { transform: "translateY(-20px)" },
          { transform: "translateY(0px)" },
        ],
        {
          duration: 3000,
          iterations: Infinity,
          easing: "ease-in-out",
        },
      );
    }

    // 外层光环旋转动画
    const ringOuter = document.querySelector(".logo-ring-outer");
    if (ringOuter) {
      ringOuter.animate(
        [
          { transform: "translate(-50%, -50%) rotate(0deg)" },
          { transform: "translate(-50%, -50%) rotate(360deg)" },
        ],
        {
          duration: 4000,
          iterations: Infinity,
          easing: "linear",
        },
      );
    }

    // 内层光环反向旋转动画
    const ringInner = document.querySelector(".logo-ring-inner");
    if (ringInner) {
      ringInner.animate(
        [
          { transform: "translate(-50%, -50%) rotate(360deg)" },
          { transform: "translate(-50%, -50%) rotate(0deg)" },
        ],
        {
          duration: 6000,
          iterations: Infinity,
          easing: "linear",
        },
      );
    }

    // 光晕脉冲动画
    const logoGlow = document.querySelector(".logo-glow");
    if (logoGlow) {
      logoGlow.animate(
        [
          {
            transform: "translate(-50%, -50%) scale(1)",
            opacity: "0.6",
          },
          {
            transform: "translate(-50%, -50%) scale(1.3)",
            opacity: "0.9",
          },
          {
            transform: "translate(-50%, -50%) scale(1)",
            opacity: "0.6",
          },
        ],
        {
          duration: 5000,
          iterations: Infinity,
          easing: "ease-in-out",
        },
      );
    }

    // 特性图标浮动动画
    const featureIcons = document.querySelectorAll(".feature-icon");
    if (featureIcons.length > 0) {
      featureIcons.forEach((icon, index) => {
        icon.animate(
          [
            { transform: "translateY(0px)" },
            { transform: "translateY(-8px)" },
            { transform: "translateY(0px)" },
          ],
          {
            duration: 3000,
            iterations: Infinity,
            easing: "ease-in-out",
            delay: index * 200, // 每个图标延迟200ms，形成波浪效果
          },
        );
      });
    }
  }, 1000);
}

// 停止所有动画（如果需要）
export function stopLoginAnimations() {
  const elements = [
    ".app-logo",
    ".logo-ring-outer",
    ".logo-ring-inner",
    ".logo-glow",
    ".feature-icon",
  ];

  elements.forEach((selector) => {
    const els = document.querySelectorAll(selector);
    els.forEach((el) => {
      const animations = el.getAnimations();
      animations.forEach((anim) => anim.cancel());
    });
  });
}

// 预加载登录页资源
export function preloadLoginResources() {
  // 预加载 logo 图片
  const img = new Image();
  img.src = "/Autograph.ai.png?v=2";
}
