/**
 * 跨设备一致性管理工具 - Cross Device Consistency Manager
 * 确保发布页面在所有设备上保持一致的用户体验
 */

import { globalDeviceDetector } from "./mobile-optimization.js";
import { globalTabletOptimizationManager } from "./tablet-optimization.js";

// 设备类型定义
export const DEVICE_TYPES = {
  MOBILE: "mobile",
  TABLET: "tablet",
  DESKTOP: "desktop",
};

// 响应式断点配置
export const RESPONSIVE_BREAKPOINTS = {
  // 移动设备断点
  mobile: {
    min: 0,
    max: 768,
    name: "mobile",
  },

  // 平板设备断点
  tablet: {
    min: 769,
    max: 1024,
    name: "tablet",
  },

  // 桌面设备断点
  desktop: {
    min: 1025,
    max: Infinity,
    name: "desktop",
  },

  // 大屏桌面断点
  desktopLarge: {
    min: 1200,
    max: Infinity,
    name: "desktop-large",
  },

  // 超大屏断点
  desktopXL: {
    min: 1440,
    max: Infinity,
    name: "desktop-xl",
  },
};

// 品牌一致性配置
export const BRAND_CONSISTENCY_CONFIG = {
  // 色彩系统
  colors: {
    primary: "#667eea",
    secondary: "#764ba2",
    success: "#52c41a",
    warning: "#fa8c16",
    error: "#ff4d4f",
    info: "#1890ff",

    // 文本颜色
    textPrimary: "#333333",
    textSecondary: "#666666",
    textDisabled: "#999999",

    // 背景颜色
    bgPrimary: "#ffffff",
    bgSecondary: "#f8f9fa",
    bgTertiary: "#f0f0f0",

    // 边框颜色
    borderPrimary: "#dddddd",
    borderSecondary: "#e8e8e8",
  },

  // 字体系统
  typography: {
    fontFamily: {
      primary:
        '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
      mono: 'SFMono-Regular, Consolas, "Liberation Mono", Menlo, Courier, monospace',
    },

    fontSize: {
      xs: "12px",
      sm: "14px",
      md: "16px",
      lg: "18px",
      xl: "20px",
      xxl: "24px",
      xxxl: "32px",
    },

    fontWeight: {
      light: 300,
      normal: 400,
      medium: 500,
      semibold: 600,
      bold: 700,
    },

    lineHeight: {
      tight: 1.2,
      normal: 1.5,
      relaxed: 1.8,
    },
  },

  // 间距系统
  spacing: {
    xs: "4px",
    sm: "8px",
    md: "12px",
    lg: "16px",
    xl: "20px",
    xxl: "24px",
    xxxl: "32px",
  },

  // 圆角系统
  borderRadius: {
    sm: "4px",
    md: "8px",
    lg: "12px",
    xl: "16px",
    full: "50%",
  },

  // 阴影系统
  shadows: {
    sm: "0 2px 4px rgba(0, 0, 0, 0.1)",
    md: "0 4px 8px rgba(0, 0, 0, 0.12)",
    lg: "0 8px 16px rgba(0, 0, 0, 0.15)",
    xl: "0 12px 24px rgba(0, 0, 0, 0.18)",
  },
};

// 跨设备一致性管理器
export class CrossDeviceConsistencyManager {
  constructor() {
    this.currentDevice = null;
    this.previousDevice = null;
    this.consistencyRules = new Map();
    this.brandTokens = { ...BRAND_CONSISTENCY_CONFIG };
    this.validationResults = new Map();

    this.init();
  }

  // 初始化
  init() {
    this.detectCurrentDevice();
    this.setupConsistencyRules();
    this.applyBrandConsistency();
    this.setupEventListeners();
    this.validateConsistency();
  }

