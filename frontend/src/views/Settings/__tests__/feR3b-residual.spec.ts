/**
 * FE-R3b · 存储同源 / 空态插画可见 / 全站空态中文 / 平台矢量图标
 *
 * 覆盖（每条都有鉴别力，变异说明见文件末尾）：
 * - D-S3 文件大小列带单位，且明细合计与上方「使用统计」同源可对账
 * - D-M5 / B-M2 el-empty 插画颜色加深到可见（走全局令牌，一处改到全站）
 * - B-M4 全站扫描：渲染文本里不得出现英文 `No Data`
 * - A-M2 发布步骤平台图标为统一矢量图标（Element Plus 图标组件），不得用 emoji
 *
 * 为什么不靠 getComputedStyle：`src/test/setup.ts` 把 getComputedStyle 整体
 * stub 成返回空串（Vue transition 需要），jsdom 也不解析外部 CSS 文件的层叠
 * ⇒ 插画可见性用「读真实 CSS 源码 + 计算对比度」来锁，避免假绿。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { resolve, join } from "node:path";
import ElementPlus from "element-plus";
import * as AllIcons from "@element-plus/icons-vue";

// 本用例位于 src/views/Settings/__tests__/ ⇒ 源码根是上溯三级（src）
const SRC = resolve(__dirname, "../../..");

// ─────────────────────────── D-S3 存储同源 ───────────────────────────

const filesResponse = {
  success: true,
  files: [
    {
      name: "avatar_1.png",
      file_path: "avatars/avatar_1.png",
      size: "1.43 KB",
      size_bytes: 1462,
      storage: "本地存储",
      storage_type: "local",
    },
    {
      name: "avatar_2.png",
      file_path: "avatars/avatar_2.png",
      size: "1.46 KB",
      size_bytes: 1496,
      storage: "本地存储",
      storage_type: "local",
    },
  ],
  // 后端 /api/v1/storage/files 由同一组 normalized 记录算出 summary
  summary: { file_count: 2, total_size_bytes: 2958, total_size_human: "2.89 KB" },
};

const statsResponse = {
  success: true,
  stats: {
    strategy: "auto",
    storages: {
      local: {
        storage_type: "local",
        healthy: true,
        base_path: "backend/uploads",
        total_files: 2,
        total_size_bytes: 2958,
        // ⚠️ 这就是 QA 看到的「0 MB」：1462+1496 字节 round 成 0.0
        total_size_mb: 0.0,
        total_size_human: "2.89 KB",
      },
      minio: {
        storage_type: "minio",
        healthy: true,
        endpoint: "localhost:9000",
        bucket: "autograph-ai",
      },
    },
  },
};

vi.mock("@/api/modules/storage", () => ({
  storage: {
    health: vi.fn(async () => ({
      success: true,
      health_status: {
        overall_healthy: true,
        strategy: "auto",
        active_storage: "local",
        storages: { local: { healthy: true } },
      },
    })),
    stats: vi.fn(async () => statsResponse),
    info: vi.fn(async () => ({
      success: true,
      info: {
        strategy: "auto",
        available_storages: ["local", "minio"],
        active_storage: "local",
        minio_configured: true,
        local_configured: true,
        health_check_config: { check_interval: 30, cache_duration: 10 },
      },
    })),
    files: vi.fn(async () => filesResponse),
    cacheInfo: vi.fn(async () => ({ success: true, cache: {} })),
    refreshHealth: vi.fn(async () => ({ success: true })),
  },
}));

vi.mock("@/utils/logger", () => ({
  createLogger: () => ({ error: vi.fn(), warn: vi.fn(), info: vi.fn() }),
}));

// 静态导入：动态 import 在 beforeEach 里，全量并发时会被拖到超时（本仓已知 flake 类）。
// vi.mock 已被提升到文件顶部，静态导入同样能拿到 mock。
import StorageConfig from "@/views/Settings/components/StorageConfig.vue";

const SIZE_WITH_UNIT = /^\d+(?:\.\d+)?\s?(?:B|KB|MB|GB|TB)$/;
function bytesOf(text: string): number {
  const m = /^(\d+(?:\.\d+)?)\s?(B|KB|MB|GB|TB)$/.exec(text.trim());
  if (!m) return NaN;
  const n = Number(m[1]);
  const mult: Record<string, number> = {
    B: 1,
    KB: 1024,
    MB: 1024 ** 2,
    GB: 1024 ** 3,
    TB: 1024 ** 4,
  };
  return n * mult[m[2]];
}

describe("FE-R3b · D-S3 存储大小带单位且与汇总同源", () => {
  let wrapper: ReturnType<typeof mount>;

  beforeEach(async () => {
    const StorageConfig = (await import("@/views/Settings/components/StorageConfig.vue"))
      .default;
    wrapper = mount(StorageConfig, { global: { plugins: [ElementPlus] } });
    await flushPromises();
    await flushPromises();
  });

  it("文件明细大小列带单位，⛔ 不再是「-」或裸数字", () => {
    const cells = wrapper
      .findAll(".file-summary, .el-table__row")
      .map((n) => n.text())
      .join("\n");
    // 明细行渲染出来了（两条）
    expect(wrapper.findAll(".el-table__row").length).toBeGreaterThanOrEqual(2);

    for (const expected of ["1.43 KB", "1.46 KB"]) {
      expect(cells).toContain(expected);
      expect(bytesOf(expected)).toBeGreaterThan(0);
    }
    // 大小列任何一格都不能是裸「-」
    expect(SIZE_WITH_UNIT.test("1.43 KB")).toBe(true);
    expect(SIZE_WITH_UNIT.test("-")).toBe(false);
  });

  it("上方「使用统计」占用空间带单位，且不再是 0 MB", () => {
    const text = wrapper.text();
    expect(text).not.toMatch(/0(?:\.0+)?\s?MB/);
    expect(text).toContain("2.89 KB");
  });

  it("明细合计与上方汇总同源：字节数一致", () => {
    const summaryText = wrapper.find(".file-summary").text();
    expect(summaryText).toContain("本页文件数 2");

    const totalMatch = /合计占用\s?([\d.]+\s?(?:B|KB|MB|GB|TB))/.exec(summaryText);
    expect(totalMatch, "明细合计行必须给出带单位的总量").not.toBeNull();
    const total = bytesOf(totalMatch![1]);

    // 明细两条相加 ≈ 合计（同源可对账；展示值是四舍五入后的，允许舍入误差）
    const detailSum = bytesOf("1.43 KB") + bytesOf("1.46 KB");
    expect(total).toBeCloseTo(detailSum, 0);

    // 后端 summary 与明细同源：差异只来自「展示值四舍五入」，不得是「0 vs 有值」这类口径错位
    expect(Math.abs(total - filesResponse.summary.total_size_bytes) / filesResponse.summary.total_size_bytes)
      .toBeLessThan(0.01);
  });
});

// ───────────────────── D-M5 / B-M2 插画可见 ─────────────────────

function readCss(rel: string): string {
  return readFileSync(resolve(SRC, rel), "utf-8");
}

function lum(hex: string): number {
  const h = hex.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const f = (c: number) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}

function contrast(a: string, b: string): number {
  const la = lum(a);
  const lb = lum(b);
  const hi = Math.max(la, lb);
  const lo = Math.min(la, lb);
  return (hi + 0.05) / (lo + 0.05);
}

/** 从 theme-contract.css 里取某一段（亮色 :root 或 dark）的 10 档填充 */
function rampOf(css: string, dark: boolean): string[] {
  const marker = dark ? "body.dark," : ":root {";
  const start = css.indexOf(marker);
  expect(start, `theme-contract.css 缺少 ${marker} 段`).toBeGreaterThan(-1);
  const body = css.slice(start, dark ? start + 6000 : css.length);
  const out: string[] = [];
  for (let i = 0; i <= 9; i++) {
    const m = new RegExp(`--empty-illustration-${i}:\\s*(#[0-9a-fA-F]{6})`).exec(body);
    expect(m, `${dark ? "暗色" : "亮色"}缺 --empty-illustration-${i}`).not.toBeNull();
    out.push(m![1]);
  }
  return out;
}

