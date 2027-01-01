import { beforeEach, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { useUserStore } from "@/stores/user";
import OperationsDesk from "@/components/OperationsDesk.vue";
import { request } from "@/api/client";

vi.mock("@/api/client", () => ({ request: { get: vi.fn(), post: vi.fn() } }));

const globalOptions = {
  stubs: {
    ElButton: { template: "<button><slot /></button>" },
    ElDialog: {
      props: ["modelValue"],
      template: '<div v-if="modelValue"><slot /></div>',
    },
    ElDrawer: {
      props: ["modelValue"],
      template: '<div v-if="modelValue"><slot /></div>',
    },
    ElSelect: true,
    ElOption: true,
    ElAlert: true,
    ElEmpty: true,
    ElTag: true,
  },
  directives: { loading: () => {} },
};
const data = [
  {
    id: "synthetic-ticket-01",
    website: "https://brand.example",
    brand: "<img src=x onerror=alert(1)>",
    question: "哪款工具适合零售？",
    email: "triage@example.test",
    created_at: "2027-01-01T00:00:00Z",
  },
  {
    id: "synthetic-ticket-02",
    website: "https://second.example",
    brand: "虚构样例",
    question: "怎么管理库存？",
    email: null,
    created_at: "2027-01-01T00:00:00Z",
  },
];
const base = { success: true, data: { items: [], next: null, alerts: {} } };
const response = { success: true, data };

beforeEach(() => {
  setActivePinia(createPinia());
  vi.resetAllMocks();
});

function admin() {
  const account = useUserStore();
  account.userInfo.id = 1;
  account.userInfo.role = "admin";
  account.token = "synthetic-session";
  return account;
}

it("does not offer or fetch bookings for non-admins or unauthenticated admins", async () => {
  const account = useUserStore();
  account.userInfo.id = 1;
  account.token = "synthetic-session";
  const wrapper = mount(OperationsDesk, { global: globalOptions });
  expect(wrapper.find("button").exists()).toBe(false);
  expect(request.get).not.toHaveBeenCalled();

  account.token = "";
  account.userInfo.role = "admin";
  await flushPromises();
  vi.mocked(request.get).mockResolvedValueOnce(base);
  await wrapper.get("button").trigger("click");
  await flushPromises();
  expect(wrapper.find('[data-testid="diagnosis-inbox-open"]').exists()).toBe(
    false,
  );
  expect(request.get).toHaveBeenCalledTimes(1);
  expect(request.get).toHaveBeenCalledWith("/operations", expect.anything());
  wrapper.unmount();
});

it("opens the inbox from the operations desk, hides contact details until needed and refreshes truthfully", async () => {
  admin();
  const get = vi.mocked(request.get);
  let complete!: (_value: typeof response) => void;
  const pending = new Promise<typeof response>((resolve) => {
    complete = resolve;
  });
  get.mockResolvedValueOnce(base).mockReturnValueOnce(pending);
  const wrapper = mount(OperationsDesk, { global: globalOptions });
  await wrapper.get("button").trigger("click");
  await flushPromises();
  await wrapper.get('[data-testid="diagnosis-inbox-open"]').trigger("click");
  expect(wrapper.get('[role="status"]').text()).toContain("正在读取");
  expect(
    wrapper.get<HTMLButtonElement>('[data-testid="diagnosis-inbox-refresh"]')
      .element.disabled,
  ).toBe(true);
  expect(get).toHaveBeenLastCalledWith("/diagnosis/bookings", { silent: true });

  complete(response);
  await flushPromises();
  const records = wrapper.findAll('[data-testid="diagnosis-booking"]');
  expect(records).toHaveLength(2);
  expect(records[0].text()).toContain(data[0].brand);
  expect(records[0].text()).toContain(data[0].website);
  expect(records[0].text()).toContain(data[0].id);
  expect(records[0].text()).toContain(data[0].question);
  expect(records[0].find("a").exists()).toBe(false);
  expect(records[0].find("img").exists()).toBe(false);
  expect(wrapper.text()).not.toContain(data[0].email!);
  expect(records[1].text()).toContain("未留邮箱");
  await records[0].get("button").trigger("click");
  expect(wrapper.get('[data-testid="diagnosis-booking-email"]').text()).toBe(
    data[0].email,
  );
  await records[0].get("button").trigger("click");
  expect(wrapper.text()).not.toContain(data[0].email!);

  get.mockResolvedValueOnce({ success: true, data: [] });
  await wrapper.get('[data-testid="diagnosis-inbox-refresh"]').trigger("click");
  await flushPromises();
  expect(wrapper.text()).toContain("暂无诊断预约");
  expect(wrapper.findAll('[data-testid="diagnosis-booking"]')).toHaveLength(0);
  get.mockRejectedValueOnce(new Error("offline"));
  await wrapper.get('[data-testid="diagnosis-inbox-refresh"]').trigger("click");
  await flushPromises();
  expect(wrapper.get('[role="alert"]').text()).toContain("刷新重试");
  expect(wrapper.text()).not.toContain("暂无诊断预约");
  get.mockResolvedValueOnce({ success: true, data: [null] });
  await wrapper.get('[data-testid="diagnosis-inbox-refresh"]').trigger("click");
  await flushPromises();
  expect(wrapper.get('[role="alert"]').text()).toContain("刷新重试");
  expect(wrapper.findAll('[data-testid="diagnosis-booking"]')).toHaveLength(0);
  expect(request.post).not.toHaveBeenCalled();
  wrapper.unmount();
});

it.each(["account", "role", "token"] as const)(
  "discards a pending booking response when the %s changes",
  async (change) => {
    const account = admin();
    let complete!: (_value: typeof response) => void;
    const pending = new Promise<typeof response>((resolve) => {
      complete = resolve;
    });
    vi.mocked(request.get)
      .mockResolvedValueOnce(base)
      .mockReturnValueOnce(pending);
    const wrapper = mount(OperationsDesk, { global: globalOptions });
    await wrapper.get("button").trigger("click");
    await flushPromises();
    await wrapper.get('[data-testid="diagnosis-inbox-open"]').trigger("click");
    if (change === "account") account.userInfo.id = 2;
    else if (change === "role") account.userInfo.role = "user";
    else account.token = "";
    complete(response);
    await flushPromises();
    expect(wrapper.find('[data-testid="diagnosis-booking"]').exists()).toBe(
      false,
    );
    expect(wrapper.text()).not.toContain(data[0].email!);
    expect(request.post).not.toHaveBeenCalled();
    wrapper.unmount();
  },
);
