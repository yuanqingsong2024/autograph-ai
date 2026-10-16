/**
 * 仪表盘 ULW 可读性 + 中文用户信息重设计契约测试（测试先行 / RED）
 *
 * 本文件锁定重设计的目标契约，当前代码尚未实现，运行时应全部红色失败：
 *
 * (a) 仪表盘快捷操作以稳定表面钩子（data-testid / data-action / role）暴露，
 *     并保留可读的中文标签；
 * (b) Navbar 用户菜单暴露中文标签 个人资料 / 系统设置 / 退出登录，
 *     退出登录确认框使用中文文案；
 * (c) 仪表盘布局使用项目 l-grid 响应式网格类（minmax(0, 1fr) 流体网格），
 *     不使用固定像素宽度，避免横向溢出。
 *
 * 全部断言基于渲染后的 DOM/属性或 ElMessageBox 调用参数，无快照。
 * Given/When/Then 结构：先挂载最小可行组件，再驱动行为，最后断言可观察结果。
 */
import { shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

// element-plus 弹窗/消息是唯一不可绕开的缝，用 hoisted 引用以便各测试内断言
const { confirmMock } = vi.hoisted(() => ({ confirmMock: vi.fn() }));
const { messageMock } = vi.hoisted(() => ({
  messageMock: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  },
}));

// Mock CSS imports - 必须在导入组件之前
vi.mock('/Volumes/software/new-code/autograph.ai/frontend/node_modules/element-plus/dist/index.css', () => ({}));
vi.mock('/Volumes/software/new-code/autograph.ai/frontend/node_modules/element-plus/theme-chalk/base.css', () => ({}));

// ---- 仅 mock 不可避免的 seam：路由 / API / 通知服务 / 主题系统 / element-plus 消息弹窗 ----
vi.mock("vue-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("vue-router")>();
  // 仅覆写路由访问缝，保留 createRouter 等导出供路由配置模块加载
  return {
    ...actual,
    useRoute: () => ({ matched: [] }),
    useRouter: () => ({ push: vi.fn() }),
  };
});

vi.mock("@/api", () => ({
  default: {
    statistics: { getUserStats: vi.fn().mockResolvedValue({ data: {} }) },
    notification: {
      getList: vi.fn().mockResolvedValue({ data: { items: [] } }),
    },
  },
}));

vi.mock("@/services/NotificationService", () => ({
  default: {
    getAllNotifications: () => [],
    addListener: () => {},
    removeListener: () => {},
    removeNotification: () => {},
    clearAllNotifications: () => {},
    markAsRead: () => {},
  },
}));

vi.mock("@/utils/theme-system", () => ({
  globalThemeSystemManager: {
    getCurrentTheme: () => "light",
    switchTheme: () => {},
  },
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...(actual as object),
    ElMessage: messageMock,
    ElMessageBox: { confirm: confirmMock },
  };
});

import Dashboard from "@/views/Dashboard/index.vue";
import StatsCards from "@/views/Dashboard/components/StatsCards.vue";
import Navbar from "@/layout/components/Navbar.vue";

// ==================== 仪表盘（契约 a / c） ====================

/** 透传 default / actions 槽位的桩，保证被测组件自身的模板内容可渲染 */
const passThroughStub = (name: string) => ({
  name,
  template: "<div class='stub-slot'><slot name='actions' /><slot /></div>",
});

function mountDashboard() {
  return shallowMount(Dashboard, {
    global: {
      stubs: {
        PageTemplate: passThroughStub("PageTemplate"),
        PageCard: passThroughStub("PageCard"),
        OverviewTab: { template: "<div data-testid='stats-grid' class='l-grid l-grid-cols-4 l-grid-desktop-4 l-grid-tablet-2 l-grid-mobile-1' />" },
        AnalyticsTab: true,
        RecommendationPanel: true,
      },
    },
  });
}

describe("仪表盘快捷操作：表面钩子与可读标签（契约 a）", () => {
  it("Given 仪表盘渲染，When 读取快捷操作容器，Then 应能通过 data-testid 找到，并暴露四个 data-action 操作项", () => {
    const wrapper = mountDashboard();

    const container = wrapper.get('[data-testid="quick-actions"]');

    expect(container.findAll("[data-action]")).toHaveLength(4);
  });

  it("Given 四个快捷操作项，When 检查其可读性，Then 每个都应是按钮式控件并带非空中文标签", () => {
    const wrapper = mountDashboard();

    const items = wrapper.findAll(
      '[data-testid="quick-actions"] [data-action]',
    );
    expect(items).toHaveLength(4);

    for (const item of items) {
      const isButtonLike =
        item.element.tagName === "BUTTON" ||
        item.attributes("role") === "button";
      expect(
        isButtonLike,
        '快捷操作项应为 <button> 或带 role="button"，便于键盘与屏幕阅读器读取',
      ).toBe(true);

      const label = item.attributes("aria-label") ?? item.text();
      expect(label.trim()).not.toBe("");
      expect(label).toMatch(
        /[\u4e00-\u9fa5]/,
        "快捷操作标签应为中文，便于可读性",
      );
    }
  });
});