  // 检测当前设备
  detectCurrentDevice() {
    const screenWidth = window.innerWidth;

    if (screenWidth <= RESPONSIVE_BREAKPOINTS.mobile.max) {
      this.currentDevice = DEVICE_TYPES.MOBILE;
    } else if (screenWidth <= RESPONSIVE_BREAKPOINTS.tablet.max) {
      this.currentDevice = DEVICE_TYPES.TABLET;
    } else {
      this.currentDevice = DEVICE_TYPES.DESKTOP;
    }
  }

  // 设置一致性规则
  setupConsistencyRules() {
    // 布局一致性规则
    this.consistencyRules.set("layout", {
      // 头部区域一致性
      header: {
        mobile: { height: "auto", padding: "16px", flexDirection: "column" },
        tablet: { height: "auto", padding: "20px", flexDirection: "row" },
        desktop: { height: "auto", padding: "24px", flexDirection: "row" },
      },

      // 卡片网格一致性
      cardGrid: {
        mobile: { columns: 1, gap: "16px", padding: "16px" },
        tablet: { columns: 2, gap: "20px", padding: "20px" },
        desktop: { columns: "auto-fit", gap: "24px", padding: "24px" },
      },

      // 表单一致性
      form: {
        mobile: { labelPosition: "top", inputHeight: "44px", fullWidth: true },
        tablet: {
          labelPosition: "left",
          inputHeight: "40px",
          fullWidth: false,
        },
        desktop: {
          labelPosition: "left",
          inputHeight: "36px",
          fullWidth: false,
        },
      },
    });

    // 交互一致性规则
    this.consistencyRules.set("interaction", {
      // 触摸目标大小
      touchTargets: {
        mobile: { minSize: "44px", padding: "12px" },
        tablet: { minSize: "40px", padding: "10px" },
        desktop: { minSize: "32px", padding: "8px" },
      },

      // 悬停效果
      hover: {
        mobile: { enabled: false },
        tablet: { enabled: true, intensity: "medium" },
        desktop: { enabled: true, intensity: "high" },
      },

      // 动画效果
      animations: {
        mobile: { duration: "fast", complexity: "low" },
        tablet: { duration: "normal", complexity: "medium" },
        desktop: { duration: "normal", complexity: "high" },
      },
    });

    // 内容一致性规则
    this.consistencyRules.set("content", {
      // 字体大小
      typography: {
        mobile: { scale: 1.0, lineHeight: 1.4 },
        tablet: { scale: 1.0, lineHeight: 1.5 },
        desktop: { scale: 1.0, lineHeight: 1.5 },
      },

      // 内容密度
      density: {
        mobile: { spacing: "loose", information: "minimal" },
        tablet: { spacing: "normal", information: "balanced" },
        desktop: { spacing: "compact", information: "detailed" },
      },
    });
  }

  // 应用品牌一致性
  applyBrandConsistency() {
    const root = document.documentElement;

    // 应用色彩系统
    Object.entries(this.brandTokens.colors).forEach(([key, value]) => {
      root.style.setProperty(`--brand-${key}`, value);
    });

    // 应用字体系统
    Object.entries(this.brandTokens.typography.fontSize).forEach(
      ([key, value]) => {
        root.style.setProperty(`--font-size-${key}`, value);
      },
    );

    Object.entries(this.brandTokens.typography.fontWeight).forEach(
      ([key, value]) => {
        root.style.setProperty(`--font-weight-${key}`, value);
      },
    );

    Object.entries(this.brandTokens.typography.lineHeight).forEach(
      ([key, value]) => {
        root.style.setProperty(`--line-height-${key}`, value);
      },
    );

    // 应用间距系统
    Object.entries(this.brandTokens.spacing).forEach(([key, value]) => {
      root.style.setProperty(`--spacing-${key}`, value);
    });

    // 应用圆角系统
    Object.entries(this.brandTokens.borderRadius).forEach(([key, value]) => {
      root.style.setProperty(`--border-radius-${key}`, value);
    });

    // 应用阴影系统
    Object.entries(this.brandTokens.shadows).forEach(([key, value]) => {
      root.style.setProperty(`--shadow-${key}`, value);
    });

    // 设置字体族
    root.style.setProperty(
      "--font-family-primary",
      this.brandTokens.typography.fontFamily.primary,
    );
    root.style.setProperty(
      "--font-family-mono",
      this.brandTokens.typography.fontFamily.mono,
    );
  }

