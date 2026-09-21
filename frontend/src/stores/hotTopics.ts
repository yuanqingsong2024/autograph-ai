import { defineStore } from "pinia";
import { ref, computed } from "vue";
import api from "@/api";
import { createLogger } from "@/utils/logger";

const log = createLogger("hotTopics");

// ==================== 类型定义 ====================

type DataSource = "google_trends" | "reddit" | "weibo" | "mixed" | "database" | "cache" | "mock" | null;
type TopicStatus = "live" | "cache" | "degraded" | "mock" | null;
type TrendDirection = "up" | "down" | "stable";
export type AnalysisStatus = "idle" | "loading" | "completed" | "partial" | "unavailable";
export interface TopicAnalysis {
    summary?: string;
    seo_title?: string;
    seo_keywords: string[];
    geo_suggestions: string[];
    source_items: Array<{ title: string; url: string }>;
}

interface Topic {
    id: string;
    title: string;
    platform: string;
    heatIndex: number;
    trend: TrendDirection;
    url: string;
    rank: number;
    description?: string;
    content?: string;
    [key: string]: unknown;
}

interface CacheData {
    data: Topic[];
    timestamp: number;
}

// 缓存配置
const CACHE_KEY = "hot-topics-cache";
const CACHE_DURATION = 30 * 60 * 1000; // 30分钟

// ==================== Store 定义 ====================