describe("仪表盘布局：响应式 l-grid 网格类（契约 c）", () => {
  // QA-1016 R1 BUG-018：恢复原断言。统计卡网格已从 Dashboard 模板移到 OverviewTab → StatsCards，
  // 因此直接挂载 StatsCards 校验同一组布局约束（断言本身未删改）。
  it("Given 统计卡片网格，When 检查布局类，Then 应使用 l-grid 响应式体系且无内联固定像素列宽", () => {
    const wrapper = shallowMount(StatsCards, {
      props: { stats: {}, loading: false },
    });

    const grid = wrapper.get('[data-testid="stats-grid"]');
    const classes = grid.classes();

    expect(classes).toContain("l-grid");
    expect(classes.some((c) => /^l-grid-cols-\d+$/.test(c))).toBe(true);
    // 需要显式的移动端/平板/桌面断点类，保证多端自适应
    expect(
      classes.some((c) => /^l-grid-(mobile|tablet|desktop)-\d+$/.test(c)),
    ).toBe(true);

    // 不允许内联固定像素列宽（横向溢出隐患）
    const inlineStyle = (grid.attributes("style") ?? "").replace(/\s+/g, "");
    expect(inlineStyle).not.toMatch(/grid-template-columns:[^;]*\d+px/);
  });

  it("Given 快捷操作网格，When 检查布局类，Then 应使用 l-grid 响应式体系而非固定列数假设", () => {
    const wrapper = mountDashboard();

    const grid = wrapper.get('[data-testid="quick-actions"]');
    const classes = grid.classes();

    expect(classes).toContain("l-grid");
    expect(classes.some((c) => /^l-grid-cols-\d+$/.test(c))).toBe(true);

    const inlineStyle = (grid.attributes("style") ?? "").replace(/\s+/g, "");
    expect(inlineStyle).not.toMatch(/grid-template-columns:[^;]*\d+px/);
  });
});

// ==================== Navbar 用户菜单（契约 b） ====================

/** Navbar 桩：仅透传 dropdown / 默认槽位，使用户菜单内容进入渲染树 */
const navbarStubs = {
  "el-dropdown": {
    name: "ElDropdown",
    template: "<div class='el-dropdown'><slot name='dropdown' /><slot /></div>",
  },
  "el-dropdown-menu": {
    name: "ElDropdownMenu",
    template: "<div class='el-dropdown-menu'><slot /></div>",
  },
  "el-dropdown-item": {
    name: "ElDropdownItem",
    template: "<div class='el-dropdown-item'><slot /></div>",
  },
  "el-tooltip": {
    name: "ElTooltip",
    template: "<div class='el-tooltip'><slot /></div>",
  },
  "el-avatar": {
    name: "ElAvatar",
    template: "<span class='el-avatar'><slot /></span>",
  },
  "el-badge": {
    name: "ElBadge",
    template: "<span class='el-badge'><slot /></span>",
  },
  "el-breadcrumb": {
    name: "ElBreadcrumb",
    template: "<div class='el-breadcrumb'><slot /></div>",
  },
  "el-breadcrumb-item": {
    name: "ElBreadcrumbItem",
    template: "<span class='el-breadcrumb-item'><slot /></span>",
  },
  "el-icon": {
    name: "ElIcon",
    template: "<i class='el-icon'><slot /></i>",
  },
  "el-button": {
    name: "ElButton",
    template: "<button class='el-button'><slot /></button>",
  },
  "el-scrollbar": {
    name: "ElScrollbar",
    template: "<div class='el-scrollbar'><slot /></div>",
  },
};

function mountNavbar() {
  return shallowMount(Navbar, {
    global: {
      plugins: [createPinia()],
      stubs: navbarStubs,
    },
  });
}

describe("Navbar 用户菜单：中文信息契约（契约 b）", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    confirmMock.mockReset();
    // 模拟用户点击"取消"，避免登出后触发 window.location 导航
    confirmMock.mockRejectedValue(new Error("用户取消退出登录"));
  });

  it("Given 用户菜单渲染，When 读取菜单项，Then 应暴露中文标签 个人资料 / 系统设置 / 退出登录", () => {
    const wrapper = mountNavbar();

    const menuItems = wrapper.findAll(".el-dropdown-item");
    for (const label of ["个人资料", "系统设置", "退出登录"]) {
      const matched = menuItems.find((w) => w.text().includes(label));
      expect(matched, `用户菜单缺少中文标签：${label}`).toBeTruthy();
    }
  });

  it("Given 点击退出登录菜单项，When 触发登出，Then ElMessageBox.confirm 应收到中文确认文案", async () => {
    const wrapper = mountNavbar();

    const logoutItem = wrapper
      .findAll(".el-dropdown-item")
      .find((w) => /退出登录|Logout/.test(w.text()));
    expect(logoutItem, "找不到退出登录菜单项").toBeTruthy();

    await logoutItem!.trigger("click");

    expect(confirmMock).toHaveBeenCalledTimes(1);
    const args = confirmMock.mock.calls[0];
    const options = args[args.length - 1] as {
      confirmButtonText?: string;
      cancelButtonText?: string;
    };

    // 确认消息正文必须是中文并提及退出登录
    expect(args[0]).toContain("退出登录");
    // 确认/取消按钮文案必须是中文
    expect(options.confirmButtonText).toContain("确定");
    expect(options.cancelButtonText).toContain("取消");
  });
});

describe("QA R2 BUG-018：StatsCards scoped 样式不覆盖 l-grid 列定义", () => {
  it("Given StatsCards.vue 样式，When 检查 .stats-overview，Then 不得设置 grid-template-columns", async () => {
    const fs = await import("node:fs");
    const path = await import("node:path");
    const src = fs.readFileSync(
      path.resolve(__dirname, "../views/Dashboard/components/StatsCards.vue"),
      "utf8",
    );
    const style = src.slice(src.indexOf("<style"));
    const blocks = style.match(/\.stats-overview\s*\{[^}]*\}/g) ?? [];
    expect(blocks.length).toBeGreaterThan(0);
    for (const b of blocks) expect(b).not.toMatch(/grid-template-columns/);
  });
});
