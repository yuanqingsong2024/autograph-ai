import { flushPromises, mount } from "@vue/test-utils";
import { it, expect, vi, afterEach } from "vitest";
import {
  delivery,
  type Batch,
  type ReviewTicket,
} from "@/api/modules/geo_delivery";
import BulkReview from "../components/BulkReview.vue";
import ReviewBoard from "../components/ReviewBoard.vue";
import BrandShelf from "../components/BrandShelf.vue";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    bulk: vi.fn(),
    archive: vi.fn(),
    board: vi.fn(),
    presets: vi.fn(),
    capture: vi.fn(),
    bookmark: vi.fn(),
    applyPreset: vi.fn(),
    removePreset: vi.fn(),
  },
}));
const batch = {
  id: 88,
  items: ["draft", "pending_review", "pending_review", "approved"].map(
    (approval, i) => ({
      id: i + 1,
      version_id: i + 4,
      title: "稿件" + i,
      type: "article",
      status: "succeeded",
      approval,
      reviewer_id: i === 1 ? 33 : null,
      quality_passed: true,
    }),
  ),
} as Batch;
const props = { campaign: 12, busy: false, batch };
const preview = [
  {
    job: 1,
    version: 4,
    title: "新稿",
    before: "旧稿",
    warnings: ["需核对"],
    replacements: 1,
    content: "新内容",
  },
];
afterEach(() => {
  vi.restoreAllMocks();
  vi.clearAllMocks();
});

it("预览绑定版本，修改输入后必须重新核对", async () => {
  vi.mocked(delivery.bulk).mockResolvedValue({ preview });
  const w = mount(BulkReview, { props });
  await w.get("select").setValue("save");
  await w.get("input[type=checkbox]").setValue(true);
  await w.get('[aria-label="标题前缀"]').setValue("新");
  await w.findAll("button")[1].trigger("click");
  await flushPromises();
  expect(delivery.bulk).toHaveBeenCalledWith(
    12,
    88,
    expect.objectContaining({
      items: [{ job: 1, version: 4 }],
      apply: false,
      prefix: "新",
    }),
  );
  expect(w.text()).toContain("需核对");
  await w.get('[aria-label="标题前缀"]').setValue("重写");
  expect(w.text()).not.toContain("确认执行");
  await w.findAll("button")[1].trigger("click");
  await flushPromises();
  vi.mocked(delivery.bulk).mockResolvedValueOnce({ batch });
  await w.findAll("button")[1].trigger("click");
  await flushPromises();
  expect(delivery.bulk).toHaveBeenLastCalledWith(
    12,
    88,
    expect.objectContaining({ apply: true, prefix: "重写" }),
  );
  expect(w.emitted("updated")).toEqual([[batch]]);
  w.unmount();
});

it("已指派稿件不能批量批准，切换动作清空已选和意见", async () => {
  const w = mount(BulkReview, { props });
  await w.get("select").setValue("approve");
  expect(w.text()).not.toContain("稿件1");
  expect(w.text()).toContain("稿件2");
  await w.get("button").trigger("click");
  expect(w.findAll("button")[1].attributes("disabled")).toBeDefined();
  await w.get("textarea").setValue("同意");
  expect(w.findAll("button")[1].attributes("disabled")).toBeUndefined();
  await w.get("select").setValue("archive");
  expect(w.text()).toContain("稿件3");
  expect(w.text()).toContain("已选 0");
  await w.get("select").setValue("reject");
  expect(w.get("textarea").element.value).toBe("");
  w.unmount();
});

it("客户审稿只显示符合条件的轮次，可回到对应批次", async () => {
  vi.mocked(delivery.board).mockResolvedValue([
    { id: 33, batch: 88, label: "发布前", unanswered: 2, state: "pending" },
    { id: 34, batch: 90, label: "终稿", unanswered: 0, state: "accepted" },
  ] as ReviewTicket[]);
  const w = mount(ReviewBoard, {
    props: { campaign: 12, queue: [], busy: false },
  });
  w.element.setAttribute("open", "");
  await w.trigger("toggle");
  await flushPromises();
  await w.get("select").setValue("unanswered");
  expect(w.findAll("article")).toHaveLength(1);
  expect(w.text()).toContain("待回复 2");
  await w.get("article button").trigger("click");
  expect(w.emitted("batch")).toEqual([[88]]);
  w.unmount();
});

it("收藏绑定已批准版本，应用前可取消", async () => {
  const item = { id: "e", kind: "example" as const, label: "范文" };
  vi.mocked(delivery.bookmark).mockResolvedValue(item);
  const w = mount(BrandShelf, { props });
  await w.get("select").setValue("4");
  await w.findAll("button")[1].trigger("click");
  await flushPromises();
  expect(delivery.bookmark).toHaveBeenCalledWith(12, 88, {
    job: 4,
    version: 7,
  });
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  await w.get("article button").trigger("click");
  expect(delivery.applyPreset).not.toHaveBeenCalled();
  confirm.mockReturnValue(true);
  await w.get("article button").trigger("click");
  await flushPromises();
  expect(w.emitted("applied")).toHaveLength(1);
  w.unmount();
});
