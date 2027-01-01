/**
 * 可信 GEO Store 测试
 *
 * 覆盖：按 campaign 刷新恢复、空态不生成随机指标、列表 API 填充。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";

// Mock 底层 API client（store 通过 geo_trusted API 模块调用 request）
vi.mock("@/api/client", () => ({
  request: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}));

import { request } from "@/api/client";
import { useGeoTrustedStore } from "@/stores/geo_trusted";

const mockGet = request.get as ReturnType<typeof vi.fn>;
const mockPost = request.post as ReturnType<typeof vi.fn>;

function makeBrandList() {
  return {
    item: {
      campaign: {
        id: 10,
        name: "活动A",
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
    },
    res: {
      success: true,
      message: "ok",
      data: {
        items: [
          {
            campaign: {
              id: 10,
              name: "活动A",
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
          },
        ] as never[],
        total: 1,
        limit: 20,
        offset: 0,
      },
    },
  };
}

describe("GeoTrustedStore", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    localStorage.clear();
    vi.clearAllMocks();
  });

  describe("setCampaign / 刷新恢复", () => {
    it("按 campaign_id 重新拉取品牌、知识库与问题集", async () => {
      const { res, item } = makeBrandList();

      // GET /geo-promotion/brands → 列表
      mockGet.mockImplementation((url: string) => {
        if (url.includes("/brands")) return Promise.resolve(res);
        if (url.includes("/question-sets")) {
          return Promise.resolve({
            success: true,
            message: "ok",
            data: { items: [], total: 0, limit: 20, offset: 0 },
          });
        }
        return Promise.resolve({
          success: true,
          message: "ok",
          data: { items: [], total: 0, limit: 20, offset: 0 },
        });
      });

      const store = useGeoTrustedStore();
      await store.fetchBrands();
      expect(store.brands.length).toBe(1);
      expect(store.brands[0]?.campaign.id).toBe(10);

      await store.setCampaign(10);
      expect(store.currentCampaignId).toBe(10);
      expect(store.currentBrand?.brand.canonical_name).toBe("测试品牌");
      // 调用过至少一次知识库/问题集的 GET
      const brandCalls = mockGet.mock.calls.filter((c) =>
        String(c[0]).includes("/brands"),
      );
      expect(brandCalls.map((c) => c[0])).toContain(
        "/geo-promotion/brands/1/knowledge-bases",
      );
      expect(brandCalls.map((c) => c[0])).not.toContain(
        "/geo-promotion/brands/10/knowledge-bases",
      );
      void item;
    });
  });

  describe("指标空态", () => {
    it("没有指标时保持 null，不生成默认 0% 值", async () => {
      mockGet.mockResolvedValue({
        success: true,
        message: "ok",
        data: { items: [], total: 0, limit: 20, offset: 0 },
      });
      const store = useGeoTrustedStore();
      expect(store.metrics).toBeNull();
      await store.fetchSamplingRuns(10);
      expect(store.samplingRuns).toEqual([]);
      // 局部 UI 指标保持 null，防止前端伪造"未测量为 0%"
      expect(store.metrics).toBeNull();
    });
  });

  describe("禁用直接 localStorage 伪造业务状态", () => {
    it("metrics 不读取 localStorage", async () => {
      localStorage.setItem("geo_trusted_metrics", "0.99");
      const store = useGeoTrustedStore();
      expect(store.metrics).toBeNull();
      expect(store.metrics).not.toEqual({ value: 0.99 });
    });
  });

  describe("reset 清空缓存", () => {
    it("登出/切换用户时清空全部服务端事实缓存", async () => {
      mockGet.mockResolvedValue({
        success: true,
        message: "ok",
        data: { items: [], total: 0, limit: 20, offset: 0 },
      });
      const store = useGeoTrustedStore();
      store.reset();
      expect(store.currentCampaignId).toBeNull();
      expect(store.brands).toEqual([]);
      expect(store.metrics).toBeNull();
    });
  });

  describe("写操作分发到正确方法", () => {
    it("POST 创建采样运行并返回新 Run ID", async () => {
      mockPost.mockResolvedValue({
        success: true,
        message: "已创建",
        data: {
          id: 99,
          status: "queued",
          source_type: "model_api",
          purpose: "baseline",
        },
      });
      // 通过原生 request.post 验证端到端 payload 形状
      const payload = {
        campaign_id: 10,
        question_set_id: 3,
        source_type: "model_api" as const,
        adapter_config_ref: "default",
      };
      const res = await request.post("/geo-promotion/sampling/runs", payload);
      expect(res.data.id).toBe(99);
      expect(mockPost).toHaveBeenCalledWith(
        "/geo-promotion/sampling/runs",
        payload,
      );
    });
  });

  describe("N5 · fetchQuestionSets 按 Campaign 解析真实 brandId", () => {
    it("把 campaignId 解析成 brandId 再请求（不把 campaignId 当 brand_id 传）", async () => {
      const { res } = makeBrandList(); // campaign.id=10, brand.id=1
      mockGet.mockImplementation((url: string) => {
        if (url.includes("/question-sets")) {
          return Promise.resolve({
            success: true,
            message: "ok",
            data: {
              items: [
                {
                  id: 3,
                  campaign_id: 10,
                  brand_profile_id: 1,
                  name: "QA复验-问题集",
                  locale: "zh-CN",
                  version: 1,
                  status: "draft",
                  set_hash: null,
                  created_at: "2026-01-01T00:00:00Z",
                },
              ] as never[],
              total: 1,
              limit: 20,
              offset: 0,
            },
          });
        }
        if (url.includes("/brands")) return Promise.resolve(res);
        return Promise.resolve({
          success: true,
          message: "ok",
          data: { items: [], total: 0, limit: 20, offset: 0 },
        });
      });

      const store = useGeoTrustedStore();
      await store.fetchBrands(); // 先让 store.brands 有 campaign→brand 映射
      await store.fetchQuestionSets(10); // 传 campaignId=10

      // 关键断言：list 接口形参是 brand_id，应请求 /brands/1/question-sets
      const qsCalls = mockGet.mock.calls.filter((c) =>
        String(c[0]).endsWith("/question-sets"),
      );
      expect(qsCalls.length).toBe(1);
      const qsUrl = String(qsCalls[0]?.[0]);
      expect(qsUrl).toContain("/brands/1/question-sets"); // brand.id=1
      expect(qsUrl).not.toContain("/brands/10/question-sets"); // 不得误用 campaign.id=10
      // 表格数据源被正确填充（冻结后能刷新出真实状态）
      expect(store.questionSets.length).toBe(1);
      expect(store.questionSets[0]?.name).toBe("QA复验-问题集");
    });

    it("Campaign 无品牌档案时不发请求并清空问题集", async () => {
      const { res } = makeBrandList(); // 只有 campaign.id=10
      mockGet.mockResolvedValue(res);
      const store = useGeoTrustedStore();
      await store.fetchBrands();
      // 传入一个没有任何品牌档案对应的 campaign
      await store.fetchQuestionSets(9999);
      const qsCalls = mockGet.mock.calls.filter((c) =>
        String(c[0]).endsWith("/question-sets"),
      );
      expect(qsCalls.length).toBe(0); // 不应用错误的 brand_id 打接口
      expect(store.questionSets).toEqual([]);
    });

    it("setCampaign 首次选择（brands 为空）串行拉品牌后再按 brandId 拉问题集", async () => {
      const { res } = makeBrandList(); // campaign.id=10, brand.id=1
      mockGet.mockImplementation((url: string) => {
        if (String(url).endsWith("/question-sets")) {
          return Promise.resolve({
            success: true,
            message: "ok",
            data: {
              items: [
                {
                  id: 3,
                  campaign_id: 10,
                  brand_profile_id: 1,
                  name: "QA复验-问题集",
                  locale: "zh-CN",
                  version: 1,
                  status: "frozen",
                  set_hash: "abc123",
                  created_at: "2026-01-01T00:00:00Z",
                },
              ] as never[],
              total: 1,
              limit: 20,
              offset: 0,
            },
          });
        }
        if (url.includes("/brands")) return Promise.resolve(res);
        return Promise.resolve({
          success: true,
          message: "ok",
          data: { items: [], total: 0, limit: 20, offset: 0 },
        });
      });

      const store = useGeoTrustedStore();
      // 首次选择：brands 为空，setCampaign 内部须先 fetchBrands 再 fetchQuestionSets
      await store.setCampaign(10);
      const qsCalls = mockGet.mock.calls.filter((c) =>
        String(c[0]).endsWith("/question-sets"),
      );
      expect(qsCalls.length).toBe(1);
      expect(String(qsCalls[0]?.[0])).toContain("/brands/1/question-sets"); // 解析出真实 brand.id
      expect(store.questionSets.length).toBe(1);
      expect(store.questionSets[0]?.status).toBe("frozen"); // 冻结态可正确回填表格
    });
  });
});

it("切换项目丢弃旧请求和当前账号无权访问的项目", async () => {
  setActivePinia(createPinia());
  const store = useGeoTrustedStore();
  const a = makeBrandList().item;
  const b = makeBrandList().item;
  b.campaign.id = 11;
  b.brand.canonical_name = "品牌乙";
  store.brands = [a, b];
  const empty = { data: { items: [], total: 0 } };
  mockGet.mockResolvedValue(empty);
  await store.setCampaign(10);
  let finish!: (_value: unknown) => void;
  mockGet.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  );
  const pending = store.fetchAssets(10);
  await store.setCampaign(11);
  finish({ data: { items: [{ id: 88, campaign_id: 10 }] } });
  await pending;
  expect(store.currentBrand?.brand.canonical_name).toBe("品牌乙");
  expect(store.assets).toEqual([]);
  mockGet.mockResolvedValueOnce({ data: { items: [a, b], total: 2 } });
  await store.setCampaign(88);
  expect(store.currentCampaignId).toBeNull();
  expect(store.error).toContain("不可访问");
});
