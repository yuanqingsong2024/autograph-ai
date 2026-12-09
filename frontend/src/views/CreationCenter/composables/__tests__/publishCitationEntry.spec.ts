/**
 * publishCitationEntry 单测（Kanban t_b3acca48 / P1-9-FE）
 *
 * 覆盖：
 * - 有真实 URL（has_publish_url=true）→ 显示入口
 * - 无 URL → 显示按平台分的原因，绝不显示假链接
 * - 头条/小红书（管理页 URL 非空但 has_publish_url=false）→ 不显示入口且有原因
 * - 变异打红：把显示条件弱化成「publish_url 非空即显示」必须变红
 */
import { describe, it, expect } from "vitest";
import {
  resolveCitationEntry,
  PUBLISH_URL_REASON,
} from "@/views/CreationCenter/composables/publishCitationEntry";

describe("resolveCitationEntry · 只有 has_publish_url 为真才显示入口", () => {
  it("微博有真实 URL → 显示入口，带 url 与 title", () => {
    const r = resolveCitationEntry({
      title: "我的文章",
      platform: "weibo",
      publish_url: "https://weibo.com/123/abc",
      has_publish_url: true,
      platform_post_id: "mid_999",
    });
    expect(r.showEntry).toBe(true);
    expect(r.url).toBe("https://weibo.com/123/abc");
    expect(r.title).toBe("我的文章");
    expect(r.reason).toBe("");
  });

  it("微信无 URL → 不显示入口，原因=该平台未返回已发布链接", () => {
    const r = resolveCitationEntry({
      title: "x",
      platform: "wechat",
      publish_url: "",
      has_publish_url: false,
    });
    expect(r.showEntry).toBe(false);
    expect(r.reason).toBe(PUBLISH_URL_REASON.NO_LINK);
    expect(r.url).toBe("");
  });

  it("头条（管理页 URL 非空但 has_publish_url=false）→ 不显示入口，原因=管理页地址", () => {
    const r = resolveCitationEntry({
      title: "x",
      platform: "toutiao",
      publish_url: "https://mp.toutiao.com/profile_v4/graphic/articles",
      has_publish_url: false,
    });
    expect(r.showEntry).toBe(false);
    expect(r.reason).toBe(PUBLISH_URL_REASON.ADMIN_PAGE_ONLY);
    expect(r.url).toBe("");
  });

  it("小红书同上 → 不显示入口，原因=管理页地址", () => {
    const r = resolveCitationEntry({
      title: "x",
      platform: "xiaohongshu",
      publish_url: "https://creator.xiaohongshu.com/creator/notes",
      has_publish_url: false,
    });
    expect(r.showEntry).toBe(false);
    expect(r.reason).toBe(PUBLISH_URL_REASON.ADMIN_PAGE_ONLY);
  });

  it("微博但 post_id 有、url 空 → 不显示入口，原因=仅有帖子 ID", () => {
    const r = resolveCitationEntry({
      title: "x",
      platform: "weibo",
      publish_url: "",
      has_publish_url: false,
      platform_post_id: "mid_1",
    });
    expect(r.showEntry).toBe(false);
    expect(r.reason).toBe(PUBLISH_URL_REASON.POST_ID_ONLY);
  });

  it("原因文案绝不包含拼成的假链接（帖子 ID 不进 URL）", () => {
    const r = resolveCitationEntry({
      title: "x",
      platform: "weibo",
      publish_url: "",
      has_publish_url: false,
      platform_post_id: "mid_1",
    });
    expect(r.reason).not.toMatch(/https?:\/\//);
    expect(r.reason).not.toContain("mid_1");
  });

  it("容错降级：后端未落地（无 has_publish_url 字段）→ 一律不显示入口", () => {
    // 即使 publish_url 非空，缺布尔也不放行（防止误显示假入口）
    const r = resolveCitationEntry({
      title: "x",
      platform: "weibo",
      publish_url: "https://weibo.com/1/2",
    });
    expect(r.showEntry).toBe(false);
  });

  it("双保险：has_publish_url=true 但 publish_url 空 → 仍不显示", () => {
    const r = resolveCitationEntry({
      title: "x",
      platform: "weibo",
      publish_url: "",
      has_publish_url: true,
      platform_post_id: "mid_2",
    });
    expect(r.showEntry).toBe(false);
    expect(r.reason).toBe(PUBLISH_URL_REASON.POST_ID_ONLY);
  });
});

describe("变异打红 · 显示条件弱化为「publish_url 非空即显示」", () => {
  // 变异：把 resolveCitationEntry 的 showEntry 条件从
  // `hasFlag && url.length > 0` 改成 `url.length > 0`。
  // 下列断言在变异前通过；变异后头条/小红书会被错误放行 ⇒ 变红。
  it("头条管理页 URL 非空但 has_publish_url=false ⇒ 必须仍不显示（变异后此断言变红）", () => {
    const toutiao = resolveCitationEntry({
      title: "x",
      platform: "toutiao",
      publish_url: "https://mp.toutiao.com/profile_v4/graphic/articles",
      has_publish_url: false,
    });
    expect(toutiao.showEntry).toBe(false);

    const xhs = resolveCitationEntry({
      title: "x",
      platform: "xiaohongshu",
      publish_url: "https://creator.xiaohongshu.com/creator/notes",
      has_publish_url: false,
    });
    expect(xhs.showEntry).toBe(false);
  });
});
