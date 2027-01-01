import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, expect, it, vi } from "vitest";
import BrandPortfolio from "../components/BrandPortfolio.vue";
import ClientSpace from "@/components/ClientSpace.vue";
import {
  delivery,
  type Portfolio,
  type ProjectRow,
} from "@/api/modules/geo_delivery";

vi.mock("@/api/modules/geo_delivery", () => ({
  delivery: {
    portfolio: vi.fn(),
    group: vi.fn(),
    pause: vi.fn(),
    rounds: vi.fn(),
    clientDoc: vi.fn(),
    brief: vi.fn(),
  },
}));
const panel = { template: "<div><slot/></div>" };
const global = {
  stubs: {
    ElDialog: panel,
    ElDrawer: panel,
    ElButton: { template: "<button><slot/></button>" },
    ElInput: true,
  },
  directives: { loading: () => {} },
};
const first: ProjectRow = {
  id: 4,
  project: "书店项目",
  brand: "晨溪书店",
  client: "甲",
  status: "active",
  group: "出版",
  snapshots: 0,
  frozen: 0,
  assets: 0,
  approved: 0,
  reports: 0,
  active: [],
  blocked: 0,
  changes: 0,
  pending: 0,
  tasks: 0,
  next: "审核知识并创建快照",
  tab: "knowledge",
};
const second: ProjectRow = {
  ...first,
  id: 9,
  project: "周末展览",
  brand: "星舟",
  client: "乙",
  group: "展览",
  snapshots: 1,
  frozen: 1,
  active: [8, 11],
  changes: 1,
  tab: "generation",
  next: "处理客户修改",
};
const fixture: Portfolio = {
  items: [first, second],
  batch_generation: true,
  white_label: true,
  api_access: false,
};

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(delivery.portfolio).mockResolvedValue(fixture);
});
const desk = () => mount(BrandPortfolio, { props: { ready: true }, global });

it("总览按需加载，搜索或分组变化不会误操作隐藏项目", async () => {
  const w = desk();
  expect(delivery.portfolio).not.toHaveBeenCalled();
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.findAll("article")).toHaveLength(2);
  expect(w.text()).not.toContain("项目 API");
  await w.get("article input").setValue(true);
  await w.get('[type="search"]').setValue("星舟");
  expect(w.text()).toContain("已选 0 / 1");
  await w.get("article input").setValue(true);
  await w
    .findAll("button")
    .find((b) => b.text() === "批量分组")!
    .trigger("click");
  await w.get('[aria-label="新分组名"]').setValue("  重点客户 ");
  await w
    .findAll("button")
    .find((b) => b.text() === "保存分组")!
    .trigger("click");
  await flushPromises();
  expect(delivery.group).toHaveBeenCalledWith([9], "重点客户");
  expect(delivery.portfolio).toHaveBeenCalledTimes(2);
  expect(w.text()).toContain("已选 0 / 1");
});

it("批量暂停须确认，准确提交计划编号而不是项目编号", async () => {
  const w = desk();
  await w.get("button").trigger("click");
  await flushPromises();
  await w.get('[aria-label="筛选项目进度"]').setValue("action");
  expect(w.findAll("article")).toHaveLength(1);
  await w.get("article input").setValue(true);
  await w
    .findAll("button")
    .find((b) => b.text() === "暂停 2 个计划")!
    .trigger("click");
  expect(delivery.pause).not.toHaveBeenCalled();
  await w
    .findAll("button")
    .find((b) => b.text() === "确认暂停计划")!
    .trigger("click");
  await flushPromises();
  expect(delivery.pause).toHaveBeenCalledWith([8, 11]);
  await w.get("article button").trigger("click");
  expect(w.emitted("jump")).toEqual([[9, "generation"]]);
});

it("空项目引导新建，刷新失败不展示上一批数据", async () => {
  vi.mocked(delivery.portfolio).mockResolvedValueOnce({
    ...fixture,
    items: [],
  });
  const w = desk();
  await w.get("button").trigger("click");
  await flushPromises();
  expect(w.text()).toContain("从首个品牌开始");
  await w
    .findAll("button")
    .find((b) => b.text() === "新建品牌")!
    .trigger("click");
  expect(w.emitted("create")).toHaveLength(1);
  await w.get("button").trigger("click");
  await flushPromises();
  vi.mocked(delivery.portfolio).mockRejectedValueOnce(new Error("项目已变更"));
  await w
    .findAll("button")
    .find((b) => b.text() === "刷新总览")!
    .trigger("click");
  await flushPromises();
  expect(w.get('[role="alert"]').text()).toContain("项目已变更");
  expect(w.find("article").exists()).toBe(false);
});

it("客户待办过滤只包含可访问的待审核轮次，基线通过差值展示", async () => {
  const row = {
    id: 1,
    label: "交付",
    role: "reader",
    available: true,
    state: "pending",
    created: 1,
    expires: 9999999999,
  };
  vi.mocked(delivery.rounds).mockResolvedValue([
    row,
    { ...row, id: 2, role: "approver", available: false },
    { ...row, id: 3, role: "approver", label: "展览简报" },
  ]);
  vi.mocked(delivery.clientDoc).mockResolvedValue({
    label: "资料",
    publisher: "出版方",
    role: "approver",
    decision: "pending",
    metrics: [
      {
        name: "品牌提及",
        value: 12.1,
        change: -13.2,
        count: 13,
        period: "2026-11",
      },
    ],
    items: [],
    logo: "",
    color: "",
    footer: "",
  });
  const w = mount(ClientSpace, { global });
  await w.get("button").trigger("click");
  await flushPromises();
  await w.get('[aria-label="筛选交付历史"]').setValue("action");
  expect(w.findAll(".round")).toHaveLength(1);
  await w.get(".round").trigger("click");
  await flushPromises();
  expect(delivery.clientDoc).toHaveBeenCalledWith(3);
  expect(w.get(".metrics").text()).toContain("基线约 25.3%");
  expect(w.text()).toContain("下载交付简报");
});
