import { flushPromises, mount } from "@vue/test-utils";
import { expect, it, vi } from "vitest";
import SamplingBudget from "../components/SamplingBudget.vue";
import { geoTrustedApi } from "@/api/modules/geo_trusted";

vi.mock("@/api/modules/geo_trusted", () => ({
  geoTrustedApi: { samplingCosts: vi.fn(), setBudget: vi.fn() },
}));

const data = {
  campaign_id: 8,
  brand_id: 3,
  period: "2026-12",
  total: {
    runs: 3,
    requests: 10,
    retests: 2,
    valid: 5,
    failed: 1,
    retries: 2,
    worker_retries: 1,
    unpriced: 1,
    blocked_calls: 0,
    cost_usd: null,
    known_usd: "0.3",
    per_valid_usd: null,
  },
  engines: [],
  budget: {
    month_usd: "1",
    unit_usd: "0.2",
    committed_usd: "0.8",
    warning: true,
    blocked: false,
    overrun: false,
  },
};

it("展示预警、缺价、明确设置零预算并刷新阻断状态", async () => {
  vi.mocked(geoTrustedApi.samplingCosts).mockResolvedValue(data);
  vi.mocked(geoTrustedApi.setBudget).mockResolvedValue({
    ...data,
    budget: { ...data.budget, month_usd: "0", blocked: true },
  });
  const w = mount(SamplingBudget, { props: { campaignId: 8 } });
  await flushPromises();
  expect(w.text()).toContain("80%");
  await w.get("[aria-expanded]").trigger("click");
  expect(w.text()).toContain("1 次费用未确认");
  await w.get("input").setValue("0");
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(geoTrustedApi.setBudget).toHaveBeenCalledWith(8, "0", "0.2");
  expect(w.text()).toContain("已停止新采样");
  w.unmount();
});

it("不展示错项目响应", async () => {
  vi.mocked(geoTrustedApi.samplingCosts).mockResolvedValue(data);
  const w = mount(SamplingBudget, { props: { campaignId: 7 } });
  await flushPromises();
  expect(w.text()).toContain("预算加载失败");
  expect(w.text()).not.toContain("$0.8");
  w.unmount();
});
