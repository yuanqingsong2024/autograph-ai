/**
 * 移动端优化工具 - Mobile Optimization Utilities
 * 为发布页面提供移动端布局和交互优化
 */

// 设备检测工具
export class DeviceDetector {
  constructor() {
    this.userAgent = navigator.userAgent || "";
    this.screenWidth = window.innerWidth;
    this.screenHeight = window.innerHeight;
    this.touchSupported = "ontouchstart" in window;
    this.devicePixelRatio = window.devicePixelRatio || 1;

    this.breakpoints = {
      mobile: 768,
      tablet: 1024,
      desktop: 1200,
    };

    this.setupEventListeners();
  }

  // 设置事件监听器
  setupEventListeners() {
    window.addEventListener("resize", this.handleResize.bind(this));
    window.addEventListener(
      "orientationchange",
      this.handleOrientationChange.bind(this),
    );
  }

  // 处理窗口大小变化
  handleResize() {
    this.screenWidth = window.innerWidth;
    this.screenHeight = window.innerHeight;
    this.notifyDeviceChange();
  }

  // 处理设备方向变化
  handleOrientationChange() {
    setTimeout(() => {
      this.screenWidth = window.innerWidth;
      this.screenHeight = window.innerHeight;
      this.notifyDeviceChange();
    }, 100); // 延迟确保尺寸更新完成
  }

  // 通知设备变化
  notifyDeviceChange() {
    const event = new CustomEvent("devicechange", {
      detail: {
        deviceType: this.getDeviceType(),
        screenWidth: this.screenWidth,
        screenHeight: this.screenHeight,
        orientation: this.getOrientation(),
      },
    });
    window.dispatchEvent(event);
  }

  // 获取设备类型
  getDeviceType() {
    if (this.screenWidth < this.breakpoints.mobile) {
      return "mobile";
    } else if (this.screenWidth < this.breakpoints.tablet) {
      return "tablet";
    } else {
      return "desktop";
    }
  }

  // 获取设备方向
  getOrientation() {
    return this.screenWidth > this.screenHeight ? "landscape" : "portrait";
  }

  // 是否为移动设备
  isMobile() {
    return this.getDeviceType() === "mobile";
  }

  // 是否为平板设备
  isTablet() {
    return this.getDeviceType() === "tablet";
  }

  // 是否为桌面设备
  isDesktop() {
    return this.getDeviceType() === "desktop";
  }

  // 是否支持触摸
  isTouchDevice() {
    return this.touchSupported;
  }

  // 是否为高分辨率屏幕
  isHighDPI() {
    return this.devicePixelRatio > 1;
  }

  // 获取安全区域信息
  getSafeAreaInsets() {
    const style = getComputedStyle(document.documentElement);
    return {
      top: parseInt(style.getPropertyValue("--safe-area-inset-top")) || 0,
      right: parseInt(style.getPropertyValue("--safe-area-inset-right")) || 0,
      bottom: parseInt(style.getPropertyValue("--safe-area-inset-bottom")) || 0,
      left: parseInt(style.getPropertyValue("--safe-area-inset-left")) || 0,
    };
  }
}

// 移动端布局管理器
export class MobileLayoutManager {
  constructor() {
    this.deviceDetector = new DeviceDetector();
    this.layoutConfigs = new Map();
    this.activeLayout = null;
    this.setupLayoutConfigs();
    this.initializeLayout();
  }

  // 设置布局配置
  setupLayoutConfigs() {
    // 移动端布局配置
    this.layoutConfigs.set("mobile", {
      cardGrid: {
        columns: 1,
        gap: "16px",
        padding: "16px",
      },
      table: {
        scrollable: true,
        hideColumns: ["created_at", "updated_at"],
        compactMode: true,
      },
      header: {
        stackVertical: true,
        hideSubtitle: true,
        compactStats: true,
      },
      form: {
        fullWidth: true,
        stackLabels: true,
        largerInputs: true,
      },
      buttons: {
        fullWidth: true,
        minHeight: "44px",
        spacing: "12px",
      },
      navigation: {
        bottomSheet: true,
        swipeGestures: true,
      },
    });

    // 平板端布局配置
    this.layoutConfigs.set("tablet", {
      cardGrid: {
        columns: 2,
        gap: "20px",
        padding: "20px",
      },
      table: {
        scrollable: false,
        hideColumns: ["updated_at"],
        compactMode: false,
      },
      header: {
        stackVertical: false,
        hideSubtitle: false,
        compactStats: false,
      },
      form: {
        fullWidth: false,
        stackLabels: false,
        largerInputs: false,
      },
      buttons: {
        fullWidth: false,
        minHeight: "40px",
        spacing: "16px",
      },
      navigation: {
        bottomSheet: false,
        swipeGestures: true,
      },
    });

    // 桌面端布局配置
    this.layoutConfigs.set("desktop", {
      cardGrid: {
        columns: "auto-fit",
        gap: "24px",
        padding: "24px",
      },
      table: {
        scrollable: false,
        hideColumns: [],
        compactMode: false,
      },
      header: {
        stackVertical: false,
        hideSubtitle: false,
        compactStats: false,
      },
      form: {
        fullWidth: false,
        stackLabels: false,
        largerInputs: false,
      },
      buttons: {
        fullWidth: false,
        minHeight: "36px",
        spacing: "20px",
      },
      navigation: {
        bottomSheet: false,
        swipeGestures: false,
      },
    });
  }

