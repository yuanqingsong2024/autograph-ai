import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";
import AIModelConfig from "@/views/Settings/components/AIModelConfig.vue";
import AIModelManager from "@/components/AIModelManager.vue";

describe("AIModelConfig", () => {
  it("应该渲染组件", () => {
    const wrapper = mount(AIModelConfig, {
      global: {
        stubs: {
          AIModelManager: true,
        },
      },
    });

    expect(wrapper.exists()).toBe(true);
    expect(wrapper.find(".ai-model-config").exists()).toBe(true);
  });

  it("应该包含AIModelManager组件", () => {
    const wrapper = mount(AIModelConfig, {
      global: {
        stubs: {
          AIModelManager: true,
        },
      },
    });

    expect(wrapper.findComponent({ name: "AIModelManager" }).exists()).toBe(
      true,
    );
  });
});
