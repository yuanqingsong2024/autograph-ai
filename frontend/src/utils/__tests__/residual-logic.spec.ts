/**
 * FE-R1d · 逻辑/状态组回归用例（A-S4 / A-G5 / D-G8 / N1 / N5 / A-S5·A-G6 / B-G1）
 *
 * 每个 describe 对应卡上一条缺陷，断言**修复后的契约**（对缺陷有鉴别力）：
 * 把修复改回缺陷写法时，对应用例必须变红。
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";

// ============================================================================
// B-G1 · CPU 使用率口径唯一（同一指标只出现一次、精度一致）
// ============================================================================
import {
  CPU_PRECISION,
  formatCpuPercent,
  cpuBarPercent,
} from "@/utils/cpu-metric";

describe("B-G1 · CPU 使用率单一口径", () => {
  it("文字统一一位小数（1.1% 而不是 1%）", () => {
    expect(CPU_PRECISION).toBe(1);
    expect(formatCpuPercent(1.1)).toBe("1.1%");
    expect(formatCpuPercent(2.8)).toBe("2.8%");
  });

  it("进度条取原值不做四舍五入（否则会并列 1.1% 与 1%）", () => {
    expect(cpuBarPercent(1.1)).toBe(1.1);
    expect(cpuBarPercent(2.8)).toBe(2.8);
  });

  it("无值时回落 '-'，不伪造 0%", () => {
    expect(formatCpuPercent(null)).toBe("-");
    expect(formatCpuPercent(undefined)).toBe("-");
    expect(formatCpuPercent("abc")).toBe("-");
  });

  it("SystemMonitor 的 CPU 进度条不显示数字（杜绝第二处精度）", () => {
    // 缺陷：文字 toFixed(1) 显示 1.1%，el-progress 默认 show-text 显示 1%。
    // 只要 CPU 的 el-progress 没有 show-text=false，同一指标就并列两个数字。
    const source = readFileSync(
      resolve(__dirname, "../../components/SystemMonitor.vue"),
      "utf8",
    );
    const cpuBlock = source.slice(
      source.indexOf("CPU 使用率"),
      source.indexOf("内存使用"),
    );
    expect(cpuBlock).toContain(':show-text="false"');
  });
});

// ============================================================================
// N5 · 路由切换不残留上一页内容
// ============================================================================
import {
  VIEW_TRANSITION_MAX_MS,
  resolveCachedViews,
  isRouteCacheable,
} from "@/utils/view-cache";

describe("N5 · 视图缓存只认路由显式声明", () => {
  it("未声明 meta.keepAlive 的页面不进缓存（每次都新建实例）", () => {
    // 缺陷：Layout 里硬编码 ["Dashboard", ...]，而视图全是 index.vue、没有 SFC name，
    // 名单永远命中不了 ⇒ 缓存边界变成「有时缓存有时不缓存」⇒ 偶发残留上一页内容。
    const routes = [
      { path: "/dashboard", name: "Dashboard", meta: { title: "仪表盘" } },
      { path: "/creation", name: "Creation", meta: { title: "创作中心" } },
    ];
    expect(resolveCachedViews(routes)).toEqual([]);
    expect(isRouteCacheable(routes[0])).toBe(false);
  });

  it("显式声明 meta.keepAlive 的路由才进缓存名单", () => {
    const routes = [
      { path: "/a", name: "RouteA", meta: { keepAlive: true } },
      { path: "/b", name: "RouteB", meta: {} },
      { path: "/c", name: "RouteC", meta: { keepAlive: true, keepAliveName: "CName" } },
    ];
    expect(resolveCachedViews(routes)).toEqual(["RouteA", "CName"]);
  });

  it("路由表为空 / 未定义时不抛错且不缓存", () => {
    expect(resolveCachedViews(undefined)).toEqual([]);
    expect(resolveCachedViews([])).toEqual([]);
  });

  it("视图切换动画有显式时长上限（out-in 不会无限等待）", () => {
    // 缺陷：mode="out-in" 没有时长上限，出栈动画丢 transitionend 后新页面被一直挡在门外
    expect(VIEW_TRANSITION_MAX_MS).toBeGreaterThan(0);
    expect(VIEW_TRANSITION_MAX_MS).toBeLessThanOrEqual(500);
    const source = readFileSync(
      resolve(__dirname, "../../layout/Layout.vue"),
      "utf8",
    );
    expect(source).toContain(":duration=\"VIEW_TRANSITION_MAX_MS\"");
    // 硬编码组件名名单必须已经不存在
    expect(source).not.toContain('"SeoOptimize"');
  });
});

// ============================================================================
// D-G8 · 顶部「AI生成」计数器点击跳转列表页
// ============================================================================
import {
  NAVBAR_COUNTER_TARGETS,
  resolveCounterTarget,
  counterAriaLabel,
} from "@/utils/navbar-counters";

describe("D-G8 · 计数器跳转目标", () => {
  it("AI生成 → 内容库的生成内容列表", () => {
    expect(resolveCounterTarget("aiGeneration")).toEqual({
      path: "/content-library",
      query: { type: "generated" },
    });
  });

  it("已发布 → 内容库的已发布列表", () => {
    expect(resolveCounterTarget("published").query).toEqual({
      type: "published",
    });
  });

  it("三个计数器都有目标，不存在死块", () => {
    for (const key of ["aiGeneration", "published", "drafts"] as const) {
      expect(NAVBAR_COUNTER_TARGETS[key].path).toBeTruthy();
    }
  });

  it("无障碍名说明「点了会去哪」", () => {
    expect(counterAriaLabel("aiGeneration", "AI生成")).toContain("生成内容");
    expect(counterAriaLabel("published", "已发布")).toContain("已发布内容");
  });

  it("Navbar 计数器绑定了点击处理（不再只弹 Tooltip）", () => {
    const source = readFileSync(
      resolve(__dirname, "../../layout/components/Navbar.vue"),
      "utf8",
    );
    expect(source).toContain("@click=\"goCounter('aiGeneration')\"");
    expect(source).toContain("role=\"button\"");
  });
});

// ============================================================================
// N1 · 追踪总数与追踪器列表条数一致
// ============================================================================
import { resolveTrackerTotal } from "@/utils/tracker-count";

describe("N1 · 追踪总数与列表一致", () => {
  it("后端 total 漏算为 0 但列表有 1 行 ⇒ 总数取 1（不出现「有 1 行却说 0 个」）", () => {
    expect(resolveTrackerTotal({ trackers: [{ id: 1 }], total: 0 })).toBe(1);
  });

  it("后端 total 正确时按 total", () => {
    expect(resolveTrackerTotal({ trackers: [{ id: 1 }], total: 7 })).toBe(7);
  });

  it("total 缺失时回落列表长度", () => {
    expect(resolveTrackerTotal({ trackers: [{ id: 1 }, { id: 2 }] })).toBe(2);
  });

  it("裸数组响应也能算对", () => {
    expect(resolveTrackerTotal([{ id: 1 }])).toBe(1);
  });

  it("空列表 + 无 total ⇒ 0", () => {
    expect(resolveTrackerTotal({ trackers: [] })).toBe(0);
    expect(resolveTrackerTotal(null)).toBe(0);
  });
});

// ============================================================================
// A-S5 / A-G6 · 内容质量分来自真实接口，不写死 85
// ============================================================================
import {
  mapAuditResponseToQuality,
  qualityScoreText,
} from "@/utils/content-quality";

describe("A-S5 / A-G6 · 内容质量分取自接口真实字段", () => {
  it("接口给分就原样用（不再恒定 85）", () => {
    expect(mapAuditResponseToQuality({ score: 62 }).score).toBe(62);
    expect(mapAuditResponseToQuality({ score: 91 }).score).toBe(91);
  });

  it("接口没给分 ⇒ null（绝不回落成常量）", () => {
    expect(mapAuditResponseToQuality({}).score).toBeNull();
    expect(mapAuditResponseToQuality(null).score).toBeNull();
  });

  it("越界脏值不静默裁剪成看似合理的分数", () => {
    expect(mapAuditResponseToQuality({ score: 850 }).score).toBeNull();
    expect(mapAuditResponseToQuality({ score: -5 }).score).toBeNull();
    expect(mapAuditResponseToQuality({ score: "85" }).score).toBeNull();
  });

  it("兼容 BaseResponse 信封", () => {
    expect(mapAuditResponseToQuality({ data: { score: 44 } }).score).toBe(44);
  });

  it("issues 逐条映射且丢弃空文案", () => {
    const q = mapAuditResponseToQuality({
      score: 70,
      issues: [
        { id: 1, priority: "low", message: "内容质量良好" },
        { id: 2, priority: "high", message: "" },
      ],
    });
    expect(q.issues).toHaveLength(1);
    expect(q.issues[0].message).toBe("内容质量良好");
  });

  it("无分数时展示文案不给假数字", () => {
    expect(qualityScoreText(null)).not.toMatch(/\d/);
  });

  it("Workspace 源码里不存在写死的 score: 85", () => {
    // 缺陷：handleProcess 里 `score: 85` 对 4 段全文与 1 行短文本恒定。
    const source = readFileSync(
      resolve(__dirname, "../../views/Workspace/index.vue"),
      "utf8",
    );
    expect(source).not.toMatch(/score:\s*85\b/);
    // 且必须真的调用了审核接口
    expect(source).toContain("processContent");
    expect(source).toContain("mapAuditResponseToQuality");
  });
});

// ============================================================================
// A-G5 · 就绪状态只取决于真实配置
// ============================================================================
import {
  isWorkflowReady,
  workflowStatusText,
  workflowMissingHint,
} from "@/utils/workflow-readiness";

describe("A-G5 · 工作流就绪与真实配置一致", () => {
  it("模型 0/0 且无 API ⇒ 不就绪（不显示「GEO 工作流就绪」）", () => {
    expect(isWorkflowReady({ aiModels: { hasDefault: false }, apiServices: { configured: 0 } })).toBe(false);
    expect(isWorkflowReady(null)).toBe(false);
    expect(isWorkflowReady(undefined)).toBe(false);
  });

  it("只有 API 没默认模型 ⇒ 不就绪", () => {
    expect(isWorkflowReady({ aiModels: { hasDefault: false }, apiServices: { configured: 2 } })).toBe(false);
  });

  it("只有默认模型没 API ⇒ 不就绪", () => {
    expect(isWorkflowReady({ aiModels: { hasDefault: true }, apiServices: { configured: 0 } })).toBe(false);
  });

  it("配置齐全 ⇒ 就绪", () => {
    expect(isWorkflowReady({ aiModels: { hasDefault: true }, apiServices: { configured: 1 } })).toBe(true);
  });

  it("就绪判据只吃配置对象——工作流推进度不得抬高状态", () => {
    // 缺陷：上一版把「填了关键词 / 选了平台」也算成就绪，采集一开始就翻。
    // 签名里没有任何工作流进度入参 ⇒ 结构上不可能被推进度影响。
    expect(isWorkflowReady.length).toBe(1);
  });

  it("文案：未就绪绝不出现「就绪」二字", () => {
    expect(workflowStatusText(false)).not.toContain("就绪");
    expect(workflowStatusText(true)).toContain("就绪");
  });

  it("未就绪时给出可见的「缺什么」提示", () => {
    const hint = workflowMissingHint({ aiModels: { hasDefault: false }, apiServices: { configured: 0 } });
    expect(hint).toContain("默认 AI 模型");
    expect(hint).toContain("API 服务");
  });
});

// ============================================================================
// A-S4 · Toast 只存活当前会话 + 文案不含 [object Object]
// ============================================================================
const { notificationMock, messageMock } = vi.hoisted(() => ({
  notificationMock: vi.fn(),
  messageMock: vi.fn(),
}));

vi.mock("element-plus", () => ({
  ElMessage: Object.assign(messageMock, { closeAll: vi.fn() }),
  ElMessageBox: { confirm: vi.fn(), alert: vi.fn() },
  ElNotification: notificationMock,
}));
vi.mock("@/utils/planNames", () => ({ getPlanName: vi.fn(() => "测试套餐") }));
vi.mock("@/utils/auth-expiry", () => ({
  isSessionExpiredError: vi.fn(() => false),
  isUnauthenticatedError: vi.fn(() => false),
  markSessionExpired: vi.fn(),
  markUnauthenticatedError: vi.fn((e: unknown) => e),
}));

import {
  MAX_NOTICE_LIFETIME_MS,
  closeAllErrorNotifications,
  getNoticeEpoch,
  sanitizeNoticeText,
  showFriendlyError,
  startNotificationSession,
} from "@/utils/error-handler";

/** 造一个带操作建议（走 ElNotification 分支）的业务错误 */
function makeNotificationReturningHandle() {
  notificationMock.mockReturnValue({ close: vi.fn() });
}

