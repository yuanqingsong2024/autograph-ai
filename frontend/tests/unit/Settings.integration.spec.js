/**
 * Settings Component Integration Tests
 *
 * Tests for the Settings container component and its child components
 * Validates: Requirements 2.8, 13.7
 */

import { describe, it, expect, beforeEach, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { nextTick } from "vue";
import Settings from "@/views/Settings/index.vue";

// Mock API service
vi.mock("@/api", () => ({
  service: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

// Mock child components to simplify testing
vi.mock("@/components/AIModelManager.vue", () => ({
  default: {
    name: "AIModelManager",
    template: '<div class="ai-model-manager-mock">AI Model Manager</div>',
  },
}));

vi.mock("@/views/Settings/components/PlatformConfig.vue", () => ({
  default: {
    name: "PlatformConfig",
    template: '<div class="platform-config-mock">Platform Config</div>',
  },
}));

vi.mock("@/views/Settings/components/DataCollectionAPIConfig.vue", () => ({
  default: {
    name: "DataCollectionAPIConfig",
    template:
      '<div class="data-collection-api-config-mock">Data Collection API Config</div>',
    methods: {
      loadConfigs: vi.fn(),
    },
  },
}));

vi.mock("@/views/Settings/components/SystemConfig.vue", () => ({
  default: {
    name: "SystemConfig",
    template: '<div class="system-config-mock">System Config</div>',
  },
}));

describe("Settings Integration", () => {
  let wrapper;
  let mockService;

  beforeEach(async () => {
    // Reset mocks
    vi.clearAllMocks();

    // Get mock service
    const api = await import("@/api");
    mockService = api.service;

    // Mock overview data API
    mockService.get.mockResolvedValue({
      success: true,
      data: {
        ai_models: { total: 5, enabled: 3 },
        platforms: { total: 8, configured: 6, enabled: 4 },
      },
    });
  });

  it("应该正确渲染Settings容器组件", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    expect(wrapper.find(".settings").exists()).toBe(true);
    expect(wrapper.find(".page-header").exists()).toBe(true);
  });

  it("应该在挂载时加载概览数据", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    expect(mockService.get).toHaveBeenCalledWith("/api/configs/overview");
  });

  it("应该显示正确的统计数据", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    // Wait for async data loading
    await new Promise((resolve) => setTimeout(resolve, 100));
    await nextTick();

    expect(wrapper.vm.overviewData.ai_models.enabled).toBe(3);
    expect(wrapper.vm.overviewData.platforms.enabled).toBe(4);
    expect(wrapper.vm.overviewData.platforms.configured).toBe(6);
  });

  it("应该默认显示AI模型配置", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    expect(wrapper.vm.activeMenu).toBe("ai");
    expect(wrapper.find(".ai-config-section").exists()).toBe(true);
  });

  it("应该正确切换到平台配置菜单", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    await wrapper.vm.handleMenuSelect("platforms");
    await nextTick();

    expect(wrapper.vm.activeMenu).toBe("platforms");
  });

  it("应该正确切换到数据采集API菜单", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    await wrapper.vm.handleMenuSelect("data-collection-api");
    await nextTick();

    expect(wrapper.vm.activeMenu).toBe("data-collection-api");
  });

  it("应该正确切换到系统信息菜单", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    await wrapper.vm.handleMenuSelect("system");
    await nextTick();

    expect(wrapper.vm.activeMenu).toBe("system");
  });

  it("应该显示所有菜单项", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    const menuItems = wrapper.findAll(".menu-item-enhanced");
    expect(menuItems.length).toBe(4); // AI, Platforms, Data Collection API, System
  });

  it("应该在菜单项上显示徽章", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    // Wait for async data loading
    await new Promise((resolve) => setTimeout(resolve, 100));
    await nextTick();

    const badges = wrapper.findAll(".menu-badge-corner");
    expect(badges.length).toBeGreaterThan(0);
  });

  it("应该包含所有子组件", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    expect(wrapper.find(".ai-config-section").exists()).toBe(true);
    expect(wrapper.find(".platform-config-section").exists()).toBe(true);
    expect(wrapper.find(".data-collection-api-section").exists()).toBe(true);
    expect(wrapper.find(".system-config-section").exists()).toBe(true);
  });

  it("应该正确处理菜单选择事件", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    const initialMenu = wrapper.vm.activeMenu;
    expect(initialMenu).toBe("ai");

    await wrapper.vm.handleMenuSelect("platforms");
    expect(wrapper.vm.activeMenu).toBe("platforms");

    await wrapper.vm.handleMenuSelect("system");
    expect(wrapper.vm.activeMenu).toBe("system");
  });

  it("应该使用useSettingsData composable", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    expect(wrapper.vm.overviewData).toBeDefined();
    expect(wrapper.vm.overviewData.ai_models).toBeDefined();
    expect(wrapper.vm.overviewData.platforms).toBeDefined();
  });

  it("应该正确显示页面标题和描述", async () => {
    wrapper = mount(Settings, {
      global: {
        stubs: {
          "el-row": false,
          "el-col": false,
          "el-card": false,
          "el-menu": false,
          "el-menu-item": false,
          "el-icon": false,
        },
      },
    });

    await nextTick();

    expect(wrapper.text()).toContain("系统设置");
    expect(wrapper.text()).toContain("配置AI模型、平台连接和系统参数");
  });
});
