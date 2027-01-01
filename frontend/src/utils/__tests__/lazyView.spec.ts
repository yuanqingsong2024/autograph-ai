/**
 * 懒加载封装 + 降级 UI 测试（FRONTEND-CHUNK-RETRY-01）
 *
 * 覆盖五条路径：
 *   1. 加载成功 ⇒ loader 解析出真实组件（用户无感）；
 *   2. 前 2 次抛 chunk 失败、第 3 次成功 ⇒ 仍解析出真实组件；
 *   3. 全部失败 ⇒ 不抛错，降级组件含「重新加载」按钮，文案不与 index.html 兜底块撞车；
 *   4. 点「重新加载」⇒ 重新触发同一个 loader，成功后就地换成真实组件（不整页刷新）；
 *   5. 路由形态不变 ⇒ `defineLazyView(...)` 是可调用的异步 loader（vue-router 兼容）。
 *
 * 退避用注入的 sleep 短路，测试不真等 3.2 秒。
 */
import { mount, flushPromises } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { defineComponent, h } from "vue";
import { defineLazyView } from "@/utils/lazy-view";

const CHUNK_URL = "https://geoautograph.top/js/Dashboard-Qc1yQY_U.js";

function chunkError(): TypeError {
  return new TypeError(
    `Failed to fetch dynamically imported module: ${CHUNK_URL}`,
  );
}

/** 被测的真实页面组件（成功时应该渲染出来的东西） */
const RealPage = defineComponent({
  name: "RealPage",
  props: { autoRefresh: { type: Boolean, default: false } },
  emits: ["ping"],
  setup(props, { emit }) {
    return () =>
      h(
        "button",
        {
          "data-testid": "real-page",
          onClick: () => emit("ping", props.autoRefresh),
        },
        String(props.autoRefresh),
      );
  },
});

/** 测试用：不真等待的退避实现 */
const noSleep = async (): Promise<void> => undefined;

describe("defineLazyView：成功路径", () => {
  it("首次加载成功 ⇒ 解析出真实组件", async () => {
    const loader = vi.fn().mockResolvedValue({ default: RealPage });
    const Page = defineLazyView(loader, { sleep: noSleep, importer: vi.fn() });

    const mod = await Page();
    expect(mod.default).toBeTruthy();

    const wrapper = mount(mod.default);
    expect(wrapper.find('[data-testid="real-page"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="lazy-load-fallback"]').exists()).toBe(
      false,
    );
    expect(loader).toHaveBeenCalledTimes(1);
  });

  it("前 2 次抛 chunk 失败、第 3 次成功 ⇒ 仍解析出真实组件（用户无感）", async () => {
    const attempts: string[] = [];
    const loader = vi.fn(async () => {
      attempts.push("loader");
      throw chunkError();
    });
    const importer = vi.fn(async (url: string) => {
      attempts.push(url);
      if (attempts.length < 3) throw chunkError();
      return { default: RealPage };
    });

    const Page = defineLazyView(loader, { sleep: noSleep, importer });
    const mod = await Page();

    expect(attempts.length).toBeGreaterThanOrEqual(3);
    const wrapper = mount(mod.default);
    expect(wrapper.find('[data-testid="real-page"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="lazy-load-fallback"]').exists()).toBe(
      false,
    );
  });

  it("父组件传入的 props / 事件透传给页面组件（不吞掉 Dashboard 现有用法）", async () => {
    const loader = vi.fn().mockResolvedValue({ default: RealPage });
    const Page = defineLazyView(loader, { sleep: noSleep, importer: vi.fn() });
    const mod = await Page();
    const onPing = vi.fn();

    const wrapper = mount(mod.default, {
      attrs: { autoRefresh: true, onPing },
    });
    const probe = wrapper.find('[data-testid="real-page"]');
    expect(probe.exists()).toBe(true);
    expect(probe.text()).toBe("true");
    await probe.trigger("click");
    expect(onPing).toHaveBeenCalledWith(true);
  });
});

