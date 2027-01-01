import { flushPromises, mount } from "@vue/test-utils";
import { it, expect, vi } from "vitest";
import MonthlyInbox from "../components/MonthlyInbox.vue";
import { geoTrustedApi } from "@/api/modules/geo_trusted";

vi.mock("@/api/modules/geo_trusted", () => ({
  geoTrustedApi: {
    listMonthly: vi.fn(),
    outcomes: vi.fn(),
    updateMonthly: vi.fn(),
  },
}));

it("月报失败按期重试、到期重建、只下载成功的报告；未测量不显示为零", async () => {
  const row = {
    id: 1,
    period: "2026-12",
    schedule_id: 10,
    run_id: 20,
    attempts: 1,
  };
  vi.mocked(geoTrustedApi.listMonthly).mockResolvedValue([
    { ...row, status: "sample_failed", reason: "版本不一致" },
    { ...row, id: 2, status: "delivered", report_status: "expired" },
    {
      ...row,
      id: 3,
      status: "delivered",
      report_status: "succeeded",
      report_id: 9,
    },
    { ...row, id: 4, status: "delivered", report_status: "revoked" },
  ]);
  vi.mocked(geoTrustedApi.outcomes).mockResolvedValue({
    first_delivery_seconds: 0,
    expected: 0,
    valid: 0,
    runs: 0,
    coverage: null,
    paid_reports: 0,
    downloads: 0,
    adoptions: 0,
    reports: 0,
    cost_usd: null,
    known_cost_usd: null,
    next_month_cny_minor: null,
    unpriced_results: 0,
  });
  const wrapper = mount(MonthlyInbox, {
    props: { campaignId: 7 },
    global: {
      stubs: {
        ElCard: { template: "<div><slot/></div>" },
        ElAlert: true,
        ElButton: { template: "<button><slot/></button>" },
      },
    },
  });
  await flushPromises();
  expect(wrapper.text()).toContain("未测量");
  expect(wrapper.text()).toContain("待核对");
  expect(wrapper.text()).toContain("版本不一致");
  expect(wrapper.text()).toContain("已撤销");
  expect(wrapper.findAll("button")).toHaveLength(3);
  for (const button of wrapper.findAll("button")) {
    await button.trigger("click");
    await flushPromises();
  }
  expect(geoTrustedApi.updateMonthly).toHaveBeenCalledWith(7, 1, "retry");
  expect(geoTrustedApi.updateMonthly).toHaveBeenCalledWith(7, 2, "renew");
  expect(wrapper.emitted("download")?.[0]?.[0]).toMatchObject({ id: 9 });
});
