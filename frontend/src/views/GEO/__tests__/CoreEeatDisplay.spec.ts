/**
 * CORE-EEAT 审核页展示测试（CORE-EEAT-04）
 *
 * 覆盖验收 B/C：
 * - BLOCK/FIX/UNDECIDED/SHIP 徽标可见状态，不替代原 overall_passed 徽标
 * - 修复项清单（FIX）与证据缺口（UNDECIDED）在审核对话框面板可见
 * - NOT_SCORED 只显示「未评分 / 无门禁结论」，不显示任何数字分数
 * - 诚实文案「分数仅为质检摘要，不保证排名或 AI 引用」
 * - 无「提升排名 / 保证被 AI 引用 / 权重提升」类承诺
 * - 高风险内容（医疗/法律/金融）显示「仅审证据与表述」，无「专家已审阅」
 * - 不出现自动批准/自动发布文案
 */
import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import type { CoreEeatReport } from "@/api/modules/geo_trusted";
import CoreEeatBadge from "@/views/GEO/components/CoreEeatBadge.vue";
import CoreEeatReviewPanel from "@/views/GEO/components/CoreEeatReviewPanel.vue";

// el-tooltip 必须透传默认 slot，否则徽标文本被吞
const elTooltipStub = {
  name: "ElTooltip",
  props: { content: { type: String, default: "" } },
  template: "<div class='el-tooltip'><slot /></div>",
};

const elTagStub = {
  name: "ElTag",
  props: {
    type: { type: String, default: "" },
    effect: { type: String, default: "" },
  },
  template: "<span class='el-tag' :data-type='type'><slot /></span>",
};

const elAlertStub = {
  name: "ElAlert",
  props: {
    title: { type: String, default: "" },
    description: { type: String, default: "" },
    type: { type: String, default: "" },
  },
  template:
    "<div class='el-alert'><span class='alert-title'>{{ title }}</span><span class='alert-desc'>{{ description }}</span><slot /></div>",
};

const stubs = {
  "el-tooltip": elTooltipStub,
  "el-tag": elTagStub,
  "el-alert": elAlertStub,
};

/** 构造 core_eeat fixture；分数键仅在显式传入时出现（缺省即缺省） */
function makeCoreEeat(overrides: Partial<CoreEeatReport> = {}): CoreEeatReport {
  return {
    verdict: "SHIP",
    status: "DONE",
    score_state: "SCORED",
    veto_items_failed: [],
    veto_count: 0,
    fix_items: [],
    score_confidence: "high",
    profile: "product-review",
    content_type: "product-review",
    market: "us",
    target: "审计资产#v1",
    observed_at: "2026-11-12",
    upstream_version: "20.2.0",
    license: "Apache-2.0",
    catalog_version: "20.2.0",
    schema_version: "3.0",
    ...overrides,
  };
}

describe("CoreEeatBadge 徽标", () => {
  it("BLOCK 渲染显著告警且列出否决项", () => {
    const wrapper = mount(CoreEeatBadge, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "BLOCK",
          status: "DONE",
          veto_items_failed: ["CORE-EEAT-C01", "CORE-EEAT-R10"],
          veto_count: 2,
          raw_score: 97,
        }),
      },
      global: { stubs },
    });
    expect(wrapper.text()).toContain("BLOCK · 禁止送审");
    expect(wrapper.find(".el-tag").attributes("data-type")).toBe("danger");
  });

  it("FIX 渲染修复项提示", () => {
    const wrapper = mount(CoreEeatBadge, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "FIX",
          status: "DONE_WITH_CONCERNS",
          cap_applied: true,
          final_score: 59,
          veto_items_failed: ["CORE-EEAT-T04"],
          veto_count: 1,
          fix_items: [
            { id: "CORE-EEAT-T04", state: "fail", reason: "必要披露缺失" },
          ],
        }),
      },
      global: { stubs },
    });
    expect(wrapper.text()).toContain("FIX · 有修复项");
    expect(wrapper.find(".el-tag").attributes("data-type")).toBe("warning");
  });

  it("UNDECIDED/NOT_SCORED 渲染未出分提示且不含数字分数", () => {
    const wrapper = mount(CoreEeatBadge, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "UNDECIDED",
          status: "NEEDS_INPUT",
          score_state: "NOT_SCORED",
          score_confidence: "not_scored",
        }),
      },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("未评分 / 无门禁结论");
    // 不渲染通过态
    expect(text).not.toContain("SHIP");
    // 不出现数字分数（fixture 无 raw/final，不允许杜撰）
    expect(text).not.toMatch(/\b\d{1,3}\b/);
  });

  it("SHIP 标注仍需人审（不渲染自动批准）", () => {
    const wrapper = mount(CoreEeatBadge, {
      props: { coreEeat: makeCoreEeat({ raw_score: 92, final_score: 92 }) },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("SHIP · 可送审（仍需人审）");
    // 不含自动批准/发布的按钮或操作入口
    expect(text).not.toContain("立即批准");
    expect(text).not.toContain("一键发布");
    expect(text).not.toContain("自动送审");
  });

  it("runtime 不可用（BLOCKED + runtime_error）渲染审计暂不可用", () => {
    const wrapper = mount(CoreEeatBadge, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "UNDECIDED",
          status: "BLOCKED",
          score_state: "NOT_SCORED",
          score_confidence: "not_scored",
          runtime_error: "审计运行时不可用",
        }),
      },
      global: { stubs },
    });
    expect(wrapper.text()).toContain("审计暂不可用");
  });

  it("无 core_eeat 时显示未审计（不显示任何结论）", () => {
    const wrapper = mount(CoreEeatBadge, {
      props: { coreEeat: null },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("未审计");
    expect(text).not.toContain("SHIP");
    expect(text).not.toContain("BLOCK");
  });
});

