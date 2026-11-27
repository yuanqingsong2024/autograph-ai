/**
 * A4 / A5 回归用例（Kanban t_7a202a16）
 *
 * 设计原则：每条用例都必须**能证伪** —— 把对应修复点改坏，用例必须转红。
 * 交接文档里记录了每条的变异验证（mutation）结果。
 *
 * 分两层：
 *  A4 纯函数层 —— `src/utils/auth-expiry.ts`（无 Vue / 无 Pinia 依赖），
 *     覆盖「无 token 的 401 不算会话过期」「带 token 的 401 才算过期」
 *     「过期提示消费一次」「主动登出清空过期标记」。
 *  A4 提示层 —— `src/utils/error-handler.ts` 的 showFriendlyError 必须尊重
 *     拦截器打上的语义标记：无 token 的 401 不得渲染成「登录状态已过期」。
 *  A5 数据层 —— `src/services/dashboard-stats-service.ts` 的 getSnapshot 必须
 *     只用真实接口数据：新账号（接口全 0/空）⇒ 计数全 0 且活动为空数组，
 *     不得回落到模拟数字，也不得出现「计数 0 但有 3 条活动」。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

/* ---------------------------- A4 依赖 seam ---------------------------- */
const { serviceGetMock } = vi.hoisted(() => ({ serviceGetMock: vi.fn() }));

vi.mock("@/api/client", () => ({
  service: { get: serviceGetMock },
}));

import {
  AUTH_NOT_AUTHENTICATED,
  AUTH_SESSION_EXPIRED,
  SESSION_EXPIRED_TEXT,
  applyAuthorizationHeader,
  clearSessionExpired,
  consumeSessionExpired,
  decideUnauthorized401,
  isSessionExpiredError,
  isUnauthenticatedError,
  markSessionExpired,
  markSessionExpiredError,
  markUnauthenticatedError,
  peekSessionExpired,
  requestCarriedToken,
  subscribeSessionExpired,
} from "@/utils/auth-expiry";

/* ==================================================================== */
describe("A4 · 401 语义判别：只有「请求带了 token」才算会话过期", () => {
  it("请求未携带 Authorization → not_authenticated（不得当作登录过期）", () => {
    expect(decideUnauthorized401({ requestHadToken: false })).toBe(
      "not_authenticated",
    );
    // 变异防线：把 decideUnauthorized401 改成恒返回 "session_expired"
    //（即修复前的旧行为）时，上面这条会转红。
  });

  it("请求携带 Authorization → session_expired", () => {
    expect(decideUnauthorized401({ requestHadToken: true })).toBe(
      "session_expired",
    );
  });
});

/* ==================================================================== */
describe("A4 · requestCarriedToken：从 axios 请求头判断是否带 token", () => {
  it("无 headers / 空对象 → false", () => {
    expect(requestCarriedToken(undefined)).toBe(false);
    expect(requestCarriedToken(null)).toBe(false);
    expect(requestCarriedToken({})).toBe(false);
    expect(requestCarriedToken({ headers: {} })).toBe(false);
  });

  it("普通对象 headers（大小写不定）→ 正确识别", () => {
    expect(
      requestCarriedToken({ headers: { Authorization: "Bearer a.b.c" } }),
    ).toBe(true);
    expect(
      requestCarriedToken({ headers: { authorization: "Bearer a.b.c" } }),
    ).toBe(true);
    // 空串 / 纯空白 视为「没带」
    expect(requestCarriedToken({ headers: { Authorization: "" } })).toBe(false);
    expect(
      requestCarriedToken({ headers: { Authorization: "   " } }),
    ).toBe(false);
  });

  it("AxiosHeaders 形态（有 get()）→ 通过 get() 读取", () => {
    const axiosHeadersLike = {
      Accept: "application/json",
      get(name: string) {
        return name.toLowerCase() === "authorization"
          ? "Bearer via-get"
          : undefined;
      },
    };
    expect(requestCarriedToken({ headers: axiosHeadersLike })).toBe(true);

    const emptyHeadersLike = {
      Accept: "application/json",
      get: () => undefined,
    };
    expect(requestCarriedToken({ headers: emptyHeadersLike })).toBe(false);
  });
});

