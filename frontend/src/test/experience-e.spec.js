import { beforeEach, expect, it, vi } from "vitest";
import { nextTick, effectScope } from "vue";
import { createPinia, setActivePinia } from "pinia";
import { mount, flushPromises } from "@vue/test-utils";
import {
  normalizeExperience,
  defaults,
  useDismissal,
} from "@/composables/useExperience";
import { useUserStore } from "@/stores/user";
import { useContentLibrary } from "@/views/ContentLibrary/composables/useContentLibrary.js";
import ProductFeedback from "@/components/ProductFeedback.vue";
import api from "@/api";

vi.mock("@/api", () => ({
  default: {
    dataCollection: { getList: vi.fn(), discardItems: vi.fn() },
    aiGeneration: { getList: vi.fn(), delete: vi.fn() },
    publishing: { getList: vi.fn() },
    user: { feedback: vi.fn() },
  },
}));

beforeEach(() => {
  setActivePinia(createPinia());
  localStorage.clear();
  vi.resetAllMocks();
});

it("restores only known destinations and layout values", () => {
  expect(
    normalizeExperience({
      landing: "/unknown",
      library_sort: "error",
      density: "x",
    }),
  ).toEqual(defaults);
  const valid = {
    landing: "/content-library",
    library_view: "table",
    library_sort: "title",
    density: "compact",
  };
  expect(normalizeExperience(valid)).toEqual(valid);
});

it("keeps onboarding state separate per device, feature and account", async () => {
  const user = useUserStore();
  const scope = effectScope();
  user.userInfo.id = 1;
  const guide = scope.run(() => useDismissal("guide"));
  expect(guide.seen.value).toBe(false);
  guide.dismiss();
  expect(scope.run(() => useDismissal("news")).seen.value).toBe(false);
  user.userInfo.id = 2;
  await nextTick();
  expect(guide.seen.value).toBe(false);
  user.userInfo.id = 1;
  await nextTick();
  expect(guide.seen.value).toBe(true);
  scope.stop();
});

it("merges source pages before sorting and reports a partial failure without mock rows", async () => {
  api.dataCollection.getList
    .mockResolvedValueOnce({ items: [{ id: 1, title: "B" }], total: 2 })
    .mockResolvedValueOnce({ items: [{ id: 2, title: "A" }], total: 2 });
  api.aiGeneration.getList.mockResolvedValue({
    data: { items: [{ id: 3, title: "C" }] },
  });
  api.publishing.getList.mockRejectedValue(new Error("offline"));
  const list = useContentLibrary();
  list.setFilters({ sortBy: "title", sortOrder: "asc" });
  await list.loadItems();
  expect(api.dataCollection.getList).toHaveBeenLastCalledWith(
    expect.objectContaining({ page: 2 }),
  );
  expect(list.items.value.map((row) => row.title)).toEqual(["A", "B", "C"]);
  expect(list.error.value).toContain("发布记录加载失败");
  list.setFilters({ type: "published" });
  await list.loadItems();
  expect(list.totalCount.value).toBe(0);
  expect(list.items.value).toEqual([]);
});

it("retains feedback until receipt and reuses the request id after a lost response", async () => {
  const user = useUserStore();
  user.userInfo.id = 1;
  user.token = "test";
  api.user.feedback
    .mockRejectedValueOnce(new Error("offline"))
    .mockResolvedValueOnce({ success: true, data: { id: 12 } });
  const wrapper = mount(ProductFeedback, {
    props: { source: "generation" },
    global: {
      stubs: {
        ElButton: { template: "<button><slot /></button>" },
        ElDialog: { template: "<div><slot /><slot name='footer' /></div>" },
        ElInput: {
          template:
            '<textarea :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
          props: ["modelValue"],
        },
        ElRate: true,
      },
    },
  });
  await wrapper.get("button").trigger("click");
  await wrapper.get("textarea").setValue("保留来源");
  const send = wrapper
    .findAll("button")
    .find((button) => button.text() === "提交反馈");
  await send.trigger("click");
  await flushPromises();
  expect(wrapper.get('[role="alert"]').text()).toContain("已保留");
  expect(wrapper.get("textarea").element.value).toBe("保留来源");
  await send.trigger("click");
  await flushPromises();
  const calls = api.user.feedback.mock.calls;
  expect(calls).toHaveLength(2);
  expect(calls[0][0].request_id).toBeTruthy();
  expect(calls[1][0]).toEqual(calls[0][0]);
  expect(wrapper.text()).not.toContain("评价草稿");
});

it("keeps duplicate numeric IDs separate and reconciles partial deletion with the server", async () => {
  const list = useContentLibrary();
  api.dataCollection.getList
    .mockResolvedValueOnce({ items: [{ id: 5, title: "temp" }] })
    .mockResolvedValue({ items: [] });
  api.aiGeneration.getList.mockResolvedValue({
    data: { items: [{ id: 5, title: "draft", tags: "sample" }] },
  });
  api.publishing.getList.mockResolvedValue({ items: [] });
  await list.loadItems();
  const temp = list.items.value.find((row) => row.title === "temp");
  list.selectItem(temp.selectionKey, true);
  expect(list.getSelectedItems().map((row) => row.title)).toEqual(["temp"]);
  api.dataCollection.discardItems.mockResolvedValue({
    success: true,
    data: { deleted_count: 1 },
  });
  await list.deleteItems(list.selectedIds.value);
  expect(api.dataCollection.discardItems).toHaveBeenCalledWith(["5"]);
  expect(api.aiGeneration.delete).not.toHaveBeenCalled();
  list.toggleSelectAll(true);
  api.aiGeneration.delete.mockRejectedValueOnce(new Error("offline"));
  await expect(list.deleteItems(list.selectedIds.value)).rejects.toThrow(
    "删除未确认",
  );
  expect(list.items.value.map((row) => row.title)).toEqual(["draft"]);
  expect(list.totalCount.value).toBe(1);
});