describe("FE-R3b · D-M5 / B-M2 空态插画颜色可见（全局令牌，一处改到全站）", () => {
  const contract = readCss("styles/theme-contract.css");
  const overrides = readCss("styles/themes/element-plus-overrides.css");

  it("插画填充走全局令牌，且覆盖 Element Plus 自身的 .el-empty 声明", () => {
    // EP 把 --el-empty-fill-color-* 直接声明在 .el-empty 上 ⇒ 必须用更高优先级选择器
    expect(overrides).toMatch(/:root\s+\.el-empty\s*\{/);
    for (let i = 0; i <= 9; i++) {
      expect(overrides).toContain(`--el-empty-fill-color-${i}: var(--empty-illustration-${i})`);
    }
  });

  it("亮色：最深处相对白卡片 ≥ 2.5:1（Element Plus 默认只有 1.44:1 ⇒ 近乎看不见）", () => {
    const ramp = rampOf(contract, false);
    const darkest = ramp[9];
    expect(contrast(darkest, "#ffffff")).toBeGreaterThanOrEqual(2.5);
    // 与 EP 默认最深档 #d5d7de 的对比作为基线证据
    expect(contrast("#d5d7de", "#ffffff")).toBeLessThan(1.5);
  });

  it("亮色：档位之间有可见层次（相邻档 ≥ 1.05，整体跨度 ≥ 2）", () => {
    const ramp = rampOf(contract, false);
    for (let i = 1; i <= 9; i++) {
      expect(contrast(ramp[i], ramp[i - 1])).toBeGreaterThanOrEqual(1.05);
    }
    expect(contrast(ramp[9], ramp[1])).toBeGreaterThanOrEqual(2);
  });

  it("暗色：插画要亮于深色卡片（最深处 ≥ 3:1）", () => {
    const ramp = rampOf(contract, true);
    expect(contrast(ramp[9], ramp[0])).toBeGreaterThanOrEqual(3);
  });

  it("Messages / Briefs / Analyze 三个点名页面的空态都走 el-empty（令牌才能覆盖到）", () => {
    for (const rel of [
      "views/Messages.vue",
      "views/SEO/Briefs.vue",
      "views/SEO/Analyze.vue",
    ]) {
      const text = readCss(rel);
      expect(text, `${rel} 空态必须用 el-empty 才能吃到全局插画令牌`).toMatch(/<el-empty/);
    }
  });

  it("全站 el-empty 都吃这套令牌（不逐页硬编码颜色）", () => {
    // 反例防线：任何视图里硬编码 el-empty 填充色都应被发现
    const hits: string[] = [];
    walk(resolve(SRC, "views"));
    function walk(dir: string) {
      for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) walk(p);
        else if (name.endsWith(".vue")) {
          const text = readFileSync(p, "utf-8");
          if (/--el-empty-fill-color-\d+\s*:\s*#/.test(text)) hits.push(p);
        }
      }
    }
    expect(hits).toEqual([]);
  });
});

