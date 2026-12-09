/**
 * SystemMonitor 系统监控回归测试（B-G1 / B-G2）。
 *
 * 鉴别力说明：
 * - 用例 1「CPU 显示与进度条同源」：变异点是把左侧百分比单独再取一次 Math.round
 *   （即 `Math.round(percent_total)` + `%`），用例会打红 —— 显示会变成 2%，
 *   与真实值 1.5% 不符；还原后转绿。
 * - 用例 2「服务调用统计只用一套中文空态」：变异点是给空态文案再叠一层英文
 *   `No Data`（mock 返回 message 含 No Data），用例会打红；还原后转绿。
 * - 用例 3「告警级别渲染中文」：变异点是直接渲染 row.level 原文 `critical`，
 *   用例会打红；还原后转绿。
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";

const apiMocks = vi.hoisted(() => ({
  metrics: vi.fn(),
  costSummary: vi.fn(),
  alerts: vi.fn(),
  systemInfo: vi.fn(),
}));

vi.mock("@/api/modules/monitoringApi", () => ({
  monitoring: apiMocks,
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<typeof import("element-plus")>();
  return {
    ...actual,
    ElMessage: { success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn() },
  };
});

const stubs = {
  "el-card": { template: "<section><slot name='header' /><slot /></section>" },
  "el-button": {
    emits: ["click"],
    template: "<button @click=\"$emit('click')\"><slot /></button>",
  },
  "el-select": { template: "<div class='monitor-select'><slot /></div>" },
  "el-option": { template: "<div />" },
  "el-progress": {
    props: ["percentage"],
    template: "<div class='ov-progress' :data-pct='percentage' />",
  },
  "el-table": {
    props: ["data"],
    template:
      "<div class='ov-table'><slot /></div>",
  },
  "el-table-column": {
    props: ["prop", "label"],
    template: "<div class='ov-cell'><slot :row='{ level: \"critical\", message: \"磁盘将满\", created_at: \"2026-12-09T00:00:00Z\" }' /></div>",
  },
  "el-empty": {
    props: ["description"],
    template: "<div class='ov-empty'>{{ description }}</div>",
  },
  "el-icon": { template: "<span><slot /></span>" },
  "el-tag": { template: "<span><slot /></span>" },
};

import SystemMonitor from "@/components/SystemMonitor.vue";

function mountMonitor() {
  return mount(SystemMonitor, { global: { stubs } });
}

beforeEach(() => {
  vi.clearAllMocks();
  apiMocks.metrics.mockResolvedValue({ success: true, metrics: {} });
  apiMocks.costSummary.mockResolvedValue({
    success: true,
    summary: { total_cost: 0, percentage: 0 },
  });
  apiMocks.alerts.mockResolvedValue({ success: true, alerts: [] });
  apiMocks.systemInfo.mockResolvedValue({
    success: true,
    system: {
      cpu: { count: 8, percent_total: 1.5, percent_per_core: [1, 2] },
      memory: { total_mb: 16000, available_mb: 8000, used_mb: 8000, percent: 50 },
      disk: { total_gb: 500, used_gb: 250, free_gb: 250, percent: 50 },
      process: { memory_rss_mb: 100, memory_vms_mb: 200, cpu_percent: 1 },
    },
  });
});

describe("SystemMonitor（B-G1 CPU 同源 + B-G2 一套空态）", () => {
  it("CPU 显示保留 1 位小数（1.5%），不与进度条 Math.round 后的 2% 冲突", async () => {
    const wrapper = mountMonitor();
    await flushPromises();

    // 真值 1.5%，左侧 .ov-value 必须显示 1.5% 而不是 Math.round 后的 2%
    const cpuItem = wrapper.findAll(".overview-item")[0];
    expect(cpuItem.text()).toContain("1.5%");
    expect(cpuItem.text()).not.toMatch(/(^|[^\d.])2%/);
  });

  it("服务调用统计空态只出现中文「暂无服务调用数据」，不再叠英文 No Data", async () => {
    const wrapper = mountMonitor();
    await flushPromises();

    expect(wrapper.text()).toContain("暂无服务调用数据");
    expect(wrapper.text()).not.toContain("No Data");
  });

  it("告警级别渲染中文（严重 / 警告），不再直接渲染英文 level", async () => {
    apiMocks.alerts.mockResolvedValue({
      success: true,
      alerts: [{ id: 1, level: "critical", message: "磁盘将满", created_at: "2026-12-09T00:00:00Z" }],
    });
    const wrapper = mountMonitor();
    await flushPromises();

    expect(wrapper.text()).toContain("严重");
    expect(wrapper.text()).not.toContain("critical");
  });
});
