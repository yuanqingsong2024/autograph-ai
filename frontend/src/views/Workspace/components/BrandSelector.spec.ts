import { flushPromises, shallowMount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import BrandSelector from "./BrandSelector.vue";

const profiles = vi.hoisted(() => ({
  list: vi.fn(),
  create: vi.fn(),
  get: vi.fn(),
}));
const messages = vi.hoisted(() => ({ error: vi.fn(), success: vi.fn() }));
vi.mock("@/api/modules/brandProfiles", () => ({ brandProfiles: profiles }));
vi.mock("element-plus", async (importOriginal) => ({
  ...(await importOriginal<typeof import("element-plus")>()),
  ElMessage: messages,
}));
const container = {
  template: "<div><slot name='header'/><slot/><slot name='footer'/></div>",
};
const brand = {
  id: 77,
  status: "active",
  name: "示例甲",
  content: {
    version_no: 1,
    brand_voice: { forbidden_words: "绝对\n\n 唯一 " },
  },
};

async function mountSelector() {
  profiles.list.mockResolvedValue({
    data: [brand, { id: 88, status: "archived", name: "已归档" }],
  });
  const w = shallowMount(BrandSelector, {
    props: { modelValue: null },
    global: {
      stubs: {
        "el-card": container,
        "el-dialog": container,
        "el-form": container,
        "el-form-item": container,
        "el-option": container,
        "el-tag": container,
        "el-icon": true,
        "el-select": { template: "<div><slot/></div>", name: "SelectStub" },
        "el-button": { template: "<button><slot/></button>" },
        "el-input": {
          template:
            "<input @input=\"$emit('update:modelValue', $event.target.value)\"/>",
        },
      },
    },
  });
  await flushPromises();
  return w;
}

describe("工作台品牌档案", () => {
  it("真实列表只展示启用品牌，选中后传递审核词", async () => {
    const w = await mountSelector();
    expect(w.text()).toContain("示例甲");
    expect(w.text()).not.toContain("已归档");
    profiles.get.mockResolvedValue({ data: brand });
    w.getComponent({ name: "SelectStub" }).vm.$emit("change", 77);
    await flushPromises();
    expect(w.emitted("update:modelValue")?.[0]).toEqual([
      { ...brand, words: ["绝对", "唯一"] },
    ]);
    w.unmount();
  });

  it("保存失败不报成功，重试仅选择后端返回的 ID", async () => {
    const w = await mountSelector();
    profiles.create
      .mockRejectedValueOnce(new Error("保存失败"))
      .mockResolvedValueOnce({
        data: { ...brand, id: 99, name: "新品牌" },
      });
    await w.get("input").setValue("新品牌");
    const submit = w.findAll("button").find((b) => b.text() === "创建")!;
    await submit.trigger("click");
    await flushPromises();
    expect(messages.success).not.toHaveBeenCalled();
    expect(w.emitted("update:modelValue")).toBeUndefined();
    await submit.trigger("click");
    await flushPromises();
    expect(messages.success).toHaveBeenCalledOnce();
    expect(w.emitted("update:modelValue")?.[0]?.[0]).toMatchObject({ id: 99 });
    w.unmount();
  });
});
