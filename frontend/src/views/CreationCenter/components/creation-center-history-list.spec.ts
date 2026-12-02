/**
 * W4 回归契约测试：创作中心「最近生成 / 最近发布」列表区
 *
 * 锁定三条不可回退的契约（对应卡面验收标准）：
 * 1. 空状态文案必须存在 —— 无数据且非加载中时，列表区不得留白。
 *    （原缺陷：组件根节点 `v-if="items.length>0||loading"` 直接隐藏整段，
 *      新账号打开后表单下方是大面积空白、无任何文案。）
 * 2. 计数与顶部统计同源、同值 —— 列表计数只能来自接口 total，
 *    不得出现硬编码（原代码写死 12 / 8）或请求失败后伪造的 mock 计数。
 * 3. 渲染稳定 —— 迟到的旧请求不得覆盖新状态（竞态），
 *    多次触发加载后文案/计数必须稳定。
 *
 * 断言全部基于渲染后的 DOM 与运行时行为，无快照、无源码文本扫描。
 */
import { mount, flushPromises } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { useHistoryList } from "@/views/CreationCenter/composables/useHistoryList";
import AIGenerationHistoryList from "@/views/CreationCenter/components/AIGenerationHistoryList.vue";
import PublishingHistoryList from "@/views/CreationCenter/components/PublishingHistoryList.vue";

// 列表组件内部用到 el-icon / el-tag / el-button / el-tooltip / SkeletonCard，
// 这里用最小 stub 替掉，避免依赖 element-plus 的完整渲染链路（与项目其他契约测试一致）
const globalStubs = {
  "el-icon": { template: "<i><slot /></i>" },
  "el-tag": { template: "<span><slot /></span>" },
  "el-button": { template: "<button><slot /></button>" },
  "el-tooltip": { template: "<span><slot /></span>" },
  SkeletonCard: { template: "<div data-testid='skeleton' />" },
};

const identityLabel = (v: unknown) => String(v ?? "");
const identityTagType = () => "info";

const mountGeneration = (props = {}) =>
  mount(AIGenerationHistoryList, {
    props: {
      items: [],
      total: 0,
      loading: false,
      contentTypeLabel: identityLabel,
      contentTypeTagType: identityTagType,
      ...props,
    },
    global: { stubs: globalStubs },
  });

const mountPublishing = (props = {}) =>
  mount(PublishingHistoryList, {
    props: {
      items: [],
      total: 0,
      loading: false,
      platformName: identityLabel,
      ...props,
    },
    global: { stubs: globalStubs },
  });

