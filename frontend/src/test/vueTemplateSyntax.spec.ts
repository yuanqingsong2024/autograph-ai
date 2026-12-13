import { readdirSync, statSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, it, expect } from "vitest";
import { parse } from "@vue/compiler-sfc";

/**
 * 全量 .vue 模板语法门禁。
 *
 * 为什么需要：`vue-tsc --noEmit` 与 Vitest 都**不解析**「未被测试渲染路径」的模板，
 * 合并冲突遗留的多余闭合标签（`</el-form-item>` 重复）或「标签属性位里的 HTML 注释」
 * 都能通过 typecheck 与单测，却会让 `vite build` 直接失败
 * （RolldownError: Element is missing end tag / Invalid end tag）。
 *
 * 2026-12-10 实测：P0 合并后的 `vite build` 曾因两处模板语法错误失败，
 * 而当时的 `vue-tsc` 是 0 错、Vitest 全绿 —— 本用例即为此类缺陷设卡。
 */
const SRC_ROOT = join(process.cwd(), "src");
const SKIP_DIRS = new Set(["node_modules", "dist", "coverage", ".git"]);

function collectVueFiles(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    if (SKIP_DIRS.has(name)) continue;
    const p = join(dir, name);
    if (statSync(p).isDirectory()) collectVueFiles(p, out);
    else if (name.endsWith(".vue")) out.push(p);
  }
  return out;
}

describe("全量 .vue 模板语法（vite build 前置门禁）", () => {
  const files = collectVueFiles(SRC_ROOT);

  it("扫描到 .vue 文件", () => {
    expect(files.length).toBeGreaterThan(100);
  });

  it("所有 .vue 文件的 SFC 模板语法合法", () => {
    const errors: string[] = [];
    for (const f of files) {
      const source = readFileSync(f, "utf8");
      const rel = f.replace(SRC_ROOT + "/", "");
      const { descriptor, errors: parseErrors } = parse(source, { filename: f });
      // 历史遗留：文件被清空为仅注释（无 template / 无 script），且无人引用 ⇒ 跳过
      if (!descriptor.template && !descriptor.script && !descriptor.scriptSetup) continue;
      for (const e of parseErrors ?? []) {
        errors.push(`${rel}: ${e.message} @${e.loc?.start?.line}:${e.loc?.start?.column}`);
      }
    }
    expect(errors, `\n${errors.join("\n")}\n`).toEqual([]);
  }, 60_000);
});
