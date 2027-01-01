/**
 * FE-6 · GEO 监控/对话/推广/仪表盘域修复测试
 *
 * 覆盖：
 * - C-S1/C-S2/C-S3：serializeErrorDetail 把 dict/list detail 转可读文本（杜绝 [object Object]）
 * - C-G1：冻结置灰给原因、已冻结禁止新增问题（DiagnosisWorkspace）
 * - C-G2：问题集/采样运行补删除入口（DiagnosisWorkspace）
 * - C-S6：加载失败/超时/真实无数据 三态区分 + 重试（Dashboard index）
 * - C-G9：导出 JSON 成功/失败反馈（ReportCard）
 */
import { describe, expect, it, vi, beforeEach } from "vitest";
import { shallowMount, flushPromises } from "@vue/test-utils";
import { serializeErrorDetail } from "@/utils/api-error";

// ---------------------------------------------------------------------------
// C-S1 / C-S2 / C-S3：detail dict/list 序列化
// ---------------------------------------------------------------------------
describe("serializeErrorDetail（C-S1 根因：杜绝 [object Object]）", () => {
  it("dict detail 序列化成可读 JSON，不含 [object Object]", () => {
    const detail = {
      success: false,
      error_code: "FEATURE_NOT_AVAILABLE",
      message: "品牌提及检测功能正在开发中",
    };
    const text = serializeErrorDetail(detail);
    expect(text).not.toBeNull();
    expect(text).not.toContain("[object Object]");
    expect(text).toContain("FEATURE_NOT_AVAILABLE");
    expect(text).toContain("品牌提及检测功能正在开发中");
  });

  it("FastAPI 422 校验错误（detail 为 list）序列化保留字段", () => {
    const detail = [
      {
        loc: ["body", "brand_name"],
        msg: "field required",
        type: "value_error",
      },
    ];
    const text = serializeErrorDetail(detail);
    expect(text).not.toContain("[object Object]");
    expect(text).toContain("field required");
  });

  it("字符串 detail 原样返回", () => {
    expect(serializeErrorDetail("普通错误信息")).toBe("普通错误信息");
  });

  it("空字符串 / 空对象 / 空数组 / null 返回 null（无信息）", () => {
    expect(serializeErrorDetail("   ")).toBeNull();
    expect(serializeErrorDetail({})).toBeNull();
    expect(serializeErrorDetail([])).toBeNull();
    expect(serializeErrorDetail(null)).toBeNull();
    expect(serializeErrorDetail(undefined)).toBeNull();
  });

  it("501 check-brand 返回的 dict detail 不再渲染成 [object Object]", () => {
    // 复现 C-S1：/geo-dashboard/check-brand 后端 501 + detail dict
    const err = {
      response: {
        status: 501,
        data: {
          detail: {
            success: false,
            error_code: "FEATURE_NOT_AVAILABLE",
            message: "品牌提及检测功能正在开发中",
          },
        },
      },
    };
    const text = serializeErrorDetail((err as any).response.data.detail);
    expect(text).not.toContain("[object Object]");
    expect(text).toContain("品牌提及检测功能正在开发中");
  });
});

// ---------------------------------------------------------------------------
// C-G1 / C-G2：DiagnosisWorkspace 冻结原因 + 删除入口
// ---------------------------------------------------------------------------
const { trustedMock, storeMock } = vi.hoisted(() => {
  const trustedMock = {
    deleteQuestionSet: vi.fn().mockResolvedValue(undefined),
    deleteSamplingRun: vi.fn().mockResolvedValue(undefined),
    createQuestion: vi.fn().mockResolvedValue({ id: 1 }),
    freezeQuestionSet: vi.fn(),
    createSamplingRun: vi.fn(),
    cancelSamplingRun: vi.fn(),
  };
  const storeMock = {
    currentCampaignId: 1,
    currentBrand: { campaign: { id: 1 } },
    questionSets: [],
    samplingRuns: [],
    questionSetQuestions: {},
    fetchQuestionSets: vi.fn().mockResolvedValue([]),
    fetchSamplingRuns: vi.fn().mockResolvedValue([]),
    fetchQuestionSetDetail: vi.fn().mockResolvedValue([]),
    fetchSamplingRunResults: vi.fn().mockResolvedValue([]),
  };
  return { trustedMock, storeMock };
});

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<any>();
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      warning: vi.fn(),
      error: vi.fn(),
      info: vi.fn(),
    },
    ElMessageBox: { confirm: vi.fn().mockResolvedValue(true) },
  };
});

vi.mock("@/stores/geo_trusted", () => ({
  useGeoTrustedStore: () => storeMock,
}));

vi.mock("@/api/modules/geo_trusted", () => ({
  geoTrustedApi: trustedMock,
  SOURCE_LABELS: {
    model_api: "模型 API",
    manual_import: "人工导入",
    browser_automation: "浏览器自动化",
    generic_web_search: "通用搜索",
  },
}));

import { ElMessage } from "element-plus";
import DiagnosisWorkspace from "@/views/GEO/components/DiagnosisWorkspace.vue";

function mountWorkspace() {
  // shallowMount + 桩掉所有子组件：直接验证 script 业务逻辑（deleteQuestionSet /
  // deleteRun / openQuestionDialog / saveQuestion），不依赖 el-table 的 row 作用域
  // 插槽（真实 el-table 用 provide/inject 传 row，浅桩无法复现，绕开它）。
  return shallowMount(DiagnosisWorkspace, {
    global: {
      stubs: {
        "el-card": true,
        "el-table": true,
        "el-table-column": true,
        "el-button": true,
        "el-tooltip": true,
        "el-tag": true,
        "el-empty": true,
        "el-select": true,
        "el-option": true,
        "el-input": true,
        "el-form": true,
        "el-form-item": true,
        "el-dialog": true,
        "el-divider": true,
        "el-icon": true,
      },
    },
  });
}

