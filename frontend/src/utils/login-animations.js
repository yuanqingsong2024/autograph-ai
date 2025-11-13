// 登录页面动画 - 使用 Web Animations API
// 完全绕过CSS，直接通过JavaScript控制动画

export function initLoginAnimations() {
  console.log("🎨 初始化登录页面动画...");

  // 等待DOM加载完成
  setTimeout(() => {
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
      console.log("✅ Logo 浮动动画已启动");
    } else {
      console.warn("⚠️ 未找到 .app-logo 元素");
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
      console.log("✅ 外层光环旋转动画已启动");
    } else {
      console.warn("⚠️ 未找到 .logo-ring-outer 元素");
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
      console.log("✅ 内层光环旋转动画已启动");
    } else {
      console.warn("⚠️ 未找到 .logo-ring-inner 元素");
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
      console.log("✅ 光晕脉冲动画已启动");
    } else {
      console.warn("⚠️ 未找到 .logo-glow 元素");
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
      console.log(`✅ ${featureIcons.length} 个特性图标浮动动画已启动`);
    } else {
      console.warn("⚠️ 未找到 .feature-icon 元素");
    }

    console.log("🎉 所有动画初始化完成！");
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

  console.log("🛑 所有动画已停止");
}