describe("A-S4 · Toast 只存活当前会话", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    closeAllErrorNotifications();
    makeNotificationReturningHandle();
  });

  it("提示有硬性最长存活时间（不会挂 15 秒还不走）", () => {
    expect(MAX_NOTICE_LIFETIME_MS).toBeGreaterThan(0);
    expect(MAX_NOTICE_LIFETIME_MS).toBeLessThanOrEqual(15000);
  });

  it("会话切换会作废上一个会话的提示（世代递增）", () => {
    const before = getNoticeEpoch();
    startNotificationSession();
    expect(getNoticeEpoch()).toBe(before + 1);
  });

  it("会话切换时，上个会话遗留的提示被关闭", () => {
    showFriendlyError({ response: { status: 400, data: { detail: "审计任务已失败" } } }, {
      context: "数据采集",
    });
    const handle = notificationMock.mock.results[0].value;
    expect(handle.close).not.toHaveBeenCalled();

    startNotificationSession();

    // 上个会话的提示必须被关掉，不能带到新会话
    expect(handle.close).toHaveBeenCalled();
  });

  it("切页后提示被清除（路由切换调用 closeAllErrorNotifications）", () => {
    showFriendlyError({ response: { status: 400, data: { detail: "采样失败" } } }, {
      context: "采样",
    });
    const handle = notificationMock.mock.results[0].value;
    expect(closeAllErrorNotifications()).toBeGreaterThan(0);
    expect(handle.close).toHaveBeenCalled();
  });
});