describe("defineLazyView：全部失败后的降级 UI", () => {
  it("重试全部失败 ⇒ 不抛错，降级组件含「重新加载」按钮", async () => {
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn(async (_url: string) => {
      throw chunkError();
    });
    const Page = defineLazyView(loader, { sleep: noSleep, importer });

    // 鉴别点：不再向上抛（旧实现抛给 window → index.html 兜底块接管整页）
    const mod = await Page();
    const wrapper = mount(mod.default);
    await flushPromises();

    const fallback = wrapper.find('[data-testid="lazy-load-fallback"]');
    expect(fallback.exists()).toBe(true);

    const retryButton = wrapper.find(
      '[data-testid="lazy-load-fallback-retry"]',
    );
    expect(retryButton.exists()).toBe(true);
    expect(retryButton.text()).toContain("重新加载");

    // 明确告知「网络加载失败」并显示已自动重试的次数
    expect(fallback.text()).toContain("网络加载失败");
    expect(fallback.text()).toContain("已自动重试");

    // ⛔ 不得复用 index.html SPA 兜底块的文案（避免与用户看到过的错误页混淆）
    expect(fallback.text()).not.toContain("应用加载失败");
    // 且不是那个兜底块的 DOM 结构
    expect(wrapper.find("#error-page").exists()).toBe(false);
    expect(wrapper.find(".error-title").exists()).toBe(false);
  });

  it("非 chunk 类异常原样抛出（不掩盖真实缺陷）", async () => {
    const loader = vi.fn(async () => {
      throw new Error("组件初始化失败");
    });
    const Page = defineLazyView(loader, { sleep: noSleep, importer: vi.fn() });

    await expect(Page()).rejects.toThrow("组件初始化失败");
  });

  it("点「重新加载」⇒ 重新触发同一个 loader，成功后原地换成真实组件", async () => {
    let manualCalls = 0;
    const loader = vi.fn(async () => {
      // 首次加载失败（自动重试全挂在 importer 上）；手动点「重新加载」这一次成功
      if (manualCalls === 0) {
        manualCalls += 1;
        throw chunkError();
      }
      return { default: RealPage };
    });
    const importer = vi.fn(async (_url: string) => {
      throw chunkError();
    });
    const Page = defineLazyView(loader, { sleep: noSleep, importer });

    const mod = await Page();
    const wrapper = mount(mod.default);
    await flushPromises();
    expect(wrapper.find('[data-testid="lazy-load-fallback"]').exists()).toBe(
      true,
    );
    const vmBefore = wrapper.vm;

    await wrapper
      .find('[data-testid="lazy-load-fallback-retry"]')
      .trigger("click");
    await flushPromises();

    // 确实重新触发了一次加载（loader 被再次调用）
    expect(loader.mock.calls.length).toBeGreaterThan(1);
    // 成功后降级 UI 消失，真实组件就位
    expect(wrapper.find('[data-testid="lazy-load-fallback"]').exists()).toBe(
      false,
    );
    expect(wrapper.find('[data-testid="real-page"]').exists()).toBe(true);
    // 同一个组件实例（没有整页刷新导致整棵树重建、SPA 状态丢失）
    expect(wrapper.vm).toBe(vmBefore);
  });

  it("再点「重新加载」仍失败 ⇒ 降级 UI 保持，按钮进入加载态不白屏", async () => {
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn(async (_url: string) => {
      throw chunkError();
    });
    // 前 3 次（首轮自动重试）sleep 直接放行；之后的 sleep 卡住，才能观察到手动重试的加载态
    let releaseGate: () => void = () => undefined;
    let gateCount = 0;
    const gatedSleep = (_ms: number): Promise<void> => {
      gateCount += 1;
      if (gateCount <= 3) return Promise.resolve();
      return new Promise((resolve) => {
        releaseGate = resolve;
      });
    };

    const Page = defineLazyView(loader, {
      sleep: gatedSleep,
      importer,
    });

    const mod = await Page();
    const wrapper = mount(mod.default);
    await flushPromises();
    expect(wrapper.find('[data-testid="lazy-load-fallback"]').exists()).toBe(
      true,
    );

    await wrapper
      .find('[data-testid="lazy-load-fallback-retry"]')
      .trigger("click");
    // 手动重试进行中：降级 UI 仍在，按钮处于加载态（避免用户连点重复触发）
    expect(wrapper.find('[data-testid="lazy-load-fallback"]').exists()).toBe(
      true,
    );
    expect(
      wrapper.find('[data-testid="lazy-load-fallback-retrying"]').exists(),
    ).toBe(true);
    expect(
      (
        wrapper.find('[data-testid="lazy-load-fallback-retry"]')
          .element as HTMLButtonElement
      ).disabled,
    ).toBe(true);

    releaseGate();
    await flushPromises();

    // 重试仍失败：降级 UI 保持，不白屏、不抛错
    expect(wrapper.find('[data-testid="lazy-load-fallback"]').exists()).toBe(
      true,
    );
    expect(wrapper.find('[data-testid="real-page"]').exists()).toBe(false);
  });

  it("inline 变体用于页面内区块（Dashboard 的懒加载组件）", async () => {
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const Page = defineLazyView(loader, {
      sleep: noSleep,
      importer: vi.fn(async (_url: string) => {
        throw chunkError();
      }),
      variant: "inline",
    });

    const mod = await Page();
    const wrapper = mount(mod.default);
    await flushPromises();

    const fallback = wrapper.find('[data-testid="lazy-load-fallback"]');
    expect(fallback.exists()).toBe(true);
    expect(fallback.classes()).toContain("lazy-load-fallback--inline");
  });
});

describe("defineLazyView：路由形态兼容", () => {
  it("返回值是可调用的异步 loader，解析出 { default: 组件 }（vue-router 按此读取）", async () => {
    const loader = vi.fn().mockResolvedValue({ default: RealPage });
    const Page = defineLazyView(loader, { sleep: noSleep, importer: vi.fn() });

    expect(typeof Page).toBe("function");
    const mod = (await Page()) as { default?: unknown };
    expect(mod.default).toBeTruthy();
  });
});
