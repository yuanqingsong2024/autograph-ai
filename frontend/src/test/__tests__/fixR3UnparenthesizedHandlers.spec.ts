/**
 * FIX-R3 · 机械门禁用例 —— 「@click 无括号 ⇒ 事件对象污染函数实参」检测器
 *
 * 覆盖：
 *   1) 门禁脚本对 4 处已修缺陷**不再**报错（回归保护）；
 *   2) 门禁脚本对 ImageDisplay.vue 的 3 处 `retryLoad` **不报错**（不得误杀正确写法）；
 *   3) 门禁脚本**有鉴别力**：把任一处改回无括号 ⇒ 必须报红；还原 ⇒ 转绿；
 *   4) 单元级：载荷分类器 / 签名提取 / 模板切片的边界行为。
 *
 * 每个用例都带「变异 → 打红 → 还原转绿」的鉴别力说明。
 */
import { describe, it, expect } from "vitest";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  scanRoot,
  scanFile,
  collectUnparenthesizedBindings,
  collectFunctionSignatures,
  parseParamNames,
  splitSfc,
  classifyPayloadArg,
  EVENT_PARAM_NAMES,
} from "../../../scripts/check-unparenthesized-handlers.mjs";

const FRONTEND_ROOT = resolve(__dirname, "..", "..", "..");
const SRC_ROOT = resolve(FRONTEND_ROOT, "src");

const readSrc = (p: string) => readFileSync(resolve(SRC_ROOT, p), "utf-8");

/** 扫全仓，返回违规列表 */
const scanAll = () => scanRoot(SRC_ROOT, FRONTEND_ROOT).violations;

// ===========================================================================
// 1. 当前代码库：门禁必须绿
// ===========================================================================

describe("FIX-R3 门禁 · 当前代码库", () => {
  it("全仓扫描无违规（4 处缺陷已修）", () => {
    const violations = scanAll();
    expect(violations.map((v) => `${v.file}:${v.line} ${v.handler}`)).toEqual(
      [],
    );
  });

  it("⛔ ImageDisplay.vue 的 3 处 retryLoad 不被误判为缺陷", () => {
    const violations = scanAll().filter((v) =>
      v.file.endsWith("ImageDisplay.vue"),
    );
    expect(violations).toEqual([]);
  });

  it("ImageDisplay.vue 仍是无括号绑定（未被改成括号，stopPropagation 未被破坏）", () => {
    const src = readSrc("components/ImageDisplay.vue");
    const { template } = splitSfc(src);
    const bindings = collectUnparenthesizedBindings(template);
    const retryLoads = bindings.filter((b) => b.handler === "retryLoad");
    // ⛔ 注意：实际是 4 处无括号绑定，不是编排方清单里的 3 处 ——
    // 任务书只列了 23/64/113，漏了 67 行的 `@click.stop="retryLoad"`。
    // 4 处都必须保持无括号（加括号会破坏 stopPropagation）。
    expect(retryLoads.length).toBe(4);
    // retryLoad 仍接收 event 并主动 stopPropagation
    expect(src).toMatch(/const retryLoad = async \(event\)/);
    expect(src).toMatch(/event\?\.stopPropagation\(\)/);
  });
});

// ===========================================================================
// 2. 门禁自证有鉴别力：改回无括号 ⇒ 报红；还原 ⇒ 转绿
// ===========================================================================

/** 变异函数：接收文件原始内容，返回变异后的内容 */
type MutationFn = (_original: string) => string;

/**
 * 把某个 .vue 临时改坏 ⇒ 门禁必须报红 ⇒ 还原 ⇒ 必须转绿。
 * 结束时无论成败都还原，绝不把变异留在仓库里。
 */