describe("A-S4 · 文案不含 [object Object]", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    closeAllErrorNotifications();
    makeNotificationReturningHandle();
  });

  it("sanitizeNoticeText 把占位换成可读文案", () => {
    expect(sanitizeNoticeText("数据验证失败 [object Object]")).not.toContain("[object Object]");
    expect(sanitizeNoticeText("数据验证失败 [object Object]")).toContain("错误详情无法解析");
  });

  it("detail 是对象时最终文案不出现 [object Object]", () => {
    showFriendlyError(
      {
        response: {
          status: 422,
          // detail 为对象：直接 String() 就会变成 "[object Object]"
          data: { detail: { task: "audit", reason: "审计任务已失败" } },
        },
      },
      { context: "数据验证" },
    );
    const opts = notificationMock.mock.calls[0][0];
    expect(opts.message).not.toContain("[object Object]");
    // 可读内容仍要在（不能为了不出现占位就把详情吞掉）
    expect(opts.message).toContain("审计任务已失败");
  });

  it("无操作建议分支（ElMessage）同样不出现 [object Object]", () => {
    showFriendlyError(
      { response: { status: 500, data: { detail: { a: 1 } } } },
      { context: "", showActions: false },
    );
    const opts = messageMock.mock.calls[0][0];
    expect(opts.message).not.toContain("[object Object]");
  });

  it("旧会话发起、新会话才回来的错误不再弹提示（request 拦截器按世代丢弃）", async () => {
    // 根因现场：旧会话的请求在登录完成后才失败 ⇒ 错误被渲染到新会话页面。
    // 契约：请求发起时记录世代，响应时世代已变 ⇒ 整条提示都不渲染。
    const { createPinia, setActivePinia } = await import("pinia");
    setActivePinia(createPinia());
    const { service } = await import("@/utils/request");

    const staleEpoch = getNoticeEpoch();
    // 模拟「期间发生了登录 / 换号」：世代 +1，旧世代作废
    startNotificationSession();
    expect(getNoticeEpoch()).not.toBe(staleEpoch);

    const config = { url: "/demo", noticeEpoch: staleEpoch } as never;
    const handler = (service.interceptors.response as never as {
      handlers: Array<{ rejected: (e: unknown) => unknown }>;
    }).handlers[0].rejected;

    await expect(
      Promise.resolve(
        handler({
          config,
          message: "boom",
          response: { status: 500, data: { detail: "审计任务已失败" } },
        }),
      ),
    ).rejects.toBeTruthy();

    // 关键断言：旧会话的错误**没有**渲染成任何提示
    expect(notificationMock).not.toHaveBeenCalled();
    expect(messageMock).not.toHaveBeenCalled();
  });
});
