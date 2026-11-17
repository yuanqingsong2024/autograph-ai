/**
 * AI 可见度追踪 · 趋势图五态测试
 *
 * 覆盖验收 P0-7/P0-8：
 * - comparable：状态条「与上一期可比」，变化数字显示（↑/↓）
 * - incomplete / no_previous：状态条对应文案，变化数字位渲染 —（change=null 不得画成 0）
 * - no_data：空态图 + 来源标记，不画假趋势
 * - 完成率 < 90% 的空心点标记（图例文案）
 */
import { describe, expect, it, vi } from "vitest";
import { shallowMount } from "@vue/test-utils";
import type { TrendData } from "@/api/modules/aiVisibility";
import AITrendChart from "@/views/GEO/components/AITrendChart.vue";
import { pageStubs } from "./aiVisibilityTestUtils";

const makeTrend = (overrides: Partial<TrendData>): TrendData => {
  const base: TrendData = {
    days: 7,
    comparison: "comparable",
    current: null,
    previous: null,
    mentions: {
      current: 60,
      previous: 50,
      change: 10,
      matched_cells: 3,
      current_cells: 3,
      previous_cells: 3,
    },
    citations: {
      current: 30,
      previous: 20,
      change: 10,
      matched_cells: 3,
      current_cells: 3,
      previous_cells: 3,
    },
    engines: [],
    runs: [
      {
        run_id: 1,
        created_at: "2026-11-12T09:00:00Z",
        mention_rate: 60,
        citation_rate: 30,
        coverage: {
          runs: 1,
          expected: 10,
          answered: 10,
          no_answer: 0,
          failed: 0,
        },
      },
      {
        run_id: 2,
        created_at: "2026-11-13T09:00:00Z",
        mention_rate: 70,
        citation_rate: 40,
        coverage: {
          runs: 1,
          expected: 10,
          answered: 9,
          no_answer: 1,
          failed: 0,
        },
      },
    ],
  };
  return { ...base, ...overrides };
};

