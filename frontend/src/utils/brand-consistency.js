/**
 * 品牌一致性管理工具 - Brand Consistency Manager
 * 确保发布页面与整个应用保持统一的品牌形象和设计语言
 */

// 品牌配置定义
export const BRAND_CONFIG = {
  // 品牌标识
  identity: {
    name: "AI内容发布平台",
    shortName: "AI发布",
    tagline: "智能内容，一键发布",
    version: "2.0",
  },

  // 品牌色彩系统
  colors: {
    // 主品牌色
    brandPrimary: "#667eea",
    brandSecondary: "#764ba2",

    // 品牌渐变
    brandGradient: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    brandGradientReverse: "linear-gradient(135deg, #764ba2 0%, #667eea 100%)",

    // 品牌辅助色
    brandAccent: "#f093fb",
    brandNeutral: "#8c8c8c",

    // 功能色彩（保持一致性）
    success: "#52c41a",
    warning: "#fa8c16",
    error: "#ff4d4f",
    info: "#1890ff",

    // 语义化色彩
    publish: "#667eea", // 发布相关
    content: "#764ba2", // 内容相关
    platform: "#f093fb", // 平台相关
    analytics: "#1890ff", // 分析相关
    settings: "#8c8c8c", // 设置相关
  },

  // 品牌字体系统
  typography: {
    // 字体族
    fontFamily: {
      primary:
        '-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", Helvetica, Arial, sans-serif',
      heading:
        '-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", Helvetica, Arial, sans-serif',
      mono: 'SFMono-Regular, Consolas, "Liberation Mono", Menlo, "Courier New", monospace',
    },

    // 字体大小层级
    fontSize: {
      xs: "12px",
      sm: "14px",
      base: "16px",
      lg: "18px",
      xl: "20px",
      "2xl": "24px",
      "3xl": "30px",
      "4xl": "36px",
      "5xl": "48px",
    },

    // 字重
    fontWeight: {
      light: 300,
      normal: 400,
      medium: 500,
      semibold: 600,
      bold: 700,
      extrabold: 800,
    },

    // 行高
    lineHeight: {
      tight: 1.25,
      snug: 1.375,
      normal: 1.5,
      relaxed: 1.625,
      loose: 2,
    },
  },

  // 品牌间距系统
  spacing: {
    xs: "4px",
    sm: "8px",
    md: "12px",
    lg: "16px",
    xl: "20px",
    "2xl": "24px",
    "3xl": "32px",
    "4xl": "40px",
    "5xl": "48px",
    "6xl": "64px",
  },

  // 品牌圆角系统
  borderRadius: {
    none: "0",
    sm: "4px",
    base: "8px",
    md: "12px",
    lg: "16px",
    xl: "20px",
    "2xl": "24px",
    full: "9999px",
  },

  // 品牌阴影系统
  shadows: {
    xs: "0 1px 2px 0 rgba(0, 0, 0, 0.05)",
    sm: "0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06)",
    base: "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)",
    md: "0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)",
    lg: "0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)",
    xl: "0 25px 50px -12px rgba(0, 0, 0, 0.25)",
    inner: "inset 0 2px 4px 0 rgba(0, 0, 0, 0.06)",
  },

  // 品牌图标系统
  icons: {
    // 图标大小
    sizes: {
      xs: "12px",
      sm: "16px",
      base: "20px",
      lg: "24px",
      xl: "32px",
      "2xl": "40px",
    },

    // 品牌图标映射
    mapping: {
      logo: "platform-eleme",
      publish: "upload",
      content: "document",
      platform: "connection",
      analytics: "data-analysis",
      settings: "setting",
      user: "user",
      success: "check-circle",
      warning: "warning-circle",
      error: "close-circle",
      info: "info-circle",
    },
  },

  // 品牌动画系统
  animations: {
    // 动画时长
    duration: {
      fast: "150ms",
      base: "300ms",
      slow: "500ms",
      slower: "800ms",
    },

    // 缓动函数
    easing: {
      linear: "linear",
      ease: "ease",
      easeIn: "ease-in",
      easeOut: "ease-out",
      easeInOut: "ease-in-out",
      brand: "cubic-bezier(0.4, 0, 0.2, 1)",
      bounce: "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
    },
  },
};

// 品牌一致性管理器
export class BrandConsistencyManager {
  constructor() {
    this.brandConfig = { ...BRAND_CONFIG };
    this.appliedElements = new Set();
    this.validationRules = new Map();
    this.consistencyChecks = new Map();

    this.init();
  }

  // 初始化品牌一致性管理器
  init() {
    this.setupValidationRules();
    this.applyBrandTokens();
    this.setupConsistencyChecks();
    this.validateBrandConsistency();
  }

