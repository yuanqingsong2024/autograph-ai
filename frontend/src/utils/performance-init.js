/**
 * Performance Initialization
 * 性能优化初始化
 */

// 延迟导入以避免循环依赖
let resourcePreloader, lazyLoader, codeSplitter, performanceMonitor;
let PRELOAD_CONFIG, LAZY_LOAD_CONFIG, MONITORING_CONFIG;

/**
 * 初始化性能优化
 */
export async function initPerformanceOptimization() {
  console.log("🚀 Initializing performance optimization...");

  try {
    // 动态导入模块以避免循环依赖
    const performanceOptimizer = await import("./performance-optimizer.js");
    resourcePreloader = performanceOptimizer.resourcePreloader;
    lazyLoader = performanceOptimizer.lazyLoader;
    codeSplitter = performanceOptimizer.codeSplitter;
    performanceMonitor = performanceOptimizer.performanceMonitor;

    const performanceConfig = await import("@/config/performance.js");
    PRELOAD_CONFIG = performanceConfig.PRELOAD_CONFIG;
    LAZY_LOAD_CONFIG = performanceConfig.LAZY_LOAD_CONFIG;
    MONITORING_CONFIG = performanceConfig.MONITORING_CONFIG;

    // 1. 预加载关键资源
    await preloadCriticalResources();

    // 2. 初始化懒加载
    initLazyLoading();

    // 3. 预加载下一个可能访问的路由
    preloadLikelyRoutes();

    // 4. 初始化性能监控
    initPerformanceMonitoring();

    // 5. 优化字体加载
    optimizeFontLoading();

    // 6. 设置资源提示
    setupResourceHints();

    console.log("✅ Performance optimization initialized");
  } catch (error) {
    console.error("❌ Performance optimization failed:", error);
  }
}

/**
 * 预加载关键资源
 */
async function preloadCriticalResources() {
  const promises = [];

  // 预加载关键图片
  if (PRELOAD_CONFIG.images?.length) {
    promises.push(resourcePreloader.preloadImages(PRELOAD_CONFIG.images));
  }

  // 预加载关键字体
  if (PRELOAD_CONFIG.fonts?.length) {
    PRELOAD_CONFIG.fonts.forEach((font) => {
      promises.push(
        resourcePreloader.preloadFont(font.family, font.weight, font.style),
      );
    });
  }

  // 预加载关键CSS
  if (PRELOAD_CONFIG.styles?.length) {
    PRELOAD_CONFIG.styles.forEach((href) => {
      promises.push(resourcePreloader.preloadCSS(href));
    });
  }

  await Promise.allSettled(promises);
}

/**
 * 初始化懒加载
 */
function initLazyLoading() {
  // 为所有带有 data-src 的图片设置懒加载
  const lazyImages = document.querySelectorAll("img[data-src]");
  lazyImages.forEach((img) => {
    lazyLoader.observe(img);
  });

  // 为所有带有 data-bg 的元素设置背景图懒加载
  const lazyBackgrounds = document.querySelectorAll("[data-bg]");
  lazyBackgrounds.forEach((el) => {
    lazyLoader.observe(el);
  });

  // 为所有带有 data-lazy-component 的元素设置组件懒加载
  const lazyComponents = document.querySelectorAll("[data-lazy-component]");
  lazyComponents.forEach((el) => {
    lazyLoader.observe(el);
  });
}

/**
 * 预加载可能访问的路由
 */
function preloadLikelyRoutes() {
  // 基于用户行为预测下一个可能访问的路由
  const currentRoute = window.location.pathname;
  let likelyRoutes = [];

  // 根据当前路由预测下一个路由
  switch (currentRoute) {
    case "/":
    case "/dashboard":
      likelyRoutes = ["Publishing", "DataCollection"];
      break;
    case "/data-collection":
      likelyRoutes = ["AIGeneration"];
      break;
    case "/ai-generation":
      likelyRoutes = ["Publishing"];
      break;
    case "/publishing":
      likelyRoutes = ["Dashboard"];
      break;
    default:
      likelyRoutes = ["Dashboard"];
  }

  // 延迟预加载，避免影响首屏性能
  setTimeout(() => {
    likelyRoutes.forEach((route) => {
      codeSplitter.preloadRouteComponent(route).catch((err) => {
        console.warn(`Failed to preload route ${route}:`, err);
      });
    });
  }, 2000);
}

/**
 * 初始化性能监控
 */
function initPerformanceMonitoring() {
  // 监控页面加载完成事件
  if (document.readyState === "complete") {
    reportInitialMetrics();
  } else {
    window.addEventListener("load", reportInitialMetrics);
  }

  // 监控路由变化性能
  let routeChangeStart = 0;

  // 监听路由开始变化
  window.addEventListener("beforeunload", () => {
    routeChangeStart = performance.now();
  });

  // 监听路由变化完成
  window.addEventListener("load", () => {
    if (routeChangeStart > 0) {
      const routeChangeTime = performance.now() - routeChangeStart;
      console.log(`Route change time: ${routeChangeTime.toFixed(2)}ms`);

      // 如果超过阈值，记录性能问题
      if (routeChangeTime > MONITORING_CONFIG.customMetrics.routeChangeTime) {
        console.warn(
          `Slow route change detected: ${routeChangeTime.toFixed(2)}ms`,
        );
      }
    }
  });
}

/**
 * 报告初始性能指标
 */
