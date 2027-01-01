import { mount, flushPromises } from "@vue/test-utils";
import { afterEach, it, vi, expect } from "vitest";
import { delivery } from "@/api/modules/geo_delivery";
import BrandPortfolio from "../components/BrandPortfolio.vue";
import AssetDesk from "../components/AssetDesk.vue";
import DocumentImport from "../components/DocumentImport.vue";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    assets: vi.fn(),
    classify: vi.fn(),
    packageAssets: vi.fn(),
    precheck: vi.fn(),
    dispatch: vi.fn(),
    portfolio: vi.fn(),
    previewDocuments: vi.fn(),
    documents: vi.fn(),
  },
}));
const global = {
  stubs: {
    ElDrawer: {
      props: ["modelValue"],
      template: '<div v-if="modelValue"><slot /></div>',
    },
    ElButton: { template: "<button><slot/></button>" },
  },
  directives: { loading: () => {} },
};

afterEach(() => {
  vi.restoreAllMocks();
  vi.resetAllMocks();
});

it("执行计划须先预览，排除暂停项，取消后不派发", async () => {
  const due = Math.floor(Date.now() / 1000) + 3600;
  const items = [1, 2].map((id) => ({
    id,
    brand: "品牌" + id,
    project: "项目" + id,
    client: "",
    active: [],
    calendar: [
      {
        id,
        state: id === 1 ? "paused" : "active",
        due: due - id,
        days: 7,
        remaining: 3,
      },
    ],
  }));
  vi.mocked(delivery.portfolio).mockResolvedValue({
    items,
    batch_generation: true,
  } as Awaited<ReturnType<typeof delivery.portfolio>>);
  const w = mount(BrandPortfolio, { props: { ready: true }, global });
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll(".slot")).toHaveLength(4);
  expect(w.get(".slot").text()).toContain("品牌2");

  vi.spyOn(window, "confirm")
    .mockReturnValueOnce(false)
    .mockReturnValueOnce(true);
  vi.mocked(delivery.dispatch).mockResolvedValue({
    projects: 1,
    jobs: 3,
    batches: [9],
  });
  await w.findAll("input[type=checkbox]")[0].setValue(true);
  const submit = w
    .findAll("button")
    .find((b) => b.text().includes("预览并执行计划"))!;
  await submit.trigger("click");
  await flushPromises();
  expect(delivery.dispatch).toHaveBeenCalledTimes(1);
  expect(delivery.dispatch).toHaveBeenCalledWith(
    [{ id: 2, due: due - 2 }],
    false,
  );
  await submit.trigger("click");
  await flushPromises();
  expect(delivery.dispatch).toHaveBeenLastCalledWith(
    [{ id: 2, due: due - 2 }],
    true,
  );
  w.unmount();
});
const asset = {
  id: 2,
  category: "资料",
  kind: "article",
  title: "稿件",
  state: "approved",
  job: 3,
  batch: 4,
  version: 5,
};
const pin = { job: 3, batch: 4, version: 5 };
async function desk(sharing = true) {
  vi.mocked(delivery.assets).mockResolvedValue({
    items: [asset, { ...asset, id: 6, job: 7, state: "draft" }],
    categories: ["资料"],
    next: null,
  });
  const w = mount(AssetDesk, { props: { campaign: 1, sharing } });
  expect(delivery.assets).not.toHaveBeenCalled();
  w.get("details").element.open = true;
  await w.get("details").trigger("toggle");
  await flushPromises();
  return w;
}
it("按版本预检并展示平台提示，未开通白标不显示客户包", async () => {
  const w = await desk(false);
  expect(w.text()).not.toContain("下载客户包");
  vi.mocked(delivery.precheck).mockResolvedValue([
    {
      channel: "qa",
      label: "问答",
      size: 14,
      limit: 5000,
      specific: false,
      issues: ["缺少原文"],
    },
  ]);
  await w
    .findAll("button")
    .find((b) => b.text() === "平台预检")!
    .trigger("click");
  await flushPromises();
  expect(delivery.precheck).toHaveBeenCalledWith(1, pin);
  expect(w.text()).toContain("缺少原文");
  await w.get('[aria-label="资产分类"]').setValue("生产");
  await w
    .findAll("button")
    .find((b) => b.text() === "保存分类")!
    .trigger("click");
  await flushPromises();
  expect(delivery.classify).toHaveBeenCalledWith(1, pin, "生产");
  w.unmount();
});
it("仅可选取批准版本，版本过期不下载", async () => {
  const w = await desk();
  expect(w.findAll("input[type=checkbox]")).toHaveLength(1);
  await w.get("input[type=checkbox]").setValue(true);
  vi.spyOn(window, "confirm").mockReturnValue(true);
  vi.mocked(delivery.packageAssets).mockRejectedValue(new Error("版本已变更"));
  await w
    .findAll("button")
    .find((b) => b.text().includes("下载客户包"))!
    .trigger("click");
  await flushPromises();
  expect(delivery.packageAssets).toHaveBeenCalledWith(1, [pin]);
  expect(w.text()).toContain("版本已变更");
  w.unmount();
});
it("清洗预览不写入，换文件清空结果", async () => {
  const w = mount(DocumentImport, { props: { campaign: 2, kb: 7 } });
  vi.mocked(delivery.previewDocuments).mockResolvedValue({
    new: 1,
    existing: 0,
    blanks: 0,
    duplicates: 1,
    cleaned: 1,
    examples: [{ file: "样本", text: "预览正文" }],
  });
  const input = w.get("input");
  Object.defineProperty(input.element, "files", {
    value: [new File(["demo"], "demo.docx")],
  });
  await input.trigger("change");
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("预览正文");
  expect(delivery.documents).not.toHaveBeenCalled();
  await input.trigger("change");
  expect(w.text()).not.toContain("预览正文");
  w.unmount();
});