  // 设置验证规则
  setupValidationRules() {
    // 色彩一致性规则
    this.validationRules.set("colors", {
      primaryColor: {
        expected: this.brandConfig.colors.brandPrimary,
        tolerance: 0,
        elements: [
          ".el-button--primary",
          ".publishing-header",
          ".theme-primary",
        ],
      },
      gradientConsistency: {
        expected: this.brandConfig.colors.brandGradient,
        elements: [".brand-gradient", ".header-gradient", ".stat-gradient"],
      },
    });

    // 字体一致性规则
    this.validationRules.set("typography", {
      fontFamily: {
        expected: this.brandConfig.typography.fontFamily.primary,
        elements: ["body", "h1", "h2", "h3", "h4", "h5", "h6", "p"],
      },
      headingHierarchy: {
        h1: this.brandConfig.typography.fontSize["4xl"],
        h2: this.brandConfig.typography.fontSize["3xl"],
        h3: this.brandConfig.typography.fontSize["2xl"],
        h4: this.brandConfig.typography.fontSize.xl,
        h5: this.brandConfig.typography.fontSize.lg,
        h6: this.brandConfig.typography.fontSize.base,
      },
    });

    // 间距一致性规则
    this.validationRules.set("spacing", {
      cardPadding: {
        expected: this.brandConfig.spacing.lg,
        elements: [".publishing-platform-card", ".publishing-stat-card"],
      },
      buttonPadding: {
        expected: `${this.brandConfig.spacing.md} ${this.brandConfig.spacing.lg}`,
        elements: [".el-button"],
      },
    });

    // 圆角一致性规则
    this.validationRules.set("borderRadius", {
      cardRadius: {
        expected: this.brandConfig.borderRadius.md,
        elements: [
          ".publishing-platform-card",
          ".publishing-stat-card",
          ".el-card",
        ],
      },
      buttonRadius: {
        expected: this.brandConfig.borderRadius.base,
        elements: [".el-button"],
      },
    });
  }

  // 应用品牌令牌
  applyBrandTokens() {
    const root = document.documentElement;

    // 应用品牌色彩
    Object.entries(this.brandConfig.colors).forEach(([key, value]) => {
      root.style.setProperty(`--brand-${key}`, value);
    });

    // 应用字体系统
    Object.entries(this.brandConfig.typography.fontSize).forEach(
      ([key, value]) => {
        root.style.setProperty(`--brand-font-${key}`, value);
      },
    );

    Object.entries(this.brandConfig.typography.fontWeight).forEach(
      ([key, value]) => {
        root.style.setProperty(`--brand-weight-${key}`, value);
      },
    );

    Object.entries(this.brandConfig.typography.lineHeight).forEach(
      ([key, value]) => {
        root.style.setProperty(`--brand-leading-${key}`, value);
      },
    );

    // 应用间距系统
    Object.entries(this.brandConfig.spacing).forEach(([key, value]) => {
      root.style.setProperty(`--brand-space-${key}`, value);
    });

    // 应用圆角系统
    Object.entries(this.brandConfig.borderRadius).forEach(([key, value]) => {
      root.style.setProperty(`--brand-radius-${key}`, value);
    });

    // 应用阴影系统
    Object.entries(this.brandConfig.shadows).forEach(([key, value]) => {
      root.style.setProperty(`--brand-shadow-${key}`, value);
    });

    // 应用动画系统
    Object.entries(this.brandConfig.animations.duration).forEach(
      ([key, value]) => {
        root.style.setProperty(`--brand-duration-${key}`, value);
      },
    );

    Object.entries(this.brandConfig.animations.easing).forEach(
      ([key, value]) => {
        root.style.setProperty(`--brand-easing-${key}`, value);
      },
    );

    // 设置字体族
    root.style.setProperty(
      "--brand-font-primary",
      this.brandConfig.typography.fontFamily.primary,
    );
    root.style.setProperty(
      "--brand-font-heading",
      this.brandConfig.typography.fontFamily.heading,
    );
    root.style.setProperty(
      "--brand-font-mono",
      this.brandConfig.typography.fontFamily.mono,
    );
  }

  // 设置一致性检查
  setupConsistencyChecks() {
    // 定期检查品牌一致性
    this.consistencyInterval = setInterval(() => {
      this.validateBrandConsistency();
    }, 10000); // 每10秒检查一次

    // 监听DOM变化
    if (typeof MutationObserver !== "undefined") {
      this.mutationObserver = new MutationObserver((mutations) => {
        let shouldValidate = false;

        mutations.forEach((mutation) => {
          if (mutation.type === "childList" && mutation.addedNodes.length > 0) {
            shouldValidate = true;
          }
        });

        if (shouldValidate) {
          setTimeout(() => this.validateBrandConsistency(), 100);
        }
      });

      this.mutationObserver.observe(document.body, {
        childList: true,
        subtree: true,
      });
    }
  }

