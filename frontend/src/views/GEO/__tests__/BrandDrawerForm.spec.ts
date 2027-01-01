/**
 * BrandDrawer 表单校验与提交链路单测
 *
 * 依据：后端 backend/schemas/geo_trusted.py BrandCreate
 *   - campaign_name：必填（1-200）
 *   - canonical_name：必填（1-200）
 *   - website_url：可选，但必须以 http:// 或 https:// 开头
 *
 * 前端行为契约：
 *   1) 必填项（campaign_name / canonical_name）缺失 → 表单校验拦截，不发请求
 *   2) 成功提交后调用 createBrand 且参数正确（含 trim）
 *   3) 成功后 emit("saved", detail) + emit("update:open", false)
 *   4) 网站非 http(s) 开头 → 校验失败阻止提交
 */
import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import BrandDrawer from "../components/BrandDrawer.vue";

// mock API 层，断言 createBrand 是否被真正调用
vi.mock("@/api/modules/geo_trusted", () => ({
  createBrand: vi.fn(async () => ({
    campaign: {
      id: 42,
      name: "测试 Campaign",
      status: "active",
      locale: "zh-CN",
      created_at: "2026-01-01T00:00:00Z",
    },
    brand: {
      id: 1,
      user_id: 1,
      canonical_name: "测试品牌",
      website_url: null,
      locale: "zh-CN",
      aliases: null,
      industry: null,
      description: null,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    },
  })),
  updateBrand: vi.fn(async () => ({
    campaign: {
      id: 42,
      name: "测试 Campaign",
      status: "active",
      locale: "zh-CN",
      created_at: "2026-01-01T00:00:00Z",
    },
    brand: {
      id: 1,
      user_id: 1,
      canonical_name: "更新品牌",
      website_url: null,
      locale: "zh-CN",
      aliases: null,
      industry: null,
      description: null,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    },
  })),
  geoTrustedApi: {
    listBrands: vi.fn(async () => ({
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    })),
  },
}));
import { createBrand } from "@/api/modules/geo_trusted";

// element-plus：保留真实组件导出（unplugin-vue-components 会从该模块解析 ElInput/ElDialog 等），
// 仅替换 ElMessage 避免真实弹出
vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  const ElMessage = {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  };
  return { ...actual, ElMessage };
});

// el-form stub：真实执行 required 校验（必填项判定），而非无条件放行
const validatingFormStub = {
  name: "ElForm",
  props: { model: { type: Object, default: () => ({}) } },
  methods: {
    async validate(): Promise<boolean> {
      const m = (this as unknown as { model: Record<string, unknown> }).model;
      const missing =
        !m.campaign_name ||
        m.campaign_name === "" ||
        !m.canonical_name ||
        m.canonical_name === "";
      return missing ? Promise.reject(false) : Promise.resolve(true);
    },
    clearValidate(): void {},
  },
  template: "<form class='el-form'><slot /></form>",
};

// el-dialog stub：透传内容
const dialogStub = {
  name: "ElDialog",
  props: {
    modelValue: { type: Boolean, default: false },
    title: { type: String, default: "" },
  },
  emits: ["update:model-value"],
  template: `<div class='el-dialog' v-if='modelValue'><span class='dialog-title'>{{ title }}</span><slot /><div class='dialog-footer'><slot name='footer' /></div></div>`,
};

const elInputStub = {
  name: "ElInput",
  props: {
    modelValue: { type: [String, Number], default: "" },
    placeholder: { type: String, default: "" },
    maxlength: { type: Number, default: undefined },
    disabled: { type: Boolean, default: false },
  },
  emits: ["update:model-value"],
  template: `<input class='el-input' :data-testid='$attrs["data-testid"]' :value='modelValue' @input='$emit("update:model-value", $event.target.value)' />`,
};

const elFormItemStub = {
  name: "ElFormItem",
  props: {
    label: { type: String, default: "" },
    prop: { type: String, default: "" },
  },
  template:
    "<div class='el-form-item'><span class='el-form-label'>{{ label }}</span><slot /></div>",
};

const elButtonStub = {
  name: "ElButton",
  props: {
    type: { type: String, default: "" },
    loading: { type: Boolean, default: false },
    disabled: { type: Boolean, default: false },
    link: { type: Boolean, default: false },
    size: { type: String, default: "" },
  },
  emits: ["click"],
  template:
    "<button class='el-button' :data-testid='$attrs[\"data-testid\"]' @click=\"$emit('click')\"><slot /></button>",
};

const elAlertStub = {
  name: "ElAlert",
  props: {
    title: { type: String, default: "" },
    type: { type: String, default: "" },
  },
  template: "<div class='el-alert'>{{ title }}<slot /></div>",
};

function mountDrawer(brand = null) {
  return mount(BrandDrawer, {
    props: {
      open: true,
      brand,
    },
    global: {
      plugins: [createPinia()],
      stubs: {
        "el-dialog": dialogStub,
        "el-form": validatingFormStub,
        "el-form-item": elFormItemStub,
        "el-input": elInputStub,
        "el-button": elButtonStub,
        "el-alert": elAlertStub,
      },
    },
  });
}

describe("BrandDrawer 表单校验与提交链路", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    setActivePinia(createPinia());
  });

  it("必填项缺失时不发提交请求（campaign_name / canonical_name 均空）", async () => {
    const wrapper = mountDrawer();
    const vm = wrapper.vm as unknown as {
      submit: () => Promise<void>;
      form: Record<string, unknown>;
    };
    vm.form.campaign_name = "";
    vm.form.canonical_name = "";
    await vm.submit();
    await flushPromises();
    expect(createBrand).not.toHaveBeenCalled();
  });

  it("成功提交后调用 createBrand 且参数正确（含 trim）", async () => {
    const wrapper = mountDrawer();
    const vm = wrapper.vm as unknown as {
      submit: () => Promise<void>;
      form: {
        campaign_name: string;
        canonical_name: string;
        website_url: string;
      };
    };
    vm.form.campaign_name = "  Q1 活动  ";
    vm.form.canonical_name = "  测试品牌  ";
    vm.form.website_url = "https://example.com";
    await vm.submit();
    await flushPromises();
    expect(createBrand).toHaveBeenCalledTimes(1);
    const payload = vi.mocked(createBrand).mock.calls[0][0];
    expect(payload.campaign_name).toBe("Q1 活动");
    expect(payload.canonical_name).toBe("测试品牌");
    expect(payload.website_url).toBe("https://example.com");
  });

  it("成功提交后 emit saved + update:open(false)", async () => {
    const wrapper = mountDrawer();
    const vm = wrapper.vm as unknown as {
      submit: () => Promise<void>;
      form: {
        campaign_name: string;
        canonical_name: string;
        website_url: string;
      };
    };
    vm.form.campaign_name = "活动X";
    vm.form.canonical_name = "品牌Y";
    await vm.submit();
    await flushPromises();
    const emitted = wrapper.emitted();
    expect(emitted.saved).toBeTruthy();
    expect(emitted["update:open"]).toBeTruthy();
    expect(emitted["update:open"]?.[0]).toEqual([false]);
  });

  it("标题显示「新建品牌档案」（isNew = brand === null）", () => {
    const wrapper = mountDrawer(null);
    expect(wrapper.text()).toContain("新建品牌档案");
  });
});
