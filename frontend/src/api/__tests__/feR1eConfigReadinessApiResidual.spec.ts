/**
 * FE-R1e · A-S3 `getConfigReadiness` 请求参数契约
 *
 * 为什么单独测这条：`/api/v1/ai/config-readiness` 由 BE-R1 交付在分支 wt/be-r1，
 * 合并前线上会返回 404。全局响应拦截器默认对每个失败请求弹一次 Toast，
 * 那会导致用户**每次进入创作中心都被弹一次「请求失败」**。
 *
 * 因此该请求显式带 `silent: true`（拦截器据此跳过全局提示，但错误照常 reject，
 * 由 useConfigIntegration 自己的 UI 给出「配置统计读取失败」的如实说明）。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M14 删掉 `{ silent: true }` ⇒ 本用例打红。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";

const serviceMock = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  put: vi.fn(),
  delete: vi.fn(),
  patch: vi.fn(),
}));

vi.mock("@/api/client", () => ({
  service: serviceMock,
  aiService: serviceMock,
}));

import { aiModels } from "@/api/modules/ai";

beforeEach(() => {
  vi.clearAllMocks();
  serviceMock.get.mockResolvedValue({ success: true, data: {} });
});

describe("A-S3 getConfigReadiness 请求参数", () => {
  it("请求 /ai/config-readiness 且带 silent:true（端点未部署时不弹全局错误提示）", async () => {
    await aiModels.getConfigReadiness();

    expect(serviceMock.get).toHaveBeenCalledTimes(1);
    const [url, config] = serviceMock.get.mock.calls[0];
    expect(url).toBe("/ai/config-readiness");
    expect(config).toEqual({ silent: true });
  });

  it("其它模型接口不带 silent（避免误把真实错误静音）", async () => {
    await aiModels.getModels();

    const [url, config] = serviceMock.get.mock.calls[0];
    expect(url).toBe("/configs/ai/models");
    expect(config).toBeUndefined();
  });
});
