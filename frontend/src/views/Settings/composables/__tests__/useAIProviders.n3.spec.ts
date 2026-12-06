/**
 * N3 · 设置页「加载供应商失败：请先登录」误报闪现 —— 回归测试
 *
 * 验收映射：
 * - 401（认证未就绪，请求没带 token）⇒ 不弹「加载供应商失败」toast，也不误标会话过期
 * - 401（token 失效，请求带了 token）⇒ 不重复弹 toast（走登录页常驻横幅），但标记会话过期
 * - 500（真故障）⇒ 仍弹 toast（变异防线：无条件删 ElMessage.error ⇒ 本用例转红）
 * - 组件卸载后请求返回 ⇒ 不弹 toast（竞态误报）
 *
 * 变异验证：把 catch 改成无条件静默 ⇒ 500 用例转红；
 * 把 status===401 分支删掉 ⇒ 401 认证未就绪用例转红（会弹 toast）。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { shallowMount, flushPromises } from "@vue/test-utils";
import { defineComponent, h, nextTick } from "vue";

vi.mock("element-plus", () => ({
  ElMessage: {
    error: vi.fn(),
    success: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  },
}));

import { ElMessage } from "element-plus";
import { useAIProviders } from "@/views/Settings/composables/useAIProviders";
import { peekSessionExpired } from "@/utils/auth-expiry";

const errorMock = ElMessage.error as unknown as ReturnType<typeof vi.fn>;

// 构造宿主组件：composable 本身**不会**在 setup 里自动加载，
// 必须显式调用 fetchProviders() 才会发出请求 —— 否则下面所有断言都空过。
const Host = defineComponent({
  setup() {
    const api = useAIProviders();
    void api.fetchProviders();
    return () => h("div");
  },
});

const mountHost = () => shallowMount(Host, { global: { stubs: {} } });

const jsonResponse = (status: number, body: Record<string, unknown>) =>
  ({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  }) as unknown as Response;

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
});

describe("N3 · useAIProviders 加载供应商失败误报闪现", () => {
  it("401 认证未就绪（请求没带 token）⇒ 不弹 toast，不误标会话过期", async () => {
    global.fetch = vi.fn().mockResolvedValue(jsonResponse(401, { message: "请先登录" }));

    const wrapper = mountHost();
    await flushPromises();

    expect(errorMock).not.toHaveBeenCalled();
    // 关键：无 token 的 401 不算「会话过期」，不该触发重新登录横幅
    expect(peekSessionExpired()).toBeNull();
    wrapper.unmount();
  });

  it("401 token 失效（请求带了 token）⇒ 不重复弹 toast，但标记会话过期横幅", async () => {
    localStorage.setItem("token", "expired-token");
    global.fetch = vi.fn().mockResolvedValue(jsonResponse(401, { message: "请先登录" }));

    const wrapper = mountHost();
    await flushPromises();

    expect(errorMock).not.toHaveBeenCalled();
    // 带 token 的 401 ⇒ token 确实失效，必须给出重新登录提示（横幅），而非完全静默
    expect(peekSessionExpired()).not.toBeNull();
    wrapper.unmount();
  });

  it("500 真故障 ⇒ 仍弹「加载供应商失败」toast（不静默吞掉）", async () => {
    localStorage.setItem("token", "valid-token");
    global.fetch = vi
      .fn()
      .mockResolvedValue(jsonResponse(500, { message: "服务器内部错误" }));

    const wrapper = mountHost();
    await flushPromises();

    expect(errorMock).toHaveBeenCalledWith("加载供应商失败: 服务器内部错误");
    wrapper.unmount();
  });

  it("组件卸载后请求返回 ⇒ 不弹 toast（竞态误报）", async () => {
    let rejectFetch!: (e: unknown) => void;
    global.fetch = vi.fn().mockReturnValue(
      new Promise((_resolve, reject) => {
        rejectFetch = reject;
      }),
    );

    const wrapper = mountHost();
    // 等一拍，确保 fetchProviders 真的在飞行中（否则下面卸载守卫空过）
    await nextTick();
    wrapper.unmount();
    rejectFetch(new Error("网络错误"));
    await flushPromises();

    expect(errorMock).not.toHaveBeenCalled();
  });
});
