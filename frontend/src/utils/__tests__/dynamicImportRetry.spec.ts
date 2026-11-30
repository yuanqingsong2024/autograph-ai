/**
 * 动态 import 重试封装单元测试（FRONTEND-CHUNK-RETRY-01）
 *
 * 缺陷背景：线上 `Dashboard-Qc1yQY_U.js` 本体完好，但 Cloudflare 边缘 ↔ 隧道 ↔ 源站
 * 链路偶发挂起，浏览器拿到 `TypeError: Failed to fetch dynamically imported module`。
 * 旧实现没有重试，一次抖动即整页落到 index.html 兜底块。
 *
 * 这里全部用注入的 loader / importer / sleep 断言行为，不真的发网络请求、不真 sleep。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  DEFAULT_RETRY_DELAYS,
  buildCacheBustedUrl,
  extractChunkUrl,
  isChunkLoadError,
  retryDynamicImport,
  type RetryAttemptInfo,
} from "@/utils/dynamic-import";

const CHUNK_URL = "https://geoautograph.top/js/Dashboard-Qc1yQY_U.js";

/** 造一个 Chrome 形态的 chunk 加载失败错误 */
function chunkError(message?: string): TypeError {
  return new TypeError(
    message ?? `Failed to fetch dynamically imported module: ${CHUNK_URL}`,
  );
}

describe("isChunkLoadError：只认链路层 chunk 失败", () => {
  it("识别 Chromium / Firefox / Safari 三种主流文案", () => {
    expect(isChunkLoadError(chunkError())).toBe(true);
    expect(
      isChunkLoadError(
        new TypeError(
          "error loading dynamically imported module: https://geoautograph.top/js/a.js",
        ),
      ),
    ).toBe(true);
    expect(
      isChunkLoadError(new TypeError("Importing a module script failed.")),
    ).toBe(true);
  });

  it("业务异常不当作 chunk 失败（不能掩盖真实缺陷）", () => {
    expect(
      isChunkLoadError(new Error("Cannot read properties of undefined")),
    ).toBe(false);
    expect(isChunkLoadError("TypeError: x is not a function")).toBe(false);
    expect(isChunkLoadError(null)).toBe(false);
    expect(isChunkLoadError(undefined)).toBe(false);
  });
});

describe("extractChunkUrl / buildCacheBustedUrl", () => {
  it("从 Chrome 文案里取出绝对 URL", () => {
    expect(extractChunkUrl(chunkError())).toBe(CHUNK_URL);
  });

  it("Safari 文案不带 URL 时返回 null", () => {
    expect(
      extractChunkUrl(new TypeError("Importing a module script failed.")),
    ).toBeNull();
  });

  it("cache-buster 改写了查询串（不同次请求 URL 不同）", () => {
    const first = buildCacheBustedUrl(CHUNK_URL, 1, 1_000);
    const second = buildCacheBustedUrl(CHUNK_URL, 2, 1_000);
    expect(first).not.toBe(second);
    expect(first).toContain("retry=1-1000");
    expect(second).toContain("retry=2-1000");
    // 路径部分不能被破坏，否则 nginx 会 404
    expect(
      first.startsWith("https://geoautograph.top/js/Dashboard-Qc1yQY_U.js"),
    ).toBe(true);
  });

  it("已有查询串时用 & 拼接，不破坏原有参数（dev server 的 ?t= / ?vue&type=script）", () => {
    const url = buildCacheBustedUrl(
      "https://host/src/views/Dashboard/index.vue?vue&type=script",
      1,
      42,
    );
    expect(url).toContain("vue");
    expect(url).toContain("type=script");
    expect(url).toContain("retry=1-42");
  });
});