/* ==================================================================== */
describe("A4 · applyAuthorizationHeader：无 token 时显式删除陈旧 Authorization", () => {
  it("有 token → 写入 Bearer", () => {
    const headers: Record<string, unknown> = {};
    applyAuthorizationHeader(headers, "tok-1");
    expect(headers.Authorization).toBe("Bearer tok-1");
  });

  it("无 token → **删除**已存在的 Authorization（防 axios 默认头污染）", () => {
    // 模拟 axios.create() 快照了 axios.defaults.headers.common.Authorization
    const headers: Record<string, unknown> = {
      Authorization: "Bearer STALE-FROM-GLOBAL-DEFAULTS",
    };
    applyAuthorizationHeader(headers, "");
    expect(headers.Authorization).toBeUndefined();
    expect("Authorization" in headers).toBe(false);

    // 变异防线：把实现改回「有 token 才设」（无 token 时不动 header），
    // 这个断言会转红 —— 那正是陈旧 token 被带进未登录请求的路径。
  });

  it("AxiosHeaders 形态（有 set/delete）→ 走 set/delete", () => {
    const calls: string[] = [];
    const headers = {
      set: (k: string, v: unknown) => {
        calls.push(`set:${k}=${String(v)}`);
      },
      delete: (k: string) => {
        calls.push(`delete:${k}`);
      },
    };
    applyAuthorizationHeader(headers, "tok-2");
    applyAuthorizationHeader(headers, null);
    expect(calls).toEqual(["set:Authorization=Bearer tok-2", "delete:Authorization"]);
  });
});

/* ==================================================================== */
describe("A4 · 过期提示生命周期：标记一次、消费一次、主动登出清空", () => {
  beforeEach(() => {
    clearSessionExpired();
  });

  it("先标记、后订阅 → 订阅时立即补发（不漏「先标记后挂载」）", () => {
    markSessionExpired();
    const seen: string[] = [];
    const unsubscribe = subscribeSessionExpired((msg) => seen.push(msg));
    expect(seen).toEqual([SESSION_EXPIRED_TEXT]);
    unsubscribe();
  });

  it("先订阅、后标记 → 标记时立即回调（覆盖「标记晚于挂载」）", () => {
    const seen: string[] = [];
    const unsubscribe = subscribeSessionExpired((msg) => seen.push(msg));
    expect(seen).toEqual([]); // 此时还没有过期
    markSessionExpired();
    expect(seen).toEqual([SESSION_EXPIRED_TEXT]);
    unsubscribe();
  });

  it("consumeSessionExpired 只能取到一次（提示是一次性事件，不是持久状态）", () => {
    markSessionExpired();
    expect(consumeSessionExpired()).toBe(SESSION_EXPIRED_TEXT);
    // 第二次必须为空：否则用户下次打开登录页会看到一条陈旧的过期提示
    expect(consumeSessionExpired()).toBeNull();
    expect(peekSessionExpired()).toBeNull();
  });

  it("主动登出清空标记 → 后续消费拿不到过期提示", () => {
    markSessionExpired();
    clearSessionExpired();
    expect(consumeSessionExpired()).toBeNull();
  });

  it("退订后不再收到回调（防页面反复进出堆订阅/泄漏）", () => {
    const seen: string[] = [];
    const unsubscribe = subscribeSessionExpired((msg) => seen.push(msg));
    unsubscribe();
    markSessionExpired();
    expect(seen).toEqual([]);
  });
});

/* ==================================================================== */
describe("A4 · 错误标记：把 401 语义带给下游提示层", () => {
  it("markUnauthenticatedError 打上「本来就没登录」标记", () => {
    const err: Record<string, unknown> = { response: { status: 401 } };
    markUnauthenticatedError(err);
    expect(isUnauthenticatedError(err)).toBe(true);
    expect(isSessionExpiredError(err)).toBe(false);
    expect(err[AUTH_NOT_AUTHENTICATED]).toBe(true);
  });

  it("markSessionExpiredError 打上「会话确实过期」标记", () => {
    const err: Record<string, unknown> = { response: { status: 401 } };
    markSessionExpiredError(err);
    expect(isSessionExpiredError(err)).toBe(true);
    expect(isUnauthenticatedError(err)).toBe(false);
    expect(err[AUTH_SESSION_EXPIRED]).toBe(true);
  });

  it("未打标记的普通错误 → 两个判定都为 false（不影响既有 401 处理）", () => {
    const err = { response: { status: 401 } };
    expect(isUnauthenticatedError(err)).toBe(false);
    expect(isSessionExpiredError(err)).toBe(false);
  });

  it("非对象错误不抛异常（标记函数对任何输入都安全）", () => {
    expect(() => markUnauthenticatedError(null)).not.toThrow();
    expect(() => markSessionExpiredError("boom")).not.toThrow();
    expect(isUnauthenticatedError(null)).toBe(false);
  });
});