  // 初始化布局
  initializeLayout() {
    this.applyLayout(this.deviceDetector.getDeviceType());

    // 监听设备变化
    window.addEventListener("devicechange", (event) => {
      this.applyLayout(event.detail.deviceType);
    });
  }

  // 应用布局
  applyLayout(deviceType) {
    if (this.activeLayout === deviceType) return;

    const config = this.layoutConfigs.get(deviceType);
    if (!config) return;

    this.activeLayout = deviceType;

    // 应用卡片网格布局
    this.applyCardGridLayout(config.cardGrid);

    // 应用表格布局
    this.applyTableLayout(config.table);

    // 应用头部布局
    this.applyHeaderLayout(config.header);

    // 应用表单布局
    this.applyFormLayout(config.form);

    // 应用按钮布局
    this.applyButtonLayout(config.buttons);

    // 应用导航布局
    this.applyNavigationLayout(config.navigation);

    // 更新CSS变量
    this.updateCSSVariables(deviceType, config);
  }

  // 应用卡片网格布局
  applyCardGridLayout(config) {
    const cardGrids = document.querySelectorAll(
      ".card-grid, .platform-grid, .stats-grid",
    );

    cardGrids.forEach((grid) => {
      if (config.columns === 1) {
        grid.style.gridTemplateColumns = "1fr";
      } else if (config.columns === 2) {
        grid.style.gridTemplateColumns = "repeat(2, 1fr)";
      } else if (config.columns === "auto-fit") {
        grid.style.gridTemplateColumns = "repeat(auto-fit, minmax(280px, 1fr))";
      }

      grid.style.gap = config.gap;
      grid.style.padding = config.padding;
    });
  }

  // 应用表格布局
  applyTableLayout(config) {
    const tables = document.querySelectorAll(".el-table");

    tables.forEach((table) => {
      if (config.scrollable) {
        table.style.overflowX = "auto";
        table.classList.add("mobile-scrollable");
      } else {
        table.style.overflowX = "visible";
        table.classList.remove("mobile-scrollable");
      }

      if (config.compactMode) {
        table.classList.add("compact-mode");
      } else {
        table.classList.remove("compact-mode");
      }

      // 隐藏指定列
      const columns = table.querySelectorAll(
        ".el-table__header-wrapper th, .el-table__body-wrapper td",
      );
      columns.forEach((col) => {
        const columnKey = col.dataset.columnKey;
        if (config.hideColumns.includes(columnKey)) {
          col.style.display = "none";
        } else {
          col.style.display = "";
        }
      });
    });
  }

  // 应用头部布局
  applyHeaderLayout(config) {
    const headers = document.querySelectorAll(".publishing-header");

    headers.forEach((header) => {
      if (config.stackVertical) {
        header.classList.add("stack-vertical");
      } else {
        header.classList.remove("stack-vertical");
      }

      const subtitle = header.querySelector(".header-subtitle");
      if (subtitle) {
        subtitle.style.display = config.hideSubtitle ? "none" : "";
      }

      const stats = header.querySelector(".publishing-header-stats");
      if (stats) {
        if (config.compactStats) {
          stats.classList.add("compact-stats");
        } else {
          stats.classList.remove("compact-stats");
        }
      }
    });
  }

