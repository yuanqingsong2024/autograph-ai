/**
 * GSC-CONFIG-02 · GSC 面板区分「凭据未配 / 状态未知 / 已授权」三态
 *
 * 设计原则：每条断言都能证伪。
 *  - 把「配置未就绪」分支改回旧的静态误导文案 → 用例 1 转红
 *  - 让 config() 失败时隐藏整张卡片（v-if 掉） → 用例 3 转红
 *  - 把 loadAll 改成串行（先 await status 再 config） → 用例 5 转红
 *  - config() 失败时顺手禁用按钮（把失败当未配置） → 用例 3 转红
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

/* ---------------------------- 依赖 seam ---------------------------- */
const { statusMock, configMock, connectMock, disconnectMock } = vi.hoisted(
  () => ({
    statusMock: vi.fn(),
    configMock: vi.fn(),
    connectMock: vi.fn(),
    disconnectMock: vi.fn(),
  }),
);

vi.mock("@/api/modules/gsc", () => ({
  gsc: {
    status: statusMock,
    config: configMock,
    connect: connectMock,
    disconnect: disconnectMock,
  },
}));

import GSCConfig from "@/views/Settings/components/GSCConfig.vue";

/* ---------------------------- 夹具 ---------------------------- */
const CONFIG_READY = {
  credentials_configured: true,
  state_hmac_configured: true,
  api_base_configured: true,
};

const STATUS_DISCONNECTED = {
  connected: false,
  email: null,
  sites: [],
  default_site: null,
};

const STATUS_CONNECTED = {
  connected: true,
  email: "qa@example.com",
  sites: [{ site_url: "https://example.com/", permission_level: "siteOwner" }],
  default_site: "https://example.com/",
};

/** 旧的静态误导文案（必须从组件里彻底消失） */
const OLD_MISLEADING_TEXT = "需要在后端配置 credentials.json";

const flush = async () => {
  for (let i = 0; i < 10; i++) await Promise.resolve();
  await new Promise((r) => setTimeout(r, 0));
};

const mountPanel = async () => {
  const wrapper = mount(GSCConfig);
  await flush();
  return wrapper;
};

const connectButton = (wrapper: ReturnType<typeof mount>) =>
  wrapper.find('[data-testid="gsc-connect-button"]');

const isDisabled = (wrapper: ReturnType<typeof mount>) => {
  const btn = connectButton(wrapper);
  // el-button 会把 disabled 透传到原生 <button>，同时挂 is-disabled 类
  return (
    btn.attributes("disabled") !== undefined ||
    (btn.classes() || []).includes("is-disabled")
  );
};

beforeEach(() => {
  statusMock.mockReset();
  configMock.mockReset();
  connectMock.mockReset();
  disconnectMock.mockReset();
  statusMock.mockResolvedValue({ ...STATUS_DISCONNECTED });
  configMock.mockResolvedValue({ ...CONFIG_READY });
});