/* ==================================================================== */
/* A4 提示层：showFriendlyError 必须尊重语义标记                          */
/* ==================================================================== */
const { elMessageMock, elNotificationMock } = vi.hoisted(() => ({
  elMessageMock: vi.fn(),
  elNotificationMock: vi.fn(),
}));

vi.mock("element-plus", () => ({
  ElMessage: elMessageMock,
  ElNotification: elNotificationMock,
  ElMessageBox: { confirm: vi.fn() },
}));

describe("A4 · showFriendlyError：无 token 的 401 不得说成「登录状态已过期」", () => {
  /** 取出这次调用里所有展示文案（toast + notification） */
  function shownText(): string {
    const parts: string[] = [];
    for (const call of elMessageMock.mock.calls) {
      parts.push(JSON.stringify(call[0]));
    }
    for (const call of elNotificationMock.mock.calls) {
      parts.push(JSON.stringify(call[0]));
    }
    return parts.join("\n");
  }

  beforeEach(() => {
    elMessageMock.mockClear();
    elNotificationMock.mockClear();
    clearSessionExpired();
  });

  it("无 token 的 401（已打 not_authenticated 标记）→ 不出现「登录状态已过期」", async () => {
    const { showFriendlyError } = await import("@/utils/error-handler");
    const err = markUnauthenticatedError({
      response: { status: 401, data: { detail: "请先登录" } },
    });

    showFriendlyError(err, { context: "请求", showActions: false });

    const text = shownText();
    expect(text).not.toContain("登录状态已过期");
    expect(text).not.toContain("您的登录状态已过期");
    // 但仍要有可理解的提示（不能说成过期，也不能完全静默让用户困惑）
    expect(text).toContain("请先登录");

    // 变异防线：去掉 error-handler 里对 isUnauthenticatedError 的判断
    //（回到「按 HTTP 状态码 401 一律映射 AUTH_EXPIRED」）时，此断言转红。
  });

  it("会话确实过期的 401（已打 session_expired 标记）→ 提示已由横幅承载，此处静默", async () => {
    const { showFriendlyError } = await import("@/utils/error-handler");
    const err = markSessionExpiredError({
      response: { status: 401, data: { detail: "请先登录" } },
    });

    showFriendlyError(err, { context: "请求", showActions: false });

    // 不弹 toast / notification：避免与登录页常驻横幅重复出现同一条过期信息
    expect(elMessageMock).not.toHaveBeenCalled();
    expect(elNotificationMock).not.toHaveBeenCalled();
  });

  it("对照：未打标记的 401 仍按既有 AUTH_EXPIRED 处理（不得把过期提示整体删掉）", async () => {
    const { showFriendlyError } = await import("@/utils/error-handler");

    showFriendlyError(
      { response: { status: 401, data: { detail: "请先登录" } } },
      { context: "请求", showActions: false },
    );

    // A4 红线：「确有过期会话时仍要出现过期提示」—— 这里保证没有把提示一刀切掉。
    expect(shownText()).toContain("登录状态已过期");
  });
});

/* ==================================================================== */
/* A5 数据层                                                             */
/* ==================================================================== */

/** 造一个「全新账号」的后端响应矩阵：三个列表接口 total=0 / items=[] */
function stubEmptyAccount() {
  serviceGetMock.mockImplementation((url: string) => {
    if (url === "/data-collection/list") {
      return Promise.resolve({
        status: "success",
        data: { items: [], total: 0, page: 1, size: 5, pages: 1 },
      });
    }
    if (url === "/ai-generation/list") {
      return Promise.resolve({
        success: true,
        data: { items: [], total: 0, page: 1, page_size: 5 },
      });
    }
    if (url === "/publishing/list") {
      return Promise.resolve({
        success: true,
        data: { items: [], total: 0, page: 1, size: 5 },
      });
    }
    if (url === "/ai-generation/stats") {
      return Promise.resolve({
        success: true,
        data: { total: 0, totalGenerated: 0, completed: 0, today: 0, success_rate: 0 },
      });
    }
    if (url === "/publishing/stats") {
      return Promise.resolve({
        success: true,
        data: { totalPublished: 0, total: 0, successRate: 0, platforms: [] },
      });
    }
    if (url === "/configs/overview") {
      return Promise.resolve({
        success: true,
        data: { platforms: { total: 8, configured: 0, enabled: 0 } },
      });
    }
    if (url === "/statistics/growth") {
      return Promise.resolve({
        success: true,
        data: {
          content_generation: { week_growth: 0, week_count: 0 },
          publishing: { week_growth: 0, week_count: 0 },
          data_collection: { week_growth: 0, week_count: 0 },
        },
      });
    }
    return Promise.reject(new Error(`unexpected url: ${url}`));
  });
}

