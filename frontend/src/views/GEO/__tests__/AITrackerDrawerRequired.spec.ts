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
import { h, defineComponent, provide } from "vue";
import { selectKey } from "element-plus/es/components/select/src/token.mjs";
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
    const rules = (wrapper.vm as unknown as { rules: Record<string, unknown> })
      .rules;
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

/**
 * N7-FE · 问题集下拉只允许选已冻结集（未冻结置灰 + 原因文案）
 *
 * Why：上游复验发现「新建追踪器」下拉里未冻结集同样可选，选中后无任何阻止，
 * 后端才以 409 拒绝 —— 体验差。改为未冻结项 :disabled 置灰并在 label 写明
 * 「需先冻结」原因（方案 B），已冻结项仍正常可选；编辑态整体禁用不变。
 */
/**
 * 真实 el-option 渲染宿主（仅供 N7-FE 渲染级断言用）。
 *
 * Why：真实 el-option 必须被 el-select 的 provide(selectKey) 上下文包住才能渲染
 * `<li class="el-select-dropdown__item">`，否则会抛「usage: <el-select><el-option/>」。
 * 但完整 el-select 状态机在 jsdom 里 dropdown 展开依赖 ResizeObserver/teleport，
 * optionsArray 始终为空、li 不出现。这里用最小宿主 provide 真实 selectKey，
 * 让真实 el-option 渲染出 li —— 从而把 :disabled 绑定断言到渲染层
 * （is-disabled 类 + aria-disabled 属性），堵住「只删 DOM 绑定仍全绿」的假绿。
 * 参考 element-plus select2.mjs（persistent 默认 true）/ option2.mjs（containerKls + aria-disabled）。
 */
const realOptionSelectHost = defineComponent({
  name: "RealOptionSelectHost",
  setup(_, { slots }) {
    // 内部状态形状非 element-plus 公开类型（部分字段未在 SelectStates 里）⇒ 用 cast
    provide(selectKey, {
      props: {
        modelValue: 1,
        multiple: false,
        multipleLimit: 0,
        valueKey: undefined,
        remote: false,
        filterable: false,
      },
      states: {
        visible: true,
        optionsArray: [],
        hoveringIndex: -1,
        cachedOptions: new Map(),
        selected: [],
        optionsCount: 0,
        hoverIndex: -1,
      },
      setSelected: () => {},
      handleOptionSelect: () => {},
      handleOptionDestroy: () => {},
      onOptionCreate: () => {},
      // option2.mjs onBeforeUnmount 调 select.onOptionDestroy(key, vm)
      onOptionDestroy: () => {},
    } as never);
    return () =>
      h("div", { class: "question-set-select-host" }, slots.default?.());
  },
});

