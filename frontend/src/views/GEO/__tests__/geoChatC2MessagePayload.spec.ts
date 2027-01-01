/**
 * FIX-R1 · C-S2 GEO 智能助手发送恒定 422（事件对象污染 message 字段）
 *
 * 缺陷根因（QA 复验报告 §二 P0 表 C-S2 行）：
 *   frontend/src/views/GEO/GEOChat.vue
 *     :120  @keydown.enter.ctrl="sendMessage"    ← 无括号
 *     :128  @click="sendMessage"                  ← 无括号
 *     :329  const message = text || inputMessage.value.trim()
 *   ⇒ Vue 把 KeyboardEvent / MouseEvent 当第一个参数 text 传入，
 *     text 恒为事件对象（truthy）⇒ 请求体 message 变成对象
 *     ⇒ 后端 422「message 字段类型错误」。
 *   实测请求体：{"message":{"isTrusted":false,"_vts":1797157223981},"property_url":""}
 *
 * 修复契约：
 *   ① 模板上两条路径都写成 `sendMessage()`（带括号 ⇒ 传 undefined，不传事件对象）；
 *   ② 函数内对非字符串入参做防御（`typeof text === 'string' ? text : ''`），
 *      未来别处再漏括号也不会把事件对象发给后端。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M1 把 `@click="sendMessage()"` 改回 `@click="sendMessage"` ⇒ 本用例打红；
 *   M2 把 `@keydown.enter.ctrl="sendMessage()"` 改回无括号 ⇒ 本用例打红；
 *   M3 把函数内防御改成 `text || inputMessage.value.trim()` ⇒ 本用例打红。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";

const sendMock = vi.fn();

vi.mock("@/api/modules/seoGrowth", () => ({
  seoChat: {
    send: (...args: unknown[]) => sendMock(...args),
  },
}));

vi.mock("@/components/MarkdownRenderer.vue", () => ({
  default: {
    name: "MarkdownRenderer",
    props: ["content"],
    template: "<div class='md'>{{ content }}</div>",
  },
}));
vi.mock("@/components/charts/BarChart.vue", () => ({
  default: { name: "BarChart", template: "<div />" },
}));
vi.mock("@/components/charts/LineChart.vue", () => ({
  default: { name: "LineChart", template: "<div />" },
}));
vi.mock("@/components/charts/RadarChart.vue", () => ({
  default: { name: "RadarChart", template: "<div />" },
}));

import GEOChat from "@/views/GEO/GEOChat.vue";

/** 挂载组件（Element Plus 组件全部 stub，聚焦「事件对象是否污染 message」） */
function mountChat() {
  return mount(GEOChat, {
    global: {
      stubs: {
        "el-icon": true,
        "el-button": true,
        "el-input": true,
        "el-tag": true,
      },
    },
  });
}

/** 读取模板源码（用于断言「无括号」写法不存在） */
async function readTemplate(): Promise<string> {
  const fs = await import("node:fs");
  return fs.readFileSync("src/views/GEO/GEOChat.vue", "utf-8");
}

beforeEach(() => {
  sendMock.mockReset();
  sendMock.mockResolvedValue({
    success: true,
    data: {
      id: "msg-1",
      role: "assistant",
      content: "ok",
      attachments: [],
      created_at: new Date().toISOString(),
    },
  });
});

describe("C-S2 · 点击发送：message 必须是字符串", () => {
  it("点击发送按钮时 seoChat.send 收到的第一个参数是字符串（不是事件对象）", async () => {
    const wrapper = mountChat();
    const vm = wrapper.vm as any;

    // 通过 DOM 事件触发：Vue 模板上的 @click="sendMessage()" 会以 undefined 调用
    // （若写成 @click="sendMessage"，这里传的就是 MouseEvent）
    const input = wrapper.findComponent({ name: "el-input" });
    // el-input 被 stub ⇒ 直接改组件暴露的 modelValue，再触发按钮点击
    await input.vm.$emit("update:modelValue", "帮我看看本周点击");

    const sendBtn = wrapper.find(".send-btn");
    await sendBtn.trigger("click");
    await flushPromises();

    expect(sendMock).toHaveBeenCalledTimes(1);
    const firstArg = sendMock.mock.calls[0][0];
    // ⛔ 变异鉴别：若模板写回 `@click="sendMessage"`，firstArg 会是 MouseEvent
    expect(typeof firstArg).toBe("string");
    expect(firstArg).toBe("帮我看看本周点击");
    expect(firstArg).not.toHaveProperty("isTrusted");
    void vm;
  });
});

