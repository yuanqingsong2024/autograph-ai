/**
 * 网格系统配置 - Grid System Configuration
 * 为发布页面提供响应式网格布局系统
 */

import { DesignTokens } from "./design-tokens";

// 网格系统配置
export const GridConfig = {
  // 默认配置
  defaults: {
    columns: 12,
    gap: DesignTokens.spacing[4], // 16px
    containerMaxWidth: "1200px",
    containerPadding: DesignTokens.spacing[4], // 16px
  },

  // 断点配置
  breakpoints: DesignTokens.breakpoints,

  // 容器配置
  container: {
    maxWidth: {
      xs: "100%",
      sm: "640px",
      md: "768px",
      lg: "1024px",
      xl: "1280px",
      "2xl": "1536px",
    },
    padding: {
      xs: DesignTokens.spacing[3], // 12px
      sm: DesignTokens.spacing[4], // 16px
      md: DesignTokens.spacing[4], // 16px
      lg: DesignTokens.spacing[5], // 20px
      xl: DesignTokens.spacing[5], // 20px
      "2xl": DesignTokens.spacing[6], // 24px
    },
  },

  // 网格间距配置
  gaps: {
    xs: DesignTokens.spacing[2], // 8px
    sm: DesignTokens.spacing[3], // 12px
    md: DesignTokens.spacing[4], // 16px
    lg: DesignTokens.spacing[5], // 20px
    xl: DesignTokens.spacing[6], // 24px
    "2xl": DesignTokens.spacing[8], // 32px
  },

  // 平台卡片网格配置
  platformGrid: {
    minColumnWidth: "260px",
    maxColumnWidth: "280px",
    gap: DesignTokens.spacing[4], // 16px
    responsive: {
      xs: { columns: 1, gap: DesignTokens.spacing[3] },
      sm: { columns: 1, gap: DesignTokens.spacing[3] },
      md: {
        columns: "auto-fill",
        minWidth: "240px",
        gap: DesignTokens.spacing[4],
      },
      lg: {
        columns: "auto-fill",
        minWidth: "260px",
        gap: DesignTokens.spacing[4],
      },
      xl: {
        columns: "auto-fill",
        minWidth: "280px",
        gap: DesignTokens.spacing[5],
      },
    },
  },

  // 统计卡片网格配置
  statsGrid: {
    responsive: {
      xs: { columns: 1, gap: DesignTokens.spacing[4] },
      sm: { columns: 2, gap: DesignTokens.spacing[4] },
      md: { columns: 2, gap: DesignTokens.spacing[5] },
      lg: { columns: 4, gap: DesignTokens.spacing[5] },
      xl: { columns: 4, gap: DesignTokens.spacing[6] },
    },
  },

  // 筛选栏网格配置
  filterGrid: {
    responsive: {
      xs: { columns: 1, gap: DesignTokens.spacing[3] },
      sm: { columns: 2, gap: DesignTokens.spacing[4] },
      md: { columns: 3, gap: DesignTokens.spacing[4] },
      lg: { columns: 4, gap: DesignTokens.spacing[4] },
      xl: { columns: 4, gap: DesignTokens.spacing[5] },
    },
  },
};

// 网格系统类
export class GridSystem {
  // 字段声明
  private config: typeof GridConfig;
  private currentBreakpoint: string;

  constructor(config: typeof GridConfig = GridConfig) {
    this.config = config;
    this.currentBreakpoint = this.getCurrentBreakpoint();
    this.init();
  }

  // 初始化
  init() {
    this.setupBreakpointListener();
    this.generateGridClasses();
  }

  // 获取当前断点
  getCurrentBreakpoint(): string {
    const width = window.innerWidth;

    if (width < parseInt(this.config.breakpoints.sm)) return "xs";
    if (width < parseInt(this.config.breakpoints.md)) return "sm";
    if (width < parseInt(this.config.breakpoints.lg)) return "md";
    if (width < parseInt(this.config.breakpoints.xl)) return "lg";
    if (width < parseInt(this.config.breakpoints["2xl"])) return "xl";
    return "2xl";
  }