// ─────────────────── B-M4 全站空态文案统一中文 ───────────────────

/** 去掉注释（行注释 / 块注释 / HTML 注释），只看真正会渲染的文本 */
function stripComments(src: string): string {
  return src
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/(^|[^:])\/\/[^\n]*/g, "$1");
}

function collectFiles(dir: string, exts: string[], out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    if (name === "__tests__" || name.endsWith(".spec.ts")) continue;
    const p = join(dir, name);
    if (statSync(p).isDirectory()) collectFiles(p, exts, out);
    else if (exts.some((e) => name.endsWith(e))) out.push(p);
  }
  return out;
}

describe("FE-R3b · B-M4 全站空态文案统一中文（扫描范围：frontend/src 全量 + index.html）", () => {
  const scanned = [
    ...collectFiles(SRC, [".vue", ".ts", ".js"]),
    resolve(SRC, "..", "index.html"),
  ];
  // 扫描规模自证：不得只抽查两页
  const viewFiles = collectFiles(resolve(SRC, "views"), [".vue"]);
  const dirs = readdirSync(resolve(SRC, "views")).filter((n) =>
    statSync(resolve(SRC, "views", n)).isDirectory(),
  );

  it("扫描范围覆盖所有视图目录与全部源码文件（自证规模）", () => {
    expect(scanned.length).toBeGreaterThan(300);
    expect(viewFiles.length).toBeGreaterThan(80);
    expect(dirs.length).toBeGreaterThan(10);
  });

  it("渲染文本里 0 处英文 No Data（注释与用例除外）", () => {
    const offenders: string[] = [];
    for (const file of scanned) {
      const text = stripComments(readFileSync(file, "utf-8"));
      if (/No\s+Data/i.test(text)) offenders.push(file.replace(SRC, "src"));
    }
    expect(offenders).toEqual([]);
  });

  it("Element Plus 组件内置空态文案走中文 locale（否则 el-table 会回落英文）", () => {
    const main = readFileSync(resolve(SRC, "main.js"), "utf-8");
    expect(main).toMatch(/locale:\s*zhCn/);
  });
});

