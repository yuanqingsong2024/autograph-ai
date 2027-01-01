import { beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises, shallowMount } from "@vue/test-utils";
import { reactive } from "vue";
import MonitoringWorkspace from "../components/MonitoringWorkspace.vue";

const api = vi.hoisted(() => ({
  listSamplingRuns: vi.fn(),
  listMonitoringSchedules: vi.fn(),
  getMetrics: vi.fn(),
  createReport: vi.fn(),
  listReports: vi.fn(),
  triggerRetest: vi.fn(),
}));
vi.mock("@/api/modules/geo_trusted", () => ({
  geoTrustedApi: api,
  SOURCE_LABELS: { model_api: "模型接口采样" },
}));
const store = reactive({
  currentCampaignId: 10,
  samplingRuns: [],
  assets: [],
  fetchAssets: vi.fn(),
});
vi.mock("@/stores/geo_trusted", () => ({ useGeoTrustedStore: () => store }));

function row(id: number, baseline?: number) {
  return {
    id,
    campaign_id: 10,
    question_set_id: 1,
    source_type: "model_api",
    purpose: baseline ? "retest" : "baseline",
    baseline_run_id: baseline,
    status: "succeeded",
  };
}
const rows = [row(1), row(2), row(3, 1), row(4, 2)];
const page = (items: unknown[]) => ({
  items,
  total: items.length,
  limit: 100,
  offset: 0,
});
const box = { template: "<div><slot name='header'/><slot/></div>" };
const select = {
  props: ["modelValue"],
  template: `<select :value="modelValue" @change="$emit('update:modelValue', Number($event.target.value))"><slot/></select>`,
};
async function render() {
  const wrapper = shallowMount(MonitoringWorkspace, {
    global: {
      stubs: {
        "el-card": box,
        "el-row": box,
        "el-col": box,
        "el-dialog": true,
        "el-table": true,
        "el-select": select,
        "el-option": { props: ["value"], template: "<option :value='value'/>" },
        "el-button": { template: "<button><slot/></button>" },
        "el-empty": true,
        "el-divider": true,
      },
    },
  });
  await flushPromises();
  return wrapper;
}

describe("监测与导出使用同一组采样", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    sessionStorage.clear();
    store.currentCampaignId = 10;
    api.listReports.mockResolvedValue([]);
    api.listMonitoringSchedules.mockResolvedValue(page([]));
    api.listSamplingRuns.mockResolvedValue(page(rows));
    api.getMetrics.mockResolvedValue({
      campaign_id: 10,
      baseline_run_id: 2,
      retest_run_id: 4,
      source_type: "model_api",
      metrics: {},
      delta: { mention_rate: 1, average_rank: -0.5 },
    });
    api.createReport.mockResolvedValue({ id: 44, status: "succeeded" });
  });

  it("选第二组，排除其他基线的复测，刷新后复用相同选择", async () => {
    const w = await render();
    await w.get('[data-testid="baseline"]').setValue("2");
    expect(w.find('[data-testid="retest"] option[value="3"]').exists()).toBe(
      false,
    );
    await w.get('[data-testid="retest"]').setValue("4");
    await w.get('[data-testid="load-metrics"]').trigger("click");
    await flushPromises();
    expect(api.getMetrics).toHaveBeenCalledWith(10, {
      baseline_run_id: 2,
      retest_run_id: 4,
      source_type: "model_api",
    });
    expect(w.text()).toContain("+100.0 个百分点");
    expect(w.text()).toContain("-0.50 位");
    await w.get('[data-testid="export-json"]').trigger("click");
    expect(api.createReport).toHaveBeenCalledWith(10, {
      run_ids: [2, 4],
      format: "json",
      filters: { source_type: "model_api" },
    });
    await w
      .findAll("button")
      .find((b) => b.text().includes("客户报告"))!
      .trigger("click");
    expect(api.createReport).toHaveBeenLastCalledWith(10, {
      run_ids: [2, 4],
      format: "html",
      filters: { source_type: "model_api" },
      competitors: [],
    });
    expect(api.listReports).toHaveBeenCalledWith(10);
    w.unmount();
    const restored = await render();
    await restored.get('[data-testid="load-metrics"]').trigger("click");
    expect(api.getMetrics).toHaveBeenLastCalledWith(
      10,
      expect.objectContaining({ baseline_run_id: 2, retest_run_id: 4 }),
    );
    restored.unmount();
  });

  it("更换项目后不沿用旧的对比或导出范围", async () => {
    const w = await render();
    await w.get('[data-testid="baseline"]').setValue("2");
    await w.get('[data-testid="retest"]').setValue("4");
    await w.get('[data-testid="load-metrics"]').trigger("click");
    await flushPromises();
    api.listSamplingRuns.mockResolvedValue(page([]));
    store.currentCampaignId = 11;
    await flushPromises();
    expect(w.text()).not.toContain("个百分点");
    expect(
      w.get('[data-testid="export-json"]').attributes("disabled"),
    ).toBeDefined();
    w.unmount();
  });
});
