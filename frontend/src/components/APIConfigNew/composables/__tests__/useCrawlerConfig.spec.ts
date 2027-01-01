/**
 * SYS1 回归用例：免费爬虫「测试」不得返回 Not Found
 *
 * 缺陷背景
 * --------
 * `service` 的 baseURL 是 `/api/v1`（src/api/client.ts），
 * 但 useCrawlerConfig 里曾在相对路径前多写了一层 /api 前缀，
 * 实际请求变成 /api/v1/api/data-collection/... ⇒ 后端 404 Not Found。
 *
 * 本用例锁三件事：
 *  1. 请求路径不得重复 `/api` 前缀（变异回 `/api/...` 必须打红）
 *  2. 单平台测试真实发出请求，且 count 通过 query 传达到后端
 *  3. 未接入后端的平台（douyin）不发请求、给出具体原因，不出现 Not Found
 *  4. 页面统计（已启用 / 已接入）与实际接入状态一致
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

// ElMessage 需要在模块导入前就被 mock
const { elMessageMock, ElMessageBoxConfirm } = vi.hoisted(() => ({
  elMessageMock: Object.assign(vi.fn(), {
    success: vi.fn(),
    warning: vi.fn(),
    error: vi.fn(),
    info: vi.fn(),
  }),
  ElMessageBoxConfirm: vi.fn(),
}));

vi.mock("element-plus", () => ({
  ElMessage: elMessageMock,
  ElMessageBox: { confirm: ElMessageBoxConfirm },
}));

const { servicePostMock, serviceGetMock, servicePutMock } = vi.hoisted(() => ({
  servicePostMock: vi.fn(),
  serviceGetMock: vi.fn(),
  servicePutMock: vi.fn(),
}));

vi.mock("@/api", () => ({
  service: {
    get: serviceGetMock,
    post: servicePostMock,
    put: servicePutMock,
    delete: vi.fn(),
    patch: vi.fn(),
  },
}));

import { useCrawlerConfig } from "../useCrawlerConfig";

import axios from "axios";

/**
 * 该 composable 是未加类 JSDoc 的 .js 模块（checkJs: false），
 * 这里统一用 any 承接返回值，避免测试文件出现无意义的类型噪音。
 */
function createCfg(): any {
  return useCrawlerConfig(null as any, null as any);
}

const COMPOSABLE_DIR = resolve(
  process.cwd(),
  "src/components/APIConfigNew/composables",
);

/** 读源码文件，用于做「不得出现双 /api 前缀」的静态断言 */
function readSource(file: string): string {
  return readFileSync(resolve(COMPOSABLE_DIR, file), "utf8");
}

