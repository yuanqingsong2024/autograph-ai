import { it, expect, vi } from "vitest";
import { shallowMount, flushPromises } from "@vue/test-utils";
import BatchDesk from "../components/BatchDesk.vue";
import ProductionStudio from "../components/ProductionStudio.vue";
const settings = vi.hoisted(() => vi.fn());
const publication = vi.hoisted(() => vi.fn());
const submit = vi.hoisted(() => vi.fn());
vi.mock("vue-router", async (load) => ({
  ...(await load<typeof import("vue-router")>()),
  useRoute: () => ({ query: {} }),
}));
vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    settings,
    publication,
    submit,
    history: async () => [],
    queue: async () => [],
  },
}));
async function desk(offline = true, allowed = true) {
  settings.mockResolvedValue({ batch_generation: allowed });
  publication.mockResolvedValue({ offline });
  const w = shallowMount(BatchDesk, {
    props: { campaignId: 1, snapshot: 5, questions: [9], styleText: "严谨" },
    global: {
      stubs: {
        ElCheckbox: true,
        ElCheckboxGroup: true,
        ElButton: true,
        ElSelect: true,
        ElOption: true,
        ElInput: true,
      },
    },
  });
  await flushPromises();
  return w;
}
it("策略只在有批量权限的本机文章出现", async () => {
  expect((await desk(false)).find(".writing-level").exists()).toBe(false);
  expect((await desk(true, false)).find(".writing-level").exists()).toBe(false);
});
it("快速、标准、专业深度向计划与提交提供一致的参数，切换不产生请求", async () => {
  const w = await desk();
  const recipe = () => w.getComponent(ProductionStudio).props("recipe");
  const buttons = w.findAll(".writing-level button");
  expect(buttons).toHaveLength(3);
  await buttons[2].trigger("click");
  expect(recipe()).toMatchObject({
    depth: 2000,
    strict: true,
    routing: "auto",
    compare: true,
  });
  await w.get('select[aria-label="文章篇幅"]').setValue("5000");
  expect(w.get(".writing-level").text()).toContain("自定义");
  await buttons[1].trigger("click");
  expect(recipe()).toMatchObject({
    depth: 2000,
    strict: true,
    routing: "auto",
  });
  expect(recipe()).not.toHaveProperty("compare");
  await buttons[0].trigger("click");
  for (const key of ["depth", "strict", "routing", "compare", "longform"])
    expect(recipe()).not.toHaveProperty(key);
  expect(recipe()).toMatchObject({
    knowledge_snapshot_id: 5,
    question_ids: [9],
    style: "严谨",
  });
  expect(submit).not.toHaveBeenCalled();
});
it("取消文章时不携带文章策略", async () => {
  const w = await desk();
  await w.findAll(".writing-level button")[2].trigger("click");
  w.getComponent({ name: "ElCheckboxGroup" }).vm.$emit("update:modelValue", [
    "faq",
  ]);
  await flushPromises();
  expect(w.find(".writing-level").exists()).toBe(false);
  expect(w.getComponent(ProductionStudio).props("recipe")).not.toHaveProperty(
    "depth",
  );
});
