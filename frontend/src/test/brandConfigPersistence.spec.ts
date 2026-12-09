/**
 * D-S4 · 设置页「品牌配置」必须真实持久化（合并裁决后回归护栏）
 *
 * 走查现象：品牌名称、品牌网址都为空 → 点「保存」→ 提示「品牌配置已保存」，
 * 但刷新后什么都没了（FE-7 原实现只写 localStorage，从未调用后端）。
 *
 * 本用例锁契约（读源码校验）：
 * 1) 不得再用 localStorage 当「持久化」；
 * 2) 必须调用 /brands（后端 brands 表有 name/domain 字段）；
 * 3) 保存后必须重读校验，一致才算成功（禁止先报成功）。
 *
 * 鉴别力：把 brands.update 换回 localStorage.setItem、或去掉重读校验，
 * 对应用例会打红。
 */
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const src = readFileSync(
  resolve(__dirname, "../views/Settings/components/BrandConfig.vue"),
  "utf-8",
);

describe("D-S4 · 品牌配置必须真实持久化到后端", () => {
  it("不得再用 localStorage 作为持久化手段", () => {
    expect(src).not.toContain("localStorage.setItem");
    expect(src).not.toContain("STORAGE_KEY");
  });

  it("必须调用后端 brands API（后端 brands 表含 name/domain）", () => {
    expect(src).toContain('from "@/api/modules/brands"');
    expect(src).toContain("brands.create(");
    expect(src).toContain("brands.update(");
  });

  it("保存后必须重读校验，一致才提示成功", () => {
    expect(src).toContain("brands.get(");
    // 重读值与写入值不一致时必须报错而不是报成功
    expect(src).toContain("重读不一致");
    expect(src).toContain("ElMessage.error(");
  });

  it("品牌名称必填校验（前端 rules + 保存前兜底）", () => {
    expect(src).toContain("required: true");
    expect(src).toContain("品牌名称不能为空");
  });

  it("变异校验：若把持久化改回 localStorage（缺陷原状）应打红", () => {
    const buggy = `localStorage.setItem(STORAGE_KEY, JSON.stringify({ brandName: form.brandName }));`;
    expect(buggy).toContain("localStorage.setItem");
    // 真实源码里必须没有它
    expect(src).not.toContain("localStorage.setItem");
  });
});