describe("FIX-R3 门禁 · 鉴别力（变异 → 打红 → 还原转绿）", () => {
  const withMutation = (
    rel: string,
    mutate: MutationFn,
    expectHandler: string,
  ) => {
    const abs = resolve(SRC_ROOT, rel);
    const original = readFileSync(abs, "utf-8");
    const mutated = mutate(original);
    // 变异必须真的生效，否则用例是假绿
    expect(mutated).not.toBe(original);
    // 基线：未变异时门禁必须绿
    expect(scanFile(abs, rel, FRONTEND_ROOT).violations).toEqual([]);
    writeFileSync(abs, mutated);
    try {
      const mutatedViolations = scanFile(abs, rel, FRONTEND_ROOT).violations;
      expect(mutatedViolations.length).toBeGreaterThan(0);
      expect(mutatedViolations.map((v) => v.handler)).toContain(expectHandler);
    } finally {
      writeFileSync(abs, original);
    }
    // 还原 ⇒ 转绿
    expect(scanFile(abs, rel, FRONTEND_ROOT).violations).toEqual([]);
  };

  it('GeoCitability.vue：@click="analyzeUrl()" 改回无括号 ⇒ 门禁报红', () => {
    withMutation(
      "views/GEO/GeoCitability.vue",
      (original) =>
        original.replace('@click="analyzeUrl()"', '@click="analyzeUrl"'),
      "analyzeUrl",
    );
  });

  it('GeoCitability.vue：@click="analyzeText()" 改回无括号 ⇒ 门禁报红', () => {
    withMutation(
      "views/GEO/GeoCitability.vue",
      (original) =>
        original.replace('@click="analyzeText()"', '@click="analyzeText"'),
      "analyzeText",
    );
  });

  it('AIVisibilityResults.vue：@click="retryDetail" 改回无括号的 loadDetail ⇒ 门禁报红', () => {
    withMutation(
      "views/GEO/AIVisibilityResults.vue",
      (original) =>
        original.replace('@click="retryDetail"', '@click="loadDetail"'),
      "loadDetail",
    );
  });

  it('AIVisibilityResults.vue：@click="retryResults" 改回无括号的 loadResults ⇒ 门禁报红', () => {
    withMutation(
      "views/GEO/AIVisibilityResults.vue",
      (original) =>
        original.replace('@click="retryResults"', '@click="loadResults"'),
      "loadResults",
    );
  });
});

// ===========================================================================
// 3. 单元级：各解析环节的边界行为
// ===========================================================================

describe("FIX-R3 门禁 · 单元级", () => {
  it("parseParamNames：跳过默认值里的嵌套括号，取顶层形参名", () => {
    expect(parseParamNames("forceRefresh = false")).toEqual(["forceRefresh"]);
    expect(parseParamNames("a, b = {x: 1}, c")).toEqual(["a", "b", "c"]);
    expect(parseParamNames("trackerIdValue: number, runId: number")).toEqual([
      "trackerIdValue",
      "runId",
    ]);
    // 解构形参不可解析 ⇒ null（⇒ 不判定，不误报）
    expect(parseParamNames("{ a, b }")).toBeNull();
    expect(parseParamNames("")).toEqual([]);
  });

  it("collectFunctionSignatures：识别 function / 箭头函数 / 对象方法", () => {
    const script = `
      function decl(a) {}
      const arrow = (b) => b;
      const asyncArrow = async (c) => c;
      const expr = function (d) {};
      const obj = { method(e) {} };
    `;
    const sigs = collectFunctionSignatures(script);
    expect(sigs.get("decl")?.params).toEqual(["a"]);
    expect(sigs.get("arrow")?.params).toEqual(["b"]);
    expect(sigs.get("asyncArrow")?.params).toEqual(["c"]);
    expect(sigs.get("expr")?.params).toEqual(["d"]);
    expect(sigs.get("method")?.params).toEqual(["e"]);
  });

  it("collectUnparenthesizedBindings：只取裸标识符，带括号/表达式一律不取", () => {
    const t = `<button @click="foo" @keyup="bar()" @change="baz.qux" @input="a + b" />`;
    const bindings = collectUnparenthesizedBindings(t).map((b) => b.handler);
    expect(bindings).toEqual(["foo"]);
  });

  it("splitSfc：⛔ 必须穿透嵌套 <template #slot> 插槽（否则漏扫后半段模板）", () => {
    const sfc = `<template>
  <div>
    <el-table>
      <template #default="{ row }">
        <el-button @click="doIt" />
      </template>
    </el-table>
  </div>
</template>
<script setup lang="ts">
function doIt(id: number) {}
</script>`;
    const { template, script } = splitSfc(sfc);
    // 插槽之后的模板内容必须仍在 template 段内
    expect(template).toContain('@click="doIt"');
    expect(template).toContain("</template>");
    expect(script).toContain("function doIt");
  });

  it("classifyPayloadArg：事件实参 ⇒ event，业务实参 ⇒ domain", () => {
    expect(classifyPayloadArg("event")).toBe("event");
    expect(classifyPayloadArg("evt")).toBe("event");
    expect(classifyPayloadArg("e")).toBe("event");
    expect(classifyPayloadArg("props.item")).toBe("domain");
    expect(classifyPayloadArg("method.type")).toBe("domain");
    expect(classifyPayloadArg("record")).toBe("domain");
    expect(classifyPayloadArg("value")).toBe("domain");
  });

  it("EVENT_PARAM_NAMES：包含 event / $event / e / evt", () => {
    for (const n of ["event", "$event", "e", "evt"]) {
      expect(EVENT_PARAM_NAMES.has(n)).toBe(true);
    }
  });
});
