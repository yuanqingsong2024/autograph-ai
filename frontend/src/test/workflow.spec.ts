import { beforeEach, describe, expect, it, vi } from "vitest";
import { createPinia, setActivePinia } from "pinia";
vi.mock("@/api", () => ({ default: {} }));
import { useWorkflowStore } from "@/stores/workflow";

describe("topic draft seed", () => {
  beforeEach(() => { setActivePinia(createPinia()); });

  it("sets and consumes a seed without changing collection ids", () => {
    const store = useWorkflowStore();
    store.selectedCollectionIds = ["existing"];
    const seed = { sourceTopic: { id: "t1", title: "热点", platform: "weibo", url: "https://example.com" }, suggestedTitle: "热点标题", summary: "摘要", keywords: ["关键词"], geoSuggestions: ["来源"] };
    store.setTopicDraftSeed(seed);
    expect(store.topicDraftSeed).toEqual(seed);
    expect(store.selectedCollectionIds).toEqual(["existing"]);
    expect(store.consumeTopicDraftSeed()).toEqual(seed);
    expect(store.topicDraftSeed).toBeNull();
  });
});