/* ==================================================================== */
describe("A · 配置未就绪（后端明确 false）", () => {
  it("显示「联系管理员」文案，不显示旧的 credentials.json 误导文案，且连接按钮不可用", async () => {
    configMock.mockResolvedValue({
      credentials_configured: false,
      state_hmac_configured: true,
      api_base_configured: true,
    });

    const wrapper = await mountPanel();
    const text = wrapper.text();

    // 正面：出现「平台尚未配置」这类不误导的提示
    expect(wrapper.find('[data-testid="gsc-config-missing"]').exists()).toBe(
      true,
    );
    expect(text).toContain("平台尚未配置 Google 授权，请联系管理员");
    // 缺项明细只到「能力名」级别，不含路径/密钥
    expect(text).toContain("OAuth 客户端凭据");

    // 反面：旧误导文案彻底消失
    expect(text).not.toContain(OLD_MISLEADING_TEXT);
    expect(text).not.toContain("需要 Google 凭证");
    expect(text).not.toContain("credentials.json");

    // 按钮不可用 + 不出现「点了就能成」的引导
    expect(isDisabled(wrapper)).toBe(true);
    expect(
      wrapper.find('[data-testid="gsc-config-ready-guide"]').exists(),
    ).toBe(false);
    expect(text).not.toContain("点击后跳转到 Google 授权页面");

    wrapper.unmount();
  });

  it("三项里任意一项为 false 都进入未就绪分支（HMAC / api_base 各自生效）", async () => {
    for (const patch of [
      { state_hmac_configured: false },
      { api_base_configured: false },
    ]) {
      statusMock.mockResolvedValue({ ...STATUS_DISCONNECTED });
      configMock.mockResolvedValue({ ...CONFIG_READY, ...patch });
      const wrapper = await mountPanel();
      expect(
        wrapper.find('[data-testid="gsc-config-missing"]').exists(),
        `patch=${JSON.stringify(patch)} 应进入未就绪分支`,
      ).toBe(true);
      expect(isDisabled(wrapper)).toBe(true);
      wrapper.unmount();
    }
  });

  it("未就绪时点击按钮不发起 connect 请求（点了必然失败的路不该走）", async () => {
    configMock.mockResolvedValue({
      credentials_configured: false,
      state_hmac_configured: false,
      api_base_configured: false,
    });
    const wrapper = await mountPanel();

    await connectButton(wrapper).trigger("click");
    await flush();

    expect(connectMock).not.toHaveBeenCalled();
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("B · 配置就绪 + 用户未授权", () => {
  it("显示操作指引，且不再出现旧误导文案与「联系管理员」提示", async () => {
    const wrapper = await mountPanel();
    const text = wrapper.text();

    const guide = wrapper.find('[data-testid="gsc-config-ready-guide"]');
    expect(guide.exists()).toBe(true);
    // D-G7：不再用「上方/下方」描述按钮位置（布局会随响应式变化 ⇒ 描述必然失真），
    // 改为可直接定位到真实按钮的动作链接。
    expect(guide.text()).not.toContain("点击上方");
    expect(guide.text()).not.toContain("点击下方");
    expect(guide.text()).toContain("连接 Google Search Console");
    expect(guide.text()).toContain("自动返回本页面");

    expect(text).not.toContain(OLD_MISLEADING_TEXT);
    expect(text).not.toContain("credentials.json");
    expect(text).not.toContain("请联系管理员");
    expect(wrapper.find('[data-testid="gsc-config-missing"]').exists()).toBe(
      false,
    );

    // 按钮可用，且保留「跳转授权页」的提示
    expect(isDisabled(wrapper)).toBe(false);
    expect(text).toContain("点击后跳转到 Google 授权页面，通过后自动返回");

    wrapper.unmount();
  });

  it("就绪时点击按钮确实发起 connect 请求", async () => {
    // 不返回 auth_url，避免 jsdom 里的真实导航；只验证请求被发出
    connectMock.mockResolvedValue({ success: true, message: "stub" });
    const wrapper = await mountPanel();

    await connectButton(wrapper).trigger("click");
    await flush();

    expect(connectMock).toHaveBeenCalledTimes(1);
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("C · config() 请求失败（端点未部署 / 404 / 网络错误）", () => {
  it("面板正常渲染不白屏，降级为「无法获取配置状态」，按钮保持可用", async () => {
    configMock.mockRejectedValue(
      Object.assign(new Error("Request failed with status code 404"), {
        response: { status: 404 },
      }),
    );

    const wrapper = await mountPanel();
    const text = wrapper.text();

    // 不白屏：根节点、连接状态卡片、连接按钮都还在
    expect(wrapper.find(".gsc-config-component").exists()).toBe(true);
    expect(wrapper.findAll(".el-card").length).toBeGreaterThan(0);
    expect(connectButton(wrapper).exists()).toBe(true);
    expect(text).toContain("尚未连接 Google Search Console");

    // 降级文案
    expect(wrapper.find('[data-testid="gsc-config-unknown"]').exists()).toBe(
      true,
    );
    expect(text).toContain("无法获取配置状态");

    // ⛔ 失败不得当成「未配置」：按钮必须可用
    expect(isDisabled(wrapper)).toBe(false);

    // 也不得回落到旧误导文案
    expect(text).not.toContain(OLD_MISLEADING_TEXT);
    expect(text).not.toContain("credentials.json");
    // 不能因为拿不到配置就说「平台尚未配置」
    expect(text).not.toContain("平台尚未配置 Google 授权");

    wrapper.unmount();
  });

  it("config() 失败时点击按钮仍会发起 connect（宁可让用户试一次）", async () => {
    configMock.mockRejectedValue(new Error("Network Error"));
    connectMock.mockResolvedValue({ success: true, message: "stub" });

    const wrapper = await mountPanel();
    await connectButton(wrapper).trigger("click");
    await flush();

    expect(connectMock).toHaveBeenCalledTimes(1);
    wrapper.unmount();
  });

  it("config() 返回空响应时按「状态未知」处理，不当作未配置", async () => {
    configMock.mockResolvedValue(null);

    const wrapper = await mountPanel();
    expect(wrapper.find('[data-testid="gsc-config-unknown"]').exists()).toBe(
      true,
    );
    expect(isDisabled(wrapper)).toBe(false);
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("D · 已授权保持原行为", () => {
  it("已授权时展示网站列表与断开按钮，「连接前准备」卡片不再渲染", async () => {
    statusMock.mockResolvedValue({ ...STATUS_CONNECTED });
    const wrapper = await mountPanel();
    const text = wrapper.text();

    expect(text).toContain("已连接");
    expect(text).toContain("已授权的网站");
    expect(text).toContain("https://example.com/");
    expect(text).toContain("断开连接");
    // 未连接分支的卡片与按钮都不该出现
    expect(connectButton(wrapper).exists()).toBe(false);
    expect(wrapper.find('[data-testid="gsc-config-card"]').exists()).toBe(
      false,
    );
    expect(text).not.toContain(OLD_MISLEADING_TEXT);

    // 已授权也应照旧拉取配置（并行），只是不渲染就绪提示
    expect(configMock).toHaveBeenCalledTimes(1);
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("E · 并行加载（不是串行两次 await）", () => {
  it("status 迟迟不返回时 config 也已被调用（串行实现会红）", async () => {
    // status 永远 pending：只有并行实现才会让 config 也被立刻发起
    statusMock.mockImplementation(() => new Promise(() => {}));
    configMock.mockResolvedValue({ ...CONFIG_READY });

    const wrapper = mount(GSCConfig);
    await flush();

    expect(statusMock).toHaveBeenCalledTimes(1);
    expect(configMock).toHaveBeenCalledTimes(1);
    // 配置已就绪 ⇒ 引导文案已经能渲染出来，不必等 status
    expect(
      wrapper.find('[data-testid="gsc-config-ready-guide"]').exists(),
    ).toBe(true);
    wrapper.unmount();
  });

  it("status 失败不影响配置分支渲染", async () => {
    statusMock.mockRejectedValue(new Error("status 500"));
    configMock.mockResolvedValue({
      credentials_configured: false,
      state_hmac_configured: true,
      api_base_configured: true,
    });

    const wrapper = await mountPanel();
    expect(wrapper.find('[data-testid="gsc-config-missing"]').exists()).toBe(
      true,
    );
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("F · 源码级约束（防止静态文案与路径字段回潮）", () => {
  const COMPONENT_SRC = readFileSync(
    resolve(__dirname, "../Settings/components/GSCConfig.vue"),
    "utf8",
  );
  const API_SRC = readFileSync(
    resolve(__dirname, "../../api/modules/gsc.ts"),
    "utf8",
  );

  it("组件里不再有 credentials.json 静态说明，也不再有「需要 Google 凭证」标题", () => {
    expect(COMPONENT_SRC).not.toContain("credentials.json");
    expect(COMPONENT_SRC).not.toContain("需要 Google 凭证");
  });

  it("API 模块新增 config() 且打的是 /gsc/config，类型只有三个布尔字段", () => {
    expect(API_SRC).toContain('"/gsc/config"');
    expect(API_SRC).toMatch(/config:\s*\(\)\s*=>\s*service\.get/);
    expect(API_SRC).toContain("credentials_configured");
    expect(API_SRC).toContain("state_hmac_configured");
    expect(API_SRC).toContain("api_base_configured");
    // ⛔ 类型里不得出现任何密钥/路径字段
    expect(API_SRC).not.toContain("client_secret");
    expect(API_SRC).not.toContain("credentials_path");
  });

  it("onMounted 走并行 loadAll，而不是只调 loadStatus", () => {
    expect(COMPONENT_SRC).toContain("onMounted(loadAll)");
    expect(COMPONENT_SRC).toContain(
      "Promise.all([loadStatus(), loadConfig()])",
    );
  });
});
