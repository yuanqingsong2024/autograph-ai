import { defineStore } from "pinia";
import { ref, computed } from "vue";
import api from "@/api";
import { createLogger } from "@/utils/logger";

const log = createLogger("hotTopics");

// ==================== 类型定义 ====================

type DataSource = "rsshub" | "database" | "cache" | "mock" | null;
type TrendDirection = "up" | "down" | "stable";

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
    const isPreloaded = ref(false);
    const isBackgroundRefreshing = ref(false);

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

            if (response?.status === "success" && response?.data?.topics) {
                topics.value = response.data.topics as typeof topics.value;
                lastFetchTime.value = Date.now();
                dataSource.value = (response.data.source || "rsshub") as DataSource;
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
                log.info("[HotTopicsStore] API 错误，使用缓存数据");
            } else if (!hasTopics.value) {
                topics.value = generateMockTopics();
                dataSource.value = "mock";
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
        topics, loading, error, lastFetchTime, dataSource,
        isPreloaded, isBackgroundRefreshing,
        hasTopics, isCacheValid, cacheRemainingTime,
        fetchTopics, preload, refreshTopics,
        loadFromCache, saveToCache, clearCache,
        filterByPlatform, getTopTopics,
    };
});

export default useHotTopicsStore;
