/**
 * CORE-EEAT 展示渲染证据落盘
 *
 * 用真实 Vue 渲染（@vue/test-utils mount）产出 HTML 片段，写入
 * workspace/t_85ccc3f2/render-evidence/，作为「界面渲染证据」（验收 E）。
 */
import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import { mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CoreEeatReport } from "@/api/modules/geo_trusted";
import CoreEeatBadge from "@/views/GEO/components/CoreEeatBadge.vue";
import CoreEeatReviewPanel from "@/views/GEO/components/CoreEeatReviewPanel.vue";

const EVIDENCE_DIR = resolve(
  import.meta.dirname,
  "../../../../../workspace/t_85ccc3f2/render-evidence",
);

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
  template: "<span class='el-tag' data-type='{{ type }}'><slot /></span>",
};
const elAlertStub = {
  name: "ElAlert",
  props: {
    title: { type: String, default: "" },
    description: { type: String, default: "" },
    type: { type: String, default: "" },
  },
  template:
    "<div class='el-alert'><b>{{ title }}</b><p>{{ description }}</p><slot /></div>",
};
const stubs = {
  "el-tooltip": elTooltipStub,
  "el-tag": elTagStub,
  "el-alert": elAlertStub,
};

function core(overrides: Partial<CoreEeatReport> = {}): CoreEeatReport {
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

const CASES: Array<{ name: string; html: string }> = [
  {
    name: "badge-block",
    html: mount(CoreEeatBadge, {
      props: {
        coreEeat: core({
          verdict: "BLOCK",
          veto_items_failed: ["CORE-EEAT-C01", "CORE-EEAT-R10"],
          veto_count: 2,
          raw_score: 97,
        }),
      },
      global: { stubs },
    }).html(),
  },
  {
    name: "badge-fix",
    html: mount(CoreEeatBadge, {
      props: {
        coreEeat: core({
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
    }).html(),
  },
  {
    name: "badge-undecided-not-scored",
    html: mount(CoreEeatBadge, {
      props: {
        coreEeat: core({
          verdict: "UNDECIDED",
          status: "NEEDS_INPUT",
          score_state: "NOT_SCORED",
          score_confidence: "not_scored",
        }),
      },
      global: { stubs },
    }).html(),
  },
  {
    name: "badge-ship",
    html: mount(CoreEeatBadge, {
      props: { coreEeat: core({ raw_score: 92, final_score: 92 }) },
      global: { stubs },
    }).html(),
  },
  {
    name: "badge-runtime-unavailable",
    html: mount(CoreEeatBadge, {
      props: {
        coreEeat: core({
          verdict: "UNDECIDED",
          status: "BLOCKED",
          score_state: "NOT_SCORED",
          score_confidence: "not_scored",
          runtime_error: "审计运行时不可用",
        }),
      },
      global: { stubs },
    }).html(),
  },
  {
    name: "badge-none",
    html: mount(CoreEeatBadge, {
      props: { coreEeat: null },
      global: { stubs },
    }).html(),
  },
  {
    name: "panel-fix",
    html: mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: core({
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
    }).html(),
  },
  {
    name: "panel-block",
    html: mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: core({
          verdict: "BLOCK",
          veto_items_failed: ["CORE-EEAT-C01", "CORE-EEAT-R10"],
          veto_count: 2,
        }),
      },
      global: { stubs },
    }).html(),
  },
  {
    name: "panel-undecided-gaps",
    html: mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: core({
          verdict: "UNDECIDED",
          status: "NEEDS_INPUT",
          score_state: "NOT_SCORED",
          score_confidence: "not_scored",
          gaps: [{ id: "CORE-EEAT-C02", reason: "未观察到可核验证据" }],
        }),
      },
      global: { stubs },
    }).html(),
  },
  {
    name: "panel-ship-highrisk-medical",
    html: mount(CoreEeatReviewPanel, {
      props: {
        coreEeat: core({
          content_type: "medical_advice",
          raw_score: 88,
          final_score: 88,
        }),
      },
      global: { stubs },
    }).html(),
  },
];

describe("CORE-EEAT 渲染证据落盘", () => {
  it("写出全部场景的真实渲染 HTML", () => {
    mkdirSync(EVIDENCE_DIR, { recursive: true });
    const index: string[] = [
      "# CORE-EEAT 展示渲染证据（真实 Vue 渲染产物）",
      "",
    ];
    for (const c of CASES) {
      const file = `${c.name}.html`;
      writeFileSync(resolve(EVIDENCE_DIR, file), c.html, "utf8");
      index.push(`## ${c.name}`, "", "```html", c.html.trim(), "```", "");
      expect(c.html.length).toBeGreaterThan(0);
    }
    writeFileSync(resolve(EVIDENCE_DIR, "index.md"), index.join("\n"), "utf8");
    expect(CASES.length).toBe(10);
  });
});