export const useHotTopicsStore = defineStore("hotTopics", () => {
    const topics = ref<Topic[]>([]);
    const loading = ref(false);
    const error = ref<string | null>(null);
    const lastFetchTime = ref<number | null>(null);
    const dataSource = ref<DataSource>(null);
    const status = ref<TopicStatus>(null);
    const isStale = ref(false);
    const warning = ref<string | null>(null);
    const failedPlatforms = ref<string[]>([]);
    const isPreloaded = ref(false);
    const isBackgroundRefreshing = ref(false);
    const analysisStatus = ref<AnalysisStatus>("idle");
    const analysis = ref<TopicAnalysis | null>(null);
    const analysisError = ref<string | null>(null);

    async function analyzeTopic(topic: Topic): Promise<void> {
        analysisStatus.value = "loading";
        analysisError.value = null;
        try {
            const response = await api.trending.analyze({
                topics: [{ id: topic.id, title: topic.title, platform: topic.platform, content: topic.content || topic.description || "", url: topic.url || "" }],
            });
            analysisStatus.value = response.analysis_status;
            const item = response.results[0];
            analysis.value = item ? {
                summary: item.summary,
                seo_title: item.seo_title,
                seo_keywords: item.seo_keywords,
                geo_suggestions: item.geo_suggestions,
                source_items: [{ title: item.title, url: item.url }],
            } : null;
            if (response.analysis_status === "unavailable") analysisError.value = response.message || "AI 分析暂不可用";
        } catch (err) {
            analysisStatus.value = "unavailable";
            analysisError.value = (err as Error).message || "AI 分析暂不可用";
        }
    }

    // Getters
    const hasTopics = computed(() => topics.value.length > 0);
    const isCacheValid = computed(() => {
        if (!lastFetchTime.value) return false;
        return Date.now() - lastFetchTime.value < CACHE_DURATION;
    });
    const cacheRemainingTime = computed(() => {
        if (!lastFetchTime.value) return 0;
        return Math.max(0, CACHE_DURATION - (Date.now() - lastFetchTime.value));
    });

    // 缓存操作
    function loadFromCache(): boolean {
        try {
            const cached = localStorage.getItem(CACHE_KEY);
            if (cached) {
                const { data, timestamp } = JSON.parse(cached) as CacheData;
                if (Date.now() - timestamp < CACHE_DURATION) {
                    topics.value = data;
                    lastFetchTime.value = timestamp;
                    dataSource.value = "cache";
                    status.value = "cache";
                    isStale.value = false;
                    return true;
                }
            }
        } catch (e) {
            log.warn("[HotTopicsStore] 从缓存加载失败:", e);
        }
        return false;
    }

    function saveToCache(data: Topic[]): void {
        try {
            const cacheData: CacheData = { data, timestamp: Date.now() };
            localStorage.setItem(CACHE_KEY, JSON.stringify(cacheData));
        } catch (e) {
            log.warn("[HotTopicsStore] 保存缓存失败:", e);
        }
    }

    function loadFromCacheIgnoreTTL(): boolean {
        try {
            const cached = localStorage.getItem(CACHE_KEY);
            if (cached) {
                const { data, timestamp } = JSON.parse(cached) as CacheData;
                if (data?.length > 0) {
                    topics.value = data;
                    lastFetchTime.value = timestamp;
                    dataSource.value = "cache";
                    status.value = "cache";
                    isStale.value = false;
                    return true;
                }
            }
        } catch (e) {
            log.warn("[HotTopicsStore] 加载过期缓存失败:", e);
        }
        return false;
    }

    // API 操作
    async function fetchTopics(
        forceRefresh = false,
        platform: string | null = null,
        limit = 20,
    ): Promise<void> {
        if (!forceRefresh && isCacheValid.value && hasTopics.value) return;
        if (!forceRefresh && loadFromCache()) return;

        const useBackgroundRefresh = hasTopics.value && !forceRefresh;
        if (useBackgroundRefresh) {
            isBackgroundRefreshing.value = true;
        } else {
            loading.value = true;
        }
        error.value = null;

        try {
            const rawResponse = await api.trending.getTopics({
                platform: platform || undefined,
                limit,
            });
            type ApiResp = { status: string; data: { topics: unknown[]; source?: string; warning?: string }; message?: string };
            const response = rawResponse as unknown as ApiResp;
            const meta = response?.data as ApiResp["data"] & { is_stale?: boolean; failed_platforms?: string[] };

            if ((response?.status === "success" || response?.status === "degraded") && meta?.topics) {
                topics.value = response.data.topics as typeof topics.value;
                lastFetchTime.value = Date.now();
                dataSource.value = (response.data.source || "database") as DataSource;
                status.value = response.status === "degraded" || meta.is_stale ? "degraded" : "live";
                isStale.value = Boolean(meta.is_stale);
                warning.value = response.data.warning || null;
                failedPlatforms.value = meta.failed_platforms || [];
                saveToCache(topics.value);

                if (response.data.warning) {
                    log.warn("[HotTopicsStore] 警告:", response.data.warning);
                }
            } else {
                throw new Error(response?.message || "获取热门话题失败");
            }
        } catch (err) {
            log.error("[HotTopicsStore] 获取失败:", err);
            error.value = (err as Error).message || "获取热门话题失败";

            if (loadFromCacheIgnoreTTL()) {
                error.value = null;
                status.value = "degraded";
                isStale.value = true;
                warning.value = "当前显示的是缓存数据，实时数据暂不可用";
                log.info("[HotTopicsStore] API 错误，使用缓存数据");
            } else if (!hasTopics.value) {
                topics.value = generateMockTopics();
                dataSource.value = "mock";
                status.value = "mock";
                isStale.value = false;
                warning.value = "无法获取实时数据，当前显示示例话题";
                lastFetchTime.value = Date.now();
            }
        } finally {
            loading.value = false;
            isBackgroundRefreshing.value = false;
        }
    }

    async function preload(): Promise<void> {
        if (isPreloaded.value) return;
        log.info("[HotTopicsStore] 开始预加载热门话题");
        try {
            if (loadFromCache()) {
                isPreloaded.value = true;
                return;
            }
            await fetchTopics(false, null, 20);
            isPreloaded.value = true;
        } catch (err) {
            log.warn("[HotTopicsStore] 预加载失败:", err);
            isPreloaded.value = true;
        }
    }

    async function refreshTopics(): Promise<void> {
        try {
            await api.trending.refresh("");
        } catch (err) {
            log.warn("[HotTopicsStore] 刷新任务触发失败，仍尝试读取最新结果:", err);
        }
        await fetchTopics(true);
    }

    function clearCache(): void {
        try {
            localStorage.removeItem(CACHE_KEY);
            topics.value = [];
            lastFetchTime.value = null;
            dataSource.value = null;
            isPreloaded.value = false;
        } catch (e) {
            log.warn("[HotTopicsStore] 清除缓存失败:", e);
        }
    }

    function filterByPlatform(platform: string): Topic[] {
        if (!platform || platform === "all") return topics.value;
        return topics.value.filter((topic) => topic.platform === platform);
    }

    function getTopTopics(count = 5): Topic[] {
        return topics.value.slice(0, count);
    }

    function generateMockTopics(): Topic[] {
        const platforms = ["weibo", "zhihu", "baidu", "36kr", "ithome"];
        const trends: TrendDirection[] = ["up", "down", "stable"];
        const mockTitles = [
            "年度热门话题盘点", "AI技术最新突破", "科技新品发布会",
            "热门影视剧推荐", "健康生活方式", "职场技能提升",
            "旅游攻略分享", "美食探店推荐", "时尚穿搭指南", "数码产品评测",
        ];

        return mockTitles
            .map((title, index) => ({
                id: `mock-topic-${index + 1}`,
                title,
                platform: platforms[index % platforms.length],
                heatIndex: Math.floor(Math.random() * 10000) + 1000,
                trend: trends[Math.floor(Math.random() * trends.length)],
                url: `https://example.com/topic/${index + 1}`,
                rank: index + 1,
                description: `这是关于"${title}"的详细描述内容。`,
                content: `这是关于"${title}"的详细描述内容。`,
            }))
            .sort((a, b) => b.heatIndex - a.heatIndex);
    }

    return {
        topics, loading, error, lastFetchTime, dataSource, status, isStale, warning, failedPlatforms,
        isPreloaded, isBackgroundRefreshing, analysisStatus, analysis, analysisError,
        hasTopics, isCacheValid, cacheRemainingTime,
        fetchTopics, preload, refreshTopics, analyzeTopic,
        loadFromCache, saveToCache, clearCache,
        filterByPlatform, getTopTopics,
    };
});

export default useHotTopicsStore;
