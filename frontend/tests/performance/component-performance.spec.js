/**
 * 组件性能测试套件
 *
 * 测试组件渲染性能、响应式更新性能和大列表滚动性能
 */

import { describe, it, expect, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import { nextTick, ref } from "vue";

// 性能测试辅助函数
const measurePerformance = async (fn) => {
  const startTime = performance.now();
  await fn();
  const endTime = performance.now();
  return endTime - startTime;
};

describe("组件渲染性能测试", () => {
  it("Dashboard组件应在合理时间内完成初始渲染", async () => {
    const Dashboard = (await import("@/views/Dashboard/index.vue")).default;

    const renderTime = await measurePerformance(async () => {
      const wrapper = mount(Dashboard, {
        global: {
          stubs: {
            "el-icon": true,
            "el-skeleton": true,
            Suspense: false,
          },
        },
      });
      await nextTick();
      wrapper.unmount();
    });

    // 初始渲染应在200ms内完成
    expect(renderTime).toBeLessThan(200);
    console.log(`Dashboard渲染时间: ${renderTime.toFixed(2)}ms`);
  });

  it("Settings组件应在合理时间内完成初始渲染", async () => {
    const Settings = (await import("@/views/Settings/index.vue")).default;

    const renderTime = await measurePerformance(async () => {
      const wrapper = mount(Settings, {
        global: {
          stubs: {
            "el-icon": true,
            "el-card": true,
            "el-menu": true,
            "el-menu-item": true,
            Suspense: false,
          },
        },
      });
      await nextTick();
      wrapper.unmount();
    });

    // 初始渲染应在200ms内完成
    expect(renderTime).toBeLessThan(200);
    console.log(`Settings渲染时间: ${renderTime.toFixed(2)}ms`);
  });

  it("DataCollection组件应在合理时间内完成初始渲染", async () => {
    const DataCollection = (await import("@/views/DataCollection/index.vue"))
      .default;

    const renderTime = await measurePerformance(async () => {
      const wrapper = mount(DataCollection, {
        global: {
          stubs: {
            "el-icon": true,
            "el-table": true,
            "el-dialog": true,
          },
        },
      });
      await nextTick();
      wrapper.unmount();
    });

    // 初始渲染应在200ms内完成
    expect(renderTime).toBeLessThan(200);
    console.log(`DataCollection渲染时间: ${renderTime.toFixed(2)}ms`);
  });
});

describe("响应式更新性能测试", () => {
  it("ref更新应比reactive更快", async () => {
    const iterations = 1000;

    // 测试ref性能
    const refTime = await measurePerformance(async () => {
      const count = ref(0);
      for (let i = 0; i < iterations; i++) {
        count.value++;
      }
      await nextTick();
    });

    // 测试reactive性能
    const { reactive } = await import("vue");
    const reactiveTime = await measurePerformance(async () => {
      const state = reactive({ count: 0 });
      for (let i = 0; i < iterations; i++) {
        state.count++;
      }
      await nextTick();
    });

    console.log(`ref更新时间: ${refTime.toFixed(2)}ms`);
    console.log(`reactive更新时间: ${reactiveTime.toFixed(2)}ms`);

    // ref应该更快或相当
    expect(refTime).toBeLessThanOrEqual(reactiveTime * 1.2);
  });

  it("computed应该缓存计算结果", async () => {
    const { computed } = await import("vue");
    const count = ref(0);
    let computeCount = 0;

    const double = computed(() => {
      computeCount++;
      return count.value * 2;
    });

    // 多次访问computed
    for (let i = 0; i < 100; i++) {
      const _ = double.value;
    }

    // computed应该只计算一次
    expect(computeCount).toBe(1);

    // 更新依赖
    count.value = 1;
    await nextTick();

    // 再次访问
    for (let i = 0; i < 100; i++) {
      const _ = double.value;
    }

    // 应该只重新计算一次
    expect(computeCount).toBe(2);
  });
});

describe("大列表性能测试", () => {
  it("虚拟滚动应显著提升大列表性能", async () => {
    const { useVirtualScroll } = await import("@/composables/useVirtualScroll");

    // 创建大列表
    const items = ref(
      Array.from({ length: 10000 }, (_, i) => ({
        id: i,
        title: `Item ${i}`,
        content: `Content for item ${i}`,
      })),
    );

    // 测试虚拟滚动性能
    const virtualTime = await measurePerformance(async () => {
      const { virtualList } = useVirtualScroll(items, {
        itemHeight: 50,
        overscan: 5,
      });
      await nextTick();

      // 虚拟列表应该只渲染可见项
      expect(virtualList.value.length).toBeLessThan(100);
    });

    console.log(`虚拟滚动初始化时间: ${virtualTime.toFixed(2)}ms`);

    // 虚拟滚动应该很快
    expect(virtualTime).toBeLessThan(50);
  });

  it("虚拟滚动应该减少内存占用", async () => {
    const { useVirtualScroll } = await import("@/composables/useVirtualScroll");

    const items = ref(
      Array.from({ length: 10000 }, (_, i) => ({
        id: i,
        data: "x".repeat(1000), // 每项1KB
      })),
    );

    const { virtualList, stats } = useVirtualScroll(items, {
      itemHeight: 50,
      overscan: 5,
    });

    await nextTick();

    // 验证只渲染了一小部分
    expect(stats.value.visible).toBeLessThan(100);
    expect(stats.value.ratio).toBeLessThan(1);

    console.log(`虚拟滚动统计:`, {
      total: stats.value.total,
      visible: stats.value.visible,
      ratio: `${stats.value.ratio}%`,
    });
  });
});

describe("懒加载性能测试", () => {
  it("defineAsyncComponent应该延迟加载组件", async () => {
    const { defineAsyncComponent } = await import("vue");

    let componentLoaded = false;

    const AsyncComponent = defineAsyncComponent(() => {
      componentLoaded = true;
      return import("@/components/CostMonitor.vue");
    });

    // 定义时不应该加载
    expect(componentLoaded).toBe(false);

    // 挂载时才加载
    const wrapper = mount(AsyncComponent, {
      global: {
        stubs: {
          "el-card": true,
          "el-icon": true,
        },
      },
    });

    await nextTick();
    await new Promise((resolve) => setTimeout(resolve, 100));

    // 现在应该已加载
    expect(componentLoaded).toBe(true);

    wrapper.unmount();
  });
});

describe("v-for key优化测试", () => {
  it("使用唯一key应该优化列表更新", async () => {
    const items = ref([
      { id: 1, name: "A" },
      { id: 2, name: "B" },
      { id: 3, name: "C" },
    ]);

    const TestComponent = {
      template: `
        <div>
          <div v-for="item in items" :key="item.id">
            {{ item.name }}
          </div>
        </div>
      `,
      setup() {
        return { items };
      },
    };

    const wrapper = mount(TestComponent);

    // 删除第一项
    const updateTime = await measurePerformance(async () => {
      items.value = items.value.slice(1);
      await nextTick();
    });

    console.log(`列表更新时间: ${updateTime.toFixed(2)}ms`);

    // 更新应该很快
    expect(updateTime).toBeLessThan(10);

    // 验证DOM正确更新
    expect(wrapper.text()).toContain("B");
    expect(wrapper.text()).toContain("C");
    expect(wrapper.text()).not.toContain("A");

    wrapper.unmount();
  });
});

describe("性能基准测试", () => {
  it("应该记录各组件的性能基准", async () => {
    const benchmarks = {};

    // Dashboard
    const Dashboard = (await import("@/views/Dashboard/index.vue")).default;
    benchmarks.Dashboard = await measurePerformance(async () => {
      const wrapper = mount(Dashboard, {
        global: { stubs: { "el-icon": true, "el-skeleton": true } },
      });
      await nextTick();
      wrapper.unmount();
    });

    // Settings
    const Settings = (await import("@/views/Settings/index.vue")).default;
    benchmarks.Settings = await measurePerformance(async () => {
      const wrapper = mount(Settings, {
        global: { stubs: { "el-icon": true, "el-card": true } },
      });
      await nextTick();
      wrapper.unmount();
    });

    // DataCollection
    const DataCollection = (await import("@/views/DataCollection/index.vue"))
      .default;
    benchmarks.DataCollection = await measurePerformance(async () => {
      const wrapper = mount(DataCollection, {
        global: { stubs: { "el-icon": true, "el-table": true } },
      });
      await nextTick();
      wrapper.unmount();
    });

    console.log("\n性能基准测试结果:");
    console.log("=".repeat(50));
    Object.entries(benchmarks).forEach(([name, time]) => {
      console.log(`${name.padEnd(20)} ${time.toFixed(2)}ms`);
    });
    console.log("=".repeat(50));

    // 所有组件应该在200ms内渲染
    Object.values(benchmarks).forEach((time) => {
      expect(time).toBeLessThan(200);
    });
  });
});