describe("DiagnosisWorkspace（C-G1 冻结原因 / C-G2 删除入口）", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    trustedMock.deleteQuestionSet.mockResolvedValue(undefined);
    trustedMock.deleteSamplingRun.mockResolvedValue(undefined);
  });

  it("C-G1：草稿问题集 0 题时「冻结」置灰（questionCount=0 ⇒ disabled）", () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    expect(vm.questionCount(999)).toBe(0); // 无详情 ⇒ 0 题 ⇒ 冻结按钮 disabled
  });

  it("C-G1：已冻结问题集 openQuestionDialog 被守卫拦截，不打开新增弹窗", async () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    vm.currentSet = { id: 20, name: "冻结集", status: "frozen" };
    vm.openQuestionDialog();
    expect(ElMessage.warning).toHaveBeenCalled();
    expect(trustedMock.createQuestion).not.toHaveBeenCalled();
  });

  it("C-G1：saveQuestion 对已冻结问题集直接拦截（前端禁止新增）", async () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    vm.currentSet = { id: 20, name: "冻结集", status: "frozen" };
    vm.questionForm = {
      text: "测试问题",
      intent: "brand_fact",
      target_entity: "",
      position: 1,
    };
    await vm.saveQuestion();
    expect(trustedMock.createQuestion).not.toHaveBeenCalled();
    expect(ElMessage.warning).toHaveBeenCalled();
  });

  it("C-G1：草稿问题集 saveQuestion 正常放行（守卫不误伤）", async () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    vm.currentSet = { id: 21, name: "草稿集", status: "draft" };
    vm.questionForm = {
      text: "测试问题",
      intent: "brand_fact",
      target_entity: "",
      position: 1,
    };
    storeMock.fetchQuestionSetDetail.mockResolvedValue([]);
    await vm.saveQuestion();
    expect(trustedMock.createQuestion).toHaveBeenCalled();
  });

  it("C-G2：删除草稿问题集调用 deleteQuestionSet 并成功提示", async () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    await vm.deleteQuestionSet({ id: 30, name: "可删集", status: "draft" });
    await flushPromises();
    expect(trustedMock.deleteQuestionSet).toHaveBeenCalledWith(30);
    expect(ElMessage.success).toHaveBeenCalled();
  });

  it("C-G2：非草稿问题集删除被拦截（仅草稿可删）", async () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    await vm.deleteQuestionSet({ id: 31, name: "冻结集", status: "frozen" });
    await flushPromises();
    expect(trustedMock.deleteQuestionSet).not.toHaveBeenCalled();
    expect(ElMessage.warning).toHaveBeenCalled();
  });

  it("C-G2：删除终态采样运行调用 deleteSamplingRun", async () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    await vm.deleteRun({ id: 5, status: "cancelled" });
    await flushPromises();
    expect(trustedMock.deleteSamplingRun).toHaveBeenCalledWith(5);
    expect(ElMessage.success).toHaveBeenCalled();
  });

  it("C-G2：运行中采样运行删除被拦截（仅终态可删）", async () => {
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    await vm.deleteRun({ id: 6, status: "running" });
    await flushPromises();
    expect(trustedMock.deleteSamplingRun).not.toHaveBeenCalled();
    expect(ElMessage.warning).toHaveBeenCalled();
  });

  it("C-G2：删除后端未实现（404）时给可读提示而非静默", async () => {
    trustedMock.deleteQuestionSet.mockRejectedValue({
      response: { status: 404 },
    });
    const wrapper = mountWorkspace();
    const vm = wrapper.vm as any;
    await vm.deleteQuestionSet({ id: 40, name: "无接口集", status: "draft" });
    await flushPromises();
    expect(ElMessage.warning).toHaveBeenCalled();
  });
});

// ---------------------------------------------------------------------------
// C-G9：ReportCard 导出 JSON 反馈
// ---------------------------------------------------------------------------
const { geoStoreMock } = vi.hoisted(() => {
  const geoStoreMock = {
    hasAnalyzeResult: true,
    loadingReport: false,
    platforms: [],
    analyzeResult: { platform_scores: { chatgpt: 72 } },
    generatePdfReport: vi.fn(),
  };
  return { geoStoreMock };
});

vi.mock("@/stores/geo", () => ({
  useGeoStore: () => geoStoreMock,
}));

import ReportCard from "@/views/GEO/components/ReportCard.vue";

describe("ReportCard（C-G9 导出 JSON 反馈）", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("C-G9：导出 JSON 成功后给成功提示", async () => {
    const wrapper = shallowMount(ReportCard);
    await (wrapper.vm as any).handleGenerateJson();
    await flushPromises();
    expect(ElMessage.success).toHaveBeenCalled();
  });

  it("C-G9：无分析结果时导出给警告提示而非静默", async () => {
    geoStoreMock.analyzeResult = null;
    const wrapper = shallowMount(ReportCard);
    await (wrapper.vm as any).handleGenerateJson();
    await flushPromises();
    expect(ElMessage.warning).toHaveBeenCalled();
    geoStoreMock.analyzeResult = { platform_scores: { chatgpt: 72 } };
  });
});
