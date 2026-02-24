/**
 * 深色主题统计卡片样式增强脚本
 * 确保统计卡片在深色主题下样式一致性
 */

// 深色主题样式配置
const DARK_THEME_STYLES = {
  background: "rgba(255, 255, 255, 0.08)",
  border: "1px solid rgba(255, 255, 255, 0.12)",
  backdropFilter: "blur(10px)",
  boxShadow: "0 2px 8px rgba(0, 0, 0, 0.3)",
  transition: "all 0.3s ease",
};

/**
 * 检测当前主题
 * @returns {boolean} 是否为深色主题
 */
function getCurrentTheme() {
  const htmlClass = document.documentElement.classList.contains("dark");
  const bodyClass = document.body.classList.contains("dark");
  const dataTheme =
    document.documentElement.getAttribute("data-theme") === "dark" ||
    document.body.getAttribute("data-theme") === "dark";
  const elConfigProvider = document.querySelector(
    '.el-config-provider[data-theme="dark"]',
  );

  return htmlClass || bodyClass || dataTheme || elConfigProvider;
}

/**
 * 应用深色主题统计卡片样式
 */
function applyDarkStatsStyles() {
  const isDark = getCurrentTheme();

  if (isDark) {
    const statCards = document.querySelectorAll(
      ".stat-card, .stat-card-compact, .settings-stat-card",
    );

    statCards.forEach((card) => {
      Object.entries(DARK_THEME_STYLES).forEach(([prop, value]) => {
        card.style.setProperty(prop, value, "important");
      });
    });
  }
}

// 防抖处理
let debounceTimer = null;

function debouncedApplyStyles() {
  if (debounceTimer) {
    clearTimeout(debounceTimer);
  }

  debounceTimer = setTimeout(() => {
    applyDarkStatsStyles();
    debounceTimer = null;
  }, 100);
}

// 初始化
if (typeof window !== "undefined") {
  // 立即执行一次
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyDarkStatsStyles);
  } else {
    applyDarkStatsStyles();
  }

  // 主题变化监听
  const observer = new MutationObserver(function (mutations) {
    let themeChanged = false;

    mutations.forEach(function (mutation) {
      if (mutation.type === "attributes") {
        if (
          mutation.attributeName === "class" ||
          mutation.attributeName === "data-theme"
        ) {
          themeChanged = true;
        }
      }
    });

    if (themeChanged) {
      debouncedApplyStyles();
    }
  });

  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["class", "data-theme"],
  });

  observer.observe(document.body, {
    attributes: true,
    attributeFilter: ["class", "data-theme"],
  });

  // DOM变化监听(新增卡片)
  const cardObserver = new MutationObserver(function (mutations) {
    let hasNewCards = false;

    mutations.forEach(function (mutation) {
      mutation.addedNodes.forEach(function (node) {
        if (node.nodeType === 1) {
          if (
            node.classList &&
            (node.classList.contains("stat-card") ||
              node.classList.contains("stat-card-compact") ||
              node.classList.contains("settings-stat-card"))
          ) {
            hasNewCards = true;
          }
        }
      });
    });

    if (hasNewCards) {
      setTimeout(applyDarkStatsStyles, 50);
    }
  });

  cardObserver.observe(document.body, {
    childList: true,
    subtree: true,
  });

  // 页面可见性监听
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) {
      setTimeout(applyDarkStatsStyles, 200);
    }
  });

  // 窗口焦点监听
  window.addEventListener("focus", function () {
    setTimeout(applyDarkStatsStyles, 200);
  });
}

export { applyDarkStatsStyles, getCurrentTheme };
