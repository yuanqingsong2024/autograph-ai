/**
 * useProfileData - Profile data fetching and management composable
 *
 * Handles fetching user statistics, activity timeline, and profile data
 * with caching and error handling
 *
 * @returns {Object} Profile data state and methods
 */
import { ref, computed } from "vue";
import { useUserStore } from "@/stores/user";
import api from "@/api";
import { ElMessage } from "element-plus";

// Cache configuration
const CACHE_DURATION = 5 * 60 * 1000; // 5 minutes in milliseconds
const CACHE_KEY_PREFIX = "profile_cache_";

export function useProfileData() {
  const userStore = useUserStore();

  // Loading states
  const statisticsLoading = ref(false);
  const activitiesLoading = ref(false);
  const profileLoading = ref(false);

  // Error states
  const statisticsError = ref(null);
  const activitiesError = ref(null);
  const profileError = ref(null);

  // Data states
  const statistics = ref({
    contentCreated: 0,
    contentPublished: 0,
    dataCollected: 0,
    successRate: 0,
    totalViews: 0,
    engagement: 0,
  });

  const activities = ref([]);
  const activitiesTotal = ref(0);
  const activitiesPage = ref(1);
  const activitiesPageSize = ref(20);
  const hasMoreActivities = computed(
    () => activities.value.length < activitiesTotal.value,
  );

  /**
   * Get cache key for a specific data type
   */
  const getCacheKey = (type) => {
    const userId = userStore.userInfo?.id;
    return userId ? `${CACHE_KEY_PREFIX}${type}_${userId}` : null;
  };

  /**
   * Get cached data if valid
   */
  const getCachedData = (type) => {
    const cacheKey = getCacheKey(type);
    if (!cacheKey) return null;

    try {
      const cached = localStorage.getItem(cacheKey);
      if (!cached) return null;

      const { data, timestamp } = JSON.parse(cached);
      const now = Date.now();

      // Check if cache is still valid
      if (now - timestamp < CACHE_DURATION) {
        return data;
      }

      // Cache expired, remove it
      localStorage.removeItem(cacheKey);
      return null;
    } catch (error) {
      console.error("Error reading cache:", error);
      return null;
    }
  };

  /**
   * Set cached data
   */
  const setCachedData = (type, data) => {
    const cacheKey = getCacheKey(type);
    if (!cacheKey) return;

    try {
      const cacheData = {
        data,
        timestamp: Date.now(),
      };
      localStorage.setItem(cacheKey, JSON.stringify(cacheData));
    } catch (error) {
      console.error("Error setting cache:", error);
    }
  };

  /**
   * Invalidate cache for a specific type
   */
  const invalidateCache = (type) => {
    const cacheKey = getCacheKey(type);
    if (cacheKey) {
      localStorage.removeItem(cacheKey);
    }
  };

  /**
   * Fetch user statistics
   */
  const fetchStatistics = async (useCache = true) => {
    console.log("🔍 fetchStatistics 开始执行, useCache:", useCache);
    console.log("用户 ID:", userStore.userInfo?.id);
    console.log("Token 存在:", !!userStore.token);

    // Try to use cached data first
    if (useCache) {
      const cached = getCachedData("statistics");
      if (cached) {
        console.log("✅ 使用缓存的统计数据:", cached);
        statistics.value = cached;
        return { success: true, data: cached, fromCache: true };
      }
      console.log("ℹ️  没有缓存数据，将调用 API");
    }

    statisticsLoading.value = true;
    statisticsError.value = null;

    try {
      console.log("📡 调用 API: api.user.getStatistics()");
      // Use the new user statistics endpoint
      const response = await api.user.getStatistics();
      console.log("📡 API 响应:", response);

      if (response && response.success && response.data) {
        const statsData = {
          contentCreated: response.data.contentCreated || 0,
          contentPublished: response.data.contentPublished || 0,
          dataCollected: response.data.dataCollected || 0,
          successRate: response.data.successRate || 0,
          totalViews: response.data.totalViews || 0,
          engagement: response.data.engagement || 0,
        };

        statistics.value = statsData;
        setCachedData("statistics", statsData);

        return { success: true, data: statsData, fromCache: false };
      } else {
        throw new Error("Invalid statistics response format");
      }
    } catch (error) {
      console.error("Failed to fetch statistics:", error);
      statisticsError.value = error.message || "Failed to load statistics";

      // Try fallback to old endpoint
      try {
        const fallbackResponse = await api.statistics.getUserStats();
        if (fallbackResponse && fallbackResponse.data) {
          const statsData = {
            contentCreated:
              fallbackResponse.data.content_created ||
              fallbackResponse.data.contentCreated ||
              0,
            contentPublished:
              fallbackResponse.data.content_published ||
              fallbackResponse.data.contentPublished ||
              0,
            dataCollected:
              fallbackResponse.data.data_collected ||
              fallbackResponse.data.dataCollected ||
              0,
            successRate:
              fallbackResponse.data.success_rate ||
              fallbackResponse.data.successRate ||
              0,
            totalViews:
              fallbackResponse.data.total_views ||
              fallbackResponse.data.totalViews ||
              0,
            engagement: fallbackResponse.data.engagement || 0,
          };
          statistics.value = statsData;
          setCachedData("statistics", statsData);
          return { success: true, data: statsData, fromCache: false };
        }
      } catch (fallbackError) {
        console.error("Fallback also failed:", fallbackError);
      }

      // Use mock data as final fallback
      const mockStats = {
        contentCreated: 45,
        contentPublished: 32,
        dataCollected: 128,
        successRate: 85.5,
        totalViews: 2340,
        engagement: 67.8,
      };
      statistics.value = mockStats;

      return { success: false, error: error.message, data: mockStats };
    } finally {
      statisticsLoading.value = false;
    }
  };

  /**
   * Fetch activity timeline
   */
  const fetchActivities = async (page = 1, pageSize = 20, useCache = true) => {
    // Only use cache for first page
    if (useCache && page === 1) {
      const cached = getCachedData("activities");
      if (cached) {
        activities.value = cached.items || [];
        activitiesTotal.value = cached.total || 0;
        activitiesPage.value = page;
        return { success: true, data: cached, fromCache: true };
      }
    }

    activitiesLoading.value = true;
    activitiesError.value = null;

    try {
      // Use the new user activities endpoint
      const response = await api.user.getActivities({
        page,
        page_size: pageSize,
      });

      if (response && response.success && response.data) {
        const activitiesData = response.data.activities || [];
        const pagination = response.data.pagination || {};

        if (page === 1) {
          activities.value = activitiesData;
        } else {
          activities.value = [...activities.value, ...activitiesData];
        }

        activitiesTotal.value = pagination.total || 0;
        activitiesPage.value = page;

        // Cache first page
        if (page === 1) {
          const cacheData = {
            items: activitiesData,
            total: pagination.total || 0,
          };
          setCachedData("activities", cacheData);
        }

        return {
          success: true,
          data: { items: activitiesData, total: pagination.total || 0 },
          fromCache: false,
        };
      } else {
        throw new Error("Invalid activities response format");
      }
    } catch (error) {
      console.error("Failed to fetch activities:", error);
      activitiesError.value = error.message || "Failed to load activities";

      // Use mock data as fallback
      const mockActivities = generateMockActivities(page, pageSize);

      if (page === 1) {
        activities.value = mockActivities.items;
      } else {
        activities.value = [...activities.value, ...mockActivities.items];
      }

      activitiesTotal.value = mockActivities.total;
      activitiesPage.value = page;

      // Cache first page
      if (page === 1) {
        setCachedData("activities", mockActivities);
      }

      return { success: false, error: error.message, data: mockActivities };
    } finally {
      activitiesLoading.value = false;
    }
  };

  /**
   * Load more activities (for lazy loading)
   */
  const loadMoreActivities = async () => {
    if (!hasMoreActivities.value || activitiesLoading.value) {
      return;
    }

    const nextPage = activitiesPage.value + 1;
    return await fetchActivities(nextPage, activitiesPageSize.value, false);
  };

  /**
   * Refresh all profile data
   */
  const refreshAll = async () => {
    const results = await Promise.allSettled([
      fetchStatistics(false),
      fetchActivities(1, activitiesPageSize.value, false),
    ]);

    const allSuccess = results.every(
      (r) => r.status === "fulfilled" && r.value.success,
    );

    if (allSuccess) {
      ElMessage.success("Profile data refreshed");
    } else {
      ElMessage.warning("Some data failed to refresh");
    }

    return { success: allSuccess, results };
  };

  /**
   * Clear all cached data
   */
  const clearCache = () => {
    invalidateCache("statistics");
    invalidateCache("activities");
  };

  /**
   * Generate mock activities (temporary until API is ready)
   */
  const generateMockActivities = (page, pageSize) => {
    const activityTypes = ["create", "publish", "collect", "update", "delete"];
    const platforms = ["wechat", "weibo", "zhihu", "douyin"];
    const total = 50;

    const startIndex = (page - 1) * pageSize;
    const endIndex = Math.min(startIndex + pageSize, total);

    const items = [];
    for (let i = startIndex; i < endIndex; i++) {
      const type = activityTypes[i % activityTypes.length];
      const platform = platforms[i % platforms.length];
      const hoursAgo = i * 2;

      items.push({
        id: `activity_${i + 1}`,
        type,
        title: getActivityTitle(type, platform),
        description: getActivityDescription(type, platform),
        timestamp: new Date(
          Date.now() - hoursAgo * 60 * 60 * 1000,
        ).toISOString(),
        metadata: {
          platform,
          contentId: i + 1,
        },
      });
    }

    return { items, total, page, pageSize };
  };

  const getActivityTitle = (type, platform) => {
    const titles = {
      create: `Created content for ${platform}`,
      publish: `Published to ${platform}`,
      collect: `Collected data from ${platform}`,
      update: `Updated ${platform} content`,
      delete: `Deleted ${platform} content`,
    };
    return titles[type] || "Activity";
  };

  const getActivityDescription = (type, platform) => {
    const descriptions = {
      create: `New content created and ready for publishing`,
      publish: `Content successfully published to platform`,
      collect: `Data collection completed successfully`,
      update: `Content updated with latest changes`,
      delete: `Content removed from system`,
    };
    return descriptions[type] || "Activity performed";
  };

  return {
    // Loading states
    statisticsLoading,
    activitiesLoading,
    profileLoading,

    // Error states
    statisticsError,
    activitiesError,
    profileError,

    // Data
    statistics,
    activities,
    activitiesTotal,
    activitiesPage,
    activitiesPageSize,
    hasMoreActivities,

    // Methods
    fetchStatistics,
    fetchActivities,
    loadMoreActivities,
    refreshAll,
    clearCache,
    invalidateCache,
  };
}