  // 设置事件监听器
  setupEventListeners() {
    // 窗口大小变化
    window.addEventListener("resize", this.handleResize.bind(this));

    // 设备方向变化
    window.addEventListener(
      "orientationchange",
      this.handleOrientationChange.bind(this),
    );

    // 设备变化事件
    window.addEventListener("devicechange", this.handleDeviceChange.bind(this));
  }

  // 处理窗口大小变化
  handleResize() {
    this.previousDevice = this.currentDevice;
    this.detectCurrentDevice();

    if (this.previousDevice !== this.currentDevice) {
      this.handleDeviceTransition();
    }

    this.validateConsistency();
  }

  // 处理设备方向变化
  handleOrientationChange() {
    setTimeout(() => {
      this.handleResize();
    }, 100);
  }

  // 处理设备变化
  handleDeviceChange(event) {
    this.currentDevice = event.detail.deviceType;
    this.handleDeviceTransition();
  }

  // 处理设备切换
  handleDeviceTransition() {
    // 应用设备特定的一致性规则
    this.applyDeviceConsistencyRules();

    // 验证切换后的一致性
    this.validateConsistency();

    // 触发设备切换事件
    this.dispatchDeviceTransitionEvent();
  }

  // 应用设备一致性规则
  applyDeviceConsistencyRules() {
    const layoutRules = this.consistencyRules.get("layout");
    const interactionRules = this.consistencyRules.get("interaction");
    const contentRules = this.consistencyRules.get("content");

    // 应用布局规则
    this.applyLayoutRules(layoutRules);

    // 应用交互规则
    this.applyInteractionRules(interactionRules);

    // 应用内容规则
    this.applyContentRules(contentRules);
  }

  // 应用布局规则
  applyLayoutRules(rules) {
    const deviceRules = {
      header: rules.header[this.currentDevice],
      cardGrid: rules.cardGrid[this.currentDevice],
      form: rules.form[this.currentDevice],
    };

    // 应用头部规则
    const headers = document.querySelectorAll(".publishing-header");
    headers.forEach((header) => {
      Object.assign(header.style, {
        padding: deviceRules.header.padding,
        flexDirection: deviceRules.header.flexDirection,
      });
    });

    // 应用卡片网格规则
    const cardGrids = document.querySelectorAll(
      ".card-grid, .publishing-platforms-grid, .publishing-stats-grid",
    );
    cardGrids.forEach((grid) => {
      const columns = deviceRules.cardGrid.columns;
      grid.style.gridTemplateColumns =
        columns === "auto-fit"
          ? "repeat(auto-fit, minmax(280px, 1fr))"
          : `repeat(${columns}, 1fr)`;
      grid.style.gap = deviceRules.cardGrid.gap;
      grid.style.padding = deviceRules.cardGrid.padding;
    });

    // 应用表单规则
    const forms = document.querySelectorAll(".el-form");
    forms.forEach((form) => {
      const formItems = form.querySelectorAll(".el-form-item");
      formItems.forEach((item) => {
        if (deviceRules.form.labelPosition === "top") {
          item.classList.add("stack-labels");
        } else {
          item.classList.remove("stack-labels");
        }

        const inputs = item.querySelectorAll(
          ".el-input, .el-select, .el-textarea",
        );
        inputs.forEach((input) => {
          input.style.minHeight = deviceRules.form.inputHeight;
          if (deviceRules.form.fullWidth) {
            input.style.width = "100%";
          }
        });
      });
    });
  }

