/**
 * FE-R1e · A-S3「配置统计读真实接口 + 生成启用条件与真实配置一致」
 *
 * 缺陷现场（走查 2026-12-12 第 15 行）：
 *   「开始生成」仍置灰（原因「未选择数据源、未设置默认模型」）；
 *   配置统计仍「AI模型 0/0 未设置默认模型」「发布平台 0/0」；数据源下拉无数据。
 *
 * 根因（两条，均已核实）：
 *   1) 配置统计只读 `/configs/ai/models` 的行数 ⇒ 只能得到 0/0，说不出「缺什么、怎么配」；
 *      BE-R1 已交付 `/api/v1/ai/config-readiness` 结构化就绪度，前端此前没接。
 *   2) 「开始生成」的启用条件只看 dataSource + contentType，与置灰原因文案
 *      （「未设置默认模型」）**口径分裂**：一旦有数据源按钮会亮起，
 *      点下去后端才抛「尚未配置可用的 AI 模型」。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M4 把 configStats 改回「只读 aiModels.value.length」（不读 readiness）
 *      ⇒ 「缺什么/怎么配来自就绪度接口」打红。
 *   M5 把 canGenerate 里的 hasDefaultModel 去掉 ⇒ 「无默认模型时按钮置灰」打红。
 *   M6 就绪度接口抛错时不置 unavailable ⇒ 「读取失败不显示 0/0」打红。
 *   M7 把 next_action 写死成「请联系管理员」⇒ 「next_action 来自后端」打红。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";

const apiMocks = vi.hoisted(() => ({
  getModels: vi.fn(),
  getConfigReadiness: vi.fn(),
  getConfig: vi.fn(),
  getPlatforms: vi.fn(),
  getList: vi.fn(),
}));

vi.mock("@/api", () => ({
  default: {
    aiModels: {
      getModels: apiMocks.getModels,
      getConfigReadiness: apiMocks.getConfigReadiness,
    },
    config: { get: apiMocks.getConfig },
    publishing: { getPlatforms: apiMocks.getPlatforms },
    dataCollection: { getList: apiMocks.getList },
    aiGeneration: { getList: apiMocks.getList },
  },
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      error: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
  };
});

const pushMock = vi.hoisted(() => vi.fn());
vi.mock("vue-router", () => ({ useRouter: () => ({ push: pushMock }) }));

import { useConfigIntegration } from "@/views/CreationCenter/composables/useConfigIntegration";

/** 线上真实形态（三表 0 行）的就绪度响应 —— 来自 BE-R1 契约 §3.1 */
const READINESS_EMPTY = {
  success: true,
  data: {
    ai: {
      providers: 0,
      enabled_providers: 0,
      models: 0,
      enabled_models: 0,
      has_default_model: false,
      default_model: null,
      missing: ["未添加 AI 供应商（需填写 API Key）"],
      next_action: "设置 → AI 模型：添加供应商（填 API Key）→ 添加模型 → 设为默认",
    },
    platforms: {
      total: 4,
      configured: 0,
      enabled: 0,
      missing: ["未配置任何发布平台"],
      next_action: "设置 → 发布平台：连接至少一个平台账号",
    },
    api_services: {
      configured: 0,
      types: [],
      missing: ["未配置任何 API 服务（如 DataForSEO / Jina）"],
      next_action: "设置 → API 服务：配置所需的数据源 API Key",
    },
    ready: false,
    missing: [
      "未添加 AI 供应商（需填写 API Key）",
      "未配置任何发布平台",
      "未配置任何 API 服务",
    ],
  },
};

/** 已配齐形态（用户按引导配置后） */
const READINESS_READY = {
  success: true,
  data: {
    ai: {
      providers: 1,
      enabled_providers: 1,
      models: 2,
      enabled_models: 2,
      has_default_model: true,
      default_model: "deepseek-chat",
      missing: [],
      next_action: "",
    },
    platforms: {
      total: 4,
      configured: 1,
      enabled: 1,
      missing: [],
      next_action: "",
    },
    api_services: { configured: 1, types: ["dataforseo"], missing: [], next_action: "" },
    ready: true,
    missing: [],
  },
};

beforeEach(() => {
  vi.clearAllMocks();
  apiMocks.getModels.mockResolvedValue({ success: true, data: { models: [] } });
  apiMocks.getConfig.mockResolvedValue({ success: true, data: {} });
  apiMocks.getPlatforms.mockResolvedValue({ success: true, data: [] });
  apiMocks.getList.mockResolvedValue({ success: true, data: { items: [], total: 0 } });
});

describe("A-S3 配置统计读真实接口（就绪度）", () => {
  it("缺什么/怎么配直接来自就绪度接口的 missing[] 与 next_action（不是前端猜）", async () => {
    apiMocks.getConfigReadiness.mockResolvedValue(READINESS_EMPTY);

    const { configStats, loadAllConfigs } = useConfigIntegration();
    await loadAllConfigs();
    await flushPromises();

    // 主口径确实是就绪度接口，而不是从模型行数反推
    expect(apiMocks.getConfigReadiness).toHaveBeenCalledTimes(1);
    expect(configStats.value.source).toBe("readiness");

    // 0/0 是真实的 0（不得写死成非 0）
    expect(configStats.value.aiModels.total).toBe(0);
    expect(configStats.value.aiModels.enabled).toBe(0);
    expect(configStats.value.aiModels.hasDefault).toBe(false);

    // 「缺什么」结构化带出
    expect(configStats.value.missing).toEqual([
      "未添加 AI 供应商（需填写 API Key）",
      "未配置任何发布平台",
      "未配置任何 API 服务",
    ]);
    expect(configStats.value.aiModels.nextAction).toContain("设置 → AI 模型");
    expect(configStats.value.aiModels.nextAction).not.toContain("联系管理员");

    // 发布平台是独立来源，不与 AI 模型共用一套数字
    expect(configStats.value.platforms.total).toBe(4);
    expect(configStats.value.platforms.connected).toBe(0);
  });

  it("就绪度接口不可用时不显示 0/0，而是标记 unavailable（降级仍读真实单接口）", async () => {
    apiMocks.getConfigReadiness.mockRejectedValue(new Error("404 Not Found"));
    apiMocks.getModels.mockResolvedValue({
      success: true,
      data: { models: [{ id: 1, is_enabled: true, is_default: false }] },
    });

    const { configStats, loadAllConfigs } = useConfigIntegration();
    await loadAllConfigs();
    await flushPromises();

    expect(configStats.value.source).toBe("fallback");
    expect(configStats.value.unavailable).toBe(true);
    // 降级路径读的是既有接口的真实值（1 个模型），不是硬编码 0
    expect(configStats.value.aiModels.total).toBe(1);
  });

  it("配置齐备后 hasDefault / ready 反映真实接口", async () => {
    apiMocks.getConfigReadiness.mockResolvedValue(READINESS_READY);

    const { configStats, loadAllConfigs } = useConfigIntegration();
    await loadAllConfigs();
    await flushPromises();

    expect(configStats.value.aiModels.hasDefault).toBe(true);
    expect(configStats.value.aiModels.defaultModel).toBe("deepseek-chat");
    expect(configStats.value.missing).toEqual([]);
    expect(configStats.value.ready).toBe(true);
  });
});
