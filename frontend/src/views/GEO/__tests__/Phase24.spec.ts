import { flushPromises, mount } from "@vue/test-utils";
import { expect, it, vi } from "vitest";
import { delivery } from "@/api/modules/geo_delivery";
import { geoTrustedApi } from "@/api/modules/geo_trusted";
import KnowledgeCoverage from "../components/KnowledgeCoverage.vue";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    inspectConflict: vi.fn(),
    correctConflict: vi.fn(),
    conflicts: vi.fn(),
    coverage: vi.fn(),
  },
}));
vi.mock("@/api/modules/geo_trusted", () => ({
  geoTrustedApi: {
    submitRevision: vi.fn(),
    reviewRevision: vi.fn(),
  },
}));

it("原批准版本在草稿和送审期间保持可见，人工复核后重新检查", async () => {
  const left = {
    entry: 1,
    revision: 3,
    latest: 3,
    review: "approved",
    title: "条款甲",
    value: "12月",
  };
  const right = {
    ...left,
    entry: 2,
    revision: 4,
    latest: 4,
    title: "条款乙",
    value: "24月",
  };
  const item = { subject: "云石泵", attribute: "保修", left, right };
  const scan = (review: string, latest: number) => ({
    scanned: 2,
    truncated: false,
    items: [{ ...item, left: { ...left, review, latest } }],
  });
  vi.mocked(delivery.conflicts)
    .mockResolvedValueOnce(scan("approved", 3))
    .mockResolvedValueOnce(scan("draft", 5))
    .mockResolvedValueOnce(scan("pending_review", 5))
    .mockResolvedValueOnce({ scanned: 2, truncated: false, items: [] });
  vi.mocked(delivery.inspectConflict).mockResolvedValue({
    original: "12个月",
    sources: [9],
    revision_sources: [9],
    proposed: "24个月",
  });
  vi.mocked(delivery.correctConflict).mockResolvedValue({ revision: 5 });
  const w = mount(KnowledgeCoverage, { props: { campaign: 9, kinds: {} } });
  async function click(text: string) {
    await w
      .findAll("button")
      .find((b) => b.text() === text)!
      .trigger("click");
    await flushPromises();
  }
  await click("核对知识冲突");
  await click("核实并修正");
  expect(w.get("textarea").element.value).toBe("12个月");
  await w.get("textarea").setValue("24个月");
  await click("沿用来源与有效期，存为草稿");
  expect(delivery.correctConflict).toHaveBeenCalledWith(
    9,
    { revision: 3, latest: 3, other: 4 },
    "24个月",
  );
  expect(w.text()).toContain("修订 #3");
  expect(geoTrustedApi.reviewRevision).not.toHaveBeenCalled();
  await click("查看草稿");
  await click("提交复核");
  expect(geoTrustedApi.submitRevision).toHaveBeenCalledWith(5);
  await click("复核修订");
  expect(
    w
      .findAll("button")
      .find((b) => b.text() === "确认依据并批准")!
      .attributes(),
  ).toHaveProperty("disabled");
  await w.get("input").setValue("已核对来源");
  await click("确认依据并批准");
  expect(geoTrustedApi.reviewRevision).toHaveBeenCalledWith(
    5,
    "approve",
    "已核对来源",
  );
  expect(w.text()).toContain("未发现可匹配");
  expect(w.text()).not.toContain("条款甲");
});