  // 设置断点监听器
  setupBreakpointListener() {
    window.addEventListener(
      "resize",
      this.debounce(() => {
        const newBreakpoint = this.getCurrentBreakpoint();
        if (newBreakpoint !== this.currentBreakpoint) {
          this.currentBreakpoint = newBreakpoint;
          this.updateGridClasses();
        }
      }, 100),
    );
  }

  // 生成网格类
  generateGridClasses() {
    const style = document.createElement("style");
    style.id = "grid-system-styles";

    let css = this.generateContainerCSS();
    css += this.generateGridCSS();
    css += this.generateResponsiveCSS();

    style.textContent = css;
    document.head.appendChild(style);
  }

  // 生成容器CSS
  generateContainerCSS(): string {
    let css = `
      .grid-container {
        width: 100%;
        margin: 0 auto;
        padding: 0 ${this.config.container.padding.xs};
      }
    `;

    Object.entries(this.config.container.maxWidth).forEach(
      ([breakpoint, maxWidth]) => {
        if (breakpoint !== "xs") {
          css += `
          @media (min-width: ${this.config.breakpoints[breakpoint as keyof typeof this.config.breakpoints]}) {
            .grid-container {
              max-width: ${maxWidth};
              padding: 0 ${this.config.container.padding[breakpoint as keyof typeof this.config.container.padding]};
            }
          }
        `;
        }
      },
    );

    return css;
  }

  // 生成基础网格CSS
  generateGridCSS(): string {
    let css = `
      .grid {
        display: grid;
        gap: ${this.config.defaults.gap};
      }
      
      .grid-cols-1 { grid-template-columns: repeat(1, minmax(0, 1fr)); }
      .grid-cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .grid-cols-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .grid-cols-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
      .grid-cols-6 { grid-template-columns: repeat(6, minmax(0, 1fr)); }
      .grid-cols-12 { grid-template-columns: repeat(12, minmax(0, 1fr)); }
      
      .grid-auto-fit { grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); }
      .grid-auto-fill { grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }
      
      /* 平台卡片专用网格 */
      .platform-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(${this.config.platformGrid.minColumnWidth}, ${this.config.platformGrid.maxColumnWidth}));
        gap: ${this.config.platformGrid.gap};
        justify-content: start;
      }
      
      /* 统计卡片网格 */
      .stats-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: ${this.config.gaps.md};
      }
      
      /* 筛选栏网格 */
      .filter-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: ${this.config.gaps.md};
        align-items: end;
      }
    `;

    // 生成间距类
    Object.entries(this.config.gaps).forEach(([size, value]) => {
      css += `.gap-${size} { gap: ${value}; }\n`;
    });

    return css;
  }

  // 生成响应式CSS
  generateResponsiveCSS(): string {
    let css = "";

    // 平台网格响应式
    Object.entries(this.config.platformGrid.responsive).forEach(
      ([breakpoint, config]) => {
        const mediaQuery =
          breakpoint === "xs"
            ? ""
            : `@media (min-width: ${this.config.breakpoints[breakpoint as keyof typeof this.config.breakpoints]})`;

        if (mediaQuery) {
          css += `${mediaQuery} {`;
        }

        if (config.columns === "auto-fill") {
          const minWidth = (config as { minWidth: string }).minWidth;
          css += `
          .platform-grid {
            grid-template-columns: repeat(auto-fill, minmax(${minWidth}, 1fr));
            gap: ${config.gap};
          }
        `;
        } else {
          css += `
          .platform-grid {
            grid-template-columns: repeat(${config.columns}, 1fr);
            gap: ${config.gap};
          }
        `;
        }

        if (mediaQuery) {
          css += "}";
        }
      },
    );

    // 统计网格响应式
    Object.entries(this.config.statsGrid.responsive).forEach(
      ([breakpoint, config]) => {
        const mediaQuery =
          breakpoint === "xs"
            ? ""
            : `@media (min-width: ${this.config.breakpoints[breakpoint as keyof typeof this.config.breakpoints]})`;

        if (mediaQuery) {
          css += `${mediaQuery} {`;
        }

        css += `
        .stats-grid {
          grid-template-columns: repeat(${config.columns}, 1fr);
          gap: ${config.gap};
        }
      `;

        if (mediaQuery) {
          css += "}";
        }
      },
    );

    // 筛选网格响应式
    Object.entries(this.config.filterGrid.responsive).forEach(
      ([breakpoint, config]) => {
        const mediaQuery =
          breakpoint === "xs"
            ? ""
            : `@media (min-width: ${this.config.breakpoints[breakpoint as keyof typeof this.config.breakpoints]})`;

        if (mediaQuery) {
          css += `${mediaQuery} {`;
        }

        css += `
        .filter-grid {
          grid-template-columns: repeat(${config.columns}, 1fr);
          gap: ${config.gap};
        }
      `;

        if (mediaQuery) {
          css += "}";
        }
      },
    );

    return css;
  }

