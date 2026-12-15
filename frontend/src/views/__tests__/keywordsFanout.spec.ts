/**
 * P0-3 · 问题地图「AI 推测追问」改接真实 POST /questions/fanout
 *
 * 设计原则：每条断言都能证伪。
 *  - 把请求体 clusters/existing_questions 传错（空数组/传 id）→ 用例 2/3 转红
 *  - 503 catch 后写入兜底示例问题 → 用例 5 转红
 *  - 失败后静默（不弹错误）→ 用例 5 转红
 *  - saveBrief 把 source 一律写成 keyword_expand → 用例 7 转红
 *  - saveBrief 仍只从 questionList 取（簇模式下取到 0 个）→ 用例 6 转红
 *  - disclaimer 不展示 → 用例 4 转红
 */
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

/* ---------------------------- 依赖 seam ---------------------------- */
const {
  expandMock,
  fanoutMock,
  createBriefMock,
} = vi.hoisted(() => ({
  expandMock: vi.fn(),
  fanoutMock: vi.fn(),
  createBriefMock: vi.fn(),
}));

vi.mock("@/api/modules/seo", () => ({
  seoKeywords: {
    discover: vi.fn().mockResolvedValue({ code: 200, data: { keywords: [] } }),
    getTracked: vi.fn().mockResolvedValue({ code: 200, data: [] }),
    expand: expandMock,
    fanoutQuestions: fanoutMock,
    addTracked: vi.fn(),
    removeTracked: vi.fn(),
  },
}));

vi.mock("@/api/modules/geoBriefs", () => ({
  geoBriefs: { create: createBriefMock },
}));

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: vi.fn() }),
  useRoute: () => ({ query: {}, path: "/seo/keywords" }),
}));

// 保留 element-plus 真实模块（模板需要组件解析），只 spy ElMessage 捕获提示
import {
  ElMessage as RealElMessage,
} from "element-plus";

import Keywords from "@/views/SEO/Keywords.vue";

let msgSuccess: any;
let msgError: any;

/* ---------------------------- 夹具 ---------------------------- */
// discoverQuestions 返回两个簇，各一条规则扩展问题
const EXPAND_FIXTURE = {
  code: 200,
  data: {
    question_clusters: [
      {
        cluster: "howto",
        label: "怎么做",
        questions: [{ text: "跨境物流怎么入门？", source: "rule_expansion" }],
      },
      {
        cluster: "definition",
        label: "是什么",
        questions: [{ text: "什么是跨境物流？", source: "rule_expansion" }],
      },
    ],
    question_stats: { total: 2, rule_expansion_count: 2, ai_inferred_count: 0 },
  },
};

// fanout 成功响应：一条 howto 的 AI 推测问题
const FANOUT_OK = {
  success: true,
  data: {
    items: [
      { cluster: "howto", text: "AI 推测的入门步骤是什么？", source: "ai_inferred", verified: false },
    ],
    disclaimer: "由模型推测生成，未经搜索数据验证",
  },
};

/** axios 错误形状（service 走 client.ts 拦截器 reject 原始 axios error）
 *  detail = FastAPI 原生 {detail} 契约；message = 本项目全局异常处理器包装后的 {message} 字段
 */
const axiosError = (status: number, detail?: string, message?: string) => ({
  response: { status, data: { detail, message } },
  message: `Request failed with status code ${status}`,
});

const flush = async () => {
  for (let i = 0; i < 10; i++) await Promise.resolve();
  await new Promise((r) => setTimeout(r, 0));
};

/* ---------------------------- mount helper ---------------------------- */
async function mountView() {
  const wrapper = mount(Keywords, {
    global: {
      // el-tabs/el-tab-pane 用透传桩：jsdom 里真 tab 的注入关系 + 过渡会吞内容。
      // 桩只保留 slot 渲染，业务状态（activeView/questionSeed）直接经 VM 驱动。
      stubs: {
        "el-tabs": { name: "ElTabs", template: "<div><slot /></div>" },
        "el-tab-pane": { name: "ElTabPane", template: "<div><slot /></div>" },
      },
    },
  });
  const vm = wrapper.vm as any;
  vm.activeView = "questions";
  vm.questionSeed = "跨境物流";
  // 先发现问题，填充 questionClusters
  await vm.discoverQuestions();
  await flush();
  return wrapper;
}

/** 打开 AI 开关并触发生成 */
async function runInfer(wrapper: ReturnType<typeof mount>) {
  const vm = wrapper.vm as any;
  vm.showAiInference = true;
  await vm.inferQuestions();
  await flush();
}

