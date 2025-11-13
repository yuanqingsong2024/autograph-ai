/**
 * 主题初始化工具 - Theme Initialization
 * 确保应用启动时正确应用主题
 */
import { globalThemeSystemManager } from "./theme-system.js";

// 主题初始化函数
export function initializeTheme() {
  try {
    // 获取保存的主题设置
    const savedTheme = localStorage.getItem("theme") || "light";

    // 应用主题
    globalThemeSystemManager.switchTheme(savedTheme);

    // 确保 body 元素有正确的主题类
    document.body.setAttribute(
      "data-theme",
      globalThemeSystemManager.getEffectiveTheme(),
    );

    // 监听主题变化，更新 body 属性
    globalThemeSystemManager.addListener("themeChanged", (event, data) => {
      document.body.setAttribute("data-theme", data.theme);

      // 触发自定义事件
      const customEvent = new CustomEvent("theme-changed", {
        detail: { theme: data.theme, config: data.config },
      });
      document.dispatchEvent(customEvent);
    });

    console.log("✅ 主题系统初始化成功");
  } catch (error) {
    console.error("❌ 主题系统初始化失败:", error);
  }
}

// 强制刷新主题
export function refreshTheme() {
  const currentTheme = globalThemeSystemManager.getCurrentTheme();
  globalThemeSystemManager.applyTheme(currentTheme);
}

// 导出主题管理器
export { globalThemeSystemManager as themeManager };

export default {
  initializeTheme,
  refreshTheme,
  themeManager: globalThemeSystemManager,
};
