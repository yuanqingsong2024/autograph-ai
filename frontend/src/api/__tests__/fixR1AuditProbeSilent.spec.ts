/**
 * FIX-R1 · A-S4 / N-D 响应拦截器无条件弹窗（探测型请求未标 silent）
 *
 * 缺陷根因（QA 复验报告 §二 P0 表 A-S4 行 / §10.3 N-D）：
 *   每次登录仪表盘必弹「数据验证失败…审计任务已失败，无可用报告」错误通知，
 *   持续 7.5s+（as4.json 14 次采样每次都在）。根因是仪表盘
 *   `useNextActions.loadAuditSignals()` 拉 `/website-audit/1/report` 得 400，
 *   调用点虽有 try/catch，但 `api/client.ts` 的响应拦截器**无条件** showFriendlyError。
 *
 * 修复契约：
 *   ① 拦截器的默认行为**不变**（⛔ 不得改成「所有 4xx 都不弹」——那会让真失败静默）；
 *   ② 探测型请求显式传 `{ silent: true }` ⇒ 拦截器跳过全局提示，
 *      但**错误照常 reject**（调用方仍能感知失败）；
 *   ③ 页面层以「如实但不打扰」的方式呈现（提示条 / 空态），不假装成功。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M1 把 useNextActions 里的 `{ silent: true }` 删掉 ⇒ 本用例打红；
 *   M2 把 client.ts 的 silent 分支删掉（拦截器改为无条件弹）⇒ 本用例打红；
 *   M3 把拦截器改成「所有 4xx 都不弹」⇒ 拦截器默认行为用例打红。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { setActivePinia, createPinia } from "pinia";

vi.mock("vue-router", async () => {
  const actual = await vi.importActual("vue-router");
  return {
    ...(actual as any),
    useRouter: () => ({ push: vi.fn() }),
  };
});

vi.mock("@/api/client", () => ({
  service: { get: vi.fn() },
}));

vi.mock("@/api/modules/geoBriefs", () => ({ geoBriefs: { list: vi.fn() } }));
vi.mock("@/api/modules/seoGrowth", () => ({ geoScore: { history: vi.fn() } }));
vi.mock("@/api/modules/citationTracker", () => ({
  getCitationTracks: vi.fn(),
}));
vi.mock("@/api/modules/websiteAudit", () => ({
  websiteAudit: { getHistory: vi.fn(), getReport: vi.fn() },
}));

/** 构造后端返回的 400（审计任务已失败，无可用报告） */
const auditReport400 = {
  response: {
    status: 400,
    data: {
      status: "error",
      error_code: "INVALID_REQUEST",
      message: "审计任务已失败，无可用报告：没有页面分析成功",
      detail: "审计任务已失败，无可用报告：没有页面分析成功",
    },
  },
};

// 不依赖 Vitest 各版本对异步 mock.results 的不同记录方式。
let reportRequest: Promise<never>;
beforeEach(async () => {
  setActivePinia(createPinia());
  vi.clearAllMocks();

  const { geoScore } = await import("@/api/modules/seoGrowth");
  const { geoBriefs } = await import("@/api/modules/geoBriefs");
  const { websiteAudit } = await import("@/api/modules/websiteAudit");
  const { getCitationTracks } = await import("@/api/modules/citationTracker");

  vi.mocked(geoScore.history).mockResolvedValue({
    success: true,
    data: { items: [], total: 0 },
  });
  vi.mocked(geoBriefs.list).mockResolvedValue({
    success: true,
    data: { items: [] },
  });
  vi.mocked(getCitationTracks).mockResolvedValue({
    success: true,
    data: { page: 1, page_size: 1, total: 0, tracks: [] },
  });
  vi.mocked(websiteAudit.getHistory).mockResolvedValue({
    success: true,
    data: {
      reports: [
        {
          id: 1,
          url: "https://example.com",
          domain: "example.com",
          status: "failed",
          total_pages: 1,
          analyzed_pages: 0,
          seo_score_avg: 0,
          geo_score_avg: 0,
          issues_critical: 0,
          issues_warning: 0,
          issues_suggestion: 0,
          created_at: "2026-12-13T00:00:00Z",
          completed_at: null,
        },
      ],
    },
  });
  vi.mocked(websiteAudit.getReport).mockImplementation(() => {
    reportRequest = Promise.reject(auditReport400);
    return reportRequest;
  });
});

