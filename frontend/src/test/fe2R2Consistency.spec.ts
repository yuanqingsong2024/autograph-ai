/**
 * FE-2 第 2 批（R2）回归用例：A-G8 / A-M1 / A-M2 + 图标登记回归
 *
 * - A-G8/A-M2 空态英文 "No Data"：根因是 main.js 未注入 Element Plus 中文 locale，
 *   el-table / el-empty 的内置空态文案默认是英文 "No Data"。注入 zh-cn 后变「暂无数据」。
 *   变异：从 provideGlobalConfig 里删掉 locale: zhCn ⇒ 用例红。
 * - 图标登记回归：PlatformButtonGroup.vue 用到的 Cellphone/Compass/Notebook 必须在
 *   src/plugins/element-plus-icons.ts 登记，否则运行时空图标。
 *   变异：从注册表删掉其中一个 ⇒ 用例红。
 * - A-M1 侧栏去重：分组名与链接名不得重名（原「SEO 优化」组 + 「SEO 优化」链接）。
 *   变异：把链接名改回与分组同名 ⇒ 用例红。
 */
import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "../..",
);
const SRC = path.join(ROOT, "src");

function read(rel: string): string {
  return fs.readFileSync(path.join(SRC, rel), "utf8");
}

describe("FE-2 R2 · A-G8/A-M2 空态中文 locale", () => {
  it("main.js 必须给 Element Plus 注入中文 locale（否则空态显示英文 No Data）", () => {
    const main = read("main.js");
    expect(main).toContain("zh-cn");
    expect(main).toMatch(/locale:\s*zhCn/);
    // 变异防线：删掉 provideGlobalConfig 里的 `locale: zhCn,` ⇒ 上面的正则断言转红。
    // 还原后转绿。
  });

  it("zh-cn locale 的 table.emptyText 必须是中文，而非英文 No Data", async () => {
    const zhCn = (await import("element-plus/es/locale/lang/zh-cn"))
      .default as any;
    // locale 包把组件文案挂在 el.* 命名空间下
    expect(zhCn.el.table.emptyText).toBe("暂无数据");
    expect(zhCn.el.table.emptyText).not.toBe("No Data");
    // 变异防线：把 main.js 的 locale: zhCn 去掉 ⇒ 组件回退英文 "No Data"，
    // 第一条用例先红；本条同时锁死 locale 包本身的中文化不被误换回英文。
  });
});

describe("FE-2 R2 · Element Plus 图标登记回归", () => {
  const REGISTRY = "plugins/element-plus-icons.ts";
  // A-M2：平台图标映射收敛到 src/config/platformIcons.ts（全站唯一来源），
  // 组件本身不再直接 import 图标，而是委派给 platformIconOf。
  // ⇒ 守卫必须沿委派链去找「实际被用到的图标名」，否则会把「已登记」误判成「漏登记」。
  const PLATFORM_ICON_MODULE = "config/platformIcons.ts";

  /** 收集某文件里实际用到的图标名：直接 import 的 + 委派给 platformIcons.ts 的 */
  function iconNamesOf(file: string): string[] {
    const src = read(file);
    const direct = src.match(
      /import\s*\{([^}]*)\}\s*from\s*['"]@element-plus\/icons-vue['"]/,
    );
    if (direct) {
      return (direct[1] || "")
        .split(",")
        .map((s) =>
          s
            .trim()
            .split(/\s+as\s+/)[0]
            .trim(),
        )
        .filter(Boolean);
    }
    // 委派链：组件 import 了 @/config/platformIcons ⇒ 图标名在映射模块里
    if (/from\s*['"]@\/config\/platformIcons['"]/.test(src)) {
      const shared = read(PLATFORM_ICON_MODULE);
      const names = [
        ...shared.matchAll(/\b([A-Z][A-Za-z0-9]*)\s*,?\s*$/gm),
      ].map((m) => m[1]);
      // 同一图标在 import 清单与映射表里各出现一次 ⇒ 去重，避免报错信息里重复
      return [...new Set(names)];
    }
    return [];
  }

  it("PlatformButtonGroup.vue 用到的图标必须全部登记（漏登记 ⇒ 运行时空图标）", () => {
    const registry = read(REGISTRY);
    const names = iconNamesOf("components/PlatformButtonGroup.vue");

    expect(
      names.length,
      "PlatformButtonGroup 必须能追到实际用到的图标名",
    ).toBeGreaterThan(0);

    const missing = names.filter(
      (n) => !new RegExp(`\\b${n}\\b`).test(registry),
    );
    expect(missing, `未登记图标：${missing.join(", ")}`).toEqual([]);
    // 变异防线：从注册表删掉 Cellphone / Compass / Notebook 任一 ⇒ missing 非空，用例红。
    // 还原后转绿。（这正是第 1 批引入的回归，已由本卡补登记修复。）
  });
});

describe("FE-2 R2 · A-M1 侧栏分组名与链接名去重", () => {
  it("分组标题不得与同组内的链接名重名", () => {
    const sidebar = read("layout/components/Sidebar.vue");
    // 抽出分组标题
    const sectionTitles = [
      ...sidebar.matchAll(/nav-section-title[\s\S]*?<span>([^<]+)<\/span>/g),
    ].map((m) => m[1].trim());
    expect(sectionTitles.length).toBeGreaterThan(0);

    // 抽出所有链接名（含 tooltip content 与 nav-text）
    const linkNames = [
      ...sidebar.matchAll(/<span class="nav-text">([^<]+)<\/span>/g),
    ].map((m) => m[1].trim());

    for (const title of sectionTitles) {
      const dup = linkNames.filter((n) => n === title);
      expect(dup, `侧栏链接名「${title}」与分组名重名（A-M1）`).toEqual([]);
    }
    // 变异防线：把 /seo/optimize 的链接名改回「SEO 优化」（与分组同名）⇒ dup 非空，用例红。
    // 还原为「内容优化」后转绿。
  });
});
