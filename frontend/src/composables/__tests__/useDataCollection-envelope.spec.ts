/**
 * L1 · useDataCollection.loadCollectionData 响应信封解包测试
 *
 * 目标缺陷：拦截器 createResponseInterceptor 只 `return response.data`
 * （不解业务信封），调用方拿到 `{status,data:{items,total}}` 完整信封。
 * 旧判据 `response && response.items` 在顶层找 items ⇒ 空列表也被判
 * 「结构异常」而误报 toast「数据格式异常，请联系管理员」，且 total 被强制 0。
 *
 * 三条用例对目标缺陷有鉴别力（修复前①②打红、修复后打绿；③始终打绿）。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock element-plus（不渲染真实 UI，仅捕获 toast 调用）
vi.mock("element-plus", () => ({
  ElMessage: {
    info: vi.fn(),
    warning: vi.fn(),
    success: vi.fn(),
    error: vi.fn(),
  },
  ElMessageBox: { confirm: vi.fn() },
}));

// 让 debounce 直接透传原函数，便于同步触发 _loadCollectionData
vi.mock("@vueuse/core", async (importOriginal) => {
  const actual =
    await importOriginal<Record<string, (...args: unknown[]) => unknown>>();
  return {
    ...actual,
    useDebounceFn: (fn: unknown) => fn,
    useThrottleFn: (fn: unknown) => fn,
  };
});

// Mock 缓存管理器：直接调用 fetchFn，不做真实缓存
vi.mock("@/utils/data-cache-manager", () => ({
  dataCollectionCache: {
    get: (_key: string, fetchFn: () => Promise<unknown>) => fetchFn(),
    invalidatePattern: vi.fn(),
  },
}));

// Mock 离线队列（不被 loadCollectionData 触发，仅满足模块导入）
vi.mock("@/utils/offline-handler", () => ({
  offlineHandler: { queueOperation: vi.fn(() => "op-1") },
  OperationType: { API_CALL: "api_call" },
}));

// Mock API 层
const getListMock = vi.fn();
vi.mock("@/api", () => ({
  default: { dataCollection: { getList: (...a: unknown[]) => getListMock(...a) } },
}));

import { ElMessage } from "element-plus";
import { useDataCollection } from "@/composables/useDataCollection";

const warningMock = ElMessage.warning as unknown as ReturnType<typeof vi.fn>;
const infoMock = ElMessage.info as unknown as ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.clearAllMocks();
  getListMock.mockReset();
});

describe("L1 · loadCollectionData 响应信封解包", () => {
  it("① 信封 {status,data:{items:[]}} ⇒ 不弹「数据格式异常」，显示空态", async () => {
    getListMock.mockResolvedValue({
      status: "success",
      data: { items: [], total: 0, page: 1, size: 10, pages: 1 },
    });

    const { loadCollectionData, collectionData, pagination } = useDataCollection();
    await loadCollectionData();

    expect(warningMock).not.toHaveBeenCalled();
    expect(
      warningMock.mock.calls.some((c) =>
        String(c[0]).includes("数据格式异常"),
      ),
    ).toBe(false);
    expect(collectionData.value).toEqual([]);
    expect(pagination.value.total).toBe(0);
    expect(infoMock).toHaveBeenCalled(); // 正常空态文案
  });

  it("② 信封 {status,data:{items:[...],total:N}} ⇒ 列表渲染、total 正确", async () => {
    const rows = [{ id: 1, title: "A" }, { id: 2, title: "B" }];
    getListMock.mockResolvedValue({
      status: "success",
      data: { items: rows, total: 25, page: 1, size: 10, pages: 3 },
    });

    const { loadCollectionData, collectionData, pagination } = useDataCollection();
    await loadCollectionData();

    expect(warningMock).not.toHaveBeenCalled();
    expect(collectionData.value).toEqual(rows);
    expect(pagination.value.total).toBe(25); // 旧 bug 下被强制为 0
  });

  it("③ 裸 {items,total}（去掉 data 包裹）⇒ 仍能解析，向后兼容", async () => {
    const rows = [{ id: 9, title: "bare" }];
    getListMock.mockResolvedValue({ items: rows, total: 7 });

    const { loadCollectionData, collectionData, pagination } = useDataCollection();
    await loadCollectionData();

    expect(warningMock).not.toHaveBeenCalled();
    expect(collectionData.value).toEqual(rows);
    expect(pagination.value.total).toBe(7);
  });

  it("④ 异常结构（items 缺失）⇒ 仍提示「数据格式异常」", async () => {
    getListMock.mockResolvedValue({ status: "success", data: { foo: "bar" } });

    const { loadCollectionData, collectionData, pagination } = useDataCollection();
    await loadCollectionData();

    expect(
      warningMock.mock.calls.some((c) =>
        String(c[0]).includes("数据格式异常"),
      ),
    ).toBe(true);
    expect(collectionData.value).toEqual([]);
    expect(pagination.value.total).toBe(0);
  });
});