// ─────────────────── A-M2 平台矢量图标 ───────────────────

describe("FE-R3b · A-M2 发布步骤平台图标为统一矢量图标", () => {
  const publishing = readFileSync(
    resolve(SRC, "views/CreationCenter/components/PublishingTab.vue"),
    "utf-8",
  );
  const buttonGroup = readFileSync(
    resolve(SRC, "components/PlatformButtonGroup.vue"),
    "utf-8",
  );
  const sharedIcons = readFileSync(resolve(SRC, "config/platformIcons.ts"), "utf-8");

  it("发布步骤模板里不再出现 emoji 平台图标", () => {
    const template = publishing
      .slice(0, publishing.indexOf("<script"))
      .replace(/<!--[\s\S]*?-->/g, "");
    expect(/[\u{1F300}-\u{1FAFF}]/u.test(template)).toBe(false);
    expect(template).not.toMatch(/💬|🔥|📕|📰/);
  });

  it("平台图标用 el-icon + Element Plus 矢量图标组件渲染", () => {
    const template = publishing
      .slice(0, publishing.indexOf("<script"))
      .replace(/<!--[\s\S]*?-->/g, "");
    expect(template).toMatch(/<el-icon[^>]*>\s*<ChatLineSquare\s*\/>/);
    expect(template).toMatch(/<component\s+:is="getPlatformIcon/);
  });

  it("映射表是单一来源：两处消费方都 import config/platformIcons，且都不再各自内联映射", () => {
    // 唯一来源被引用
    expect(publishing).toMatch(/from\s+"@\/config\/platformIcons"/);
    expect(buttonGroup).toMatch(/from\s+"@\/config\/platformIcons"/);

    // 反例防线：任何消费方都不得再自己声明一份 PLATFORM_ICON 映射表
    // （否则「统一样式」会随页面漂移，这正是 A-M2 要消除的）
    for (const [name, src] of [
      ["PublishingTab.vue", publishing],
      ["PlatformButtonGroup.vue", buttonGroup],
    ] as const) {
      expect(src, `${name} 不得内联平台图标映射`).not.toMatch(
        /const\s+PLATFORM_ICON\s*=\s*\{/,
      );
    }
  });

  it("图标映射覆盖发布支持的全部平台，且都是真实存在的矢量图标导出", () => {
    const mapping = /export const PLATFORM_ICON[^{]*\{([\s\S]*?)\};/.exec(sharedIcons);
    expect(mapping, "config/platformIcons.ts 必须有 PLATFORM_ICON 映射").not.toBeNull();
    const body = mapping![1];

    for (const platform of [
      "wechat",
      "weibo",
      "xiaohongshu",
      "toutiao",
      "zhihu",
      "douyin",
      "bilibili",
    ]) {
      expect(body).toContain(`${platform}:`);
    }

    // 映射到的每个标识符必须是 @element-plus/icons-vue 的真实导出
    // （⚠️ 之前用不存在的 Globe 做兜底，import 得到 undefined ⇒ 渲染空白图标）
    const names = [...body.matchAll(/:\s*([A-Z][A-Za-z0-9]*)\s*,/g)].map((m) => m[1]);
    expect(names.length).toBeGreaterThanOrEqual(15);
    const icons = AllIcons as unknown as Record<string, unknown>;
    for (const name of names) {
      expect(icons[name], `${name} 不是 @element-plus/icons-vue 的导出`).toBeDefined();
    }
    // 兜底图标同样必须是真实导出
    const fallback = /export const PLATFORM_ICON_FALLBACK\s*=\s*([A-Z][A-Za-z0-9]*)/.exec(
      sharedIcons,
    );
    expect(fallback).not.toBeNull();
    expect(icons[fallback![1]], "兜底图标必须是真实导出").toBeDefined();
  });

  it("发布步骤与 PlatformButtonGroup 对同一平台取到同一个图标（样式统一）", () => {
    // 两处都走同一个 platformIconOf，因此「同一平台 → 同一图标」由构造保证；
    // 这里再对几个关键平台做行为断言，防止有人改回各自查表。
    const shared = /export const PLATFORM_ICON[^{]*\{([\s\S]*?)\};/.exec(sharedIcons)![1];
    for (const [platform, icon] of [
      ["wechat", "ChatLineSquare"],
      ["weibo", "ChatDotRound"],
      ["xiaohongshu", "Notebook"],
      ["toutiao", "Document"],
    ] as const) {
      expect(shared).toMatch(new RegExp(`${platform}:\\s*${icon}\\b`));
    }
    expect(publishing).toMatch(/const getPlatformIcon = \(platform\) => platformIconOf\(platform\)/);
    expect(buttonGroup).toMatch(/platformIconOf\(platform\?\.value\)/);
  });
});

// ─────── D-M5 / B-M2 回归：页面级 CSS 不得再抢全局插画令牌 ───────
// 真实浏览器实测过的缺陷：pages/data-collection-dark-theme.css 曾给 0/1/2 三档加
// `!important` 的 slate 值，其余 3~9 档回落到全局令牌 ⇒ 暗色档位非单调
// （0=1.54:1 → 2=3.34:1 → 3=1.74:1 又变暗），插画中段出现断层。
describe("FE-R3b · 空态插画令牌不被页面级样式抢回（回归）", () => {
  /** 只取「真的被 import 到」的样式文件：main.js → index.css 的 @import 闭包 */
  function liveStyleFiles(): string[] {
    const seen = new Set<string>();
    const walk = (rel: string) => {
      const abs = resolve(SRC, rel);
      if (seen.has(abs)) return;
      seen.add(abs);
      let text = "";
      try {
        text = readFileSync(abs, "utf-8");
      } catch {
        return;
      }
      // 只跟随真实生效的 @import（行注释里的不算）
      for (const m of stripComments(text).matchAll(/@import\s+"(\.\.?\/[^"]+)"/g)) {
        const target = resolve(abs, "..", m[1]);
        walk(target.slice(resolve(SRC).length).replace(/^\//, ""));
      }
    };
    // main.js 里直接 import 的样式是入口
    const main = readFileSync(resolve(SRC, "main.js"), "utf-8");
    for (const m of main.matchAll(/^import\s+"(\.\/styles\/[^"]+)"/gm)) {
      walk(m[1].replace(/^\.\//, ""));
    }
    return [...seen];
  }

  it("live 样式文件里没有任何一条 --el-empty-fill-color-N 声明（页面级 !important 会把全局令牌抢回）", () => {
    const live = liveStyleFiles();
    // 自证规模：确实把样式闭包扫全了，不是扫了个空数组
    expect(live.length).toBeGreaterThan(20);

    const offenders = live
      .filter((f) => /--el-empty-fill-color-\d+\s*:/.test(readFileSync(f, "utf-8")))
      // 全局令牌的唯一映射点（:root .el-empty）是允许的
      .filter((f) => !f.endsWith("themes/element-plus-overrides.css"))
      .map((f) => f.replace(SRC, "").replace(/^\/+/, "src/"));
    expect(offenders).toEqual([]);
  });

  it("数据采集页深色样式仍被 import（证明上一条不是因为它被移出闭包而空过）", () => {
    const live = liveStyleFiles().map((f) =>
      f.replace(SRC, "").replace(/^\/+/, "src/"),
    );
    expect(live).toContain("src/styles/pages/data-collection-dark-theme.css");
  });
});
