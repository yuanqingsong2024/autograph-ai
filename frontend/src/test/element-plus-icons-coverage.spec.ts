/**
 * PERF-BUNDLE-02 守门测试：Element Plus 图标「按需注册」覆盖率
 *
 * 为什么需要这条测试：
 * - `src/main.js` 不再 `import * as ElementPlusIconsVue` 全量注册（省 ~225 KB 首屏 JS），
 *   改为只注册 `src/plugins/element-plus-icons.ts` 里显式列出的图标。
 * - 代价是：任何「新用到但忘登记」的图标都会在**运行时**才暴露（图标空白 + Vue 警告），
 *   而这在构建/类型检查里都发现不了。
 * - 本测试把这件事前移到单测：扫全仓（模板标签 / 显式 import / 字符串动态解析）取并集，
 *   断言「用到 ⊆ 已登记」，漏登记即红。
 *
 * 鉴别力（为什么不是空断言）：
 * - 若把 `element-plus-icons.ts` 里某个图标（例如 `Pointer`）删掉，本测试必须变红；
 * - 若有人改回全量注册（293 个），第二个断言（注册数量上限）必须变红。
 */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { elementPlusIcons } from "@/plugins/element-plus-icons";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../..");
const SRC = path.join(ROOT, "src");
const REGISTRY_FILE = "plugins/element-plus-icons.ts";

function walk(dir: string, acc: string[] = []): string[] {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name === "node_modules") continue;
      walk(p, acc);
    } else if (/\.(vue|ts|js)$/.test(entry.name)) {
      acc.push(p);
    }
  }
  return acc;
}

/** @element-plus/icons-vue 导出的全部图标名（293 个） */
function allIconExports(): Set<string> {
  const entry = path.join(
    ROOT,
    "node_modules/@element-plus/icons-vue/dist/index.js",
  );
  const source = fs.readFileSync(entry, "utf8");
  const names = new Set<string>();
  for (const m of source.matchAll(/^export\s*\{([^}]*)\}/gm)) {
    for (const raw of m[1].split(",")) {
      const name = raw
        .trim()
        .split(/\s+as\s+/)
        .pop()
        ?.trim();
      if (name) names.add(name);
    }
  }
  return names;
}

/** 全仓引用到的图标名并集 */
function usedIconNames(): Map<string, string[]> {
  const known = allIconExports();
  const used = new Map<string, string[]>();
  const add = (name: string, file: string) => {
    if (!known.has(name)) return;
    const rel = path.relative(ROOT, file);
    const list = used.get(name) ?? [];
    if (!list.includes(rel)) list.push(rel);
    used.set(name, list);
  };

  for (const file of walk(SRC)) {
    const rel = path.relative(ROOT, file);
    // 注册表自身不算“使用”
    if (rel.endsWith(REGISTRY_FILE)) continue;
    const source = fs.readFileSync(file, "utf8");

    // 1) 显式 import
    for (const m of source.matchAll(
      /import\s*\{([^}]*)\}\s*from\s*['"]@element-plus\/icons-vue['"]/g,
    )) {
      for (const raw of m[1].split(",")) {
        const name = raw
          .trim()
          .split(/\s+as\s+/)[0]
          ?.trim();
        if (name) add(name, file);
      }
    }

    // 2) 字符串字面量（`<component :is="meta.icon" />` 的取值来源）
    for (const m of source.matchAll(/['"`]([A-Z][A-Za-z0-9]{1,30})['"`]/g)) {
      add(m[1], file);
    }

    // 3) 模板里当标签用（`<el-icon><Pointer /></el-icon>`，未显式 import）
    if (file.endsWith(".vue")) {
      const template = source.split(/<script/)[0];
      for (const m of template.matchAll(/<([A-Z][A-Za-z0-9]*)[\s/>]/g)) {
        add(m[1], file);
      }
    }
  }
  return used;
}

describe("Element Plus 图标按需注册覆盖率（PERF-BUNDLE-02）", () => {
  it("全仓用到的图标必须全部已登记（漏登记 ⇒ 运行时空图标）", () => {
    const registered = new Set(Object.keys(elementPlusIcons));
    const used = usedIconNames();
    const missing = [...used.keys()]
      .filter((name) => !registered.has(name))
      .sort();

    expect(
      missing,
      `以下图标在 src/ 中被使用但未在 src/plugins/element-plus-icons.ts 登记：${missing.join(", ")}`,
    ).toEqual([]);
  });

  it("登记数量必须显著小于图标包全量（防止悄悄退回全量注册）", () => {
    const total = allIconExports().size;
    const count = Object.keys(elementPlusIcons).length;
    expect(total).toBeGreaterThan(200); // 包本身确实很大（当前 293）
    expect(count).toBeLessThanOrEqual(total * 0.6); // 至少砍掉 40%
  });
});