describe("retryDynamicImport：核心重试行为", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("首次就成功 ⇒ 只调用一次 loader，不进入重试", async () => {
    const loader = vi.fn().mockResolvedValue({ default: "Dashboard" });
    const importer = vi.fn();

    const promise = retryDynamicImport(loader, { importer });
    await vi.runAllTimersAsync();

    await expect(promise).resolves.toEqual({ default: "Dashboard" });
    expect(loader).toHaveBeenCalledTimes(1);
    expect(importer).not.toHaveBeenCalled();
  });

  it("前 2 次抛 chunk 失败、第 3 次成功 ⇒ 最终解析成功，且实际尝试次数 ≥ 3", async () => {
    // 同一个「动态 import」视角：第一次走 loader，之后走带 cache-buster 的 importer
    const attempts: string[] = [];
    const loader = vi.fn(async () => {
      attempts.push("loader");
      throw chunkError();
    });
    const importer = vi.fn(async (url: string) => {
      attempts.push(url);
      if (attempts.length < 3) throw chunkError();
      return { default: "Dashboard" };
    });

    const promise = retryDynamicImport(loader, { importer });
    await vi.runAllTimersAsync();

    await expect(promise).resolves.toEqual({ default: "Dashboard" });
    expect(attempts.length).toBeGreaterThanOrEqual(3);
    expect(loader).toHaveBeenCalledTimes(1);
    expect(importer).toHaveBeenCalledTimes(2);
  });

  it("重试请求带 cache-buster：每次 URL 都不同，且都指向同一个 chunk", async () => {
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn(async (_url: string) => {
      throw chunkError();
    });

    const promise = retryDynamicImport(loader, { importer, maxRetries: 3 });
    const assertion = expect(promise).rejects.toThrow(
      /Failed to fetch dynamically imported module/,
    );
    await vi.runAllTimersAsync();
    await assertion;

    const urls = importer.mock.calls.map((call) => String(call[0]));
    expect(urls).toHaveLength(3);
    // 每条重试 URL 都带 retry 标记
    urls.forEach((url) => expect(url).toContain("retry="));
    // 且互不相同（cache-buster 生效，不会反复命中同一份边缘缓存）
    expect(new Set(urls).size).toBe(urls.length);
    // 路径本体不变
    urls.forEach((url) => expect(url).toContain("/js/Dashboard-Qc1yQY_U.js"));
  });

  it("退避是递增的：300 / 900 / 2000（默认表，按真实定时器推进）", async () => {
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn(async () => {
      throw chunkError();
    });

    void retryDynamicImport(loader, { importer }).catch(() => undefined);

    // 第 1 次重试要等 300ms
    await vi.advanceTimersByTimeAsync(DEFAULT_RETRY_DELAYS[0] - 1);
    expect(importer).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(importer).toHaveBeenCalledTimes(1);

    // 第 2 次重试要再等 900ms（递增，不是固定间隔）
    await vi.advanceTimersByTimeAsync(DEFAULT_RETRY_DELAYS[1] - 1);
    expect(importer).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(1);
    expect(importer).toHaveBeenCalledTimes(2);

    // 第 3 次重试再等 2000ms
    await vi.advanceTimersByTimeAsync(DEFAULT_RETRY_DELAYS[2] - 1);
    expect(importer).toHaveBeenCalledTimes(2);
    await vi.advanceTimersByTimeAsync(1);
    expect(importer).toHaveBeenCalledTimes(3);
  });

  it("退避序列严格递增（注入 sleep 断言实参，不看墙钟）", async () => {
    const sleep = vi.fn(async (_ms: number) => undefined);
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn(async (_url: string) => {
      throw chunkError();
    });

    await expect(
      retryDynamicImport(loader, { importer, sleep }),
    ).rejects.toThrow();

    const delays = sleep.mock.calls.map((call) => Number(call[0]));
    expect(delays).toEqual([...DEFAULT_RETRY_DELAYS]);
    for (let i = 1; i < delays.length; i += 1) {
      expect(delays[i]).toBeGreaterThan(delays[i - 1]);
    }
  });

  it("全部失败 ⇒ 抛出最后一次错误，尝试次数 = 1 + maxRetries", async () => {
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn(async () => {
      throw chunkError();
    });
    const sleep = vi.fn(async () => undefined);

    await expect(
      retryDynamicImport(loader, { importer, sleep }),
    ).rejects.toThrow(/Failed to fetch dynamically imported module/);
    expect(loader).toHaveBeenCalledTimes(1);
    expect(importer).toHaveBeenCalledTimes(DEFAULT_RETRY_DELAYS.length);
    expect(loader.mock.calls.length + importer.mock.calls.length).toBe(
      1 + DEFAULT_RETRY_DELAYS.length,
    );
  });

  it("非 chunk 类异常首次即上抛，不浪费重试", async () => {
    const loader = vi.fn(async () => {
      throw new Error("组件初始化失败");
    });
    const importer = vi.fn();
    const sleep = vi.fn(async () => undefined);

    await expect(
      retryDynamicImport(loader, { importer, sleep }),
    ).rejects.toThrow("组件初始化失败");
    expect(loader).toHaveBeenCalledTimes(1);
    expect(importer).not.toHaveBeenCalled();
    expect(sleep).not.toHaveBeenCalled();
  });

  it("错误里拿不到 URL（Safari 文案）时退化为重新执行 loader，仍会重试", async () => {
    let calls = 0;
    const loader = vi.fn(async () => {
      calls += 1;
      if (calls < 2) {
        throw new TypeError("Importing a module script failed.");
      }
      return { default: "Legal" };
    });
    const importer = vi.fn();
    const sleep = vi.fn(async () => undefined);

    await expect(
      retryDynamicImport(loader, { importer, sleep }),
    ).resolves.toEqual({
      default: "Legal",
    });
    expect(loader).toHaveBeenCalledTimes(2);
    expect(importer).not.toHaveBeenCalled();
  });

  it("onRetry 回调逐次上报序号与退避时长（供 UI 显示「正在第 N 次重试」）", async () => {
    const sleep = vi.fn(async (_ms: number) => undefined);
    const onRetry = vi.fn((_info: RetryAttemptInfo) => undefined);
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn(async (url: string) => ({ default: url }));

    await expect(
      retryDynamicImport(loader, { importer, sleep, onRetry }),
    ).resolves.toEqual({ default: expect.stringContaining("retry=1-") });

    expect(onRetry).toHaveBeenCalledTimes(1);
    expect(onRetry.mock.calls[0][0]).toMatchObject({
      attempt: 1,
      maxRetries: DEFAULT_RETRY_DELAYS.length,
      delay: DEFAULT_RETRY_DELAYS[0],
    });
  });

  it("maxRetries=0 时退化为单次尝试（关闭重试的对照组）", async () => {
    const loader = vi.fn(async () => {
      throw chunkError();
    });
    const importer = vi.fn();
    const sleep = vi.fn(async () => undefined);

    await expect(
      retryDynamicImport(loader, { importer, sleep, maxRetries: 0 }),
    ).rejects.toThrow(/Failed to fetch dynamically imported module/);
    expect(loader).toHaveBeenCalledTimes(1);
    expect(importer).not.toHaveBeenCalled();
    expect(sleep).not.toHaveBeenCalled();
  });
});
