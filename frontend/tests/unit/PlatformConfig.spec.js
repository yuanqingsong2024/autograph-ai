/**
 * PlatformConfig Component Unit Tests
 *
 * Tests for the platform configuration component
 * Validates: Requirements 2.2, 13.1
 */

import { describe, it, expect, beforeEach, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { ElMessage, ElMessageBox } from "element-plus";
import PlatformConfig from "@/views/Settings/components/PlatformConfig.vue";

// Mock API service
vi.mock("@/api", () => ({
  service: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

// Mock Element Plus components
vi.mock("element-plus", async () => {
  const actual = await vi.importActual("element-plus");
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      error: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
    ElMessageBox: {
      confirm: vi.fn(),
    },
  };
});

describe("PlatformConfig", () => {
  let wrapper;
  let mockService;

  beforeEach(async () => {
    // Reset mocks
    vi.clearAllMocks();

    // Get mock service
    const api = await import("@/api");
    mockService = api.service;

    // Mock successful API responses
    mockService.get.mockResolvedValue({
      data: {
        platforms: {
          wechat: {
            enabled: false,
            configured: false,
            status: "未配置",
            config: {},
          },
        },
      },
    });

    mockService.post.mockResolvedValue({
      data: {
        success: true,
        message: "保存成功",
      },
    });
  });

  it("应该正确渲染组件", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    expect(wrapper.find(".platform-config-component").exists()).toBe(true);
    expect(wrapper.find(".enhanced-header").exists()).toBe(true);
    expect(wrapper.find(".header-title").text()).toBe("平台配置");
  });

  it("应该显示平台摘要信息", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": false,
          "el-card": false,
          "el-form": false,
          "el-form-item": false,
          "el-input": false,
          "el-switch": false,
          "el-tag": false,
          "el-icon": false,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Check that summary computed property works
    expect(wrapper.vm.summary).toBeDefined();
    expect(wrapper.vm.summary.total).toBeGreaterThan(0);
    expect(wrapper.vm.summary.enabled).toBeGreaterThanOrEqual(0);
    expect(wrapper.vm.summary.configured).toBeGreaterThanOrEqual(0);
  });

  it("应该在组件挂载时加载平台配置", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    expect(mockService.get).toHaveBeenCalledWith("/configs/platform");
  });

  it("应该正确更新平台配置状态", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Update platform config
    const platformKey = "wechat";
    wrapper.vm.platformConfigs[platformKey].config.appId = "test-app-id";
    wrapper.vm.platformConfigs[platformKey].config.appSecret = "test-secret";

    wrapper.vm.updatePlatformStatus(platformKey);

    expect(wrapper.vm.platformConfigs[platformKey].configured).toBe(true);
  });

  it("应该在保存时验证必需字段", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Set incomplete config
    wrapper.vm.platformConfigs.wechat.config.appId = "test-id";
    // Missing appSecret

    await wrapper.vm.handleSave();

    expect(ElMessage.warning).toHaveBeenCalled();
  });

  it("应该成功保存完整的平台配置", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Set complete config
    wrapper.vm.platformConfigs.wechat.config.appId = "test-app-id";
    wrapper.vm.platformConfigs.wechat.config.appSecret = "test-secret";

    await wrapper.vm.handleSave();

    expect(mockService.post).toHaveBeenCalledWith(
      "/configs/platform",
      expect.any(Object),
    );
    expect(ElMessage.success).toHaveBeenCalled();
  });

  it("应该正确测试平台连接", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Set complete config
    wrapper.vm.platformConfigs.wechat.config.appId = "test-app-id";
    wrapper.vm.platformConfigs.wechat.config.appSecret = "test-secret";
    wrapper.vm.platformConfigs.wechat.configured = true;

    mockService.post.mockResolvedValueOnce({
      data: {
        success: true,
        message: "连接成功",
      },
    });

    await wrapper.vm.testConnection("wechat");

    expect(mockService.post).toHaveBeenCalledWith(
      "/configs/platform/wechat/test",
      expect.objectContaining({
        enabled: true,
        appId: "test-app-id",
        appSecret: "test-secret",
      }),
    );
    expect(ElMessage.success).toHaveBeenCalled();
  });

  it("应该在测试连接失败时显示错误", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Set complete config
    wrapper.vm.platformConfigs.wechat.config.appId = "test-app-id";
    wrapper.vm.platformConfigs.wechat.config.appSecret = "test-secret";
    wrapper.vm.platformConfigs.wechat.configured = true;

    mockService.post.mockRejectedValueOnce(new Error("连接失败"));

    await wrapper.vm.testConnection("wechat");

    expect(ElMessage.error).toHaveBeenCalled();
  });

  it("应该正确切换平台展开状态", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    expect(wrapper.vm.expandedPlatforms.wechat).toBeFalsy();

    wrapper.vm.togglePlatformExpand("wechat");
    expect(wrapper.vm.expandedPlatforms.wechat).toBe(true);

    wrapper.vm.togglePlatformExpand("wechat");
    expect(wrapper.vm.expandedPlatforms.wechat).toBe(false);
  });

  it("应该正确识别密码字段", () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    expect(wrapper.vm.isPasswordField("appSecret")).toBe(true);
    expect(wrapper.vm.isPasswordField("password")).toBe(true);
    expect(wrapper.vm.isPasswordField("token")).toBe(true);
    expect(wrapper.vm.isPasswordField("appId")).toBe(false);
    expect(wrapper.vm.isPasswordField("username")).toBe(false);
  });

  it("应该正确获取状态标签类型", () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    expect(wrapper.vm.getStatusTagType("已启用")).toBe("success");
    expect(wrapper.vm.getStatusTagType("已禁用")).toBe("warning");
    expect(wrapper.vm.getStatusTagType("未配置")).toBe("info");
    expect(wrapper.vm.getStatusTagType("配置错误")).toBe("danger");
  });

  it("应该在启用平台前要求测试连接", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Set complete config
    wrapper.vm.platformConfigs.wechat.config.appId = "test-app-id";
    wrapper.vm.platformConfigs.wechat.config.appSecret = "test-secret";
    wrapper.vm.platformConfigs.wechat.configured = true;

    // Mock user confirming test
    ElMessageBox.confirm.mockResolvedValueOnce(true);
    mockService.post.mockResolvedValueOnce({
      data: {
        success: true,
        message: "测试成功",
      },
    });

    await wrapper.vm.handleEnabledChange("wechat", true);

    expect(ElMessageBox.confirm).toHaveBeenCalled();
    expect(mockService.post).toHaveBeenCalledWith(
      "/configs/platform/wechat/test",
      expect.any(Object),
    );
  });

  it("应该在配置不完整时阻止启用", async () => {
    wrapper = mount(PlatformConfig, {
      global: {
        stubs: {
          "el-button": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-switch": true,
          "el-tag": true,
          "el-icon": true,
        },
      },
    });

    await wrapper.vm.$nextTick();

    // Set incomplete config
    wrapper.vm.platformConfigs.wechat.config.appId = "test-id";
    // Missing appSecret

    await wrapper.vm.handleEnabledChange("wechat", true);

    expect(ElMessage.warning).toHaveBeenCalled();
    expect(wrapper.vm.platformConfigs.wechat.enabled).toBe(false);
  });
});
