import { flushPromises, mount } from "@vue/test-utils";
import { vi, it, expect, afterEach } from "vitest";
import BrandHub from "../components/BrandHub.vue";
import {
  delivery,
  type HubPage,
  type HubItem,
  type WorkJob,
} from "@/api/modules/geo_delivery";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: { hub: vi.fn(), retryGroup: vi.fn() },
}));
const summary: HubPage<HubItem> = {
  production: true,
  delivery: true,
  counts: { all: 1, attention: 1 },
  next: null,
  items: [
    {
      id: 7,
      revision: 2,
      kind: "product",
      title: "松桥",
      kb: 1,
      review: "approved",
      newest: 2,
      soon: true,
      duplicate: true,
      copies: 2,
    } as HubItem,
  ],
};
const job = {
  id: 4,
  batch: 5,
  attempt: 1,
  kind: "article",
  status: "failed",
  retryable: true,
  created: 1234,
} as WorkJob;
const runs = { counts: { failed: 1, all: 1 }, next: null, items: [job] };
function render() {
  return mount(BrandHub, {
    props: { campaign: 66, brand: "虚构品牌" },
    global: {
      stubs: {
        ElDrawer: {
          props: ["modelValue"],
          template: '<section v-if="modelValue"><slot/></section>',
        },
        ElButton: { template: "<button><slot/></button>" },
      },
    },
  });
}
async function open() {
  vi.mocked(delivery.hub).mockResolvedValue(summary);
  const w = render();
  await flushPromises();
  expect(w.text()).toContain("知识待办 1");
  await w.get("button").trigger("click");
  await flushPromises();
  return w;
}
afterEach(() => {
  vi.restoreAllMocks();
  vi.resetAllMocks();
  vi.useRealTimers();
});
it("最新修订按类整理，状态过滤始终带上当前项目", async () => {
  const w = await open();
  expect(w.get("article").text()).toContain("相同内容 2 条");
  expect(w.get("article").text()).toContain("即将到期");
  await w.get("select").setValue("soon");
  expect(delivery.hub).toHaveBeenLastCalledWith(
    66,
    "knowledge",
    "soon",
    undefined,
  );
  w.unmount();
});
it("跨批重排固定尝试次数，取消无副作用", async () => {
  const w = await open();
  vi.mocked(delivery.hub).mockResolvedValue(runs);
  await w.findAll("nav button")[1].trigger("click");
  await flushPromises();
  await w.get('article input[type="checkbox"]').setValue(true);
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  const submit = () =>
    w
      .findAll("button")
      .find((b) => b.text() === "重新排队 1 项")!
      .trigger("click");
  await submit();
  expect(delivery.retryGroup).not.toHaveBeenCalled();
  confirm.mockReturnValue(true);
  vi.mocked(delivery.retryGroup).mockResolvedValue(1);
  await submit();
  await flushPromises();
  expect(delivery.retryGroup).toHaveBeenCalledWith(66, [
    { id: 4, batch: 5, attempt: 1 },
  ]);
  expect(w.text()).toContain("已重新排队 1 项");
  await w.get("article button").trigger("click");
  expect(w.emitted("open")).toEqual([[5]]);
  w.unmount();
});
it("客户筛选切换后不展示迟到的生产数据", async () => {
  const w = await open();
  let resolveJobs!: (_jobs: typeof runs) => void;
  vi.mocked(delivery.hub)
    .mockReturnValueOnce(
      new Promise((resolve) => {
        resolveJobs = resolve;
      }),
    )
    .mockResolvedValueOnce({
      counts: { all: 1 },
      items: [
        {
          id: 18,
          batch: 30,
          state: "pending",
          unanswered: 2,
          label: "对外稿件",
          created: 1,
          expires: 2,
        } as HubItem,
      ],
      next: null,
    });
  await w.findAll("nav button")[1].trigger("click");
  await w.findAll("nav button")[2].trigger("click");
  resolveJobs(runs);
  await flushPromises();
  expect(w.get("article").text()).toContain("2 条批注待回复");
  await w.get("article button").trigger("click");
  expect(w.emitted("open")).toEqual([[30]]);
  w.unmount();
});
it("无生产权益时不展示管理操作", async () => {
  vi.mocked(delivery.hub).mockResolvedValue({
    ...summary,
    production: false,
    delivery: false,
  });
  const w = render();
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll("nav button")).toHaveLength(1);
  w.unmount();
});
it("分页按游标读取，卸载后停止轮询", async () => {
  vi.useFakeTimers();
  const w = await open();
  vi.mocked(delivery.hub).mockResolvedValue({
    ...runs,
    counts: { all: 22, active: 2 },
    next: 4,
  });
  await w.findAll("nav button")[1].trigger("click");
  await flushPromises();
  await w.findAll("footer button")[1].trigger("click");
  await flushPromises();
  expect(delivery.hub).toHaveBeenLastCalledWith(66, "runs", "all", 4);
  await vi.advanceTimersByTimeAsync(15000);
  expect(delivery.hub).toHaveBeenCalledTimes(5);
  w.unmount();
  await vi.advanceTimersByTimeAsync(15000);
  expect(delivery.hub).toHaveBeenCalledTimes(5);
});