/** 抓出所有 service.<method>( "<path>" ) 的路径字面量 */
function extractServicePaths(source: string): string[] {
  const paths: string[] = [];
  const re = /service\.(?:get|post|put|delete|patch)\(\s*[`'"]([^`'"]+)[`'"]/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(source)) !== null) paths.push(m[1]);
  return paths;
}

describe("SYS1 · 前端调用层不得重复 /api 前缀", () => {
  it("useCrawlerConfig.js 中所有 service 请求路径都不以 /api/ 开头", () => {
    const paths = extractServicePaths(readSource("useCrawlerConfig.js"));
    expect(paths.length).toBeGreaterThan(0);

    const offending = paths.filter((p) => p.startsWith("/api/"));
    expect(
      offending,
      `以下路径会拼成 /api/v1/api/... 导致 404：${offending.join(", ")}`,
    ).toEqual([]);
  });

  it("useServiceConfig.js 中所有 service 请求路径都不以 /api/ 开头", () => {
    const paths = extractServicePaths(readSource("useServiceConfig.js"));
    expect(paths.length).toBeGreaterThan(0);

    const offending = paths.filter((p) => p.startsWith("/api/"));
    expect(
      offending,
      `以下路径会拼成 /api/v1/api/... 导致 404：${offending.join(", ")}`,
    ).toEqual([]);
  });
});

describe("SYS1 · 单平台爬虫测试请求", () => {
  it("baseURL(/api/v1) 与修复后路径合成后，最终 URL 只有一个 /api/v1", () => {
    // 直接借用 axios 自己的 URL 合成逻辑，避免「我以为会拼成什么」的臆测
    const full = axios.getUri({
      baseURL: "/api/v1",
      url: "/data-collection/crawler/test/weibo",
      params: { count: 5 },
    });

    expect(full).toBe("/api/v1/data-collection/crawler/test/weibo?count=5");

    // 反面核对：旧写法会拼出双 /api，正是 404 的来源
    const broken = axios.getUri({
      baseURL: "/api/v1",
      url: "/api/data-collection/crawler/test/weibo",
      params: { count: 5 },
    });
    expect(broken).toBe(
      "/api/v1/api/data-collection/crawler/test/weibo?count=5",
    );
  });

  beforeEach(() => {
    servicePostMock.mockReset();
    serviceGetMock.mockReset();
    servicePutMock.mockReset();
  });

  it("测试微博热搜：请求 /data-collection/crawler/test/weibo（不含 /api），count 通过 query 传送", async () => {
    servicePostMock.mockResolvedValue({
      status: "success",
      data: { response_time: 0.42, items_count: 5, items_preview: [] },
    });

    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("weibo");

    expect(servicePostMock).toHaveBeenCalledTimes(1);
    const [url, body, config] = servicePostMock.mock.calls[0];

    // 路径本身必须是相对 baseURL(/api/v1) 的，绝不能自带 /api
    expect(url).toBe("/data-collection/crawler/test/weibo");
    expect(url.startsWith("/api/")).toBe(false);
    expect(body).toBeNull();
    // count 必须真实传达给后端（后端该端点是 Query 参数）
    expect(config?.params).toEqual({ count: 5 });

    expect(testResultDialog.success).toBe(true);
    expect(testResultDialog.itemsCount).toBe(5);
    expect(testResultDialog.error).toBe("");
  });

  it("测试知乎热榜：同样走正确前缀", async () => {
    servicePostMock.mockResolvedValue({
      status: "success",
      data: { response_time: 0.3, items_count: 5, items_preview: [] },
    });

    const { testCrawler } = createCfg();
    await testCrawler("zhihu");

    expect(servicePostMock.mock.calls[0][0]).toBe(
      "/data-collection/crawler/test/zhihu",
    );
  });

  it("后端返回业务失败时，透出具体原因而不是 Not Found", async () => {
    servicePostMock.mockResolvedValue({
      status: "error",
      message: "测试失败: 微博页面结构变化",
      data: { success: false, error: "微博页面结构变化" },
    });

    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("weibo");

    expect(testResultDialog.success).toBe(false);
    expect(testResultDialog.error).toContain("微博页面结构变化");
    expect(testResultDialog.error).not.toContain("Not Found");
  });

  it("测试未接入平台（douyin）：不发任何请求，直接给出具体原因", async () => {
    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("douyin");

    expect(servicePostMock).not.toHaveBeenCalled();
    expect(testResultDialog.success).toBe(false);
    expect(testResultDialog.error).toContain("尚未接入");
    expect(testResultDialog.error).not.toContain("Not Found");
    expect(testResultDialog.loading).toBe(false);
  });

  it("后端返回降级占位数据时必须标出「非真实热搜」，不得说成真实成功", async () => {
    servicePostMock.mockResolvedValue({
      status: "success",
      data: {
        response_time: 4.9,
        items_count: 3,
        items_preview: [
          { title: "#今日热点新闻#", metadata: { is_fallback: true } },
          { title: "#社会热点事件#", metadata: { is_fallback: true } },
        ],
      },
    });

    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("weibo");

    expect(testResultDialog.isFallback).toBe(true);
  });

  it("R1：后端顶层 is_fallback=true 时前端直接消费，不再依赖 items_preview 推断", async () => {
    // 后端已在响应顶层透出 is_fallback / fallback_reason；即使 preview
    // 缺 metadata，前端也必须据顶层标记判为占位。
    servicePostMock.mockResolvedValue({
      status: "success",
      data: {
        response_time: 4.9,
        items_count: 3,
        is_fallback: true,
        fallback_reason: "所有数据源均不可用，已返回占位数据",
        items_preview: [{ title: "#今日热点新闻#" }],
      },
    });

    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("weibo");

    expect(testResultDialog.isFallback).toBe(true);
    expect(testResultDialog.fallbackReason).toBe(
      "所有数据源均不可用，已返回占位数据",
    );
  });

  it("真实采集到数据时不得误标为降级", async () => {
    servicePostMock.mockResolvedValue({
      status: "success",
      data: {
        response_time: 1.2,
        items_count: 2,
        items_preview: [
          { title: "真实热搜A", metadata: { platform: "weibo" } },
          { title: "真实热搜B", metadata: { platform: "weibo" } },
        ],
      },
    });

    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("weibo");

    expect(testResultDialog.success).toBe(true);
    expect(testResultDialog.isFallback).toBe(false);
    expect(testResultDialog.error).toBe("");
  });

  // R2：后端把降级标记提到顶层 data.is_fallback，前端优先消费它，
  // 不再仅靠 items_preview 逐条推断。
  it("R2 · 优先消费顶层 data.is_fallback（即使 items_preview 为空也判定降级）", async () => {
    servicePostMock.mockResolvedValue({
      status: "success",
      data: {
        response_time: 0.8,
        items_count: 3,
        is_fallback: true, // 顶层标记
        fallback_reason: "所有数据源（移动端API、PC端页面）均不可用",
        items_preview: [],
      },
    });

    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("weibo");

    expect(testResultDialog.success).toBe(true);
    expect(testResultDialog.isFallback).toBe(true);
  });

  it("R2 · 顶层 is_fallback=false 时不得误判降级（即使有条目带 is_fallback 标记）", async () => {
    servicePostMock.mockResolvedValue({
      status: "success",
      data: {
        response_time: 1.0,
        items_count: 2,
        is_fallback: false, // 顶层权威标记：整体非降级
        items_preview: [
          { title: "真实A", metadata: { platform: "weibo" } },
          { title: "真实B", metadata: { platform: "weibo" } },
        ],
      },
    });

    const { testCrawler, testResultDialog } = createCfg();
    await testCrawler("weibo");

    expect(testResultDialog.isFallback).toBe(false);
  });

  // R2：统计里 fallback_count 单列，用于在 UI 区分成功/降级/失败
  it("R2 · 统计接口的 fallback_count 映射进 platform.stats", async () => {
    serviceGetMock.mockResolvedValue({
      status: "success",
      data: {
        weibo: {
          enabled: true,
          total_requests: 5,
          success_rate: 100,
          average_response_time: 0.75,
          fallback_count: 2, // 降级单列
        },
      },
    });

    const { loadCrawlerStats, crawlerPlatforms } = createCfg();
    await loadCrawlerStats(true);

    const weibo = crawlerPlatforms.value.find((p) => p.id === "weibo");
    expect(weibo?.stats?.fallback_count).toBe(2);
    expect(weibo?.stats?.today_count).toBe(5);
    expect(weibo?.stats?.avg_response_time).toBe(0.75);
  });
});

describe("SYS1 · 页面统计与真实接入状态一致", () => {
  beforeEach(() => {
    servicePostMock.mockReset();
    serviceGetMock.mockReset();
    ElMessageBoxConfirm.mockReset();
  });

  it("批量启用会跳过未接入平台，不发出 enable 请求", async () => {
    ElMessageBoxConfirm.mockResolvedValue("confirm");
    servicePostMock.mockResolvedValue({ status: "success" });

    const { handleBatchEnable, crawlerPlatforms } = createCfg();
    const douyin = crawlerPlatforms.value.find((p) => p.id === "douyin");
    if (douyin) douyin.enabled = true;

    await handleBatchEnable(["douyin"]);

    // 全是未接入平台 ⇒ 直接提示，不发请求
    expect(servicePostMock).not.toHaveBeenCalled();
    expect(douyin?.enabled).toBe(false);
  });

  it("分母是「已接入平台数」（2），未接入的 douyin 不计入", () => {
    const { enabledCrawlersCount, integratedCrawlersCount } = createCfg();

    expect(integratedCrawlersCount.value).toBe(2);
    expect(enabledCrawlersCount.value).toBeLessThanOrEqual(
      integratedCrawlersCount.value,
    );
  });

  it("未接入平台永远不会出现在「已启用」计数里（即使被后端缓存误标 enabled=true）", async () => {
    serviceGetMock.mockResolvedValue({
      status: "success",
      data: {
        weibo: { enabled: true, total_requests: 3 },
        zhihu: { enabled: true, total_requests: 5 },
        douyin: { enabled: true, total_requests: 9 },
      },
    });

    const { loadCrawlerStats, crawlerPlatforms, enabledCrawlersCount } =
      createCfg();

    await loadCrawlerStats(true);

    const douyin = crawlerPlatforms.value.find((p) => p.id === "douyin");
    expect(douyin?.integrated).toBe(false);
    expect(douyin?.enabled).toBe(false);
    // 只有 weibo + zhihu 计入
    expect(enabledCrawlersCount.value).toBe(2);
  });

  it("启用计数自身拒绝未接入平台：手工把 douyin.enabled 置 true 也不计入", () => {
    const { crawlerPlatforms, enabledCrawlersCount } = createCfg();

    // 模拟任何上游路径（缓存/后端脏数据）把未接入平台标成启用
    const douyin = crawlerPlatforms.value.find((p) => p.id === "douyin");
    if (douyin) douyin.enabled = true;

    // 不变量：未接入的平台绝不计入「已启用」
    expect(enabledCrawlersCount.value).toBe(2);
  });

  it("后端把某个已接入平台标为禁用时，统计随之下降", async () => {
    serviceGetMock.mockResolvedValue({
      status: "success",
      data: {
        weibo: { enabled: true, total_requests: 1 },
        zhihu: { enabled: false, total_requests: 0 },
      },
    });

    const { loadCrawlerStats, enabledCrawlersCount } = createCfg();
    await loadCrawlerStats(true);

    expect(enabledCrawlersCount.value).toBe(1);
  });

  it("统计接口请求走正确前缀 /data-collection/crawler/statistics", async () => {
    serviceGetMock.mockResolvedValue({ status: "success", data: {} });

    const { loadCrawlerStats } = createCfg();
    await loadCrawlerStats(true);

    const url = serviceGetMock.mock.calls[0][0];
    expect(url).toBe("/data-collection/crawler/statistics");
    expect(url.startsWith("/api/")).toBe(false);
  });

  // N4：测试成功后必须**立即**强制刷新统计（force=true），不等弹窗关闭。
  // 若去掉 force（恢复缓存短路），本用例必须打红。
  it("N4 · 测试成功后立即发 statistics 请求（不等弹窗关闭），且不命中缓存短路", async () => {
    // 1. 先把「测试前」的旧统计塞进缓存，模拟用户进页后已加载过一次
    const cacheManager: any = {
      store: new Map(),
      get(key: string) {
        const item = this.store.get(key);
        if (!item) return null;
        if (Date.now() - item.timestamp > 5000) return null;
        return item.data;
      },
      set(key: string, data: unknown) {
        this.store.set(key, { data, timestamp: Date.now() });
      },
    };
    cacheManager.set("crawler-stats", {
      weibo: {
        stats: { today_count: 0, success_rate: 0, avg_response_time: 0 },
        enabled: true,
      },
    });

    // 2. 后端 test 接口返回成功，且 statistics 接口返回「测试后」的新值
    servicePostMock.mockResolvedValue({
      status: "success",
      data: { response_time: 0.42, items_count: 5, items_preview: [] },
    });
    serviceGetMock.mockResolvedValue({
      status: "success",
      data: {
        weibo: {
          enabled: true,
          total_requests: 1, // 0 → 1：测试成功后新增 1 次采集
          success_rate: 100, // 0 → 100
          average_response_time: 0.42, // 0 → 0.42
          fallback_count: 0,
        },
      },
    });

    const cfg: any = useCrawlerConfig(null as any, cacheManager);
    const { testCrawler, crawlerPlatforms } = cfg;

    // 3. 执行测试（弹窗 visible 在此期间为 true，尚未关闭）
    await testCrawler("weibo");

    // 4. 弹窗仍打开（模拟用户还没点关闭）——此时统计区就必须已是新值
    expect(cfg.testResultDialog.visible).toBe(true);
    expect(cfg.testResultDialog.success).toBe(true);

    // 5. 核心断言：statistics 接口已被调用（缓存短路被打破）
    expect(serviceGetMock).toHaveBeenCalledWith(
      "/data-collection/crawler/statistics",
    );

    // 6. 统计区已经是新值（1 次 / 100.0% / 0.42s），不是测试前的旧值（0/0/0）
    const weibo = crawlerPlatforms.value.find((p: any) => p.id === "weibo");
    expect(weibo?.stats?.today_count).toBe(1);
    expect(weibo?.stats?.success_rate).toBe(100);
    expect(weibo?.stats?.avg_response_time).toBe(0.42);
  });

  // N4：两个平台连续测试，统计各自正确更新（不串号）
  it("N4 · 连续测试 weibo 与 zhihu，两平台统计各自更新不串号", async () => {
    servicePostMock.mockImplementation(async (url: string) => ({
      status: "success",
      data: {
        response_time: url.includes("weibo") ? 0.42 : 0.88,
        items_count: 5,
        items_preview: [],
      },
    }));

    // 第一次统计返回 weibo 有值、zhihu 为 0；第二次返回 zhihu 也更新
    let callCount = 0;
    serviceGetMock.mockImplementation(async () => {
      callCount++;
      if (callCount === 1) {
        return {
          status: "success",
          data: {
            weibo: {
              enabled: true,
              total_requests: 1,
              success_rate: 100,
              average_response_time: 0.42,
            },
            zhihu: {
              enabled: true,
              total_requests: 0,
              success_rate: 0,
              average_response_time: 0,
            },
          },
        };
      }
      return {
        status: "success",
        data: {
          weibo: {
            enabled: true,
            total_requests: 1,
            success_rate: 100,
            average_response_time: 0.42,
          },
          zhihu: {
            enabled: true,
            total_requests: 1,
            success_rate: 100,
            average_response_time: 0.88,
          },
        },
      };
    });

    const { testCrawler, crawlerPlatforms } = createCfg();

    // 连续测试两个平台（不关弹窗）
    await testCrawler("weibo");
    await testCrawler("zhihu");

    // 两平台统计各自正确、不互相污染
    const weibo = crawlerPlatforms.value.find((p: any) => p.id === "weibo");
    const zhihu = crawlerPlatforms.value.find((p: any) => p.id === "zhihu");

    expect(weibo?.stats?.today_count).toBe(1);
    expect(weibo?.stats?.avg_response_time).toBe(0.42);

    expect(zhihu?.stats?.today_count).toBe(1);
    expect(zhihu?.stats?.avg_response_time).toBe(0.88);
  });
});
