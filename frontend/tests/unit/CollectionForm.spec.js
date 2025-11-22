import { describe, it, expect, beforeEach, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { ElMessage } from "element-plus";
import CollectionForm from "@/views/DataCollection/components/CollectionForm.vue";

// Mock Element Plus message
vi.mock("element-plus", async () => {
  const actual = await vi.importActual("element-plus");
  return {
    ...actual,
    ElMessage: {
      warning: vi.fn(),
      success: vi.fn(),
      error: vi.fn(),
    },
  };
});

describe("CollectionForm", () => {
  let wrapper;
  const mockFormData = {
    platforms: ["weibo"],
    count: 20,
    keywords: "",
    customUrl: "",
    mode: "trending",
    formats: ["title", "content", "author"],
    strategy: "auto",
    useAIOptimization: false,
  };

  const mockPlatforms = [
    { label: "微博", value: "weibo", icon: "weibo" },
    { label: "知乎", value: "zhihu", icon: "zhihu" },
  ];

  beforeEach(() => {
    wrapper = mount(CollectionForm, {
      props: {
        modelValue: { ...mockFormData },
        collecting: false,
        availablePlatforms: mockPlatforms,
      },
    });
  });

  describe("组件渲染", () => {
    it("应该正确渲染表单", () => {
      expect(wrapper.find(".collection-config").exists()).toBe(true);
      expect(wrapper.find(".card-header-enhanced").exists()).toBe(true);
    });

    it("应该显示开始采集按钮", () => {
      const buttons = wrapper.findAll("button");
      const startButton = buttons.find((btn) =>
        btn.text().includes("开始采集"),
      );
      expect(startButton).toBeDefined();
      expect(startButton.text()).toContain("开始采集");
    });

    it("采集中时应该显示停止按钮", async () => {
      await wrapper.setProps({ collecting: true });
      const stopButton = wrapper
        .findAll("button")
        .find((btn) => btn.text().includes("停止采集"));
      expect(stopButton).toBeDefined();
    });
  });

  describe("表单验证", () => {
    it("应该验证平台选择为必填项", async () => {
      await wrapper.setProps({
        modelValue: { ...mockFormData, platforms: [] },
      });

      const isValid = await wrapper.vm.validate();
      expect(isValid).toBe(false);
    });

    it("应该验证采集数量范围", () => {
      // Test that count validation rules exist
      expect(wrapper.vm.rules.count).toBeDefined();
      expect(wrapper.vm.rules.count.length).toBeGreaterThan(0);

      // Verify the validation rule includes min/max constraints
      const numberRule = wrapper.vm.rules.count.find(
        (rule) => rule.type === "number",
      );
      expect(numberRule).toBeDefined();
      expect(numberRule.min).toBe(1);
      expect(numberRule.max).toBe(100);
    });

    it("应该接受有效的表单数据", async () => {
      const isValid = await wrapper.vm.validate();
      expect(isValid).toBe(true);
    });
  });

  describe("URL验证", () => {
    it("应该验证有效的URL", async () => {
      await wrapper.setProps({
        modelValue: {
          ...mockFormData,
          customUrl: "https://example.com",
        },
      });

      const urlInput = wrapper.find('textarea[aria-label="自定义采集URL"]');
      await urlInput.trigger("blur");

      expect(wrapper.vm.urlValidationStatus).toBe("success");
    });

    it("应该拒绝无效的URL", async () => {
      await wrapper.setProps({
        modelValue: {
          ...mockFormData,
          customUrl: "invalid-url",
        },
      });

      const urlInput = wrapper.find('textarea[aria-label="自定义采集URL"]');
      await urlInput.trigger("blur");

      expect(wrapper.vm.urlValidationStatus).toBe("error");
    });

    it("应该支持多个URL验证", async () => {
      await wrapper.setProps({
        modelValue: {
          ...mockFormData,
          customUrl: "https://example1.com\nhttps://example2.com",
        },
      });

      const urlInput = wrapper.find('textarea[aria-label="自定义采集URL"]');
      await urlInput.trigger("blur");

      expect(wrapper.vm.urlValidationStatus).toBe("success");
      expect(wrapper.vm.urlValidationMessage).toContain("2");
    });
  });

  describe("事件触发", () => {
    it("应该触发start-collection事件", async () => {
      // Call the method directly since form validation might prevent event emission
      await wrapper.vm.handleStartCollection();

      // Wait for next tick to ensure event is emitted
      await wrapper.vm.$nextTick();

      expect(wrapper.emitted("start-collection")).toBeTruthy();
    });

    it("应该触发stop-collection事件", async () => {
      await wrapper.setProps({ collecting: true });

      const stopButton = wrapper
        .findAll("button")
        .find((btn) => btn.text().includes("停止采集"));
      await stopButton.trigger("click");

      expect(wrapper.emitted("stop-collection")).toBeTruthy();
    });

    it("应该触发collect-from-url事件", async () => {
      await wrapper.setProps({
        modelValue: {
          ...mockFormData,
          customUrl: "https://example.com",
        },
      });

      // 先验证URL
      const urlInput = wrapper.find('textarea[aria-label="自定义采集URL"]');
      await urlInput.trigger("blur");

      // 点击采集URL按钮
      const collectUrlButton = wrapper
        .findAll("button")
        .find((btn) => btn.text().includes("采集URL"));
      await collectUrlButton.trigger("click");

      expect(wrapper.emitted("collect-from-url")).toBeTruthy();
      expect(wrapper.emitted("collect-from-url")[0][0]).toEqual([
        "https://example.com",
      ]);
    });
  });

  describe("策略提示", () => {
    it("应该显示正确的策略提示", () => {
      const hint = wrapper.vm.getStrategyHint("auto");
      expect(hint).toContain("自动选择");
    });

    it("应该为所有策略提供提示", () => {
      const strategies = ["auto", "api_only", "ai_only", "hybrid"];
      strategies.forEach((strategy) => {
        const hint = wrapper.vm.getStrategyHint(strategy);
        expect(hint).toBeTruthy();
        expect(hint.length).toBeGreaterThan(0);
      });
    });
  });

  describe("URL清空功能", () => {
    it("应该清空URL输入", async () => {
      // Set customUrl
      await wrapper.setProps({
        modelValue: {
          ...mockFormData,
          customUrl: "https://example.com",
        },
      });

      await wrapper.vm.$nextTick();

      // Call clearUrl method directly
      wrapper.vm.clearUrl();

      // Verify the URL validation status is cleared
      expect(wrapper.vm.urlValidationStatus).toBe("");
      expect(wrapper.vm.urlValidationMessage).toBe("");
    });
  });
});