  // 应用表单布局
  applyFormLayout(config) {
    const forms = document.querySelectorAll(".el-form");

    forms.forEach((form) => {
      const formItems = form.querySelectorAll(".el-form-item");

      formItems.forEach((item) => {
        if (config.fullWidth) {
          item.style.width = "100%";
        }

        if (config.stackLabels) {
          item.classList.add("stack-labels");
        } else {
          item.classList.remove("stack-labels");
        }

        const inputs = item.querySelectorAll(
          ".el-input, .el-select, .el-textarea",
        );
        inputs.forEach((input) => {
          if (config.largerInputs) {
            input.classList.add("large-input");
          } else {
            input.classList.remove("large-input");
          }
        });
      });
    });
  }

  // 应用按钮布局
  applyButtonLayout(config) {
    const buttons = document.querySelectorAll(".el-button");

    buttons.forEach((button) => {
      if (config.fullWidth && this.deviceDetector.isMobile()) {
        button.style.width = "100%";
      } else {
        button.style.width = "";
      }

      button.style.minHeight = config.minHeight;
      button.style.marginBottom = config.spacing;
    });
  }

  // 应用导航布局
  applyNavigationLayout(config) {
    const navElements = document.querySelectorAll(".navigation, .toolbar");

    navElements.forEach((nav) => {
      if (config.bottomSheet) {
        nav.classList.add("bottom-sheet");
      } else {
        nav.classList.remove("bottom-sheet");
      }

      if (config.swipeGestures) {
        this.enableSwipeGestures(nav);
      }
    });
  }

  // 启用滑动手势
  enableSwipeGestures(element) {
    if (!this.deviceDetector.isTouchDevice()) return;

    let startX = 0;
    let startY = 0;
    let currentX = 0;
    let currentY = 0;

    element.addEventListener("touchstart", (e) => {
      startX = e.touches[0].clientX;
      startY = e.touches[0].clientY;
    });

    element.addEventListener("touchmove", (e) => {
      currentX = e.touches[0].clientX;
      currentY = e.touches[0].clientY;
    });

    element.addEventListener("touchend", () => {
      const deltaX = currentX - startX;
      const deltaY = currentY - startY;

      // 水平滑动
      if (Math.abs(deltaX) > Math.abs(deltaY) && Math.abs(deltaX) > 50) {
        if (deltaX > 0) {
          this.handleSwipeRight(element);
        } else {
          this.handleSwipeLeft(element);
        }
      }

      // 垂直滑动
      if (Math.abs(deltaY) > Math.abs(deltaX) && Math.abs(deltaY) > 50) {
        if (deltaY > 0) {
          this.handleSwipeDown(element);
        } else {
          this.handleSwipeUp(element);
        }
      }
    });
  }

  // 处理向右滑动
  handleSwipeRight(element) {
    element.dispatchEvent(new CustomEvent("swiperight"));
  }

  // 处理向左滑动
  handleSwipeLeft(element) {
    element.dispatchEvent(new CustomEvent("swipeleft"));
  }

  // 处理向下滑动
  handleSwipeDown(element) {
    element.dispatchEvent(new CustomEvent("swipedown"));
  }

  // 处理向上滑动
  handleSwipeUp(element) {
    element.dispatchEvent(new CustomEvent("swipeup"));
  }

  // 更新CSS变量
  updateCSSVariables(deviceType, config) {
    const root = document.documentElement;

    // 设备类型变量
    root.style.setProperty("--device-type", deviceType);

    // 布局变量
    root.style.setProperty(
      "--card-columns",
      config.cardGrid.columns.toString(),
    );
    root.style.setProperty("--card-gap", config.cardGrid.gap);
    root.style.setProperty("--card-padding", config.cardGrid.padding);

    // 按钮变量
    root.style.setProperty("--button-min-height", config.buttons.minHeight);
    root.style.setProperty("--button-spacing", config.buttons.spacing);

    // 触摸目标大小
    if (this.deviceDetector.isTouchDevice()) {
      root.style.setProperty("--touch-target-size", "44px");
    } else {
      root.style.setProperty("--touch-target-size", "32px");
    }
  }

  // 获取当前布局配置
  getCurrentConfig() {
    return this.layoutConfigs.get(this.activeLayout);
  }

  // 获取设备信息
  getDeviceInfo() {
    return {
      type: this.deviceDetector.getDeviceType(),
      orientation: this.deviceDetector.getOrientation(),
      touchSupported: this.deviceDetector.isTouchDevice(),
      highDPI: this.deviceDetector.isHighDPI(),
      screenWidth: this.deviceDetector.screenWidth,
      screenHeight: this.deviceDetector.screenHeight,
    };
  }
}