describe("W4 · 生成阶段列表区（AIGenerationHistoryList）", () => {
  it("无数据且非加载中时渲染空状态文案，而不是留白", () => {
    const wrapper = mountGeneration({ items: [], total: 0, loading: false });

    // 整段区块必须存在（原缺陷：根节点 v-if 使其整体消失）
    expect(wrapper.find(".generation-history-section").exists()).toBe(true);

    const empty = wrapper.find('[data-testid="history-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("暂无生成记录");
  });

  it("加载中不显示空状态文案，改为骨架占位（避免文案一闪而过）", () => {
    const wrapper = mountGeneration({ items: [], total: 0, loading: true });

    expect(wrapper.find('[data-testid="history-empty"]').exists()).toBe(false);
    expect(wrapper.findAll('[data-testid="skeleton"]').length).toBeGreaterThan(
      0,
    );
  });

  it("计数与列表条数同源：total 与 items 长度一致时渲染一致", () => {
    const items = [
      {
        id: 1,
        type: "article",
        preview: "记录一",
        wordCount: 100,
        time: "刚刚",
      },
      {
        id: 2,
        type: "video",
        preview: "记录二",
        wordCount: 200,
        time: "1小时前",
      },
    ];
    const wrapper = mountGeneration({
      items,
      total: items.length,
      loading: false,
    });

    expect(wrapper.findAll(".history-item-compact")).toHaveLength(items.length);
    // 未超过 maxDisplay 时不显示「共 N 条」，但列表条数即计数
    expect(wrapper.text()).not.toContain("共 12 条");
  });

  it("total 超过 maxDisplay 时「共 N 条」取自 total 而非硬编码", () => {
    const items = Array.from({ length: 5 }, (_, i) => ({
      id: i + 1,
      type: "article",
      preview: `记录${i + 1}`,
      wordCount: 10,
      time: "刚刚",
    }));
    const wrapper = mountGeneration({ items, total: 37, loading: false });

    expect(wrapper.text()).toContain("共 37 条");
    // 硬编码 12 是被修复的缺陷值，必须不再出现
    expect(wrapper.text()).not.toContain("共 12 条");
  });
});

describe("W4 · 发布阶段列表区（PublishingHistoryList）", () => {
  it("无数据且非加载中时渲染空状态文案，而不是留白", () => {
    const wrapper = mountPublishing({ items: [], total: 0, loading: false });

    expect(wrapper.find(".publishing-history-section").exists()).toBe(true);

    const empty = wrapper.find('[data-testid="history-empty"]');
    expect(empty.exists()).toBe(true);
    expect(empty.text()).toContain("暂无发布记录");
  });

  it("加载中不显示空状态文案，改为骨架占位", () => {
    const wrapper = mountPublishing({ items: [], total: 0, loading: true });

    expect(wrapper.find('[data-testid="history-empty"]').exists()).toBe(false);
    expect(wrapper.findAll('[data-testid="skeleton"]').length).toBeGreaterThan(
      0,
    );
  });

  it("计数取自 total，不出现硬编码 8 条", () => {
    const items = Array.from({ length: 5 }, (_, i) => ({
      id: i + 1,
      title: `发布${i + 1}`,
      platforms: [{ name: "wechat", success: true }],
      time: "刚刚",
    }));
    const wrapper = mountPublishing({ items, total: 21, loading: false });

    expect(wrapper.findAll(".history-item-compact")).toHaveLength(5);
    expect(wrapper.text()).toContain("共 21 条");
    expect(wrapper.text()).not.toContain("共 8 条");
  });
});

describe("W4 · 单一数据源（useHistoryList）", () => {
  it("total 取自接口 total，与 items 条数解耦（新账号 total=0 时列表为空）", async () => {
    const fetchList = vi.fn().mockResolvedValue({ items: [], total: 0 });
    const list = useHistoryList({ fetchList });

    await list.load();

    expect(fetchList).toHaveBeenCalledTimes(1);
    expect(list.items.value).toHaveLength(0);
    // 关键回归点：绝不允许出现硬编码的 12
    expect(list.total.value).toBe(0);
    expect(list.loading.value).toBe(false);
  });

  it("接口失败时不伪造数据，保持空列表并标记 loadError", async () => {
    const fetchList = vi.fn().mockRejectedValue(new Error("network down"));
    const list = useHistoryList({ fetchList });

    await list.load();

    // 原缺陷：catch 里塞 3 条 mock + historyCount=12
    expect(list.items.value).toHaveLength(0);
    expect(list.total.value).toBe(0);
    expect(list.loadError.value).toBe(true);
  });

  it("竞态防护：迟到的旧请求不得覆盖新请求的结果", async () => {
    let resolveFirst: (_v: unknown) => void = () => {};
    const first = new Promise((resolve) => {
      resolveFirst = resolve;
    });
    const fetchList = vi
      .fn()
      .mockImplementationOnce(() => first)
      .mockImplementationOnce(() => Promise.resolve({ items: [], total: 0 }));

    const list = useHistoryList({ fetchList });

    // 第一次加载挂起中，强制发起第二次
    const p1 = list.load();
    const p2 = list.load({ force: true });

    // 第二次先返回（空列表），随后第一次的旧响应才回来（12 条）
    await p2;
    expect(list.items.value).toHaveLength(0);
    expect(list.total.value).toBe(0);

    resolveFirst({
      items: Array.from({ length: 12 }, (_, i) => ({ id: i })),
      total: 12,
    });
    await p1;
    await flushPromises();

    // 旧响应被丢弃：仍是第二次的结果，不出现「共 12 条」一闪而过
    expect(list.items.value).toHaveLength(0);
    expect(list.total.value).toBe(0);
  });

  it("卸载后（dispose）迟到的响应不写入状态", async () => {
    let resolveFetch: (_v: unknown) => void = () => {};
    const fetchList = vi.fn().mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveFetch = resolve;
        }),
    );
    const list = useHistoryList({ fetchList });

    const pending = list.load();
    list.dispose();
    resolveFetch({ items: [{ id: 1 }], total: 1 });
    await pending;

    expect(list.items.value).toHaveLength(0);
    expect(list.total.value).toBe(0);
  });

  it("prependItem 使计数与列表条数同步递增", () => {
    const list = useHistoryList({ fetchList: vi.fn() });

    list.prependItem({ id: 1 });
    list.prependItem({ id: 2 });

    expect(list.items.value).toHaveLength(2);
    // 计数与列表条数一致：契约要求「计数与列表条数必须一致」
    expect(list.total.value).toBe(list.items.value.length);
  });
});