  // 验证品牌一致性
  validateBrandConsistency() {
    const results = {
      colors: this.validateColors(),
      typography: this.validateTypography(),
      spacing: this.validateSpacing(),
      borderRadius: this.validateBorderRadius(),
      overall: true,
    };

    // 计算总体一致性
    results.overall = Object.values(results).every((result) =>
      typeof result === "boolean" ? result : result.passed,
    );

    // 存储检查结果
    this.consistencyChecks.set("latest", {
      timestamp: Date.now(),
      results,
    });

    // 报告结果
    this.reportConsistencyResults(results);

    return results;
  }

  // 验证色彩一致性
  validateColors() {
    const colorRules = this.validationRules.get("colors");
    const issues = [];

    // 检查主色调一致性
    const primaryElements = document.querySelectorAll(
      colorRules.primaryColor.elements.join(", "),
    );
    primaryElements.forEach((element) => {
      const computedStyle = getComputedStyle(element);
      const backgroundColor = computedStyle.backgroundColor;

      // 这里可以添加更复杂的颜色比较逻辑
      if (!backgroundColor || backgroundColor === "rgba(0, 0, 0, 0)") {
        issues.push(`Element ${element.tagName} missing primary color`);
      }
    });

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 验证字体一致性
  validateTypography() {
    const typographyRules = this.validationRules.get("typography");
    const issues = [];

    // 检查字体族一致性
    const textElements = document.querySelectorAll(
      typographyRules.fontFamily.elements.join(", "),
    );
    textElements.forEach((element) => {
      const computedStyle = getComputedStyle(element);
      const fontFamily = computedStyle.fontFamily;

      if (!fontFamily.includes("system") && !fontFamily.includes("PingFang")) {
        issues.push(
          `Element ${element.tagName} using non-brand font: ${fontFamily}`,
        );
      }
    });

    // 检查标题层级
    Object.entries(typographyRules.headingHierarchy).forEach(
      ([tag, expectedSize]) => {
        const headings = document.querySelectorAll(tag);
        headings.forEach((heading) => {
          const computedStyle = getComputedStyle(heading);
          const fontSize = computedStyle.fontSize;

          if (fontSize !== expectedSize) {
            issues.push(
              `${tag} font size mismatch: expected ${expectedSize}, got ${fontSize}`,
            );
          }
        });
      },
    );

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 验证间距一致性
  validateSpacing() {
    const spacingRules = this.validationRules.get("spacing");
    const issues = [];

    // 检查卡片内边距
    const cardElements = document.querySelectorAll(
      spacingRules.cardPadding.elements.join(", "),
    );
    cardElements.forEach((element) => {
      const computedStyle = getComputedStyle(element);
      const padding = computedStyle.padding;

      if (!padding.includes("16px")) {
        issues.push(`Card padding inconsistent: ${padding}`);
      }
    });

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 验证圆角一致性
  validateBorderRadius() {
    const radiusRules = this.validationRules.get("borderRadius");
    const issues = [];

    // 检查卡片圆角
    const cardElements = document.querySelectorAll(
      radiusRules.cardRadius.elements.join(", "),
    );
    cardElements.forEach((element) => {
      const computedStyle = getComputedStyle(element);
      const borderRadius = computedStyle.borderRadius;

      if (!borderRadius.includes("12px")) {
        issues.push(`Card border radius inconsistent: ${borderRadius}`);
      }
    });

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 报告一致性结果
  reportConsistencyResults(results) {
    const totalIssues = Object.values(results)
      .filter((result) => typeof result === "object" && result.issues)
      .reduce((sum, result) => sum + result.issues.length, 0);

    if (totalIssues === 0) {
      console.log("✅ 品牌一致性验证通过");
    } else {
      console.warn(`⚠️ 发现 ${totalIssues} 个品牌一致性问题:`);

      Object.entries(results).forEach(([category, result]) => {
        if (
          typeof result === "object" &&
          result.issues &&
          result.issues.length > 0
        ) {
          console.warn(`  ${category}:`, result.issues);
        }
      });
    }

    // 在开发模式下显示一致性指示器
    if (process.env.NODE_ENV === "development") {
      this.updateConsistencyIndicator(results.overall);
    }
  }

  // 更新一致性指示器
  updateConsistencyIndicator(isConsistent) {
    let indicator = document.querySelector(".brand-consistency-indicator");

    if (!indicator) {
      indicator = document.createElement("div");
      indicator.className = "brand-consistency-indicator";
      indicator.style.cssText = `
        position: fixed;
        top: 50px;
        right: 20px;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        z-index: 9999;
        transition: all 0.3s ease;
      `;
      document.body.appendChild(indicator);
    }

    if (isConsistent) {
      indicator.style.backgroundColor = this.brandConfig.colors.success;
      indicator.title = "品牌一致性验证通过";
    } else {
      indicator.style.backgroundColor = this.brandConfig.colors.error;
      indicator.title = "品牌一致性存在问题";
    }
  }

  // 应用品牌样式到元素
  applyBrandStyles(element, styleType = "default") {
    if (!element) return;

    const styles = this.getBrandStyles(styleType);
    Object.assign(element.style, styles);

    this.appliedElements.add(element);
  }

  // 获取品牌样式
  getBrandStyles(styleType) {
    const baseStyles = {
      fontFamily: this.brandConfig.typography.fontFamily.primary,
      color: this.brandConfig.colors.brandPrimary,
    };

    const styleMap = {
      card: {
        ...baseStyles,
        backgroundColor: "#ffffff",
        borderRadius: this.brandConfig.borderRadius.md,
        padding: this.brandConfig.spacing.lg,
        boxShadow: this.brandConfig.shadows.base,
      },
      button: {
        ...baseStyles,
        backgroundColor: this.brandConfig.colors.brandPrimary,
        color: "#ffffff",
        borderRadius: this.brandConfig.borderRadius.base,
        padding: `${this.brandConfig.spacing.md} ${this.brandConfig.spacing.lg}`,
        border: "none",
        cursor: "pointer",
        transition: `all ${this.brandConfig.animations.duration.base} ${this.brandConfig.animations.easing.brand}`,
      },
      heading: {
        ...baseStyles,
        fontWeight: this.brandConfig.typography.fontWeight.semibold,
        lineHeight: this.brandConfig.typography.lineHeight.tight,
      },
      text: {
        ...baseStyles,
        lineHeight: this.brandConfig.typography.lineHeight.normal,
      },
    };

    return styleMap[styleType] || baseStyles;
  }

  // 获取品牌配置
  getBrandConfig() {
    return { ...this.brandConfig };
  }

  // 更新品牌配置
  updateBrandConfig(newConfig) {
    this.brandConfig = { ...this.brandConfig, ...newConfig };
    this.applyBrandTokens();
    this.validateBrandConsistency();
  }

  // 获取一致性检查结果
  getConsistencyResults() {
    return this.consistencyChecks.get("latest");
  }

  // 强制重新验证
  forceValidation() {
    return this.validateBrandConsistency();
  }

  // 销毁管理器
  destroy() {
    if (this.consistencyInterval) {
      clearInterval(this.consistencyInterval);
    }

    if (this.mutationObserver) {
      this.mutationObserver.disconnect();
    }

    const indicator = document.querySelector(".brand-consistency-indicator");
    if (indicator) {
      indicator.remove();
    }
  }
}

// 创建全局品牌一致性管理器实例
export const globalBrandConsistencyManager = new BrandConsistencyManager();

// 便捷函数
export const brandUtils = {
  // 配置管理
  getConfig: () => globalBrandConsistencyManager.getBrandConfig(),
  updateConfig: (config) =>
    globalBrandConsistencyManager.updateBrandConfig(config),

  // 样式应用
  applyStyles: (element, type) =>
    globalBrandConsistencyManager.applyBrandStyles(element, type),
  getStyles: (type) => globalBrandConsistencyManager.getBrandStyles(type),

  // 一致性验证
  validate: () => globalBrandConsistencyManager.forceValidation(),
  getResults: () => globalBrandConsistencyManager.getConsistencyResults(),

  // 品牌令牌
  getColor: (name) => BRAND_CONFIG.colors[name],
  getSpacing: (name) => BRAND_CONFIG.spacing[name],
  getRadius: (name) => BRAND_CONFIG.borderRadius[name],
  getShadow: (name) => BRAND_CONFIG.shadows[name],
  getFontSize: (name) => BRAND_CONFIG.typography.fontSize[name],
  getFontWeight: (name) => BRAND_CONFIG.typography.fontWeight[name],
};

// Vue 3 组合式 API 支持
export function useBrandConsistency() {
  return {
    brandUtils,
    globalBrandConsistencyManager,
    BRAND_CONFIG,
  };
}

export default {
  BrandConsistencyManager,
  globalBrandConsistencyManager,
  brandUtils,
  useBrandConsistency,
  BRAND_CONFIG,
};