// 触摸交互优化器
export class TouchInteractionOptimizer {
  constructor() {
    this.touchTargets = new Set();
    this.gestureHandlers = new Map();
    this.setupTouchOptimizations();
  }

  // 设置触摸优化
  setupTouchOptimizations() {
    // 禁用双击缩放
    this.disableDoubleTapZoom();

    // 优化滚动性能
    this.optimizeScrolling();

    // 设置触摸反馈
    this.setupTouchFeedback();
  }

  // 禁用双击缩放
  disableDoubleTapZoom() {
    document.addEventListener("touchstart", (e) => {
      if (e.touches.length > 1) {
        e.preventDefault();
      }
    });

    let lastTouchEnd = 0;
    document.addEventListener(
      "touchend",
      (e) => {
        const now = new Date().getTime();
        if (now - lastTouchEnd <= 300) {
          e.preventDefault();
        }
        lastTouchEnd = now;
      },
      false,
    );
  }

  // 优化滚动性能
  optimizeScrolling() {
    // 启用硬件加速滚动
    const scrollableElements = document.querySelectorAll(
      ".scrollable, .el-table__body-wrapper",
    );
    scrollableElements.forEach((element) => {
      element.style.webkitOverflowScrolling = "touch";
      element.style.overscrollBehavior = "contain";
    });
  }

  // 设置触摸反馈
  setupTouchFeedback() {
    document.addEventListener("touchstart", (e) => {
      const target = e.target.closest(".el-button, .card, .touch-target");
      if (target) {
        target.classList.add("touch-active");
      }
    });

    document.addEventListener("touchend", (e) => {
      const target = e.target.closest(".el-button, .card, .touch-target");
      if (target) {
        setTimeout(() => {
          target.classList.remove("touch-active");
        }, 150);
      }
    });
  }

  // 注册触摸目标
  registerTouchTarget(element, options = {}) {
    const { minSize = 44, feedback = true, haptic = false } = options;

    // 确保最小触摸目标大小
    const rect = element.getBoundingClientRect();
    if (rect.width < minSize || rect.height < minSize) {
      element.style.minWidth = `${minSize}px`;
      element.style.minHeight = `${minSize}px`;
    }

    // 添加触摸反馈
    if (feedback) {
      element.classList.add("touch-feedback");
    }

    // 添加触觉反馈
    if (haptic && "vibrate" in navigator) {
      element.addEventListener("touchstart", () => {
        navigator.vibrate(10);
      });
    }

    this.touchTargets.add(element);
  }

  // 批量注册触摸目标
  registerBatchTouchTargets(selector, options = {}) {
    const elements = document.querySelectorAll(selector);
    elements.forEach((element) => {
      this.registerTouchTarget(element, options);
    });
  }
}

// 创建全局实例
export const globalDeviceDetector = new DeviceDetector();
export const globalMobileLayoutManager = new MobileLayoutManager();
export const globalTouchInteractionOptimizer = new TouchInteractionOptimizer();

// 便捷函数
export const mobileUtils = {
  // 设备检测
  isMobile: () => globalDeviceDetector.isMobile(),
  isTablet: () => globalDeviceDetector.isTablet(),
  isDesktop: () => globalDeviceDetector.isDesktop(),
  isTouchDevice: () => globalDeviceDetector.isTouchDevice(),

  // 布局管理
  getCurrentLayout: () => globalMobileLayoutManager.activeLayout,
  getLayoutConfig: () => globalMobileLayoutManager.getCurrentConfig(),
  getDeviceInfo: () => globalMobileLayoutManager.getDeviceInfo(),

  // 触摸优化
  registerTouchTarget: (element, options) => {
    globalTouchInteractionOptimizer.registerTouchTarget(element, options);
  },

  registerBatchTouchTargets: (selector, options) => {
    globalTouchInteractionOptimizer.registerBatchTouchTargets(
      selector,
      options,
    );
  },
};

// Vue 3 组合式 API 支持
export function useMobileOptimization() {
  return {
    mobileUtils,
    globalDeviceDetector,
    globalMobileLayoutManager,
    globalTouchInteractionOptimizer,
  };
}

export default {
  DeviceDetector,
  MobileLayoutManager,
  TouchInteractionOptimizer,
  globalDeviceDetector,
  globalMobileLayoutManager,
  globalTouchInteractionOptimizer,
  mobileUtils,
  useMobileOptimization,
};
