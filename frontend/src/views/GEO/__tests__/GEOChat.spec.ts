/**
 * GEOChat 非 mock 行为锁
 * - 必须调用 seoChat.send
 * - 后端失败时展示错误，不得注入假成功文案
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { nextTick } from "vue";
import { mount, flushPromises } from "@vue/test-utils";

const sendMock = vi.fn();

vi.mock("@/api/modules/seoGrowth", () => ({
  seoChat: {
    send: (...args: unknown[]) => sendMock(...args),
  },
}));

vi.mock("@/components/MarkdownRenderer.vue", () => ({
  default: { name: "MarkdownRenderer", props: ["content"], template: "<div class='md'>{{ content }}</div>" },
}));
vi.mock("@/components/charts/BarChart.vue", () => ({ default: { name: "BarChart", template: "<div />" } }));
vi.mock("@/components/charts/LineChart.vue", () => ({ default: { name: "LineChart", template: "<div />" } }));
vi.mock("@/components/charts/RadarChart.vue", () => ({ default: { name: "RadarChart", template: "<div />" } }));

import GEOChat from "@/views/GEO/GEOChat.vue";

describe("GEOChat real API wiring", () => {
  beforeEach(() => {
    sendMock.mockReset();
  });

  it("calls seoChat.send and renders real assistant content", async () => {
    sendMock.mockResolvedValue({
      success: true,
      data: {
        id: "msg-1",
        role: "assistant",
        content: "真实后端回复：本周点击 42",
        attachments: [],
        created_at: new Date().toISOString(),
        conversation_id: "conv-abc",
      },
    });

    const wrapper = mount(GEOChat, {
      global: {
        stubs: {
          "el-icon": true,
          "el-button": true,
          "el-input": true,
          "el-tag": true,
        },
      },
    });

    // drive send via exposed internals: set input and click is hard with stubs;
    // call setup logic by finding textarea and triggering — instead invoke via DOM quick action
    const vm = wrapper.vm as any;
    // sendMessage is not exported; trigger by setting input and emitting
    // Use quick action button click which calls sendMessage(action.prompt)
    await wrapper.findAll(".quick-btn")[0].trigger("click");
    await flushPromises();
    await nextTick();

    expect(sendMock).toHaveBeenCalledTimes(1);
    expect(sendMock.mock.calls[0][0]).toContain("关键词");
    const text = wrapper.text();
    expect(text).toContain("真实后端回复：本周点击 42");
    expect(text).not.toContain("SEO优化技巧"); // old mock table keyword
  });

  it("shows error and never fakes success when API fails", async () => {
    sendMock.mockRejectedValue(new Error("Network Error"));

    const wrapper = mount(GEOChat, {
      global: {
        stubs: {
          "el-icon": true,
          "el-button": true,
          "el-input": true,
          "el-tag": true,
        },
      },
    });

    await wrapper.findAll(".quick-btn")[0].trigger("click");
    await flushPromises();
    await nextTick();

    expect(sendMock).toHaveBeenCalled();
    const text = wrapper.text();
    expect(text).toMatch(/无法获取回复|Network Error|暂时不可用/);
    expect(text).not.toContain("作为 GEO 智能助手，我可以帮您");
  });
});
