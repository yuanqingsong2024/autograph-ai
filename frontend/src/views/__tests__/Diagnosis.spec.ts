import { expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import Diagnosis from "../Diagnosis.vue";

const post = vi.hoisted(() => vi.fn());
vi.mock("@/api/client", () => ({ request: { post } }));

it("预约只在收到有效回执时显示已登记，失败保留输入供重试", async () => {
  const w = mount(Diagnosis, { global: { stubs: { "router-link": true } } });
  await w.get("input[type=url]").setValue("https://example.com");
  await w.findAll("input")[1].setValue("品牌");
  await w.get("textarea").setValue("采购问题");
  post.mockResolvedValueOnce({ success: true, data: {} });
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(w.get("[role=alert]").text()).toContain("重试");
  expect(w.text()).not.toContain("已登记");
  post.mockResolvedValueOnce({ success: true, data: { ticket: "T123" } });
  await w.get("form").trigger("submit");
  await flushPromises();
  expect(post).toHaveBeenLastCalledWith("/diagnosis/bookings", expect.objectContaining({ brand: "品牌" }));
  expect(w.get("[role=status]").text()).toContain("T123");
  expect(w.find("form").exists()).toBe(false);
  w.unmount();
});
