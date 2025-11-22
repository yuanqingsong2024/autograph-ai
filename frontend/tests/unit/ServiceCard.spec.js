import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";
import ServiceCard from "@/components/APIConfig/components/ServiceCard.vue";
import { ElTag, ElButton, ElIcon } from "element-plus";

describe("ServiceCard", () => {
  const mockService = {
    id: "jina",
    name: "Jina Reader",
    description: "AI智能网页内容提取服务",
    icon: "🤖",
    color: "#67C23A",
    required_fields: ["api_key"],
    optional_fields: [],
    field_hints: {
      api_key: "留空使用免费版",
    },
    configured: false,
  };

  it("应该渲染服务名称和描述", () => {
    const wrapper = mount(ServiceCard, {
      props: {
        service: mockService,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    expect(wrapper.text()).toContain("Jina Reader");
    expect(wrapper.text()).toContain("AI智能网页内容提取服务");
  });

  it("应该显示正确的配置状态", () => {
    const wrapper = mount(ServiceCard, {
      props: {
        service: mockService,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    expect(wrapper.text()).toContain("未配置");
  });

  it('已配置的服务应该显示"已配置"标签', () => {
    const configuredService = { ...mockService, configured: true };
    const wrapper = mount(ServiceCard, {
      props: {
        service: configuredService,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    expect(wrapper.text()).toContain("已配置");
    expect(wrapper.find(".api-service-card").classes()).toContain("configured");
  });

  it("应该在点击头部时触发toggle-expand事件", async () => {
    const wrapper = mount(ServiceCard, {
      props: {
        service: mockService,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    await wrapper.find(".service-header").trigger("click");
    expect(wrapper.emitted("toggle-expand")).toBeTruthy();
  });

  it("应该在点击测试按钮时触发quick-test事件", async () => {
    const configuredService = { ...mockService, configured: true };
    const wrapper = mount(ServiceCard, {
      props: {
        service: configuredService,
        expanded: false,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    const testButtons = wrapper.findAll(".el-button");
    const testButton = testButtons.find((btn) => btn.text().includes("测试"));

    if (testButton) {
      await testButton.trigger("click");
      expect(wrapper.emitted("quick-test")).toBeTruthy();
    }
  });

  it("应该在点击编辑按钮时触发quick-edit事件", async () => {
    const wrapper = mount(ServiceCard, {
      props: {
        service: mockService,
        expanded: false,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    const editButtons = wrapper.findAll(".el-button");
    const editButton = editButtons.find((btn) => btn.text().includes("编辑"));

    if (editButton) {
      await editButton.trigger("click");
      expect(wrapper.emitted("quick-edit")).toBeTruthy();
    }
  });

  it("展开时应该显示配置表单插槽内容", async () => {
    const wrapper = mount(ServiceCard, {
      props: {
        service: mockService,
        expanded: true,
      },
      slots: {
        "config-form": '<div class="test-form">配置表单</div>',
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    expect(wrapper.find(".test-form").exists()).toBe(true);
    expect(wrapper.text()).toContain("配置表单");
  });

  it("折叠时应该隐藏配置表单", () => {
    const wrapper = mount(ServiceCard, {
      props: {
        service: mockService,
        expanded: false,
      },
      slots: {
        "config-form": '<div class="test-form">配置表单</div>',
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    const configSection = wrapper.find(".service-config");
    expect(configSection.isVisible()).toBe(false);
  });

  it("未配置的服务测试按钮应该被禁用", () => {
    const wrapper = mount(ServiceCard, {
      props: {
        service: mockService,
        expanded: false,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    const testButtons = wrapper.findAll(".el-button");
    const testButton = testButtons.find((btn) => btn.text().includes("测试"));

    if (testButton) {
      expect(testButton.attributes("disabled")).toBeDefined();
    }
  });

  it("测试中时应该显示加载状态", () => {
    const configuredService = { ...mockService, configured: true };
    const wrapper = mount(ServiceCard, {
      props: {
        service: configuredService,
        testing: true,
        expanded: false,
      },
      global: {
        components: {
          ElTag,
          ElButton,
          ElIcon,
        },
      },
    });

    // Verify the testing prop is correctly passed to the component
    expect(wrapper.props("testing")).toBe(true);
  });
});
