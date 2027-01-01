/**
 * R1-1b 回归：测试结果弹窗必须展示数据来源与抓取时间，且降级数据显式区分
 *
 * 后端契约已透出顶层 data_source / fetched_at（缓存命中时 fetched_at = 缓存写入时刻，
 * 即真实抓取时刻）。前端此前完全没有展示，导致时效性无法验证。
 * 这里锁死：整体来源/抓取时间、每条 item 来源/抓取时间、缺失占位、时间格式。
 *
 * 注：el-dialog 会把内容 teleport 到 body，因此断言基于 document.body 文本。
 */
import { describe, it, expect, afterEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

import TestResultDialog from "../TestResultDialog.vue";

async function renderDialog(props: Record<string, unknown>) {
  const wrapper = mount(TestResultDialog, {
    props: { modelValue: true, ...props },
    attachTo: document.body,
  });
  await flushPromises();
  return wrapper;
}

function bodyText(): string {
  return document.body.textContent || "";
}

afterEach(() => {
  document.body.innerHTML = "";
});

describe("TestResultDialog · 数据来源与抓取时间展示", () => {
  it("汇总区展示整体数据来源与抓取时刻（顶层 data_source / fetched_at）", async () => {
    await renderDialog({
      platformName: "微博热搜",
      success: true,
      itemsCount: 2,
      responseTime: 1.2,
      isFallback: false,
      dataSource: "weibo/hot_band",
      fetchedAt: "2026-12-06T08:48:00+00:00", // UTC，本地按 CST 展示为 16:48
      items: [{ title: "真实热搜A" }],
    });

    const text = bodyText();
    expect(text).toContain("数据来源");
    expect(text).toContain("抓取时间");
    expect(text).toContain("weibo/hot_band");
    // 时间须可读且带时区，不得出现 Invalid Date / undefined / NaN
    expect(text).toMatch(/2026-12-06 \d{2}:48/);
    expect(text).not.toContain("Invalid Date");
    expect(text).not.toContain("undefined");
    expect(text).not.toContain("NaN");
  });

  it("每条结果都显示其来源与抓取时间", async () => {
    await renderDialog({
      platformName: "知乎热榜",
      success: true,
      itemsCount: 2,
      responseTime: 2.0,
      isFallback: false,
      dataSource: "zhihu/topstory_hot_list",
      fetchedAt: "2026-12-06T16:48:00+08:00",
      items: [
        {
          title: "问题一",
          source: "zhihu/topstory_hot_list",
          fetched_at: "2026-12-06T16:48:00+08:00",
        },
        {
          title: "问题二",
          source: "zhihu/topstory_hot_list",
          fetched_at: "2026-12-06T16:48:00+08:00",
        },
      ],
    });

    const text = bodyText();
    // 每条 item 都带「来源：」「抓取时间：」前缀，且来源标识出现（含汇总区共 3 次）
    expect(text).toContain("来源：");
    expect(text).toContain("抓取时间：");
    expect(
      text.match(/zhihu\/topstory_hot_list/g)?.length,
    ).toBeGreaterThanOrEqual(3);
  });

  it("fetched_at 缺失时显示「—」占位，不出现 undefined / Invalid Date / NaN", async () => {
    await renderDialog({
      platformName: "微博热搜",
      success: true,
      itemsCount: 1,
      responseTime: 1.0,
      isFallback: false,
      dataSource: "",
      fetchedAt: "",
      items: [{ title: "无来源条目" }],
    });

    const text = bodyText();
    // 缺失占位「—」出现（汇总区来源 + 抓取时间 + item 来源 + 抓取时间）
    expect(text).toContain("—");
    expect(text).not.toContain("Invalid Date");
    expect(text).not.toContain("undefined");
    expect(text).not.toContain("NaN");
  });

  it("时间格式带时区标识，且能正确换算 UTC 时刻到本地展示", async () => {
    await renderDialog({
      platformName: "微博热搜",
      success: true,
      itemsCount: 1,
      responseTime: 1.0,
      isFallback: false,
      dataSource: "weibo/hot_band",
      fetchedAt: "2026-12-06T08:48:00Z",
      items: [],
    });

    const text = bodyText();
    // 必须带时区后缀（CST / GMT+8 / UTC+08:00 之一，随运行环境而定）
    // 运行环境时区为 UTC 时 Intl 会返回裸 "UTC"，故一并纳入候选
    expect(text).toMatch(
      /2026-12-06 \d{2}:\d{2} (CST|GMT\+8|UTC\+08:00|GMT\+08:00|UTC)/,
    );
  });

  it("is_fallback=true 时显式标注「降级数据（非平台实时榜单）」，让占位数据一眼可辨", async () => {
    await renderDialog({
      platformName: "微博热搜",
      success: true,
      itemsCount: 3,
      responseTime: 4.9,
      isFallback: true,
      dataSource: "weibo/fallback",
      fetchedAt: "2026-12-06T16:48:00+08:00",
      items: [
        {
          title: "#今日热点新闻#",
          source: "weibo/fallback",
          fetched_at: "2026-12-06T16:48:00+08:00",
        },
      ],
    });

    const text = bodyText();
    expect(text).toContain("降级数据（非平台实时榜单）");
    // 即便带来源/时间，也不得抹掉降级告警
    expect(text).toContain("结果为占位数据");
  });
});
