import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, expect, it, vi } from "vitest";
import {
  delivery,
  type Batch,
  type Conflicts,
} from "@/api/modules/geo_delivery";
import BulkReview from "../components/BulkReview.vue";
import BrandPortfolio from "../components/BrandPortfolio.vue";
import KnowledgeCoverage from "../components/KnowledgeCoverage.vue";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: { conflicts: vi.fn(), bulk: vi.fn(), portfolio: vi.fn() },
}));
afterEach(() => vi.resetAllMocks());

it("冲突按需核对，切换项目不显示前项目迟到结果", async () => {
  let finish!: (_v: Conflicts) => void;
  vi.mocked(delivery.conflicts)
    .mockReturnValueOnce(
      new Promise<Conflicts>((resolve) => {
        finish = resolve;
      }),
    )
    .mockResolvedValueOnce({ scanned: 0, items: [], truncated: false });
  const w = mount(KnowledgeCoverage, { props: { campaign: 7, kinds: {} } });
  const check = w.findAll("button").find((x) => x.text() === "核对知识冲突")!;
  expect(delivery.conflicts).not.toHaveBeenCalled();
  await check.trigger("click");
  await w.setProps({ campaign: 8 });
  finish({ scanned: 354, items: [], truncated: true });
  await flushPromises();
  expect(w.text()).not.toContain("354");
  await check.trigger("click");
  await flushPromises();
  expect(delivery.conflicts).toHaveBeenLastCalledWith(8);
  expect(w.text()).toContain("未发现可匹配");
});
it("批量修复限文章草稿，需要预览，版本变化清空选择", async () => {
  const batch = {
    id: 7,
    items: [1, 2, 3].map((id) => ({
      id,
      status: "succeeded",
      type: id === 2 ? "faq" : "article",
      approval: id === 3 ? "approved" : "draft",
      title: "正文",
      version_id: id + 10,
    })),
  } as Batch;
  vi.mocked(delivery.bulk).mockResolvedValue({
    preview: [
      {
        job: 1,
        version: 11,
        before: "正文",
        title: "正文",
        content: "调整后",
        replacements: 1,
        edits: [{ before: "多余句", after: "" }],
        warnings: [],
      },
    ],
  });
  const w = mount(BulkReview, { props: { campaign: 4, batch, busy: false } });
  await w.get("select").setValue("repair");
  expect(w.findAll("input[type=checkbox]")).toHaveLength(1);
  await w.get("input[type=checkbox]").setValue(true);
  await w
    .findAll("button")
    .find((x) => x.text() === "预览所选")!
    .trigger("click");
  await flushPromises();
  expect(delivery.bulk).toHaveBeenCalledWith(
    4,
    7,
    expect.objectContaining({
      action: "repair",
      apply: false,
      items: [{ job: 1, version: 11 }],
    }),
  );
  expect(w.get("del").text()).toBe("多余句");
  await w.setProps({
    batch: { ...batch, items: [{ ...batch.items[0], version_id: 21 }] },
  });
  expect(w.text()).not.toContain("确认执行");
  expect(delivery.bulk).toHaveBeenCalledTimes(1);
});
it("跨项目只显示临期交付并按最近到期排序", async () => {
  const items = [3, 1, 0].map((id) => ({
    id,
    project: "合成项目" + id,
    brand: "品牌",
    client: "",
    active: [],
    expiring: id ? 1 : 0,
    deadline: id || null,
  }));
  vi.mocked(delivery.portfolio).mockResolvedValue({
    items,
    batch_generation: true,
  } as Awaited<ReturnType<typeof delivery.portfolio>>);
  const w = mount(BrandPortfolio, {
    props: { ready: true },
    global: {
      stubs: {
        ElDrawer: {
          props: ["modelValue"],
          template: '<div v-if="modelValue"><slot /></div>',
        },
        ElButton: { template: "<button><slot/></button>" },
      },
      directives: { loading: () => {} },
    },
  });
  await w.get("button").trigger("click");
  await flushPromises();
  await w.get('select[aria-label="筛选项目进度"]').setValue("deadline");
  expect(w.findAll("article")).toHaveLength(2);
  expect(w.get("article").text()).toContain("合成项目1");
});
