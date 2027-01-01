/**
 * GeoPromotion 工作台「新建品牌档案」入口可见性测试
 *
 * 验收：/geo/promotion 上有明确的「新建品牌档案」入口（顶部按钮 + 下拉空态引导）。
 */
import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import GeoPromotion from "../GeoPromotion.vue";
import { pageStubs } from "./aiVisibilityTestUtils";

// mock store：模拟无品牌（空态）与有品牌两种场景
const mockStore = {
  currentCampaignId: null as number | null,
  brands: [] as unknown[],
  knowledgeBases: [],
  entries: [],
  questionSets: [],
  samplingRuns: [],
  assets: [],
  metrics: null,
  hasActiveBrand: false,
  currentBrand: null,
  error: null,
  setCampaign: vi.fn(async () => undefined),
  fetchBrands: vi.fn(async () => undefined),
  fetchKnowledgeBases: vi.fn(async () => undefined),
  fetchQuestionSets: vi.fn(async () => undefined),
  fetchSamplingRuns: vi.fn(async () => undefined),
  fetchAssets: vi.fn(async () => undefined),
  fetchGenerationJobs: vi.fn(async () => undefined),
};

vi.mock("@/stores/geo_trusted", () => ({
  useGeoTrustedStore: () => mockStore,
}));

// workspace 子组件 stub：避免递归挂载（它们各自依赖 store）
vi.mock("../components/KnowledgeWorkspace.vue", () => ({
  default: {
    name: "KnowledgeWorkspace",
    template: "<div class='stub-knowledge' />",
  },
}));
vi.mock("../components/DiagnosisWorkspace.vue", () => ({
  default: {
    name: "DiagnosisWorkspace",
    template: "<div class='stub-diagnosis' />",
  },
}));
vi.mock("../components/GenerationWorkspace.vue", () => ({
  default: {
    name: "GenerationWorkspace",
    template: "<div class='stub-generation' />",
  },
}));
vi.mock("../components/AssetWorkspace.vue", () => ({
  default: { name: "AssetWorkspace", template: "<div class='stub-asset' />" },
}));
vi.mock("../components/MonitoringWorkspace.vue", () => ({
  default: {
    name: "MonitoringWorkspace",
    template: "<div class='stub-monitoring' />",
  },
}));

function mountPage() {
  return mount(GeoPromotion, {
    global: {
      plugins: [createPinia()],
      stubs: {
        ...pageStubs,
        // el-select stub 需渲染 #empty slot，才能让下拉空态引导（campaign-empty）被文本扫描命中
        "el-select": {
          name: "ElSelect",
          props: {
            modelValue: { type: [String, Number], default: "" },
            placeholder: { type: String, default: "" },
          },
          emits: ["update:model-value", "change"],
          template: `<div class='el-select'><slot /><slot name='empty' /></div>`,
        },
        BrandDrawer: {
          name: "BrandDrawer",
          props: ["open", "brand"],
          template: "<div class='stub-brand-drawer' />",
        },
      },
    },
  });
}

describe("GeoPromotion 新建品牌档案入口", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
    mockStore.brands = [];
    mockStore.hasActiveBrand = false;
  });

  it("顶部有「新建品牌档案」按钮入口", () => {
    const wrapper = mountPage();
    expect(wrapper.text()).toContain("新建品牌档案");
    const btn = wrapper.find('[data-testid="create-brand-btn"]');
    expect(btn.exists()).toBe(true);
  });

  it("Campaign 下拉空态也提供「新建品牌档案」引导", () => {
    const wrapper = mountPage();
    const empty = wrapper.find('[data-testid="campaign-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("新建品牌档案");
    expect(wrapper.find('[data-testid="campaign-empty-create"]').exists()).toBe(
      true,
    );
  });

  it("品牌档案保存成功后：刷新品牌列表并选中新建 Campaign", async () => {
    const wrapper = mountPage();
    const drawer = wrapper.findComponent({ name: "BrandDrawer" });
    expect(drawer.exists()).toBe(true);
    // 模拟 BrandDrawer emit saved（携带新建品牌详情）
    await drawer.vm.$emit("saved", {
      campaign: {
        id: 77,
        name: "新 Campaign",
        status: "active",
        locale: "zh-CN",
        created_at: "2026-01-01T00:00:00Z",
      },
      brand: {
        id: 9,
        user_id: 1,
        canonical_name: "新品牌",
        website_url: null,
        locale: "zh-CN",
        aliases: null,
        industry: null,
        description: null,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    });
    await flushPromises();
    // 列表自动刷新（fetchBrands 被调用）
    expect(mockStore.fetchBrands).toHaveBeenCalled();
    // 选中新建 Campaign（setCampaign 收到新 id）
    expect(mockStore.setCampaign).toHaveBeenCalledWith(77);
  });
});