  // 更新网格类
  updateGridClasses() {
    const existingStyle = document.getElementById("grid-system-styles");
    if (existingStyle) {
      existingStyle.remove();
    }
    this.generateGridClasses();
  }

  // 防抖函数
  debounce(func: (...args: unknown[]) => void, wait: number): (...args: unknown[]) => void {
    let timeout: ReturnType<typeof setTimeout> | null;
    return function executedFunction(...args: unknown[]) {
      const later = () => {
        timeout = null;
        func(...args);
      };
      clearTimeout(timeout!);
      timeout = setTimeout(later, wait);
    };
  }

  // 获取当前断点配置
  getCurrentConfig<T = unknown>(configType: string): T | undefined {
    const config = this.config[configType as keyof typeof this.config] as Record<string, unknown> | undefined;
    if (config && typeof config === "object" && "responsive" in config) {
      const resp = config.responsive as Record<string, T>;
      return resp[this.currentBreakpoint as keyof typeof resp] || resp.xs;
    }
    return config as T | undefined;
  }

  // 创建自定义网格
  createCustomGrid(columns: number | string, gap: number | string = this.config.defaults.gap) {
    return {
      display: "grid",
      gridTemplateColumns:
        typeof columns === "number" ? `repeat(${columns}, 1fr)` : columns,
      gap: gap,
    };
  }

  // 创建响应式网格配置
  createResponsiveGrid(configs: Record<string, { columns: number | string; gap?: string | number }>) {
    const styles: Record<string, string | Record<string, string | number>> = {};

    Object.entries(configs).forEach(([breakpoint, config]) => {
      if (breakpoint === "xs") {
        (styles as Record<string, string | number>).gridTemplateColumns =
          typeof config.columns === "number"
            ? `repeat(${config.columns}, 1fr)`
            : config.columns;
        (styles as Record<string, string | number>).gap = config.gap || this.config.defaults.gap;
      } else {
        const mediaQuery = `@media (min-width: ${this.config.breakpoints[breakpoint as keyof typeof this.config.breakpoints]})`;
        styles[mediaQuery] = {
          gridTemplateColumns:
            typeof config.columns === "number"
              ? `repeat(${config.columns}, 1fr)`
              : config.columns,
          gap: config.gap || this.config.defaults.gap,
        };
      }
    });

    return styles;
  }
}

// 网格工具函数
export const GridUtils = {
  // 计算网格项跨度
  calculateSpan(totalColumns: number, itemsPerRow: number): number {
    return Math.floor(totalColumns / itemsPerRow);
  },

  // 获取最优列数
  getOptimalColumns(containerWidth: number, minItemWidth: number, gap: number = 16): number {
    return Math.floor((containerWidth + gap) / (minItemWidth + gap));
  },

  // 创建网格项样式
  createGridItem(span: number = 1, start: number | null = null) {
    const styles: Record<string, string> = {
      gridColumn: start ? `${start} / span ${span}` : `span ${span}`,
    };
    return styles;
  },

  // 创建网格区域
  createGridArea(rowStart: number, colStart: number, rowEnd: number, colEnd: number) {
    return {
      gridArea: `${rowStart} / ${colStart} / ${rowEnd} / ${colEnd}`,
    };
  },
};

// 创建全局网格系统实例
export const globalGridSystem = new GridSystem();

// 在DOM加载完成后初始化
if (typeof window !== "undefined") {
  document.addEventListener("DOMContentLoaded", () => {
    globalGridSystem.init();
  });
}

export default {
  GridConfig,
  GridSystem,
  GridUtils,
  globalGridSystem,
};
