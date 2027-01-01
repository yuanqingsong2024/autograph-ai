import { beforeEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { useUserStore } from "@/stores/user";
import DraftReview from "@/views/GEO/components/DraftReview.vue";
import OperationsDesk from "@/components/OperationsDesk.vue";
import { request } from "@/api/client";

vi.mock("@/api/client", () => ({ request: { get: vi.fn(), post: vi.fn() } }));
beforeEach(() => setActivePinia(createPinia()));

const globalOptions = {
  stubs: {
    ElButton: { template: "<button><slot/></button>" },
    ElDialog: {
      template: '<div v-if="modelValue"><slot/><slot name="footer"/></div>',
      props: ["modelValue"],
    },
    ElDrawer: {
      template: '<div v-if="modelValue"><slot/></div>',
      props: ["modelValue"],
    },
    ElInput: {
      template:
        '<textarea :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)"></textarea>',
      props: ["modelValue"],
    },
    ElForm: { template: "<div><slot/></div>" },
    ElFormItem: { template: "<div><slot/></div>" },
    ElSelect: true,
    ElOption: true,
    ElTag: true,
    ElAlert: true,
    ElRadioButton: true,
    ElRadioGroup: true,
  },
  directives: { loading: () => {} },
};
const item = {
  id: 5,
  question_id: 9,
  type: "article" as const,
  title: "原稿",
  draft: "事实",
  version_id: 2,
  approval: "draft",
  attempts: 1,
  status: "succeeded",
  quality_passed: false,
  retryable: false,
  error: null,
  cost_usd: null,
  structure: { entities: ["品牌"] },
};

it("blocks submission until quality passes; invalid JSON cannot be saved", async () => {
  const wrapper = mount(DraftReview, {
    props: { item, busy: false, problem: "" },
    global: globalOptions,
  });
  expect(wrapper.findAll("button")[1].element.disabled).toBe(true);
  await wrapper.get("button").trigger("click");
  await wrapper.findAll("textarea")[2].setValue("{");
  await wrapper.findAll("button").at(-1)!.trigger("click");
  expect(wrapper.get('[role="alert"]').text()).toContain("JSON");
  expect(wrapper.emitted("review")).toBeUndefined();
  await wrapper.findAll("textarea")[2].setValue('{"entities":["品牌"]}');
  await wrapper.findAll("button").at(-1)!.trigger("click");
  expect(wrapper.emitted("review")![0][0]).toMatchObject({
    action: "save",
    title: "原稿",
    content: "事实",
  });
});

it("requires review reason and never offers editing on approved versions", async () => {
  const wrapper = mount(DraftReview, {
    props: {
      item: { ...item, approval: "pending_review" },
      busy: false,
      problem: "",
    },
    global: globalOptions,
  });
  expect(wrapper.findAll("button").every((b) => b.element.disabled)).toBe(true);
  await wrapper.get("textarea").setValue("  来源正确  ");
  await wrapper.findAll("button")[1].trigger("click");
  expect(wrapper.emitted("review")![0][0]).toMatchObject({
    action: "approve",
    reason: "来源正确",
  });
  await wrapper.setProps({ item: { ...item, approval: "approved" } });
  expect(wrapper.findAll("button")).toHaveLength(0);
});

it("does not fetch operator data for non-admins and clears on account change", async () => {
  const user = useUserStore();
  user.userInfo.id = 1;
  const wrapper = mount(OperationsDesk, { global: globalOptions });
  expect(wrapper.find("button").exists()).toBe(false);
  expect(request.get).not.toHaveBeenCalled();
  vi.mocked(request.get).mockResolvedValueOnce({
    data: { items: [{ id: 1, message: "建议", state: "open" }], alerts: {} },
  } as any);
  user.userInfo.role = "admin";
  await flushPromises();
  await wrapper.get("button").trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("建议");
  user.userInfo.id = 2;
  await flushPromises();
  expect(wrapper.text()).not.toContain("建议");
});

it("shows local score boundaries and does not offer an owner decision after assignment", () => {
  const wrapper = mount(DraftReview, {
    props: {
      item: {
        ...item,
        approval: "pending_review",
        reviewer_id: 3,
        scores: { originality: 21, consistency: 75, readability: 68 },
      },
      busy: false,
      problem: "",
    },
    global: globalOptions,
  });
  expect(wrapper.text()).toContain("原创性 21");
  expect(wrapper.text()).toContain("不代表全网查重");
  expect(wrapper.text()).toContain("已指派审核");
  expect(wrapper.findAll("button")).toHaveLength(0);
});

it("uses a version-bound reply, then clears a completed assignment", async () => {
  const { default: Inbox } = await import("@/components/ReviewInbox.vue");
  const get = vi.mocked(request.get);
  get.mockResolvedValueOnce({
    data: [{ item, project: "项目", comments: [] }],
  } as any);
  const wrapper = mount(Inbox, { global: globalOptions });
  await wrapper.get("button").trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("原稿");
  expect(wrapper.findAll("button").at(-1)!.element.disabled).toBe(true);
  await wrapper.get("textarea").setValue("符合要求");
  vi.mocked(request.post).mockResolvedValueOnce({ data: true } as any);
  get.mockResolvedValueOnce({ data: [] } as any);
  await wrapper.findAll("button").at(-1)!.trigger("click");
  await flushPromises();
  expect(request.post).toHaveBeenCalledWith("/geo-promotion/review-inbox/2", {
    action: "approve",
    message: "符合要求",
  });
  expect(wrapper.text()).toContain("暂无指派");
});
