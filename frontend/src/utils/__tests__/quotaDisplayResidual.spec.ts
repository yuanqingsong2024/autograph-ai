/**
 * 配额展示工具回归用例（FE-R2c：B-S5 / B-G4）
 *
 * 纯函数层：格式化重置时间、判定额度用尽、生成 inline 原因文案。
 */
import { describe, expect, it } from "vitest";
import {
  formatResetAt,
  isQuotaExhausted,
  pickFeatureUsage,
  quotaExhaustedReason,
} from "@/utils/quota-display";

const exhausted = {
  feature: "website_audit",
  label: "网站审计",
  used: 1,
  limit: 1,
  remaining: 0,
  is_unlimited: false,
  reset_at: "2027-01-01",
};

describe("formatResetAt", () => {
  it("后端日历日期保持日期，不受浏览器时区影响（跨年不歧义）", () => {
    expect(formatResetAt("2027-01-01")).toBe("2027 年 1 月 1 日");
    expect(formatResetAt("2028-02-29")).toBe("2028 年 2 月 29 日");
    expect(formatResetAt("2027-01-01", false)).toBe("1 月 1 日");
  });

  it("ISO 时间戳按浏览器本地时区显示，而非假定 CI 位于 UTC+8", () => {
    const timestamp = "2026-12-31T16:00:00Z";
    const [month, day, year] = new Intl.DateTimeFormat("en-US", {
      year: "numeric",
      month: "numeric",
      day: "numeric",
    }).format(new Date(timestamp)).split("/");
    expect(formatResetAt(timestamp)).toBe(`${year} 年 ${month} 月 ${day} 日`);
    expect(formatResetAt(timestamp, false)).toBe(`${month} 月 ${day} 日`);
  });

  it("空串/非法值返回 null（不展示，也不编造日期）", () => {
    expect(formatResetAt("")).toBeNull();
    expect(formatResetAt(undefined)).toBeNull();
    expect(formatResetAt(null)).toBeNull();
    expect(formatResetAt("not-a-date")).toBeNull();
    expect(formatResetAt("2027-02-29")).toBeNull();
    expect(formatResetAt("2027-02-30")).toBeNull();
  });
});

describe("isQuotaExhausted", () => {
  it("remaining 为 0 时判定用尽", () => {
    expect(isQuotaExhausted(exhausted)).toBe(true);
  });

  it("仍有剩余时不算用尽", () => {
    expect(isQuotaExhausted({ ...exhausted, used: 0, remaining: 1 })).toBe(false);
  });

  it("无限额度永不算用尽", () => {
    expect(isQuotaExhausted({ ...exhausted, is_unlimited: true })).toBe(false);
  });

  it("limit 缺失/为 0 视为查不到额度，不误禁用", () => {
    expect(isQuotaExhausted({ ...exhausted, limit: 0, remaining: 0 })).toBe(false);
    expect(isQuotaExhausted(null)).toBe(false);
  });

  it("缺 remaining 字段时按 limit - used 兜底", () => {
    const { remaining, ...rest } = exhausted;
    expect(isQuotaExhausted(rest as any)).toBe(true);
  });
});

describe("quotaExhaustedReason", () => {
  it("额度用尽且带 reset_at：文案含已用/上限与重置时间", () => {
    const text = quotaExhaustedReason(exhausted, "网站审计");
    expect(text).toBe("本月网站审计额度已用尽（1/1），将于 2027 年 1 月 1 日重置");
  });

  it("缺 reset_at：退化为「等待重置或升级」，不编造日期", () => {
    const text = quotaExhaustedReason({ ...exhausted, reset_at: "" }, "网站审计");
    expect(text).toBe("本月网站审计额度已用尽（1/1），请等待额度重置或升级套餐");
    expect(text).not.toContain("将于");
  });

  it("后端没给 label 时用调用方传入的兜底名", () => {
    const text = quotaExhaustedReason({ ...exhausted, label: "" }, "技术 SEO 分析");
    expect(text).toContain("本月技术 SEO 分析额度已用尽");
  });

  it("额度未用尽时返回 null（页面不显示任何额度提示）", () => {
    expect(quotaExhaustedReason({ ...exhausted, used: 0, remaining: 1 }, "网站审计")).toBeNull();
    expect(quotaExhaustedReason(null, "网站审计")).toBeNull();
  });
});

describe("pickFeatureUsage", () => {
  it("按 feature 键取到对应项", () => {
    const usage = { features: [exhausted, { ...exhausted, feature: "technical_seo" }] };
    expect(pickFeatureUsage(usage, "technical_seo")?.feature).toBe("technical_seo");
  });

  it("键不存在或响应为空时返回 null", () => {
    expect(pickFeatureUsage({ features: [exhausted] }, "technical_seo")).toBeNull();
    expect(pickFeatureUsage(null, "website_audit")).toBeNull();
    expect(pickFeatureUsage({}, "website_audit")).toBeNull();
  });
});
