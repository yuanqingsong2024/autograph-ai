/**
 * W1 渲染冒烟回归（Kanban t_b831aa21）
 *
 * 目的：证明恢复的 `/data-collection` 页面**真的能挂载渲染**，而不是
 * 「路由表里有个壳、点进去白屏/报错」。
 *
 * 证伪性：把 DataCollection/index.vue 删掉或让它抛错，本用例转红。
 */
import { describe, it, expect, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { createRouter, createMemoryHistory } from "vue-router";

/* 页面挂载会打接口：全部桩掉，避免真实网络 */
vi.mock("@/api", () => {
  const ok = () => Promise.resolve({ items: [], total: 0, data: { items: [], total: 0 } });
  const api = new Proxy(
    {},
    {
      get: () =>
        new Proxy(
          {},
          { get: () => ok },
        ),
    },
  );
  return { default: api, ...api };
});

vi.mock("@/services/NotificationService", () => ({
  default: { info: vi.fn(), warning: vi.fn(), success: vi.fn(), error: vi.fn() },
}));

import DataCollectionPage from "@/views/DataCollection/index.vue";

describe("W1 · 数据采集完整页面可真实渲染", () => {
  it("挂载后渲染页面标题「智能数据采集」，且不抛运行时错误", async () => {
    setActivePinia(createPinia());

    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: "/", name: "Home", component: { template: "<div/>" } },
        {
          path: "/data-collection",
          name: "DataCollection",
          component: DataCollectionPage,
        },
        {
          path: "/creation-center",
          name: "CreationCenter",
          component: { template: "<div/>" },
        },
      ],
    });
    await router.push("/data-collection");
    await router.isReady();

    const wrapper = mount(DataCollectionPage, {
      global: {
        plugins: [router],
        stubs: {
          // 浮动工具栏用 Teleport/全局样式，测试环境无关，桩掉减少噪音
          FloatingToolbar: true,
        },
      },
    });
    await flushPromises();

    // 页面根节点必须是数据采集页，而不是空白/错误页
    expect(wrapper.find(".data-collection").exists()).toBe(true);
    // 页面标题文案（页面真实内容，不是占位）
    expect(wrapper.text()).toContain("智能数据采集");

    wrapper.unmount();
  });
});