describe("N7-FE 问题集下拉只允许选已冻结集", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
  });

  // ⚠️ el-select 用 realOptionSelectHost、el-option 不 stub（渲染真实 el-option）：
  // 只有真实 el-option 才会把 :disabled 绑定渲染成 li 的 `is-disabled` 类 +
  // `aria-disabled` 属性。此前用 elSelectStub/elOptionStub（不渲染状态）时，
  // 删掉模板里的 :disabled 绑定用例仍全绿 —— 渲染层假绿，见复审 Round 1。
  const mountWithMixedSets = () => {
    const { "el-select": _s, "el-option": _o, ...restStubs } = pageStubs;
    return mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [
          { id: 2, label: "QA复验-问题集2", frozen: false },
          { id: 1, label: "QA复验-问题集", frozen: true },
        ],
      },
      global: {
        plugins: [createPinia()],
        stubs: { ...restStubs, "el-select": realOptionSelectHost },
      },
    });
  };

  it("已冻结项可选中、未冻结项置灰不可选（disabled 选项不进入可选集）", async () => {
    const wrapper = mountWithMixedSets();
    (
      wrapper.vm as unknown as { form: Record<string, unknown> }
    ).form.campaign_id = 1;
    await flushPromises();
    const html = wrapper.html();
    // 未冻结项保留展示但标注「需先冻结」原因
    expect(html).toContain("QA复验-问题集2（未冻结）");
    expect(html).toContain("需先冻结");
    // 已冻结项标注不变
    expect(html).toContain("QA复验-问题集（已冻结）");

    // 选中「未冻结」集 id=2：表单必须拒收（disabled 选项不可选）
    const vm = wrapper.vm as unknown as {
      form: Record<string, unknown>;
      questionSetOptions: Array<{ id: number; disabled: boolean }>;
      rules: Record<
        string,
        Array<{
          validator?: (
            _r: unknown,
            _v: number | null,
            _cb: (_e?: Error) => void,
          ) => void;
        }>
      >;
    };
    const submit = (wrapper.vm as unknown as { submit: () => Promise<void> })
      .submit;
    const unfrozen = vm.questionSetOptions.find((q) => q.id === 2);
    const frozen = vm.questionSetOptions.find((q) => q.id === 1);
    expect(unfrozen?.disabled).toBe(true);
    expect(frozen?.disabled).toBe(false);

    // 【渲染级断言 · 单层变异护栏】真实 el-option 必须把 :disabled 绑定渲染出来：
    // 未冻结项 li 带 `is-disabled` 类 + aria-disabled="true"（Element Plus option2.mjs:
    // ns.is("disabled", isDisabled) + "aria-disabled": isDisabled），
    // 已冻结项 li 两者都不带。只删模板 :disabled 绑定 ⇒ 此处必须变红。
    // 注意：campaign / brand 下拉各自也渲染真实 el-option（stub 不覆盖 el-option），
    // 故不能用 li 计数定位；改用「禁用 li 的渲染文本」精确断言问题集两项。
    const disabledItems = wrapper.findAll(
      "li.el-select-dropdown__item[aria-disabled='true']",
    );
    expect(disabledItems.length).toBe(1);
    expect(disabledItems[0].text()).toContain("QA复验-问题集2（未冻结）");
    // 已冻结项不带 is-disabled / aria-disabled
    const enabledItems = wrapper.findAll(
      "li.el-select-dropdown__item:not(.is-disabled)",
    );
    expect(
      enabledItems.some((li) => li.text().includes("QA复验-问题集（已冻结）")),
    ).toBe(true);

    // 选中未冻结 id=2：校验规则必须拦截（不产生 createTracker 请求）
    const validator = vm.rules.question_set_id.find(
      (r) => r.validator,
    )?.validator;
    expect(validator).toBeDefined();
    vm.form.name = "R5校验追踪器";
    vm.form.campaign_id = 1;
    vm.form.question_set_id = 2;
    let unfrozenError: Error | undefined;
    validator?.({}, 2, (e?: Error) => {
      unfrozenError = e;
    });
    expect(unfrozenError).toBeInstanceOf(Error);

    // 选中已冻结 id=1：校验放行，提交成功
    vm.form.question_set_id = 1;
    let frozenError: Error | undefined;
    validator?.({}, 1, (e?: Error) => {
      frozenError = e;
    });
    expect(frozenError).toBeUndefined();
    await submit();
    await flushPromises();
    expect(createTracker).toHaveBeenCalledTimes(1);
    expect(vi.mocked(createTracker).mock.calls[0][0].question_set_id).toBe(1);
  });

  it("变异护栏：仅未冻结集时仍显示「均未冻结」提示（不得回退 R5-1）", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [{ id: 1, label: "草稿集", frozen: false }],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    (
      wrapper.vm as unknown as { form: Record<string, unknown> }
    ).form.campaign_id = 1;
    await flushPromises();
    const html = wrapper.html();
    expect(html).toContain("question-set-none-frozen");
    expect(html).toContain("均未冻结");
  });
});

/**
 * R5-1 · 问题集缺失提示按「是否存在已冻结项」动态判定
 *
 * 原缺陷：判据只看 questionSetOptions.length === 0，二次打开抽屉时
 * 父组件先清空 questionSets → 抽屉在 awaiting 期间命中空态误报
 * 「暂无已冻结的问题集」，与下拉里实际存在的「QA复验-问题集（已冻结）」矛盾。
 */
