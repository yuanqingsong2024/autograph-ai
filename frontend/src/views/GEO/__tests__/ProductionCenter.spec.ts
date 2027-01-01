import { flushPromises, mount } from "@vue/test-utils";
import { expect, it, vi, beforeEach } from "vitest";
import { delivery } from "@/api/modules/geo_delivery";
import ProductionCenter from "@/components/ProductionCenter.vue";
import { ElMessageBox } from "element-plus";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: { production: vi.fn(), recover: vi.fn() },
}));
vi.mock("element-plus", () => ({ ElMessageBox: { confirm: vi.fn() } }));
const row = {
  id: 9,
  project: "样例品牌",
  campaign: 1,
  created: 10,
  total: 2,
  done: 1,
  review: 1,
  failed: 1,
  missing: 0,
  blocked: 0,
  cancelled: 0,
  attempts: { "32": 1 },
};
const load = vi.mocked(delivery.production);
const show = () =>
  mount(ProductionCenter, {
    global: { stubs: { RouterLink: { template: "<a><slot/></a>" } } },
  });
beforeEach(() => {
  vi.resetAllMocks();
  load.mockResolvedValue({ items: [row], next: 9 });
});

it("同一实例短时回看复用游标，刷新绕开缓存", async () => {
  const wrapper = show();
  await flushPromises();
  expect(wrapper.text()).toContain("1 篇待审");
  load.mockResolvedValueOnce({
    items: [{ ...row, project: "另一个项目", id: 7, attempts: {} }],
    next: null,
  });
  await wrapper.findAll("footer button")[1].trigger("click");
  await flushPromises();
  expect(load).toHaveBeenLastCalledWith(9);
  expect(wrapper.text()).toContain("另一个项目");
  await wrapper.get("footer button").trigger("click");
  await flushPromises();
  expect(load).toHaveBeenCalledTimes(2);
  expect(wrapper.text()).toContain("样例品牌");
  await wrapper.get("header button").trigger("click");
  await flushPromises();
  expect(load).toHaveBeenCalledTimes(3);
  wrapper.unmount();
});
it("重试确认后仅传最新可恢复项，取消无写入", async () => {
  const wrapper = show();
  await flushPromises();
  vi.mocked(ElMessageBox.confirm).mockRejectedValueOnce("cancel");
  await wrapper.get("li button").trigger("click");
  await flushPromises();
  expect(delivery.recover).not.toHaveBeenCalled();
  await wrapper.get("li button").trigger("click");
  await flushPromises();
  expect(delivery.recover).toHaveBeenCalledWith(row);
  expect(load).toHaveBeenCalledTimes(3);
  await wrapper.get("select").setValue("pending");
  expect(wrapper.text()).toContain("没有匹配项");
  wrapper.unmount();
});
it("刷新失败隐藏过期数据", async () => {
  const wrapper = show();
  await flushPromises();
  load.mockRejectedValueOnce(new Error("offline"));
  await wrapper.get("header button").trigger("click");
  await flushPromises();
  expect(wrapper.get("[role=alert]").text()).toContain("请刷新");
  expect(wrapper.text()).not.toContain("样例品牌");
  wrapper.unmount();
});
