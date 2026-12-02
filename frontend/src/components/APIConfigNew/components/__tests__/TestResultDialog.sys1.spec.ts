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
  it("isFallback=true 时渲染降级告警，不得只显示「测试成功」", async () => {
    await renderDialog({
      platformName: "微博热搜",
      success: true,
      itemsCount: 3,
      responseTime: 4.9,
      isFallback: true,
      items: [{ title: "#今日热点新闻#" }],
    });

    const text = bodyText();
    expect(text).toContain("结果为降级数据");
    expect(text).toContain("不是真实热搜");
    expect(text).toContain("接口连通，但采集被拦截");
    expect(text).not.toContain("测试成功");
  });

  it("isFallback=false 时保持正常成功文案，不出现降级告警", async () => {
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
    expect(text).not.toContain("结果为降级数据");
    expect(text).not.toContain("采集被拦截");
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