describe("AITrendChart · comparison 五态", () => {
  it("comparable 时显示状态条文案与变化数字", () => {
    const wrapper = shallowMount(AITrendChart, {
      props: { trend: makeTrend({ comparison: "comparable" }), days: 7 },
      global: { stubs: pageStubs },
    });
    const text = wrapper.text();
    expect(text).toContain("与上一期可比");
    // 变化数字：↑10 个百分点（绝对值 + 符号，不出现 ↓- 双符号）
    expect(
      wrapper.find('[data-testid="trend-delta-mentions"]').text(),
    ).toContain("↑10 个百分点");
    expect(
      wrapper.find('[data-testid="trend-delta-citations"]').text(),
    ).toContain("↑10 个百分点");
  });

  it("incomplete 时不显示变化数字，status bar 渲染为 — 而非 0", () => {
    const trend = makeTrend({
      comparison: "incomplete",
      mentions: {
        current: 60,
        previous: null,
        change: null,
        matched_cells: 0,
        current_cells: 3,
        previous_cells: 2,
      },
      citations: {
        current: 30,
        previous: null,
        change: null,
        matched_cells: 0,
        current_cells: 3,
        previous_cells: 2,
      },
    });
    const wrapper = shallowMount(AITrendChart, {
      props: { trend, days: 7 },
      global: { stubs: pageStubs },
    });
    const text = wrapper.text();
    expect(text).toContain("近期运行完成率不足 90%，暂无法与上一期对比");
    // 变化数字位 = —，不出现 0 / 0%（注意不能用 not.toContain("0%")——"90%"/"10" 也含 0；
    // 精确断言 delta 位本身非数字）
    const deltaText = wrapper.find('[data-testid="trend-delta"]').text();
    expect(deltaText).toContain("—");
    expect(deltaText).not.toContain("%");
    expect(deltaText).not.toContain("0");
    expect(wrapper.find('[data-testid="trend-delta-mentions"]').text()).toBe(
      "提及率变化—",
    );
    expect(wrapper.find('[data-testid="trend-delta-citations"]').text()).toBe(
      "引用率变化—",
    );
  });

  it("no_previous 时不显示变化数字，状态条文案正确", () => {
    const trend = makeTrend({
      comparison: "no_previous",
      mentions: {
        current: 60,
        previous: null,
        change: null,
        matched_cells: 0,
        current_cells: 3,
        previous_cells: 0,
      },
      citations: {
        current: 30,
        previous: null,
        change: null,
        matched_cells: 0,
        current_cells: 3,
        previous_cells: 0,
      },
    });
    const wrapper = shallowMount(AITrendChart, {
      props: { trend, days: 7 },
      global: { stubs: pageStubs },
    });
    const text = wrapper.text();
    expect(text).toContain("暂无上一期数据，趋势对比尚未形成");
    const deltaText = wrapper.find('[data-testid="trend-delta"]').text();
    expect(deltaText).toContain("—");
    expect(deltaText).not.toContain("%");
    expect(deltaText).not.toContain("0");
    expect(wrapper.find('[data-testid="trend-delta-mentions"]').text()).toBe(
      "提及率变化—",
    );
    expect(wrapper.find('[data-testid="trend-delta-citations"]').text()).toBe(
      "引用率变化—",
    );
  });

  it("scope_changed 时不显示变化数字", () => {
    const trend = makeTrend({
      comparison: "scope_changed",
      mentions: {
        current: 60,
        previous: null,
        change: null,
        matched_cells: 0,
        current_cells: 3,
        previous_cells: 3,
      },
      citations: {
        current: 30,
        previous: null,
        change: null,
        matched_cells: 0,
        current_cells: 3,
        previous_cells: 3,
      },
    });
    const wrapper = shallowMount(AITrendChart, {
      props: { trend, days: 7 },
      global: { stubs: pageStubs },
    });
    expect(wrapper.text()).toContain("本期追踪范围与上期不同");
    const deltaText = wrapper.find('[data-testid="trend-delta"]').text();
    expect(deltaText).toContain("—");
    expect(deltaText).not.toContain("%");
    expect(deltaText).not.toContain("0");
  });

  it("no_data 时渲染空态图 + 来源标记，不画假趋势", () => {
    const wrapper = shallowMount(AITrendChart, {
      props: {
        trend: makeTrend({
          comparison: "no_data",
          runs: [],
          mentions: {
            current: null,
            previous: null,
            change: null,
            matched_cells: 0,
            current_cells: 0,
            previous_cells: 0,
          },
          citations: {
            current: null,
            previous: null,
            change: null,
            matched_cells: 0,
            current_cells: 0,
            previous_cells: 0,
          },
        }),
        days: 7,
      },
      global: { stubs: pageStubs },
    });
    const text = wrapper.text();
    expect(text).toContain("暂无趋势数据");
    expect(text).toContain("数据源：AI 答案观测");
    // 空态区不出现假百分比
    const emptyArea = wrapper.find('[data-testid="trend-empty"]').text();
    expect(emptyArea).not.toContain("%");
  });

  it("数据点按完成率渲染：<90% 空心（透明底+描边），≥90% 实心", () => {
    // 判据来自渲染层 option.series[].data[].itemStyle，而非源码字符串匹配
    const wrapper = shallowMount(AITrendChart, {
      props: { trend: makeTrend({}), days: 7 },
      global: { stubs: pageStubs },
    });
    const chart = wrapper.findComponent({ name: "VChart" });
    expect(chart.exists()).toBe(true);
    const option = chart.props("option") as any;
    const series = option.series ?? [];
    expect(series.length).toBeGreaterThan(0);
    const mention = series.find((s: any) =>
      String(s.name ?? "").includes("提及"),
    );
    expect(mention).toBeTruthy();
    const pts = mention.data ?? [];
    // makeTrend 的 run1 = 10/10 (100%) → 实心；run2 = 9/10 (90%) → 实心（恰在门禁上）
    expect(pts.length).toBe(2);
    expect(pts[0].itemStyle.color).not.toBe("transparent");
    expect(pts[0].itemStyle.color).toBeTruthy();
    expect(pts[1].itemStyle.color).not.toBe("transparent");
    // 低于 90% 的点必须空心
    const lowTrend = makeTrend({
      runs: [
        {
          run_id: 9,
          created_at: "2026-11-12T09:00:00Z",
          mention_rate: 60,
          citation_rate: 30,
          coverage: {
            runs: 1,
            expected: 10,
            answered: 8,
            no_answer: 0,
            failed: 2,
          },
        },
      ],
    });
    const w2 = shallowMount(AITrendChart, {
      props: { trend: lowTrend, days: 7 },
      global: { stubs: pageStubs },
    });
    const opt2 = w2.findComponent({ name: "VChart" }).props("option") as any;
    const m2 = (opt2.series ?? []).find((s: any) =>
      String(s.name ?? "").includes("提及"),
    );
    const p2 = (m2?.data ?? [])[0];
    expect(p2.itemStyle.color).toBe("transparent");
    expect(p2.itemStyle.borderColor).toBeTruthy();
    expect(p2.itemStyle.borderWidth).toBeGreaterThan(0);
  });

  it("图例包含空心点 = 完成率低于 90% 门禁说明", () => {
    const wrapper = shallowMount(AITrendChart, {
      props: { trend: makeTrend({}), days: 7 },
      global: { stubs: pageStubs },
    });
    expect(wrapper.text()).toContain("空心点 = 完成率低于 90% 门禁");
    expect(wrapper.text()).toContain("提及率(自有模型 API)");
    expect(wrapper.text()).toContain("引用率");
  });
});