  // 应用交互规则
  applyInteractionRules(rules) {
    const deviceRules = {
      touchTargets: rules.touchTargets[this.currentDevice],
      hover: rules.hover[this.currentDevice],
      animations: rules.animations[this.currentDevice],
    };

    // 应用触摸目标规则
    const touchTargets = document.querySelectorAll(".el-button, .touch-target");
    touchTargets.forEach((target) => {
      target.style.minWidth = deviceRules.touchTargets.minSize;
      target.style.minHeight = deviceRules.touchTargets.minSize;
      target.style.padding = deviceRules.touchTargets.padding;
    });

    // 应用悬停效果规则
    if (deviceRules.hover.enabled) {
      document.body.classList.add("enable-hover-effects");
      document.body.classList.add(`hover-${deviceRules.hover.intensity}`);
    } else {
      document.body.classList.remove("enable-hover-effects");
      document.body.classList.remove("hover-medium", "hover-high");
    }

    // 应用动画规则
    document.body.classList.add(`animation-${deviceRules.animations.duration}`);
    document.body.classList.add(
      `animation-complexity-${deviceRules.animations.complexity}`,
    );
  }

  // 应用内容规则
  applyContentRules(rules) {
    const deviceRules = {
      typography: rules.typography[this.currentDevice],
      density: rules.density[this.currentDevice],
    };

    // 应用字体规则
    const root = document.documentElement;
    root.style.setProperty("--typography-scale", deviceRules.typography.scale);
    root.style.setProperty(
      "--typography-line-height",
      deviceRules.typography.lineHeight,
    );

    // 应用内容密度规则
    document.body.classList.add(`density-${deviceRules.density.spacing}`);
    document.body.classList.add(
      `information-${deviceRules.density.information}`,
    );
  }

  // 验证一致性
  validateConsistency() {
    const validationResults = {
      layout: this.validateLayoutConsistency(),
      interaction: this.validateInteractionConsistency(),
      content: this.validateContentConsistency(),
      brand: this.validateBrandConsistency(),
    };

    this.validationResults.set(this.currentDevice, validationResults);

    // 输出验证结果
    this.reportValidationResults(validationResults);

    return validationResults;
  }

