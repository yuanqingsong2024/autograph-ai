/**
 * QA-1016 BUG-009 回归（F13-02）：Briefs 入口位于「SEO 优化」分组内，E-E-A-T 仍在 GEO 分组。
 */
import { describe, it, expect } from "vitest";
import source from "../Sidebar.vue?raw";

function sectionOf(marker: string): string {
  const idx = source.indexOf(marker);
  const seo = source.indexOf("<!-- SEO 优化 -->");
  const geo = source.indexOf("<!-- GEO 增长");
  const sys = source.indexOf("<!-- 系统 -->");
  if (idx > seo && idx < geo) return "seo";
  if (idx > geo && idx < sys) return "geo";
  return "other";
}

describe("Sidebar F13 分组", () => {
  it("nav-seo-briefs 在 SEO 组", () => {
    expect(sectionOf('data-testid="nav-seo-briefs"')).toBe("seo");
  });
  it("nav-geo-eeat 在 GEO 组", () => {
    expect(sectionOf('data-testid="nav-geo-eeat"')).toBe("geo");
  });
});