describe("R5-1 问题集缺失提示动态判定", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
  });

  it("有已冻结问题集时：不显示缺失提示，下拉正常回显已冻结项", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [{ id: 1, label: "QA复验-问题集", frozen: true }],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    // 选定 Campaign（触发缺失判定的前置条件 campaign_id !== null）
    (
      wrapper.vm as unknown as { form: Record<string, unknown> }
    ).form.campaign_id = 1;
    await flushPromises();
    const html = wrapper.html();
    // 不应出现任何缺失提示
    expect(html).not.toContain("no-question-set");
    expect(html).not.toContain("question-set-none-frozen");
    expect(html).not.toContain("暂无问题集");
    expect(html).not.toContain("均未冻结");
    // 下拉正常回显已冻结项
    expect(html).toContain("QA复验-问题集（已冻结）");
  });

  it("有问题集但均未冻结时：显示「均未冻结」提示，不误导重复建集", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [{ id: 1, label: "草稿集", frozen: false }],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    // 选定 Campaign（触发缺失判定的前置条件 campaign_id !== null）
    (
      wrapper.vm as unknown as { form: Record<string, unknown> }
    ).form.campaign_id = 1;
    await flushPromises();
    const html = wrapper.html();
    // 命中「均未冻结」态，使用专用 testid
    expect(html).toContain("question-set-none-frozen");
    expect(html).toContain("均未冻结");
    expect(html).toContain("草稿集（未冻结）");
    // 不应暗示需要重复创建问题集
    expect(html).not.toContain("no-question-set");
    expect(html).not.toContain("请先创建问题集并添加问题");
  });

  it("完全没有问题集时：显示「暂无问题集」提示", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    (
      wrapper.vm as unknown as { form: Record<string, unknown> }
    ).form.campaign_id = 1;
    await flushPromises();
    const html = wrapper.html();
    expect(html).toContain("no-question-set");
    expect(html).toContain("当前 Campaign 下暂无问题集");
  });

  it("加载期（questionSetsLoading=true）不判缺失，避免时序误报", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [],
        questionSetsLoading: true,
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    (
      wrapper.vm as unknown as { form: Record<string, unknown> }
    ).form.campaign_id = 1;
    await flushPromises();
    const html = wrapper.html();
    // 加载中不应闪出缺失提示
    expect(html).not.toContain("no-question-set");
    expect(html).not.toContain("question-set-none-frozen");
  });

  it("二次打开抽屉：提示与下拉保持一致（open→close→open）", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [{ id: 1, label: "QA复验-问题集", frozen: true }],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    await flushPromises();
    // 第一次打开：有已冻结项，无提示
    expect(wrapper.html()).not.toContain("no-question-set");
    expect(wrapper.html()).toContain("QA复验-问题集（已冻结）");

    // 关闭再打开（模拟连续打开两次），questionSets 保持已加载状态
    await wrapper.setProps({ open: false });
    await flushPromises();
    await wrapper.setProps({ open: true });
    await flushPromises();

    const html = wrapper.html();
    expect(html).not.toContain("no-question-set");
    expect(html).not.toContain("暂无问题集");
    // 下拉仍回显已冻结项，与提示口径一致
    expect(html).toContain("QA复验-问题集（已冻结）");
  });
});

describe("N7 未冻结问题集置灰不可选", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
  });

  it("未冻结集渲染为 disabled=true，已冻结集渲染为 disabled=false", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [
          { id: 10, label: "QA复验-问题集", frozen: true },
          { id: 20, label: "QA复验-问题集2", frozen: false },
        ],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    await flushPromises();
    const html = wrapper.html();
    // 抽取每个 el-option 完整标签（属性顺序不定，按 testid 定位其所在标签）
    const optionTags =
      html.match(/<div[^>]*class="el-option"[^>]*>[^<]*<\/div>/g) ?? [];
    const byId = (id: number) =>
      optionTags.find((tag) => tag.includes(`question-set-option-${id}`));
    const unfrozen = byId(20);
    const frozen = byId(10);
    expect(unfrozen).toBeDefined();
    expect(unfrozen).toContain('data-disabled="true"');
    expect(frozen).toBeDefined();
    expect(frozen).toContain('data-disabled="false"');
  });

  it("存在未冻结集 + 已冻结集时显示「需先冻结」原因提示", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [
          { id: 10, label: "QA复验-问题集", frozen: true },
          { id: 20, label: "QA复验-问题集2", frozen: false },
        ],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    (
      wrapper.vm as unknown as { form: Record<string, unknown> }
    ).form.campaign_id = 1;
    await flushPromises();
    const html = wrapper.html();
    expect(html).toContain("question-set-unfrozen-disabled");
    expect(html).toContain("未冻结的问题集需先冻结后才能用于创建追踪器");
  });

  it("只有已冻结集时不出现「需先冻结」原因提示（避免噪声）", async () => {
    const wrapper = mount(AITrackerDrawer, {
      props: {
        open: true,
        detail: null,
        campaigns: campaign,
        brands,
        questionSets: [{ id: 10, label: "QA复验-问题集", frozen: true }],
      },
      global: { plugins: [createPinia()], stubs: { ...pageStubs } },
    });
    await flushPromises();
    const html = wrapper.html();
    expect(html).not.toContain("question-set-unfrozen-disabled");
    expect(html).not.toContain("未冻结的问题集需先冻结后才能用于创建追踪器");
  });
});
