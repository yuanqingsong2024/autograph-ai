import { beforeEach, describe, expect, it, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import api from "@/api";
import { useHotTopicsStore } from "@/stores/hotTopics";
import { useHotTopics } from "@/views/CreationCenter/composables/useHotTopics";

vi.mock("@/api", () => ({
  default: {
    trending: { getTopics: vi.fn(), refresh: vi.fn(), analyze: vi.fn() },
  },
}));
const trending = (api as any).trending;
const topic = {
  id: "1",
  title: "topic",
  platform: "weibo",
  heatIndex: 1,
  trend: "stable" as const,
  url: "",
  rank: 1,
};

describe("hot topics resilience state", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    localStorage.clear();
    vi.clearAllMocks();
  });
  it("labels successful backend data as live", async () => {
    trending.getTopics.mockResolvedValue({
      status: "success",
      data: { topics: [topic], source: "mixed" },
    });
    const store = useHotTopicsStore();
    await store.fetchTopics();
    expect(store.status).toBe("live");
    expect(store.isStale).toBe(false);
  });
  it("labels stale cache and preserves warning metadata", async () => {
    localStorage.setItem(
      "hot-topics-cache",
      JSON.stringify({ data: [topic], timestamp: Date.now() - 3600001 }),
    );
    trending.getTopics.mockRejectedValue(new Error("offline"));
    const store = useHotTopicsStore();
    await store.fetchTopics(true);
    expect(store.status).toBe("degraded");
    expect(store.dataSource).toBe("cache");
    expect(store.isStale).toBe(true);
  });
  it("labels an empty upstream failure as degraded rather than mock", async () => {
    trending.getTopics.mockResolvedValue({
      status: "degraded",
      data: {
        topics: [],
        source: "cache",
        is_stale: true,
        warning: "sources unavailable",
      },
    });
    const store = useHotTopicsStore();
    await store.fetchTopics(true);
    expect(store.status).toBe("degraded");
    expect(store.warning).toBe("sources unavailable");
  });
  it("uses mock fallback with explicit mock label", async () => {
    trending.getTopics.mockRejectedValue(new Error("offline"));
    const store = useHotTopicsStore();
    await store.fetchTopics(true);
    expect(store.status).toBe("mock");
    expect(store.dataSource).toBe("mock");
  });
  it("analyzes a topic and stores SEO/GEO suggestions and sources", async () => {
    trending.getTopics.mockResolvedValue({
      status: "success",
      data: { topics: [topic], source: "mixed" },
    });
    trending.analyze.mockResolvedValue({
      analysis_status: "completed",
      results: [
        {
          topic_id: "1",
          title: "topic",
          url: "https://example.com",
          seo_keywords: ["加标题"],
          geo_suggestions: ["补充来源"],
          status: "completed",
        },
      ],
    });
    const store = useHotTopicsStore();
    await store.fetchTopics();
    await store.analyzeTopic(topic);
    expect(trending.analyze).toHaveBeenCalledWith({
      topics: [
        { id: "1", title: "topic", platform: "weibo", content: "", url: "" },
      ],
    });
    expect(store.analysisStatus).toBe("completed");
    expect(store.analysis?.source_items[0].url).toBe("https://example.com");
  });
  it("preserves topics when analysis is unavailable", async () => {
    trending.getTopics.mockResolvedValue({
      status: "success",
      data: { topics: [topic], source: "mixed" },
    });
    trending.analyze.mockRejectedValue(new Error("unavailable"));
    const store = useHotTopicsStore();
    await store.fetchTopics();
    await store.analyzeTopic(topic);
    expect(store.topics).toHaveLength(1);
    expect(store.analysisStatus).toBe("unavailable");
  });
  it("builds a draft seed from analysis with the original topic", () => {
    const { buildTopicDraftSeed } = useHotTopics() as any;
    const analysis = {
      seo_title: "SEO title",
      summary: "Summary",
      seo_keywords: ["keyword"],
      geo_suggestions: ["source"],
    };
    expect(buildTopicDraftSeed(topic, analysis)).toEqual({
      sourceTopic: topic,
      suggestedTitle: "SEO title",
      summary: "Summary",
      keywords: ["keyword"],
      geoSuggestions: ["source"],
    });
  });

  it("falls back to topic content when analysis is unavailable", () => {
    const { buildTopicDraftSeed } = useHotTopics() as any;
    const fallbackTopic = { ...topic, description: "Topic description" };
    expect(buildTopicDraftSeed(fallbackTopic)).toEqual({
      sourceTopic: fallbackTopic,
      suggestedTitle: "topic",
      summary: "Topic description",
      keywords: [],
      geoSuggestions: [],
    });
  });

  it("calls backend refresh before reloading topics", async () => {
    trending.refresh.mockResolvedValue({ status: "success" });
    trending.getTopics.mockResolvedValue({
      status: "success",
      data: { topics: [topic], source: "mixed" },
    });
    const store = useHotTopicsStore();
    await store.refreshTopics();
    expect(trending.refresh).toHaveBeenCalledWith("");
    expect(trending.getTopics).toHaveBeenCalled();
  });
});
