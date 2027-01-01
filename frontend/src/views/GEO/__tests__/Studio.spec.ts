import { flushPromises, mount } from "@vue/test-utils";
import { expect, it, vi } from "vitest";
import ProductionStudio from "../components/ProductionStudio.vue";
import ClientSpace from "@/components/ClientSpace.vue";
import { delivery } from "@/api/modules/geo_delivery";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    studio: vi.fn(),
    schedule: vi.fn(),
    rounds: vi.fn(),
    clientDoc: vi.fn(),
    decide: vi.fn(),
  },
}));
const panel = { template: "<div><slot/></div>" };
const global = {
  stubs: {
    ElDialog: panel,
    ElDrawer: panel,
    ElButton: { template: "<button><slot/></button>" },
    ElInput: true,
  },
  directives: { loading: () => {} },
};
it("明确确认额度且轮数改变时重置确认", async () => {
  vi.mocked(delivery.studio).mockResolvedValue({
    voice: { industry: null, terms: [], audience: "", tone: "neutral" },
    observations: [],
    plans: [],
    tasks: [],
  });
  const w = mount(ProductionStudio, {
    global,
    props: {
      campaign: 1,
      recipe: {
        question_ids: [2],
        types: ["faq"],
        style: "",
        knowledge_snapshot_id: 1,
        request_id: "recipe-id",
      },
    },
  });
  expect(delivery.studio).not.toHaveBeenCalled();
  await w.get("button").trigger("click");
  await flushPromises();
  await w
    .get('[type="datetime-local"]')
    .setValue(new Date(Date.now() + 86400000).toISOString().slice(0, 16));
  const submit = w.findAll("button").find((b) => b.text() === "创建生产计划")!;
  expect(submit.attributes("disabled")).toBeDefined();
  await w.get('[type="checkbox"]').setValue(true);
  expect(submit.attributes("disabled")).toBeUndefined();
  await w.get('[type="number"]').setValue("2");
  expect(submit.attributes("disabled")).toBeDefined();
  expect(w.text()).toContain("共 2 次");
});
it("客户只读账号不能签收，只能打开有效交付", async () => {
  const row = {
    id: 5,
    label: "合成交付",
    role: "reader",
    available: true,
    state: "pending",
    created: 1,
    expires: 9999999999,
  };
  vi.mocked(delivery.rounds).mockResolvedValue([
    row,
    { ...row, id: 4, available: false },
  ]);
  vi.mocked(delivery.clientDoc).mockResolvedValue({
    label: "测试",
    decision: "pending",
    role: "reader",
    publisher: "测试出品方",
    logo: "",
    footer: "",
    color: "",
    items: [],
    metrics: [
      { period: "2026-01", name: "品牌提及", count: 4, value: 25, change: -25 },
    ],
  });
  const w = mount(ClientSpace, { global });
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll(".round")[1].attributes("disabled")).toBeDefined();
  await w.get(".round").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("测试出品方");
  expect(w.text()).toContain("较基线 -25");
  expect(w.text()).not.toContain("确认本轮验收");
});