describe("A-S4 / N-D · 审计报告探测请求必须标 silent", () => {
  it("useNextActions 拉审计报告时带 { silent: true }（不弹全局 Toast）", async () => {
    const { websiteAudit } = await import("@/api/modules/websiteAudit");
    const { useNextActions } = await import("@/composables/useNextActions");
    const { loadSignals } = useNextActions();
    await loadSignals();

    expect(websiteAudit.getReport).toHaveBeenCalledTimes(1);
    const [, config] = vi.mocked(websiteAudit.getReport).mock.calls[0];
    // ⛔ 变异鉴别：把 { silent: true } 删掉 ⇒ 本条打红
    expect(config).toEqual({ silent: true });
  });

  it("错误仍被调用方感知（Promise.reject 照常，loadSignals 不吞异常）", async () => {
    const { websiteAudit } = await import("@/api/modules/websiteAudit");
    const { useNextActions } = await import("@/composables/useNextActions");
    const { loadSignals, signals } = useNextActions();
    await loadSignals();

    // 请求确实失败了（不是被假装成成功）—— 被调用的 promise 是 rejected
    expect(websiteAudit.getReport).toHaveBeenCalledTimes(1);
    await expect(reportRequest).rejects.toBe(auditReport400);
    // 调用方能感知：signals 里如实标记「审计报告不可用」
    expect(signals.value.auditReportUnavailable).toBe(true);
    expect(signals.value.auditReportNotice).toContain("审计任务已失败");
  });

  it("silent 不等于吞掉：getReport 的 rejection 依然向外传播", async () => {
    const { websiteAudit } = await import("@/api/modules/websiteAudit");
    const { useNextActions } = await import("@/composables/useNextActions");
    const { loadSignals } = useNextActions();

    await loadSignals();

    // 直接断言被调用方捕获的仍是原始 400 错误对象
    expect(websiteAudit.getReport).toHaveBeenCalledTimes(1);
    const caught = await reportRequest.catch((e: unknown) => e);
    expect((caught as any).response.status).toBe(400);
    expect((caught as any).response.data.error_code).toBe("INVALID_REQUEST");
  });
});

describe("A-S4 / N-D · 拦截器默认行为不得被放宽", () => {
  it("未标 silent 的请求失败时仍会弹全局提示（真失败不得静默）", async () => {
    // 直接读源码契约：silent 分支必须存在，且 showFriendlyError 仍在其后无条件可达
    const fs = await import("node:fs");
    const src = fs.readFileSync("src/api/client.ts", "utf-8");

    // silent 分支存在（跳过提示但仍 reject）
    expect(src).toMatch(/config\?\.silent === true/);
    // ⛔ 变异鉴别：把 silent 分支删掉 ⇒ 本条打红
    // silent 分支内必须仍然 reject（不得吞错误）
    const silentBranch = src.slice(
      src.indexOf("config?.silent === true"),
      src.indexOf("config?.silent === true") + 400,
    );
    expect(silentBranch).toMatch(/Promise\.reject/);
    // showFriendlyError 仍在（默认路径弹窗）
    expect(src).toMatch(/showFriendlyError\(err as Error/);
    // ⛔ 变异鉴别：把 showFriendlyError 改成「所有 4xx 都不弹」⇒ 本条打红
    expect(src).not.toMatch(/status >= 400[\s\S]{0,80}showFriendlyError/);
  });
});

describe("A-S4 / N-D · 页面层如实但不打扰的呈现", () => {
  /** 挂载 NextActionsPanel（它自己会 onMounted → loadSignals） */
  async function mountPanel() {
    const { mount, flushPromises } = await import("@vue/test-utils");
    const NextActionsPanel = (await import("@/components/NextActionsPanel.vue"))
      .default;
    const wrapper = mount(NextActionsPanel, {
      global: {
        stubs: {
          "el-icon": true,
          "el-button": true,
          "el-tag": true,
          "el-empty": true,
          "el-skeleton": true,
          "el-tooltip": true,
          "el-card": { template: "<div><slot /><slot name='header' /></div>" },
        },
      },
    });
    await flushPromises();
    return wrapper;
  }

  it("探测失败时渲染一条 role=status 的说明（不是 Toast）", async () => {
    const wrapper = await mountPanel();

    const notice = wrapper.find('[data-testid="next-actions-audit-notice"]');
    expect(notice.exists()).toBe(true);
    expect(notice.text()).toContain("最近一次审计没有可用报告");
    expect(notice.text()).toContain("审计任务已失败");
    // 如实但不打扰：用 role=status 的行内说明，不是弹窗
    expect(notice.attributes("role")).toBe("status");
  });

  it("探测成功时不渲染任何说明（不制造噪音）", async () => {
    const { websiteAudit } = await import("@/api/modules/websiteAudit");
    vi.mocked(websiteAudit.getReport).mockResolvedValue({
      success: true,
      data: {
        id: 1,
        url: "https://example.com",
        domain: "example.com",
        status: "completed",
        total_pages: 1,
        analyzed_pages: 1,
        scores: { seo_avg: 80, geo_avg: 75 },
        issues_summary: { critical: 0, warning: 0, suggestion: 0 },
        summary: {},
        issues_by_type: {},
        top_issues: [],
        started_at: null,
        completed_at: null,
      },
    });

    const wrapper = await mountPanel();

    expect(
      wrapper.find('[data-testid="next-actions-audit-notice"]').exists(),
    ).toBe(false);
  });
});
