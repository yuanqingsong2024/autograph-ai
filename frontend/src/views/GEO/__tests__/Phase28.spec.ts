import { it, expect, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import PublicationPanel from "../components/PublicationPanel.vue";
import {
  inferStyle,
  encodeStyle,
  decodeStyle,
} from "../components/sampleStyle";
const configure = vi.hoisted(() => vi.fn());
vi.mock("@/api/modules/geo_delivery", () => ({ delivery: { configure } }));
const sample =
  "我们在星河项目逐条核实报告的来源。团队先逐项核对资料的更新日期。我们在交付前再次确认全文的细节。";
it("infer reversible anonymous style and reject invalid codes", () => {
  const result = inferStyle(sample);
  expect(result.profile).toEqual({
    cadence: "brief",
    perspective: "team",
    ending: "action",
  });
  expect(decodeStyle(encodeStyle(result.profile))).toEqual(result.profile);
  expect(() => inferStyle("太短")).toThrow();
  expect(() => decodeStyle("GEO28-997")).toThrow();
});
it("sample stays in browser; apply and save only confirmed preferences and template", async () => {
  const w = mount(PublicationPanel, {
    props: {
      campaign: 2,
      snapshot: null,
      initial: {
        offline: true,
        rules: { snapshot: null, guidance: "原要求", avoid: ["原禁用词"] },
        layout: {
          order: "metrics",
          compact: false,
          accent: "#112233",
          headline: "标题",
        },
      },
    },
  });
  const click = async (label: string) => {
    await w
      .findAll("button")
      .find((b) => b.text() === label)!
      .trigger("click");
    await flushPromises();
  };
  await w.get(".samples textarea").setValue(sample);
  await click("分析样本");
  expect(configure).not.toHaveBeenCalled();
  await click("仅应用这三项偏好");
  await w.get(".designer textarea").setValue("交付说明");
  await w.get(".designer input[type=checkbox]").setValue(true);
  await click("保存项目规范");
  const saved = configure.mock.calls[0][1];
  expect(saved.rules).toMatchObject({
    guidance: "原要求",
    avoid: ["原禁用词"],
    perspective: "team",
    ending: "action",
  });
  expect(saved.layout).toMatchObject({
    closing: "交付说明",
    hide_metrics: true,
  });
  expect(JSON.stringify(saved)).not.toContain("星河");
});