beforeEach(() => {
  expandMock.mockReset();
  fanoutMock.mockReset();
  createBriefMock.mockReset();
  msgSuccess = vi.spyOn(RealElMessage, "success").mockImplementation(() => ({} as any));
  msgError = vi.spyOn(RealElMessage, "error").mockImplementation(() => ({} as any));
  // Vitest 的 spyOn 对同一 target + method 重复 spy 时会复用已有 spy 实例，
  // 于是 mock.calls 跨用例累积 —— 后续用例断言 calls[0] 会拿到上一个用例的旧调用
  // （现象：用例 6 读到用例 5 的 "暂无可用的AI模型..." 文案）。
  // ⇒ 每个用例开始前显式清空调用记录。
  msgSuccess.mockClear();
  msgError.mockClear();
  expandMock.mockResolvedValue({ ...EXPAND_FIXTURE });
  createBriefMock.mockResolvedValue({ code: 200, data: { id: 1 } });
});

/* ==================================================================== */
describe("A · 成功路径：调用 fanout 并写入对应簇", () => {
  it("1 · 点击生成发出 POST /keywords/questions/fanout，items 写入对应簇且标 AI 推测·未验证", async () => {
    fanoutMock.mockResolvedValue({ ...FANOUT_OK });
    const wrapper = await mountView();
    await runInfer(wrapper);

    // 请求 URL：service.post('/keywords/questions/fanout')
    expect(fanoutMock).toHaveBeenCalledTimes(1);
    const call = fanoutMock.mock.calls[0][0];

    // 写入 howto 簇
    const howto = (wrapper.vm as any).questionClusters.find(
      (c: any) => c.cluster === "howto",
    );
    expect(howto.questions).toHaveLength(2); // 1 规则 + 1 AI
    const aiItem = howto.questions[1];
    expect(aiItem.text).toBe("AI 推测的入门步骤是什么？");
    expect(aiItem.source).toBe("ai_inferred"); // 取后端 source，非编造

    // definition 簇不受影响
    const def = (wrapper.vm as any).questionClusters.find(
      (c: any) => c.cluster === "definition",
    );
    expect(def.questions).toHaveLength(1);

    // 「AI 推测·未验证」标签渲染（复用已有 ai_inferred 分支）
    expect(wrapper.text()).toContain("AI 推测·未验证");
    wrapper.unmount();
  });

  it("2 · 请求体携带 seed_keyword + clusters(已加载簇 ID) + existing_questions(文本非 id)", async () => {
    fanoutMock.mockResolvedValue({ ...FANOUT_OK });
    const wrapper = await mountView();
    await runInfer(wrapper);

    const call = fanoutMock.mock.calls[0][0];
    expect(call.seed_keyword).toBe("跨境物流");
    // clusters = 当前已加载簇 ID（不自造）
    expect(call.clusters).toEqual(["howto", "definition"]);
    // existing_questions = 已有问题文本数组（去重用），不是 id
    expect(call.existing_questions).toEqual([
      "跨境物流怎么入门？",
      "什么是跨境物流？",
    ]);
    // 变异护栏：传空数组 or 传 id 都应转红
    expect(call.existing_questions.length).toBeGreaterThan(0);
    expect(call.existing_questions).not.toContain("q-howto-0");
    wrapper.unmount();
  });

  it("3 · 无簇时（未发现问题）不发起请求", async () => {
    expandMock.mockResolvedValue({
      code: 200,
      data: { question_clusters: [], question_stats: { total: 0 } },
    });
    const wrapper = await mountView();
    const vm = wrapper.vm as any;
    vm.showAiInference = true;
    await vm.inferQuestions();
    await flush();
    expect(fanoutMock).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it("4 · 后端 disclaimer 作为提示文案展示", async () => {
    fanoutMock.mockResolvedValue({ ...FANOUT_OK });
    const wrapper = await mountView();
    await runInfer(wrapper);

    expect((wrapper.vm as any).fanoutDisclaimer).toBe(
      "由模型推测生成，未经搜索数据验证",
    );
    const tip = wrapper.find('[data-testid="fanout-disclaimer"]');
    expect(tip.exists()).toBe(true);
    expect(tip.text()).toBe("由模型推测生成，未经搜索数据验证");
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("B · 失败路径：明确失败，不写入示例问题", () => {
  it("5 · 503 未配置模型：弹后端原因，新增问题数=0，不写兜底", async () => {
    // 实测：本项目全局异常处理器(main.py)把 HTTPException 包装成 {status,error_code,message}，无 detail 字段
    fanoutMock.mockRejectedValue(
      axiosError(503, undefined, "暂无可用的AI模型，请先在设置中配置AI模型API密钥"),
    );
    const wrapper = await mountView();
    const before = (wrapper.vm as any).questionClusters.flatMap((c: any) =>
      c.questions.map((q: any) => q.text),
    );
    await runInfer(wrapper);

    // 明确报错（读 error.response.data.message —— 全局包装格式的业务文案），不静默
    expect(msgError).toHaveBeenCalled();
    expect(msgError.mock.calls[0][0]).toContain("暂无可用的AI模型");

    // 列表不新增任何问题（=0），无兜底示例
    const after = (wrapper.vm as any).questionClusters.flatMap((c: any) =>
      c.questions.map((q: any) => q.text),
    );
    expect(after).toEqual(before);
    expect(after.filter((t: string) => t.includes("AI 推测"))).toHaveLength(0);
    // 写死的两条示例彻底不存在
    expect(wrapper.text()).not.toContain("GEO 优化第一步做什么");
    expect(wrapper.text()).not.toContain("生成式引擎优化的核心是什么");
    wrapper.unmount();
  });

  it("5b · 兼容 FastAPI 原生 detail 契约（detail 与 message 两者皆可读）", async () => {
    // 兼容路径：若后端直返 {detail:"..."}（未经全局包装），也应显示 detail 文案
    fanoutMock.mockRejectedValue(
      axiosError(503, "暂无可用的AI模型，请先在设置中配置AI模型API密钥"),
    );
    const wrapper = await mountView();
    await runInfer(wrapper);
    expect(msgError.mock.calls[0][0]).toContain("暂无可用的AI模型");
    wrapper.unmount();
  });

  it("6 · 502 模型输出无效：明确失败且不写入，不静默", async () => {
    fanoutMock.mockRejectedValue(
      axiosError(502, undefined, "MODEL_OUTPUT_INVALID: parse error"),
    );
    const wrapper = await mountView();
    const before = (wrapper.vm as any).questionClusters.flatMap((c: any) =>
      c.questions.map((q: any) => q.text),
    );
    await runInfer(wrapper);

    expect(msgError).toHaveBeenCalled();
    expect(msgError.mock.calls[0][0]).toContain("MODEL_OUTPUT_INVALID");
    const after = (wrapper.vm as any).questionClusters.flatMap((c: any) =>
      c.questions.map((q: any) => q.text),
    );
    expect(after).toEqual(before);
    wrapper.unmount();
  });

  it("7 · source 不被标成高频/搜索数据：只有规则扩展候选 + AI 推测·未验证两种标签", async () => {
    fanoutMock.mockResolvedValue({ ...FANOUT_OK });
    const wrapper = await mountView();
    await runInfer(wrapper);

    const text = wrapper.text();
    expect(text).toContain("规则扩展候选");
    expect(text).toContain("AI 推测·未验证");
    // 簇模式（questionClusters.length>0）下不出现旧结构的「高频」标记
    expect(text).not.toContain("高频");
    wrapper.unmount();
  });
});

/* ==================================================================== */
describe("C · 可保存进 Brief（簇模式 + source 如实保留）", () => {
  it("8 · 簇模式下勾选（含 AI 推测项）能被 saveBrief 取到，source 如实保留", async () => {
    fanoutMock.mockResolvedValue({ ...FANOUT_OK });
    const wrapper = await mountView();
    await runInfer(wrapper);

    const vm = wrapper.vm as any;
    // 勾选：howto 的规则项(id q-howto-0) + AI 项 + definition 规则项
    const howto = vm.questionClusters.find((c: any) => c.cluster === "howto");
    const def = vm.questionClusters.find((c: any) => c.cluster === "definition");
    vm.selectedQuestions = [
      howto.questions[0].id,
      howto.questions[1].id,
      def.questions[0].id,
    ];

    vm.briefTitle = "跨境物流 Brief";
    await vm.saveBrief();
    await flush();

    expect(createBriefMock).toHaveBeenCalledTimes(1);
    const payload = createBriefMock.mock.calls[0][0];
    const qs = payload.questions;
    expect(qs).toHaveLength(3); // 簇模式下取到 3 个（修复 questionList-only bug）

    // source 如实保留：AI 项=ai_inferred，规则项=rule_expansion（后端 expand 实际值）
    const aiQ = qs.find((q: any) => q.text === "AI 推测的入门步骤是什么？");
    expect(aiQ.source).toBe("ai_inferred"); // 不得谎报成 keyword_expand
    const ruleQ = qs.find((q: any) => q.text === "跨境物流怎么入门？");
    expect(ruleQ.source).not.toBe("keyword_expand"); // 后端为 rule_expansion
    expect(ruleQ.source).toBe("rule_expansion");
    wrapper.unmount();
  });

  it("9 · saveBrief 不再把所有 source 一律写成 keyword_expand（变异护栏）", async () => {
    fanoutMock.mockResolvedValue({ ...FANOUT_OK });
    const wrapper = await mountView();
    await runInfer(wrapper);

    const vm = wrapper.vm as any;
    const howto = vm.questionClusters.find((c: any) => c.cluster === "howto");
    vm.selectedQuestions = [howto.questions[1].id]; // 仅勾 AI 项
    vm.briefTitle = "仅 AI";
    await vm.saveBrief();
    await flush();

    const qs = createBriefMock.mock.calls[0][0].questions;
    expect(qs).toHaveLength(1);
    expect(qs[0].source).toBe("ai_inferred");
    expect(qs[0].source).not.toBe("keyword_expand");
    wrapper.unmount();
  });
});
