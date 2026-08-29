/**
 * useHotTopics - 热门话题逻辑 composable
 *
 * 重构为 Store 包装器，从 hotTopicsStore 读取状态
 * 保持原有 API 接口不变，确保向后兼容
 *
 * Requirements: 3.1, 3.2, 3.3
 * Property 5: Singleton state sharing - 所有组件共享同一 store 状态
 */

import { computed } from "vue";
import { useHotTopicsStore } from "@/stores/hotTopics";

/**
 * 热门话题管理
 *
 * 这是一个 Store 包装器，提供与原有 API 兼容的接口
 * 所有状态和方法都代理到 hotTopicsStore
 *
 * @returns {Object} 热门话题状态和方法
 */
export function useHotTopics() {
  const store = useHotTopicsStore();

  // 计算属性 - 从 store 暴露响应式状态
  const topics = computed(() => store.topics);
  const loading = computed(() => store.loading);
  const error = computed(() => store.error);
  const hasTopics = computed(() => store.hasTopics);
  const isCacheValid = computed(() => store.isCacheValid);
  const dataSource = computed(() => store.dataSource);
  const isBackgroundRefreshing = computed(() => store.isBackgroundRefreshing);
  const lastFetchTime = computed(() => store.lastFetchTime);
  const analysisStatus = computed(() => store.analysisStatus);
  const analysis = computed(() => store.analysis);
  const analyzeTopic = (topic) => store.analyzeTopic(topic);
  const buildTopicDraftSeed = (topic, topicAnalysis = null) => ({
    sourceTopic: topic,
    suggestedTitle: topicAnalysis?.seo_title || topic.title,
    summary: topicAnalysis?.summary || topic.description || topic.content || "",
    keywords: topicAnalysis?.seo_keywords || [],
    geoSuggestions: topicAnalysis?.geo_suggestions || [],
  });

  /**
   * 获取热门话题
   * @param {boolean} forceRefresh - 是否强制刷新
   * @param {string} platform - 平台过滤
   * @param {number} limit - 数量限制
   */
  const fetchTopics = async (
    forceRefresh = false,
    platform = null,
    limit = 20,
  ) => {
    await store.fetchTopics(forceRefresh, platform, limit);
  };

  /**
   * 刷新热门话题
   */
  const refreshTopics = async () => {
    await store.refreshTopics();
  };

  /**
   * 按平台过滤话题
   * @param {string} platform - 平台标识
   */
  const filterByPlatform = (platform) => {
    return store.filterByPlatform(platform);
  };

  /**
   * 获取热门话题（前N个）
   * @param {number} count - 数量
   */
  const getTopTopics = (count = 5) => {
    return store.getTopTopics(count);
  };

  /**
   * 从缓存加载数据
   */
  const loadFromCache = () => {
    return store.loadFromCache();
  };

  /**
   * 清除缓存
   */
  const clearCache = () => {
    store.clearCache();
  };

  return {
    // 状态（响应式）
    topics,
    loading,
    error,
    hasTopics,
    isCacheValid,
    dataSource,
    isBackgroundRefreshing,
    lastFetchTime,
    analysisStatus,
    analysis,

    // 方法
    fetchTopics,
    refreshTopics,
    analyzeTopic,
    buildTopicDraftSeed,
    filterByPlatform,
    getTopTopics,
    loadFromCache,
    clearCache,
  };
}

export default useHotTopics;