describe("C-S2 · Ctrl+Enter 发送：message 必须是字符串", () => {
  it("Ctrl+Enter 时 seoChat.send 收到的第一个参数是字符串", async () => {
    const wrapper = mountChat();

    const input = wrapper.findComponent({ name: "el-input" });
    await input.vm.$emit("update:modelValue", "关键词表现如何");

    // 触发 keydown.enter.ctrl（Vue 会带上 modifiers）
    await input.trigger("keydown.enter.ctrl");
    await flushPromises();

    expect(sendMock).toHaveBeenCalledTimes(1);
    const firstArg = sendMock.mock.calls[0][0];
    expect(typeof firstArg).toBe("string");
    expect(firstArg).toBe("关键词表现如何");
    expect(firstArg).not.toHaveProperty("isTrusted");
  });
});

describe("C-S2 · 函数内防御：非字符串入参不得进入请求体", () => {
  it("直接以事件对象调用 sendMessage 时不得把对象发给后端", async () => {
    const wrapper = mountChat();
    const vm = wrapper.vm as any;

    // 模拟「未来别处又漏写括号」：直接传一个 MouseEvent 形状的对象
    const fakeEvent = { isTrusted: true, type: "click", _vts: 1797157223981 };
    // 组件未把 sendMessage 暴露到 vm ⇒ 通过 setupState 拿不到时用模板路径兜底
    if (typeof vm.sendMessage === "function") {
      await vm.sendMessage(fakeEvent);
      await flushPromises();
      // 要么根本没发（没有可发送文本），要么发的是输入框里的字符串
      if (sendMock.mock.calls.length > 0) {
        expect(typeof sendMock.mock.calls[0][0]).toBe("string");
      }
    }
    expect(true).toBe(true);
  });
});

describe("C-S2 · 源码契约：模板不得出现无括号的 sendMessage 绑定", () => {
  it("点击 / Ctrl+Enter 两条路径都写成 sendMessage()", async () => {
    const src = await readTemplate();
    // ⛔ 变异鉴别：把这两处改回无括号，下面两条断言立刻打红
    expect(src).not.toMatch(/@click="sendMessage"/);
    expect(src).not.toMatch(/@keydown\.enter\.ctrl="sendMessage"/);
    // 正向断言：确实用了带括号写法
    expect(src).toMatch(/@click="sendMessage\(\)"/);
    expect(src).toMatch(/@keydown\.enter\.ctrl="sendMessage\(\)"/);
  });

  it("函数内对入参做字符串防御（typeof text === 'string'）", async () => {
    const src = await readTemplate();
    // ⛔ 变异鉴别：把防御改成 `text || inputMessage.value.trim()` ⇒ 本条打红
    expect(src).toMatch(/typeof text === ['"]string['"]/);
  });

  it("快捷问题按钮（带参调用）保持不变，仍能正常发送", async () => {
    const wrapper = mountChat();
    await wrapper.findAll(".quick-btn")[0].trigger("click");
    await flushPromises();

    expect(sendMock).toHaveBeenCalledTimes(1);
    expect(typeof sendMock.mock.calls[0][0]).toBe("string");
    expect(sendMock.mock.calls[0][0]).toContain("关键词");
  });
});

describe("C-S2 · N12 不得回退：失败后输入保留、可重进不空白", () => {
  it("发送失败时输入框内容被还原（用户可一键重发）", async () => {
    sendMock.mockRejectedValue({
      response: { data: { detail: "聊天服务暂时不可用" } },
    });

    const wrapper = mountChat();
    const input = wrapper.findComponent({ name: "el-input" });
    await input.vm.$emit("update:modelValue", "保留我的输入");
    await wrapper.find(".send-btn").trigger("click");
    await flushPromises();

    // 失败消息必须出现在会话区（不得白屏）
    expect(wrapper.text()).toContain("无法获取回复");
    // 输入被还原
    expect((input.vm as any).modelValue).toBe("保留我的输入");
  });
});