function reportInitialMetrics() {
  setTimeout(() => {
    const report = performanceMonitor.generateReport();
    console.log("📊 Performance Report:", report);

    // 检查 Core Web Vitals
    const { lcp, fid, cls } = report.coreWebVitals;

    if (lcp && lcp > MONITORING_CONFIG.thresholds.lcp) {
      console.warn(
        `⚠️ LCP is slow: ${lcp.toFixed(2)}ms (threshold: ${MONITORING_CONFIG.thresholds.lcp}ms)`,
      );
    }

    if (fid && fid > MONITORING_CONFIG.thresholds.fid) {
      console.warn(
        `⚠️ FID is slow: ${fid.toFixed(2)}ms (threshold: ${MONITORING_CONFIG.thresholds.fid}ms)`,
      );
    }

    if (cls && cls > MONITORING_CONFIG.thresholds.cls) {
      console.warn(
        `⚠️ CLS is high: ${cls.toFixed(3)} (threshold: ${MONITORING_CONFIG.thresholds.cls})`,
      );
    }

    // 发送性能数据到服务器（如果配置了）
    if (
      MONITORING_CONFIG.reportEndpoint &&
      Math.random() < MONITORING_CONFIG.sampleRate
    ) {
      sendPerformanceReport(report);
    }
  }, 1000);
}

/**
 * 发送性能报告到服务器
 */
async function sendPerformanceReport(report) {
  try {
    await fetch(MONITORING_CONFIG.reportEndpoint, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(report),
    });
  } catch (error) {
    console.warn("Failed to send performance report:", error);
  }
}

/**
 * 优化字体加载
 */
function optimizeFontLoading() {
  // 添加字体显示优化
  const style = document.createElement("style");
  style.textContent = `
    @font-face {
      font-family: 'system-ui';
      font-display: swap;
    }
  `;
  document.head.appendChild(style);

  // 预连接到字体服务
  const preconnectLinks = [
    "https://fonts.googleapis.com",
    "https://fonts.gstatic.com",
  ];

  preconnectLinks.forEach((href) => {
    const link = document.createElement("link");
    link.rel = "preconnect";
    link.href = href;
    link.crossOrigin = "anonymous";
    document.head.appendChild(link);
  });
}

/**
 * 设置资源提示
 */
function setupResourceHints() {
  // DNS 预解析
  const dnsPrefetchDomains = ["//api.example.com", "//cdn.example.com"];

  dnsPrefetchDomains.forEach((href) => {
    const link = document.createElement("link");
    link.rel = "dns-prefetch";
    link.href = href;
    document.head.appendChild(link);
  });

  // 预连接到关键第三方域名
  const preconnectDomains = [
    { href: "https://api.example.com", crossorigin: true },
  ];

  preconnectDomains.forEach(({ href, crossorigin }) => {
    const link = document.createElement("link");
    link.rel = "preconnect";
    link.href = href;
    if (crossorigin) {
      link.crossOrigin = "anonymous";
    }
    document.head.appendChild(link);
  });
}

/**
 * 清理性能优化资源
 */
export function cleanupPerformanceOptimization() {
  console.log("🧹 Cleaning up performance optimization...");

  // 销毁懒加载观察器
  lazyLoader.destroy();

  // 销毁性能监控器
  performanceMonitor.destroy();

  console.log("✅ Performance optimization cleanup completed");
}

/**
 * 获取性能建议
 */
export function getPerformanceRecommendations() {
  const report = performanceMonitor.generateReport();
  const recommendations = [];

  // 基于 LCP 的建议
  if (report.coreWebVitals.lcp > MONITORING_CONFIG.thresholds.lcp) {
    recommendations.push({
      type: "LCP",
      severity: "high",
      message:
        "Largest Contentful Paint is slow. Consider optimizing images and critical resources.",
      suggestions: [
        "Optimize and compress images",
        "Use modern image formats (WebP, AVIF)",
        "Implement critical CSS",
        "Preload key resources",
      ],
    });
  }

  // 基于 FID 的建议
  if (report.coreWebVitals.fid > MONITORING_CONFIG.thresholds.fid) {
    recommendations.push({
      type: "FID",
      severity: "medium",
      message:
        "First Input Delay is high. Consider reducing JavaScript execution time.",
      suggestions: [
        "Split large JavaScript bundles",
        "Remove unused JavaScript",
        "Use web workers for heavy computations",
        "Defer non-critical JavaScript",
      ],
    });
  }

  // 基于 CLS 的建议
  if (report.coreWebVitals.cls > MONITORING_CONFIG.thresholds.cls) {
    recommendations.push({
      type: "CLS",
      severity: "medium",
      message: "Cumulative Layout Shift is high. Consider stabilizing layout.",
      suggestions: [
        "Set dimensions for images and videos",
        "Reserve space for dynamic content",
        "Avoid inserting content above existing content",
        "Use CSS transforms for animations",
      ],
    });
  }

  // 基于资源大小的建议
  const resourceMetrics = report.resourceMetrics;
  if (resourceMetrics.totalSize > 2 * 1024 * 1024) {
    // 2MB
    recommendations.push({
      type: "Bundle Size",
      severity: "medium",
      message: "Total resource size is large. Consider optimizing bundle size.",
      suggestions: [
        "Enable code splitting",
        "Remove unused dependencies",
        "Use dynamic imports",
        "Optimize images and assets",
      ],
    });
  }

  return recommendations;
}

// 导出默认初始化函数
export default initPerformanceOptimization;