describe("A5 · 全新账号：计数全 0 且最近活动为空（不得出现 mock）", () => {
  beforeEach(() => {
    serviceGetMock.mockReset();
  });

  it("三个计数全为真实 0，最近活动为空数组", async () => {
    stubEmptyAccount();
    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );

    const snapshot = await DashboardStatsService.getSnapshot({ activityLimit: 5 });

    expect(snapshot.stats.totalCollectedData).toBe(0);
    expect(snapshot.stats.totalGeneratedContent).toBe(0);
    expect(snapshot.stats.totalPublishedContent).toBe(0);
    expect(snapshot.stats.todayDataCollection).toBe(0);

    // 核心断言：不得再出现改动前那 3 条硬编码活动
    expect(snapshot.activities).toEqual([]);
    // 变异防线：把 recentActivities 初值改回 3 条 mock，或在 getSnapshot 里
    // 回落 getFallbackStats()，上面两条会转红。
  });

  it("新账号不得出现「计数 0 但有活动」的自相矛盾", async () => {
    stubEmptyAccount();
    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );

    const { stats, activities } = await DashboardStatsService.getSnapshot();

    const totalCount =
      stats.totalCollectedData + stats.totalGeneratedContent + stats.totalPublishedContent;
    // 同口径不变式：计数为 0 ⇔ 没有活动
    if (totalCount === 0) {
      expect(activities).toHaveLength(0);
    }
  });

  it("不得在接口全 0 时返回模拟数字（getFallbackStats 的 800-1300 等）", async () => {
    stubEmptyAccount();
    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );

    const { stats } = await DashboardStatsService.getSnapshot();

    // 改动前 getFallbackStats() 会给出采集 800-1300 / 生成 300-500 / 发布 500-800
    expect(stats.totalCollectedData).toBeLessThan(100);
    expect(stats.totalGeneratedContent).toBeLessThan(100);
    expect(stats.totalPublishedContent).toBeLessThan(100);
  });
});

describe("A5 · 有真实数据的账号：计数来自接口 total，活动来自同接口 items", () => {
  beforeEach(() => {
    serviceGetMock.mockReset();
  });

  it("采集 2 条 → 计数 2，且活动里能对上这两条（同口径）", async () => {
    serviceGetMock.mockImplementation((url: string) => {
      if (url === "/data-collection/list") {
        // 注意：getSnapshot 会为「今日新增」再请求一次，带 start_date
        return Promise.resolve({
          status: "success",
          data: {
            items: [
              {
                id: 7,
                title: "探针采集A",
                source: "weibo",
                created_at: "2026-11-26 23:02:19.006729",
              },
              {
                id: 8,
                title: "探针采集B",
                source: "zhihu",
                created_at: "2026-11-23 23:02:19.006729",
              },
            ],
            total: 2,
            page: 1,
            size: 5,
            pages: 1,
          },
        });
      }
      return Promise.resolve({ success: true, data: { items: [], total: 0 } });
    });

    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );
    const { stats, activities } = await DashboardStatsService.getSnapshot({
      activityLimit: 5,
    });

    expect(stats.totalCollectedData).toBe(2);
    expect(activities).toHaveLength(2);
    expect(activities.map((a) => a.type)).toEqual([
      "data_collection",
      "data_collection",
    ]);
    // 采集「存在即已完成」：不得把成功采集显示成「处理中」
    expect(activities.every((a) => a.status === "success")).toBe(true);
  });

  it("按时间倒序：较新的活动排在前面", async () => {
    serviceGetMock.mockImplementation((url: string) => {
      if (url === "/ai-generation/list") {
        return Promise.resolve({
          success: true,
          data: {
            items: [
              { id: 1, title: "新文章", created_at: "2026-11-26 12:00:00", word_count: 10 },
              { id: 2, title: "旧文章", created_at: "2026-11-20 12:00:00", word_count: 10 },
            ],
            total: 2,
          },
        });
      }
      return Promise.resolve({ success: true, data: { items: [], total: 0 } });
    });

    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );
    const { activities } = await DashboardStatsService.getSnapshot({ activityLimit: 5 });

    expect(activities).toHaveLength(2);
    expect(activities[0].title).toContain("新文章");
    expect(activities[1].title).toContain("旧文章");
  });
});

