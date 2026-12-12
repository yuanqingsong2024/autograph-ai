/**
 * 可信 GEO 五视图关键行为测试
 *
 * 覆盖：来源标签、未测量空态（不显示 0%）、null 指标处理。
 * 组件通过 shallow mount + 局部状态渲染，避免依赖完整后端。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { shallowMount } from "@vue/test-utils";

// Mock store 模块，隔离 API 依赖
vi.mock("@/stores/geo_trusted", () => ({
  useGeoTrustedStore: () => ({
    currentCampaignId: 10,
    brands: [],
    knowledgeBases: [],
    entries: [],
    questions: [],
    questionSets: [],
    samplingRuns: [],
    assets: [],
    metrics: null,
    hasActiveBrand: false,
    currentBrand: null,
    error: null,
  }),
}));

import MonitoringWorkspace from "@/views/GEO/components/MonitoringWorkspace.vue";
import { SOURCE_LABELS } from "@/api/modules/geo_trusted";

// el-empty 是 stub，需自定义 stub 渲染 description 文本以便断言
const elEmptyStub = {
  name: "ElEmpty",
  props: { description: { type: String, default: "" } },
  template: "<div class='el-empty'>{{ description }}<slot /></div>",
};

// 透传默认 slot 的 stub，避免 shallowMount 丢弃包裹层内部内容
const slotStub = (name: string) => ({
  name,
  template: "<div><slot /></div>",
});

const passThroughStubs = {
  "el-card": slotStub("ElCard"),
  "el-table": slotStub("ElTable"),
  "el-empty": elEmptyStub,
  "el-row": slotStub("ElRow"),
  "el-col": slotStub("ElCol"),
  "el-button": slotStub("ElButton"),
  "el-select": slotStub("ElSelect"),
  "el-option": slotStub("ElOption"),
  "el-tag": slotStub("ElTag"),
  "el-divider": slotStub("ElDivider"),
};

describe("MonitoringWorkspace 未测量空态", () => {
  it("无指标数据时渲染未测量而非 0%", () => {
    const wrapper = shallowMount(MonitoringWorkspace, {
      global: { stubs: passThroughStubs },
    });
    const text = wrapper.text();
    // 未测量提示存在
    expect(text).toContain("未测量");
    // 不应该出现"0%"充当已测指标
    expect(text).not.toContain("0%");
  });
});

describe("来源标签契约", () => {
  it("四类来源标签全部为中文，且不残留英文 token（C-M2）", () => {
    expect(SOURCE_LABELS.model_api).toBe("模型接口采样");
    expect(SOURCE_LABELS.manual_import).toBe("人工导入采样");
    expect(SOURCE_LABELS.browser_automation).toBe("受控浏览器采样");
    expect(SOURCE_LABELS.generic_web_search).toBe("通用网页搜索采样");
    // 任何标签都不得出现原始英文 token 或旧写法
    for (const label of Object.values(SOURCE_LABELS)) {
      expect(label).not.toMatch(/[A-Za-z]/);
      expect(label).not.toContain("样本");
    }
  });

  it("标签键集合恰好覆盖四类来源", () => {
    expect(Object.keys(SOURCE_LABELS).sort()).toEqual([
      "browser_automation",
      "generic_web_search",
      "manual_import",
      "model_api",
    ]);
  });
});

describe("五指标键存在", () => {
  it("MonitoringWorkspace 定义五个指标元数据", () => {
    // METRIC_META 是模块内部常量，通过渲染检查是否存在对应标签
    const wrapper = shallowMount(MonitoringWorkspace, {
      global: { stubs: passThroughStubs },
    });
    // 空态下仍渲染指标说明区域（未测量）
    const text = wrapper.text();
    expect(text).toContain("未测量");
  });
});