describe("CoreEeatReviewPanel 审核结论面板", () => {
  it("FIX 场景可见具体修复项清单", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "FIX",
          status: "DONE_WITH_CONCERNS",
          cap_applied: true,
          final_score: 59,
          veto_items_failed: ["CORE-EEAT-T04"],
          veto_count: 1,
          fix_items: [
            {
              id: "CORE-EEAT-T04",
              state: "fail",
              reason: "关联关系必要披露缺失",
            },
            {
              id: "CORE-EEAT-C03",
              state: "partial",
              reason: "标题与正文口径不完全一致",
            },
          ],
        }),
      },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("修复项（2）");
    expect(text).toContain("CORE-EEAT-T04");
    expect(text).toContain("关联关系必要披露缺失");
    expect(text).toContain("CORE-EEAT-C03");
    expect(text).toContain("标题与正文口径不完全一致");
  });

  it("BLOCK 场景展示否决项清单", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "BLOCK",
          veto_items_failed: ["CORE-EEAT-C01", "CORE-EEAT-R10"],
          veto_count: 2,
        }),
      },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("否决项（禁止送审）");
    expect(text).toContain("CORE-EEAT-C01");
    expect(text).toContain("CORE-EEAT-R10");
  });

  it("UNDECIDED 场景展示证据缺口提示", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "UNDECIDED",
          status: "NEEDS_INPUT",
          score_state: "NOT_SCORED",
          score_confidence: "not_scored",
          gaps: [{ id: "CORE-EEAT-C02", reason: "未观察到可核验证据" }],
        }),
      },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("证据缺口（需补齐证据或人工检视）");
    expect(text).toContain("CORE-EEAT-C02");
    expect(text).toContain("未观察到可核验证据");
    expect(text).toContain("证据不充分，无法出分");
    // 不得渲染 SHIP 通过态徽标；诚实否定句可存在
    expect(text).not.toContain("SHIP ·");
    expect(text).toContain("不视为 SHIP");
  });

  it("NOT_SCORED 只显示未评分口径，不显示数字分数", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: makeCoreEeat({
          verdict: "UNDECIDED",
          status: "NEEDS_INPUT",
          score_state: "NOT_SCORED",
          score_confidence: "not_scored",
          coverage: 23,
        }),
      },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("未评分 / 无门禁结论");
    // 不出现 0 或任何分数数字冒充（fixture 无 raw/final score）
    expect(text).not.toMatch(/\b0\b/);
    expect(text).not.toMatch(/final|raw/);
  });

  it("任何结论都带诚实文案：不保证排名或 AI 引用", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: { coreEeat: makeCoreEeat({ raw_score: 88, final_score: 88 }) },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("分数仅为质检摘要，不保证排名或 AI 引用");
  });

  it("文案不含提升排名/保证被 AI 引用/权重提升等承诺", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: { coreEeat: makeCoreEeat({ raw_score: 88, final_score: 88 }) },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).not.toContain("提升排名");
    expect(text).not.toContain("保证被 AI 引用");
    expect(text).not.toContain("权重提升");
  });

  it("SHIP 显示人工审核提示，含「不会自动批准/发布」否定声明，无自动操作按钮", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: { coreEeat: makeCoreEeat({ raw_score: 88, final_score: 88 }) },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("SHIP · 可送审");
    expect(text).toContain("仍须人工审核");
    // 诚实声明：结论不会自动批准或自动发布（否定句）
    expect(text).toContain("不会自动批准或自动发布");
    // 不存在自动批准/自动发布的按钮或操作入口
    expect(text).not.toContain("立即批准");
    expect(text).not.toContain("自动送审");
    expect(text).not.toContain("确认发布");
  });

  it("高风险内容（医疗）显示仅审证据与表述，无专家字样", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: { coreEeat: makeCoreEeat({ content_type: "medical_advice" }) },
      global: { stubs },
    });
    const text = wrapper.text();
    expect(text).toContain("仅核对证据与表述");
    // 彻底无「专家」字样（验收 C：不得显示"专家已审阅"类字样）
    expect(text).not.toContain("专家");
  });

  it("高风险内容（法律/金融）同样命中仅审证据与表述", () => {
    for (const ct of ["legal", "finance"]) {
      const wrapper = mount(CoreEeatReviewPanel, {
        props: { coreEeat: makeCoreEeat({ content_type: ct }) },
        global: { stubs },
      });
      expect(wrapper.text()).toContain("仅核对证据与表述");
      expect(wrapper.text()).not.toContain("专家");
    }
  });

  it("非高风险内容不渲染高风险提示", () => {
    const wrapper = mount(CoreEeatReviewPanel, {
      props: { coreEeat: makeCoreEeat({ content_type: "product-review" }) },
      global: { stubs },
    });
    expect(wrapper.text()).not.toContain("高风险领域内容");
  });
});