describe("A5 · 接口失败时保持真实空态（不造数、不抛给页面）", () => {
  beforeEach(() => {
    serviceGetMock.mockReset();
  });

  it("全部接口 500 → 计数 0、活动空、degraded=true", async () => {
    serviceGetMock.mockRejectedValue(new Error("500"));
    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );

    const snapshot = await DashboardStatsService.getSnapshot();

    expect(snapshot.stats.totalCollectedData).toBe(0);
    expect(snapshot.stats.totalGeneratedContent).toBe(0);
    expect(snapshot.stats.totalPublishedContent).toBe(0);
    expect(snapshot.activities).toEqual([]);
    expect(snapshot.degraded).toBe(true);
  });

  it("接口全 0 时不得用 Math.random 造 pendingPublish / 增长率", async () => {
    stubEmptyAccount();
    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );

    const { stats } = await DashboardStatsService.getSnapshot();

    expect(stats.pendingPublish).toBe(0);
    expect(stats.dataGrowth).toBe(0);
    expect(stats.contentGrowth).toBe(0);
    expect(stats.publishGrowth).toBe(0);
    // 变异防线：恢复 `Math.floor(Math.random() * 10)` 造 pendingPublish 时转红。
  });
});

describe("A5 · utcDayStart：今日新增按 UTC 日界（与后端 naive UTC 存储对齐）", () => {
  it("取 UTC 当日零点、格式为 'YYYY-MM-DD HH:MM:SS'", async () => {
    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );

    // 固定时刻：UTC 2026-11-26 23:02 ⇒ 日界应为 2026-11-26 00:00:00
    // 若误用本地时区（CST=UTC+8）会算成 2026-11-27，今日新增口径就错了。
    const fixed = new Date("2026-11-26T23:02:19.000Z");
    expect(DashboardStatsService.utcDayStart(fixed)).toBe("2026-11-26 00:00:00");
  });
});

describe("A5 · 今日新增采集来自真实 start_date 过滤（不再硬编码 0）", () => {
  beforeEach(() => {
    serviceGetMock.mockReset();
  });

  it("带 start_date 的那次请求返回 total=1 ⇒ todayDataCollection = 1", async () => {
    const requestedParams: Array<Record<string, unknown>> = [];
    serviceGetMock.mockImplementation(
      (url: string, config?: { params?: Record<string, unknown> }) => {
        if (url === "/data-collection/list") {
          requestedParams.push(config?.params ?? {});
          // 带 start_date 的请求（今日新增）返回 1；不带的全量请求返回 2
          const isToday = Boolean(config?.params?.start_date);
          return Promise.resolve({
            status: "success",
            data: {
              items: isToday
                ? [{ id: 7, title: "今天的采集", source: "weibo", created_at: "2026-11-27 01:00:00" }]
                : [
                    { id: 7, title: "今天的采集", source: "weibo", created_at: "2026-11-27 01:00:00" },
                    { id: 8, title: "前天的采集", source: "zhihu", created_at: "2026-11-25 01:00:00" },
                  ],
              total: isToday ? 1 : 2,
            },
          });
        }
        return Promise.resolve({ success: true, data: { items: [], total: 0 } });
      },
    );

    const { DashboardStatsService } = await import(
      "@/services/dashboard-stats-service"
    );
    const { stats } = await DashboardStatsService.getSnapshot();

    expect(stats.totalCollectedData).toBe(2);
    expect(stats.todayDataCollection).toBe(1);
    // 变异防线：把 todayDataCollection 改回硬编码 0 时，上面这条转红。
    // 同时确认真的发了带 start_date 的请求（不是本地瞎算）
    expect(
      requestedParams.some((p) => typeof p.start_date === "string"),
    ).toBe(true);
  });
});
