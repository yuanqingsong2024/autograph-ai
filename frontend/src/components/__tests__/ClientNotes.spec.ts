import { flushPromises, mount } from "@vue/test-utils";
import { vi, it, expect, beforeEach } from "vitest";
import { delivery } from "@/api/modules/geo_delivery";
import ClientNotes from "../ClientNotes.vue";
import TeamLibrary from "@/views/GEO/components/TeamLibrary.vue";
import PublicationPanel from "@/views/GEO/components/PublicationPanel.vue";
vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    annotate: vi.fn(),
    share: vi.fn(),
    library: vi.fn(),
    configure: vi.fn(),
  },
}));
beforeEach(() => vi.resetAllMocks());
const props = {
  seat: 3,
  index: 1,
  pending: true,
  busy: false,
  content: "首行\n\n末行",
  notes: [],
};
const row = {
  id: 4,
  item: 1,
  line: 3,
  message: "如何核实？",
  quote: "末行",
  answer: null,
  created: 1,
  answered: null,
};
it("批注跳过空行，使用批准正文真实行号，失败保留输入", async () => {
  vi.mocked(delivery.annotate)
    .mockRejectedValueOnce(new Error("稍后再试"))
    .mockResolvedValueOnce(row);
  const w = mount(ClientNotes, { props });
  expect(w.findAll("option")).toHaveLength(2);
  await w.get("select").setValue("3");
  await w.get("textarea").setValue(row.message);
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("稍后再试");
  expect(w.get("textarea").element.value).toBe(row.message);
  await w.get("button").trigger("click");
  await flushPromises();
  expect(delivery.annotate).toHaveBeenCalledWith(3, 1, 3, row.message);
  expect(w.emitted("saved")).toEqual([[row]]);
  expect(w.get("textarea").element.value).toBe("");
});
it("本轮验收关闭后只展示已回复的历史，不再显示提交", () => {
  const w = mount(ClientNotes, {
    props: { ...props, pending: false, notes: [{ ...row, answer: "已确认" }] },
  });
  expect(w.text()).toContain("已确认");
  expect(w.find("button").exists()).toBe(false);
});
it("开放共享需主动选择，每次保存后回到项目专用", async () => {
  vi.mocked(delivery.library).mockResolvedValue([]);
  const w = mount(TeamLibrary, { props: { campaign: 8 } });
  const scope = w.get('select[aria-label="素材可见范围"]');
  expect((scope.element as HTMLSelectElement).value).toBe("project");
  await scope.setValue("team");
  await w.get(".add input").setValue("标题");
  await w.get("textarea").setValue("选题");
  await w.get(".add button").trigger("click");
  await flushPromises();
  expect(delivery.share).toHaveBeenCalledWith(
    8,
    expect.objectContaining({ scope: "team" }),
  );
  expect((scope.element as HTMLSelectElement).value).toBe("project");
});
it("旧规范可追加品牌节奏和去重后的推荐词", async () => {
  const w = mount(PublicationPanel, {
    props: {
      campaign: 2,
      snapshot: null,
      initial: {
        offline: true,
        layout: null,
        rules: { guidance: "", avoid: [], snapshot: null },
      },
    },
  });
  await w.get('[aria-label="长文风格"]').setValue("brief");
  await w.get('[aria-label="品牌推荐用语"]').setValue("核对，记录,核对");
  await w
    .findAll("button")
    .find((b) => b.text() === "保存项目规范")!
    .trigger("click");
  await flushPromises();
  expect(delivery.configure).toHaveBeenCalledWith(
    2,
    expect.objectContaining({
      rules: expect.objectContaining({
        preferred: ["核对", "记录"],
        cadence: "brief",
      }),
    }),
  );
});
