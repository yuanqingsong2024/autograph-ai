/**
 * PublishingHistoryList 引用观察入口渲染单测（Kanban t_b3acca48 / P1-9-FE）
 *
 * 证伪性：
 * - 有真实 URL → 渲染「去观察引用」按钮，点击 emit observe-citation 带 url/title
 * - 无 URL → 渲染原因文案，页面文本不得出现把帖子 ID 拼成的链接
 * - 头条/小红书 → 不渲染入口，渲染管理页原因
 * - 变异：把显示条件弱化成「publish_url 非空即显示」⇒ 头条/小红书会渲染入口 ⇒ 变红
 */
import { describe, it, expect, vi } from "vitest";
import { mount } from "@vue/test-utils";
import PublishingHistoryList from "@/views/CreationCenter/components/PublishingHistoryList.vue";

const platformName = (p) =>
  ({ weibo: "微博", toutiao: "头条", xiaohongshu: "小红书", wechat: "微信" })[
    p
  ] || p;

const mountList = (items) =>
  mount(PublishingHistoryList, {
    props: {
      items,
      total: items.length,
      platformName,
    },
  });

describe("PublishingHistoryList · 去观察引用入口", () => {
  it("微博有真实 URL → 显示「去观察引用」，点击 emit 带 url/title", async () => {
    const wrapper = mountList([
      {
        id: 1,
        title: "微博文章",
        platforms: [{ name: "weibo", success: true }],
        time: "刚刚",
        publish_url: "https://weibo.com/123/abc",
        has_publish_url: true,
        platform_post_id: "mid_1",
      },
    ]);
    const btn = wrapper.find('[data-testid="citation-entry-1"]');
    expect(btn.exists()).toBe(true);
    expect(btn.text()).toContain("去观察引用");
    await btn.trigger("click");
    const emitted = wrapper.emitted("observe-citation");
    expect(emitted).toBeTruthy();
    expect(emitted[0][0]).toMatchObject({
      showEntry: true,
      url: "https://weibo.com/123/abc",
      title: "微博文章",
    });
  });

  it("微信无 URL → 显示原因，不显示入口，无假链接", () => {
    const wrapper = mountList([
      {
        id: 2,
        title: "微信文章",
        platforms: [{ name: "wechat", success: true }],
        time: "刚刚",
        publish_url: "",
        has_publish_url: false,
      },
    ]);
    expect(wrapper.find('[data-testid="citation-entry-2"]').exists()).toBe(
      false,
    );
    const reason = wrapper.find('[data-testid="citation-reason-2"]');
    expect(reason.exists()).toBe(true);
    expect(reason.text()).toBe("该平台未返回已发布链接");
    expect(wrapper.text()).not.toMatch(/https?:\/\//);
  });

  it("头条（管理页 URL 非空但 has_publish_url=false）→ 不显示入口，显示管理页原因", () => {
    const wrapper = mountList([
      {
        id: 3,
        title: "头条文章",
        platforms: [{ name: "toutiao", success: true }],
        time: "刚刚",
        publish_url: "https://mp.toutiao.com/profile_v4/graphic/articles",
        has_publish_url: false,
      },
    ]);
    expect(wrapper.find('[data-testid="citation-entry-3"]').exists()).toBe(
      false,
    );
    expect(wrapper.find('[data-testid="citation-reason-3"]').text()).toBe(
      "该平台当前只返回创作中心管理页地址，非内容地址",
    );
  });

  it("小红书同上 → 不显示入口，显示管理页原因", () => {
    const wrapper = mountList([
      {
        id: 4,
        title: "小红书笔记",
        platforms: [{ name: "xiaohongshu", success: true }],
        time: "刚刚",
        publish_url: "https://creator.xiaohongshu.com/creator/notes",
        has_publish_url: false,
      },
    ]);
    expect(wrapper.find('[data-testid="citation-entry-4"]').exists()).toBe(
      false,
    );
    expect(wrapper.find('[data-testid="citation-reason-4"]').text()).toBe(
      "该平台当前只返回创作中心管理页地址，非内容地址",
    );
  });

  it("变异打红：条件弱化成 publish_url 非空即显示 ⇒ 头条会渲染入口 ⇒ 本用例变红", () => {
    // 变异前：has_publish_url=false ⇒ 不渲染入口（本断言通过）
    // 变异后（弱化为 url 非空即显示）：头条渲染入口 ⇒ 下一行断言转红
    const wrapper = mountList([
      {
        id: 5,
        title: "头条变异探针",
        platforms: [{ name: "toutiao", success: true }],
        time: "刚刚",
        publish_url: "https://mp.toutiao.com/profile_v4/graphic/articles",
        has_publish_url: false,
      },
    ]);
    expect(wrapper.find('[data-testid="citation-entry-5"]').exists()).toBe(
      false,
    );
  });
});
