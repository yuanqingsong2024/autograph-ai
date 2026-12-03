/**
 * AITrackerDrawer 必填项判定与提交链路单测
 *
 * 依据：后端 backend/services/geo_ai_visibility_service.py create_tracker()
 *   - campaign_id：必填（查不到 → 404）
 *   - brand_profile_id：后端必填（解析链 resolved_brand_id = brand_profile_id or campaign.brand_profile_id，
 *     解析结果为空 → 404）；前端 UI 标注「品牌档案（可选）」属契约不一致，见 R5 报告。
 *   - question_set_id：必填且必须属于该 campaign（不属于 → 409）
 *
 * 前端行为契约：
 *   1) 必填项（name / campaign_id / question_set_id）缺失 → 表单校验拦截，不发请求
 *   2) 品牌档案字段前端按可选处理：为空时 submit 不被阻塞（后端由 campaign 回填兜底）
 *   3) 下拉有数据时可正常回显所选值
 */
import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import AITrackerDrawer from "../components/AITrackerDrawer.vue";
import { pageStubs } from "./aiVisibilityTestUtils";

// mock API 层，断言 createTracker 是否被真正调用
vi.mock("@/api/modules/aiVisibility", () => ({
  createTracker: vi.fn(async () => ({
    tracker: { id: 999, name: "t" },
    created: 1,
  })),
  patchTracker: vi.fn(async () => ({})),
  newIdempotencyKey: vi.fn(() => "test-key"),
  parseApiError: vi.fn(() => ({ status: 0, message: "", errorCode: "" })),
}));
import { createTracker } from "@/api/modules/aiVisibility";

// el-form stub：真实执行 required 校验（必填项判定），而非无条件放行
// 用 options API + this.model（Vue 会把 props 挂到 this 上）
const validatingFormStub = {
  name: "ElForm",
  props: { model: { type: Object, default: () => ({}) } },
  methods: {
    async validate(): Promise<boolean> {
      const m = (this as unknown as { model: Record<string, unknown> }).model;
      const missing =
        !m.name ||
        m.name === "" ||
        m.campaign_id === null ||
        m.question_set_id === null;
      return missing ? Promise.reject(false) : Promise.resolve(true);
    },
    clearValidate(): void {},
  },
  template: "<form class='el-form'><slot /></form>",
};

const campaign = [{ id: 1, name: "R5测试Campaign" }];
const brands = [{ id: 1, label: "R5品牌A", campaignId: 1 }];
const questionSets = [{ id: 1, label: "R5测试问题集", frozen: false }];

function mountDrawer(extra = {}) {
  return mount(AITrackerDrawer, {
    props: {
      open: true,
      detail: null,
      campaigns: campaign,
      brands,
      questionSets,
      ...extra,
    },
    global: {
      plugins: [createPinia()],
      stubs: { ...pageStubs, "el-form": validatingFormStub },
    },
  });
}

describe("AITrackerDrawer 必填项判定与提交链路", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
  });

  it("必填项（name/campaign/question_set）缺失时不发提交请求", async () => {
    const wrapper = mountDrawer();
    // 名称、Campaign、问题集全部为空
    await (wrapper.vm as unknown as { submit: () => Promise<void> }).submit();
    await flushPromises();
    expect(createTracker).not.toHaveBeenCalled();
    // 前端必填校验规则存在：name/campaign_id/question_set_id 均声明 required
    const rules = (wrapper.vm as unknown as { rules: Record<string, unknown> }).rules;
    expect(rules.name).toBeDefined();
    expect(rules.campaign_id).toBeDefined();
    expect(rules.question_set_id).toBeDefined();
  });

  it("品牌档案为空（前端可选）时不阻塞提交，createTracker 被调用", async () => {
    const wrapper = mountDrawer();
    const vm = wrapper.vm as unknown as {
      form: Record<string, unknown>;
      submit: () => Promise<void>;
    };
    vm.form.name = "R5单测追踪器";
    vm.form.campaign_id = 1;
    vm.form.question_set_id = 1;
    vm.form.brand_profile_id = null; // 品牌留空
    await vm.submit();
    await flushPromises();
    // 品牌为空不应阻塞提交
    expect(createTracker).toHaveBeenCalledTimes(1);
    const call = vi.mocked(createTracker).mock.calls[0][0];
    expect(call.brand_profile_id).toBeNull();
    expect(call.campaign_id).toBe(1);
    expect(call.question_set_id).toBe(1);
  });

  it("下拉有数据时正常回显所选值（campaign / brand / question_set）", async () => {
    const wrapper = mountDrawer();
    const vm = wrapper.vm as unknown as { form: Record<string, unknown> };
    vm.form.campaign_id = 1;
    vm.form.brand_profile_id = 1;
    vm.form.question_set_id = 1;
    await flushPromises();
    const html = wrapper.html();
    expect(html).toContain("R5测试Campaign"); // campaignOptions 渲染 campaign 名
    expect(html).toContain("R5品牌A"); // brandOptions 渲染品牌名
    expect(html).toContain("R5测试问题集"); // questionSetOptions 渲染问题集名
  });
});
