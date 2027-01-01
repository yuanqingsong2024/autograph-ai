import { mount, flushPromises } from "@vue/test-utils";
import { beforeEach, expect, it, vi } from "vitest";
import {
  delivery,
  type Studio,
  type Publication,
} from "@/api/modules/geo_delivery";
import ProductionCalendar from "../components/ProductionCalendar.vue";
import PublicationPanel from "../components/PublicationPanel.vue";
import DocumentImport from "../components/DocumentImport.vue";
vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: { configure: vi.fn(), documents: vi.fn() },
}));
beforeEach(() => vi.resetAllMocks());
it("按日展开轮次，改期携带原到期时间", async () => {
  const now = new Date();
  const due = Math.floor(
    new Date(now.getFullYear(), now.getMonth(), 2, 10).getTime() / 1000,
  );
  const plan: Studio["plans"][number] = {
    id: 1,
    due,
    days: 7,
    remaining: 3,
    state: "paused",
    batch: null,
    error: null,
    attempts: 0,
    recipe: {
      request_id: "calendar",
      knowledge_snapshot_id: 1,
      types: ["article"],
      question_ids: [2],
      style: "",
    },
  };
  const w = mount(ProductionCalendar, {
    props: { plans: [plan], busy: false },
  });
  expect(w.findAll(".planned").length).toBe(3);
  await w.get(".planned").trigger("click");
  await w
    .findAll("button")
    .find((b) => b.text() === "改期")!
    .trigger("click");
  const when = now.getFullYear() + 1 + "-01-01T10:00";
  await w.get("input").setValue(when);
  await w
    .findAll("button")
    .find((b) => b.text() === "确认改期")!
    .trigger("click");
  expect(w.emitted("move")).toEqual([
    [1, due, new Date(when).getTime() / 1000],
  ]);
});
it("保存版式与快照前不修改原配置", async () => {
  const initial: Publication = {
    offline: true,
    rules: { avoid: [], guidance: "", snapshot: null },
    layout: {
      accent: "#075c5a",
      order: "metrics",
      headline: "",
      compact: false,
    },
  };
  const w = mount(PublicationPanel, {
    props: { initial, snapshot: 23, campaign: 2 },
  });
  const button = (name: string) =>
    w.findAll("button").find((b) => b.text() === name)!;
  await button("限定当前快照").trigger("click");
  await w.get('[aria-label="品牌视角"]').setValue("advisor");
  await w.get('[aria-label="收尾偏好"]').setValue("action");
  await button("签收交付").trigger("click");
  expect(w.get(".preview").text()).toContain("接收人");
  expect(initial.layout?.order).toBe("metrics");
  await w.get("input[maxlength='48']").setValue("客户版");
  expect(w.get(".preview").text()).toContain("客户版");
  expect(initial.layout?.headline).toBe("");
  await button("保存项目规范").trigger("click");
  await flushPromises();
  expect(delivery.configure).toHaveBeenCalledWith(
    2,
    expect.objectContaining({
      rules: expect.objectContaining({
        snapshot: 23,
        perspective: "advisor",
        ending: "action",
      }),
      layout: expect.objectContaining({ order: "catalog", signoff: true }),
    }),
  );
  expect(w.emitted("saved")).toHaveLength(1);
});
it("文件大小超限不会提交", async () => {
  const w = mount(DocumentImport, { props: { campaign: 1, kb: 2 } });
  const input = w.get("input");
  Object.defineProperty(input.element, "files", { value: [{ size: 4194305 }] });
  await input.trigger("change");
  expect(w.text()).toContain("超过限制");
  expect(delivery.documents).not.toHaveBeenCalled();
});
