/**
 * SYS1 回归：测试结果弹窗必须如实区分「真实采集」与「降级占位数据」
 *
 * 后端在目标站反爬拦截时会静默返回 is_fallback=true 的占位话题。
 * 若弹窗仍然只显示「测试成功」，用户会误以为采到的是真实热搜，
 * 属于「文案与事实不一致」。这里锁死渲染结果。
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

describe("TestResultDialog · 降级数据如实提示", () => {
  it("isFallback=true 时渲染占位告警，不得只显示「测试成功」", async () => {
    await renderDialog({
      platformName: "微博热搜",
      success: true,
      itemsCount: 3,
      responseTime: 4.9,
      isFallback: true,
      items: [{ title: "#今日热点新闻#" }],
    });

    const text = bodyText();
    expect(text).toContain("结果为占位数据");
    expect(text).toContain("不是真实热搜内容");
    expect(text).toContain("接口连通，但返回的是占位数据");
    // 占位态不得出现「测试成功」标题（统计里的「成功」已另作说明）
    expect(text).not.toContain("测试成功");
  });

  it("isFallback=true 且有 fallbackReason 时显著展示降级原因", async () => {
    await renderDialog({
      platformName: "知乎热榜",
      success: true,
      itemsCount: 5,
      responseTime: 3.1,
      isFallback: true,
      fallbackReason: "所有数据源（API接口、网页版）均不可用",
      items: [{ title: "通用提问" }],
    });

    const text = bodyText();
    expect(text).toContain("降级原因");
    expect(text).toContain("所有数据源（API接口、网页版）均不可用");
  });

  it("isFallback=false 时保持正常成功文案，不出现占位告警", async () => {
    await renderDialog({
      platformName: "微博热搜",
      success: true,
      itemsCount: 2,
      responseTime: 1.2,
      isFallback: false,
      items: [{ title: "真实热搜A" }],
    });

    const text = bodyText();
    expect(text).toContain("测试成功");
    expect(text).not.toContain("结果为占位数据");
    expect(text).not.toContain("返回的是占位数据");
  });

  it("失败态优先展示错误原因（未接入/反爬等具体说明）", async () => {
    await renderDialog({
      platformName: "抖音热点",
      success: false,
      error: "「抖音热点」尚未接入后端爬虫适配器，暂无法测试连通性",
    });

    const text = bodyText();
    expect(text).toContain("测试失败");
    expect(text).toContain("尚未接入后端爬虫适配器");
    expect(text).not.toContain("Not Found");
  });
});
