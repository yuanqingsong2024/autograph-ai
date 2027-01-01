import { mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";
import { describe, expect, it } from "vitest";

describe("测试基础设施", () => {
  it("计算 1 + 1 得到 2", () => {
    expect(1 + 1).toBe(2);
  });

  it("可以挂载并渲染 Vue 组件", () => {
    const TestComponent = defineComponent({
      setup() {
        return () => h("p", "Vue 测试正常");
      },
    });

    const wrapper = mount(TestComponent);

    expect(wrapper.get("p").text()).toBe("Vue 测试正常");
  });
});
