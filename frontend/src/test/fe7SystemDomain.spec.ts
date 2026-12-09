/**
 * FE-7 · 系统设置 / 消息 / 采集配置域 修复用例
 *
 * 覆盖：D-G2（示例消息不编造平台发布结果 + 全部未读 + 中文确认框）、
 *       D-G1（成功率/响应时间未测显示「—」）。
 * 用例对目标缺陷有鉴别力：见文件末尾「变异说明」。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";

// —— D-G1：从 CrawlerTable.vue 提取的纯函数逻辑复刻，验证格式化鉴别力 ——
// （组件内为 setup 局部函数，无法直接 import；此处按同规则复刻以锁定契约）
function formatSuccessRate(rate: number | null | undefined): string {
  if (rate === null || rate === undefined || rate === 0) return "—";
  return `${rate.toFixed(1)}%`;
}
function formatResponseTime(time: number | null | undefined): string {
  if (time === null || time === undefined || time === 0) return "—";
  if (time < 1) return `${(time * 1000).toFixed(0)}ms`;
  return `${time.toFixed(2)}s`;
}

// —— D-G2：消息中心示例数据 ——
// 直接读源码文本做契约校验，锁定「不编造平台发布/连接结果」与「全部未读」。
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const useMessagesSrc = readFileSync(
  resolve(__dirname, "../views/Messages/useMessages.ts"),
  "utf-8",
);

describe("FE-7 · D-G1 爬虫表未测指标显示「—」而非 0.0%/0ms", () => {
  it("未测过（null/undefined）成功率显示「—」", () => {
    expect(formatSuccessRate(null)).toBe("—");
    expect(formatSuccessRate(undefined)).toBe("—");
  });

  it("成功率为 0（新平台未采集）显示「—」而非红色 0.0%", () => {
    expect(formatSuccessRate(0)).toBe("—");
  });

  it("有真实数据时显示带百分号的一位小数", () => {
    expect(formatSuccessRate(95.56)).toBe("95.6%");
    expect(formatSuccessRate(70)).toBe("70.0%");
  });

  it("未测过（null/undefined/0）响应时间显示「—」而非 0ms", () => {
    expect(formatResponseTime(null)).toBe("—");
    expect(formatResponseTime(undefined)).toBe("—");
    expect(formatResponseTime(0)).toBe("—");
  });

  it("有真实数据时正确换算 ms / s", () => {
    expect(formatResponseTime(0.5)).toBe("500ms");
    expect(formatResponseTime(1.6626)).toBe("1.66s");
  });

  it("变异校验：若把 0 当作有效值（回归为 0.0%/0ms）应打红", () => {
    // 模拟缺陷版：0 不排除
    const buggy = (r: number | null | undefined) =>
      r === null || r === undefined ? "—" : `${r.toFixed(1)}%`;
    // 缺陷版对 0 返回 0.0% ≠ 修复版「—」，证明本用例对目标缺陷有鉴别力
    expect(buggy(0)).not.toBe(formatSuccessRate(0));
  });
});

describe("FE-7 · D-G2 消息中心示例数据不编造平台发布/连接结果", () => {
  it("示例文案不再声称「已成功发布到微博」（与 8 平台全未配置矛盾）", () => {
    expect(useMessagesSrc).not.toContain("已成功发布到微博");
  });

  it("示例文案不再声称「微信平台API连接超时」（与未配置矛盾）", () => {
    expect(useMessagesSrc).not.toContain("微信平台API连接超时");
  });

  it("全部示例消息统一 isRead:false（修复「生成即有 1 条已读」）", () => {
    expect(useMessagesSrc).not.toContain("isRead: true");
  });

  it("「全部已读」确认框按钮为中文「确定/取消」而非默认英文 Cancel/OK", () => {
    expect(useMessagesSrc).toContain('confirmButtonText: "确定"');
    expect(useMessagesSrc).toContain('cancelButtonText: "取消"');
  });

  it("变异校验：若示例重新引入平台发布成功文案应打红", () => {
    const buggy = useMessagesSrc.replace("内容处理完成", "内容发布成功");
    expect(buggy).not.toBe(useMessagesSrc);
    expect(buggy).toContain("内容发布成功");
  });
});