  // 验证布局一致性
  validateLayoutConsistency() {
    const issues = [];

    // 检查头部布局
    const headers = document.querySelectorAll(".publishing-header");
    headers.forEach((header) => {
      const computedStyle = getComputedStyle(header);
      if (!computedStyle.padding || computedStyle.padding === "0px") {
        issues.push("Header padding not applied");
      }
    });

    // 检查卡片网格
    const cardGrids = document.querySelectorAll(
      ".card-grid, .publishing-platforms-grid",
    );
    cardGrids.forEach((grid) => {
      const computedStyle = getComputedStyle(grid);
      if (
        !computedStyle.gridTemplateColumns ||
        computedStyle.gridTemplateColumns === "none"
      ) {
        issues.push("Card grid columns not applied");
      }
    });

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 验证交互一致性
  validateInteractionConsistency() {
    const issues = [];

    // 检查触摸目标大小
    const touchTargets = document.querySelectorAll(".el-button");
    touchTargets.forEach((target) => {
      const rect = target.getBoundingClientRect();
      const minSize =
        this.consistencyRules.get("interaction").touchTargets[
          this.currentDevice
        ].minSize;
      const minSizeValue = parseInt(minSize);

      if (rect.width < minSizeValue || rect.height < minSizeValue) {
        issues.push(
          `Touch target too small: ${rect.width}x${rect.height} < ${minSize}`,
        );
      }
    });

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 验证内容一致性
  validateContentConsistency() {
    const issues = [];

    // 检查字体大小
    const textElements = document.querySelectorAll(
      "h1, h2, h3, h4, h5, h6, p, span",
    );
    textElements.forEach((element) => {
      const computedStyle = getComputedStyle(element);
      const fontSize = parseFloat(computedStyle.fontSize);

      if (fontSize < 12) {
        issues.push(`Font size too small: ${fontSize}px`);
      }
    });

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 验证品牌一致性
  validateBrandConsistency() {
    const issues = [];

    // 检查品牌色彩是否应用
    const root = document.documentElement;
    const primaryColor =
      getComputedStyle(root).getPropertyValue("--brand-primary");

    if (!primaryColor) {
      issues.push("Brand primary color not applied");
    }

    return {
      passed: issues.length === 0,
      issues,
    };
  }

  // 报告验证结果
  reportValidationResults(results) {
    const totalIssues = Object.values(results).reduce(
      (sum, result) => sum + result.issues.length,
      0,
    );

    if (totalIssues === 0) {
      console.log(
        `✅ Cross-device consistency validation passed for ${this.currentDevice}`,
      );
    } else {
      console.warn(
        `⚠️ Cross-device consistency issues found for ${this.currentDevice}:`,
      );
      Object.entries(results).forEach(([category, result]) => {
        if (result.issues.length > 0) {
          console.warn(`  ${category}:`, result.issues);
        }
      });
    }
  }

  // 触发设备切换事件
  dispatchDeviceTransitionEvent() {
    const event = new CustomEvent("devicetransition", {
      detail: {
        from: this.previousDevice,
        to: this.currentDevice,
        timestamp: Date.now(),
      },
    });
    window.dispatchEvent(event);
  }

  // 获取当前设备类型
  getCurrentDevice() {
    return this.currentDevice;
  }

  // 获取验证结果
  getValidationResults(device = this.currentDevice) {
    return this.validationResults.get(device);
  }

  // 获取品牌令牌
  getBrandTokens() {
    return { ...this.brandTokens };
  }

  // 更新品牌令牌
  updateBrandTokens(newTokens) {
    this.brandTokens = { ...this.brandTokens, ...newTokens };
    this.applyBrandConsistency();
  }

  // 强制重新验证
  forceValidation() {
    return this.validateConsistency();
  }
}

// 创建全局跨设备一致性管理器实例
export const globalCrossDeviceConsistencyManager =
  new CrossDeviceConsistencyManager();

// 便捷函数
export const consistencyUtils = {
  // 设备检测
  getCurrentDevice: () =>
    globalCrossDeviceConsistencyManager.getCurrentDevice(),

  // 验证一致性
  validate: () => globalCrossDeviceConsistencyManager.forceValidation(),

  // 获取验证结果
  getValidationResults: (device) =>
    globalCrossDeviceConsistencyManager.getValidationResults(device),

  // 品牌令牌管理
  getBrandTokens: () => globalCrossDeviceConsistencyManager.getBrandTokens(),
  updateBrandTokens: (tokens) =>
    globalCrossDeviceConsistencyManager.updateBrandTokens(tokens),

  // 断点检测
  isDevice: (deviceType) =>
    globalCrossDeviceConsistencyManager.getCurrentDevice() === deviceType,
  isMobile: () =>
    globalCrossDeviceConsistencyManager.getCurrentDevice() ===
    DEVICE_TYPES.MOBILE,
  isTablet: () =>
    globalCrossDeviceConsistencyManager.getCurrentDevice() ===
    DEVICE_TYPES.TABLET,
  isDesktop: () =>
    globalCrossDeviceConsistencyManager.getCurrentDevice() ===
    DEVICE_TYPES.DESKTOP,
};

// Vue 3 组合式 API 支持
export function useCrossDeviceConsistency() {
  return {
    consistencyUtils,
    globalCrossDeviceConsistencyManager,
    DEVICE_TYPES,
    RESPONSIVE_BREAKPOINTS,
    BRAND_CONSISTENCY_CONFIG,
  };
}

export default {
  CrossDeviceConsistencyManager,
  globalCrossDeviceConsistencyManager,
  consistencyUtils,
  useCrossDeviceConsistency,
  DEVICE_TYPES,
  RESPONSIVE_BREAKPOINTS,
  BRAND_CONSISTENCY_CONFIG,
};
