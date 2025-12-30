/**
 * useDataCollection - 数据采集逻辑组合式函数
 *
 * 管理数据采集的完整生命周期，包括表单管理、采集执行、进度追踪、
 * 数据管理和离线处理。支持多平台并发采集和智能缓存。
 *
 * @module composables/useDataCollection
 * @returns {Object} 数据采集相关的状态和方法
 * 
 * @typedef {Object} CollectionForm
 * @property {Array<string>} platforms - 选中的平台列表
 * @property {number} count - 采集数量
 * @property {string} keywords - 关键词
 * @property {string} customUrl - 自定义URL
 * @property {string} mode - 采集模式 ('trending' | 'search')
 * @property {Array<string>} formats - 采集格式
 * @property {string} strategy - 采集策略 ('auto' | 'manual')
 * @property {boolean} useAIOptimization - 是否使用AI优化
 * @property {Array<Date>|null} dateRange - 日期范围
 * @property {Array<string>} contentTypes - 内容类型
 * @property {string} sortBy - 排序方式
 * @property {number} qualityThreshold - 质量阈值
 * 
 * @typedef {Object} CollectionProgress
 * @property {number} percentage - 进度百分比 (0-100)
 * @property {string} status - 状态 ('active' | 'success' | 'exception')
 * @property {number} current - 当前采集数量
 * @property {number} total - 总采集数量
 * @property {string} platform - 当前采集的平台
 * 
 * @typedef {Object} CollectionMetadata
 * @property {number|null} startTime - 开始时间戳
 * @property {number|null} endTime - 结束时间戳
 * @property {number} duration - 采集耗时（毫秒）
 * @property {string} errorMessage - 错误信息
 * @property {string} successMessage - 成功消息
 * @property {Date|null} completedAt - 完成时间
 * 
 * @typedef {Object} PlatformProgress
 * @property {string} name - 平台名称
 * @property {string} label - 平台标签
 * @property {string} icon - 平台图标
 * @property {string} color - 平台颜色
 * @property {string} status - 状态 ('pending' | 'active' | 'success' | 'exception')
 * @property {number} percentage - 进度百分比
 * @property {number} collected - 已采集数量
 * 
 * @typedef {Object} SearchResultMetadata
 * @property {Array<string>} searchKeywords - 搜索使用的关键词
 * @property {boolean} isKeywordSearch - 是否为关键词搜索
 * @property {string} noResultsMessage - 无结果时的友好提示
 * @property {number} resultCount - 结果数量
 * @property {boolean} hasResults - 是否有结果
 * 
 * @returns {Ref<CollectionForm>} collectionForm - 采集表单数据
 * @returns {Ref<boolean>} collecting - 是否正在采集
 * @returns {Ref<boolean>} loading - 是否正在加载数据列表
 * @returns {Ref<boolean>} collectingUrl - 是否正在从URL采集
 * @returns {Ref<Error|null>} error - 最后一次错误信息
 * @returns {Ref<CollectionProgress>} collectionProgress - 采集进度
 * @returns {Ref<CollectionMetadata>} collectionMetadata - 采集元数据
 * @returns {Ref<Array<PlatformProgress>>} platformProgress - 多平台进度追踪
 * @returns {Ref<Object>} filters - 筛选条件
 * @returns {Ref<Object>} pagination - 分页信息
 * @returns {Ref<Array>} collectionData - 采集数据列表
 * @returns {Ref<Array>} selectedData - 选中的数据ID列表
 * 
 * @returns {Function} startCollection - 开始采集
 *   @async
 *   @returns {Promise<void>}
 *   @throws {Error} 采集失败时抛出错误
 *   @description 根据表单配置开始采集，支持离线队列
 * 
 * @returns {Function} stopCollection - 停止采集
 *   @returns {void}
 *   @description 立即停止正在进行的采集
 * 
 * @returns {Function} loadCollectionData - 加载采集数据列表
 *   @async
 *   @returns {Promise<void>}
 *   @throws {Error} 加载失败时抛出错误
 *   @description 根据筛选条件和分页加载数据，支持缓存
 * 
 * @returns {Function} deleteData - 删除单条数据
 *   @async
 *   @param {Object} row - 要删除的数据行
 *   @returns {Promise<void>}
 *   @throws {Error} 删除失败时抛出错误
 * 
 * @returns {Function} batchDelete - 批量删除数据
 *   @async
 *   @param {Array<number>} ids - 要删除的数据ID列表
 *   @returns {Promise<void>}
 *   @throws {Error} 删除失败时抛出错误
 * 
 * @returns {Function} collectFromUrl - 从自定义URL采集
 *   @async
 *   @param {Array<string>} urls - URL列表
 *   @returns {Promise<void>}
 *   @throws {Error} 采集失败时抛出错误
 *   @description 使用Jina Reader从自定义URL提取内容
 * 
 * @example
 * // 基本使用
 * import { useDataCollection } from '@/composables/useDataCollection'
 * 
 * export default {
 *   setup() {
 *     const {
 *       collectionForm,
 *       collecting,
 *       collectionProgress,
 *       collectionData,
 *       startCollection,
 *       loadCollectionData,
 *       deleteData,
 *       batchDelete
 *     } = useDataCollection()
 *     
 *     onMounted(() => {
 *       loadCollectionData()
 *     })
 *     
 *     const handleStartCollection = async () => {
 *       try {
 *         await startCollection()
 *       } catch (error) {
 *         console.error('采集失败:', error)
 *       }
 *     }
 *     
 *     return {
 *       collectionForm,
 *       collecting,
 *       collectionProgress,
 *       collectionData,
 *       handleStartCollection,
 *       loadCollectionData,
 *       deleteData,
 *       batchDelete
 *     }
 *   }
 * }
 */

import { ref, watch } from "vue";
import { useDebounceFn, useThrottleFn } from "@vueuse/core";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import {
  showSuccess,
  showWarning,
  handleApiError,
} from "@/utils/error-handler";
import notificationService from "@/services/NotificationService";
import { dataCollectionCache } from "@/utils/data-cache-manager";
import { offlineHandler, OperationType } from "@/utils/offline-handler";

/**
 * useDataCollection - 数据采集逻辑组合式函数
 * 
 * 与创作中心集成：
 * - 支持通过 syncWithWorkflowStore 选项与 workflow store 同步状态
 * - 提供 getRecentItems 方法获取最近采集项目（最多5条）
 * - 提供 sendToGeneration 方法将选中数据传递到AI生成标签页
 * 
 * @param {Object} options - 配置选项
 * @param {boolean} options.syncWithWorkflowStore - 是否与 workflow store 同步状态
 * @returns {Object} 数据采集相关的状态和方法
 */
export function useDataCollection(options = {}) {
  const { syncWithWorkflowStore = false } = options;
  // 采集状态
  const collecting = ref(false);
  const loading = ref(false);
  const collectingUrl = ref(false);
  const error = ref(null);

  // 选中的数据
  const selectedData = ref([]);

  // 采集表单 - 使用ref优化性能
  const collectionForm = ref({
    platforms: ["weibo"],
    count: 10,
    keywords: "",
    customUrl: "",
    mode: "trending",
    formats: ["title", "content", "author"],
    strategy: "auto",
    useAIOptimization: false,
    // 高级选项
    dateRange: null,
    contentTypes: ["article"],
    sortBy: "hot",
    qualityThreshold: 0,
  });

  // 采集进度 - 使用ref优化性能
  const collectionProgress = ref({
    percentage: 0,
    status: "active",
    current: 0,
    total: 0,
    platform: "",
  });

  // 采集元数据
  const collectionMetadata = ref({
    startTime: null,
    endTime: null,
    duration: 0,
    errorMessage: "",
    successMessage: "",
    completedAt: null,
  });

  // 多平台进度追踪
  const platformProgress = ref([]);

  // 采集方式相关状态 - 需求 6.1, 6.2, 6.3, 6.4
  const methodUsed = ref({
    primary: null,        // 主要采集方式
    fallbackUsed: false,  // 是否使用了备用方式
    perPlatform: {},      // 各平台使用的采集方式
  });

  // 实际成本 - 需求 6.4
  const actualCost = ref(null);

  // 失败原因 - 需求 6.3
  const failureReason = ref("");

  // 可用的备用方式 - 需求 6.3
  const fallbackMethod = ref(null);

  // 各采集方式进度 - 需求 6.2
  const methodProgressData = ref([]);

  // 搜索结果元数据 - 需求 1.4, 3.1, 1.2
  const searchResultMetadata = ref({
    searchKeywords: [],       // 搜索使用的关键词
    isKeywordSearch: false,   // 是否为关键词搜索
    noResultsMessage: "",     // 无结果时的友好提示
    resultCount: 0,           // 结果数量
    hasResults: true,         // 是否有结果
    // 需求 1.2: 关键词搜索降级警告
    keywordSearchSupported: true,  // 是否支持关键词搜索
    fallbackWarning: "",      // 降级警告信息
    platformName: "",         // 需求 1.2: 平台名称（用于降级警告显示）
  });

  // ==================== 临时结果保留相关状态 - 需求 5.1, 5.3, 5.4, 5.5 ====================
  
  // 当前采集会话ID
  const currentSessionId = ref(null);
  
  // 临时采集结果
  const tempResults = ref([]);
  
  // 是否有未保留的临时结果
  const hasUnsavedResults = ref(false);
  
  // 保留操作加载状态
  const retaining = ref(false);
  
  // 选中的临时结果ID列表
  const selectedTempIds = ref([]);

  // 筛选器 - 使用ref优化性能
  const filters = ref({
    platform: "",
    status: "",
    dateRange: null,
  });

  // 分页 - 使用ref优化性能
  const pagination = ref({
    currentPage: 1,
    pageSize: 20,
    total: 0,
  });

  // 采集数据
  const collectionData = ref([]);

  /**
   * 开始采集
   * @returns {Promise<void>}
   */
  const startCollection = async () => {
    try {
      // 检查网络连接
      if (!navigator.onLine) {
        // 离线状态：将采集操作加入队列
        const operationId = offlineHandler.queueOperation({
          type: OperationType.COLLECTION_START,
          name: `数据采集 - ${(collectionForm.value.platforms || ["weibo"]).join(", ")}`,
          fn: async () => {
            // 执行实际的采集操作
            return await _performCollection();
          },
          args: [],
          maxRetries: 3
        });

        if (operationId) {
          ElMessage.warning("网络离线，采集操作已加入队列，网络恢复后将自动执行");
          collecting.value = false;
          return;
        }
      }

      // 在线状态：直接执行采集
      await _performCollection();
    } catch (err) {
      collecting.value = false;
      collectionProgress.value.status = "exception";
      error.value = err;
      
      // 记录结束时间
      if (collectionMetadata.value.startTime) {
        collectionMetadata.value.endTime = Date.now();
        collectionMetadata.value.duration = 
          collectionMetadata.value.endTime - collectionMetadata.value.startTime;
      }
      
      throw err;
    }
  };

  /**
   * 执行采集操作（内部方法）
   * @returns {Promise<void>}
   */
  const _performCollection = async () => {
    // 重置状态
    error.value = null;
    collecting.value = true;
    collectionProgress.value.percentage = 0;
    collectionProgress.value.status = "active";
    collectionProgress.value.current = 0;
    collectionProgress.value.total = collectionForm.value.count;
    
    // 记录开始时间
    collectionMetadata.value.startTime = Date.now();
    collectionMetadata.value.endTime = null;
    collectionMetadata.value.duration = 0;
    collectionMetadata.value.errorMessage = "";
    collectionMetadata.value.successMessage = "";
    collectionMetadata.value.completedAt = null;

    // 重置采集方式相关状态 - 需求 6.1, 6.2, 6.3, 6.4
    methodUsed.value = {
      primary: collectionForm.value.sourceType || 'auto',
      fallbackUsed: false,
      perPlatform: {},
    };
    actualCost.value = null;
    failureReason.value = "";
    fallbackMethod.value = null;
    methodProgressData.value = [];

    // 重置搜索结果元数据 - 需求 1.4, 3.1
    searchResultMetadata.value = {
      searchKeywords: [],
      isKeywordSearch: false,
      noResultsMessage: "",
      resultCount: 0,
      hasResults: true,
    };

    const platforms = collectionForm.value.platforms || ["weibo"];
    let totalCollected = 0;

    try {
      // 初始化多平台进度
      platformProgress.value = platforms.map(platform => ({
        name: platform,
        label: getPlatformLabel(platform),
        icon: getPlatformIcon(platform),
        color: getPlatformColor(platform),
        status: 'pending',
        percentage: 0,
        collected: 0,
      }));

      showSuccess("数据采集已启动", [
        `正在从 ${platforms.length} 个平台采集数据`,
      ]);

      try {
        // 将策略映射到采集方式 - 需求 1.4, 9.1
      const strategyToSourceType = {
        auto: 'auto',
        api_only: 'api',
        ai_only: 'ai',
        hybrid: 'auto', // 混合模式使用自动选择
        crawler_only: 'crawler',
      };
      const sourceType = collectionForm.value.sourceType || 
        strategyToSourceType[collectionForm.value.strategy] || 'auto';

      // 确保 keywords 是数组格式
      let keywordsArray = [];
      if (collectionForm.value.keywords) {
        if (Array.isArray(collectionForm.value.keywords)) {
          keywordsArray = collectionForm.value.keywords.filter(k => k && k.trim());
        } else if (typeof collectionForm.value.keywords === 'string') {
          keywordsArray = collectionForm.value.keywords.split(/[,，\s]+/).filter(k => k && k.trim());
        }
      }
      
      const collectParams = {
          platforms: platforms,
          keywords: keywordsArray,
          max_count: collectionForm.value.count,
          date_range: collectionForm.value.dateRange || null,
          strategy: collectionForm.value.strategy || "auto",
          use_ai_optimization: collectionForm.value.useAIOptimization || false,
          source_type: sourceType,
        };

        // 如果是多平台采集，逐个平台采集并更新进度
        if (platforms.length > 1) {
          // 用于累积多平台的临时结果 - 需求 5.1
          let allTempItems = [];
          let lastSessionId = null;

          for (let i = 0; i < platforms.length; i++) {
            const platform = platforms[i];
            
            // 更新当前平台状态
            platformProgress.value[i].status = 'active';
            collectionProgress.value.platform = platform;
            
            try {
              const singlePlatformParams = {
                ...collectParams,
                platforms: [platform],
              };
              
              const response = await api.dataCollection.collect(singlePlatformParams);
              
              // [DEBUG] 完整响应数据结构 - 需求 3.1 诊断
              console.log('[DEBUG] 多平台采集 - 完整响应:', {
                response_type: typeof response,
                response_keys: response ? Object.keys(response) : [],
                response_status: response?.status,
                response_data_type: typeof response?.data,
                response_data_keys: response?.data ? Object.keys(response.data) : [],
                response_data_items_length: response?.data?.items?.length,
                response_data_is_temp: response?.data?.is_temp,
                response_data_session_id: response?.data?.session_id
              });
              
              const collected = response.data?.collected_count || 0;
              
              // 更新平台进度
              platformProgress.value[i].status = 'success';
              platformProgress.value[i].percentage = 100;
              platformProgress.value[i].collected = collected;
              
              totalCollected += collected;
              
              // 更新总进度
              collectionProgress.value.percentage = ((i + 1) / platforms.length) * 100;
              collectionProgress.value.current = totalCollected;

              // 提取采集方式信息 - 需求 6.1, 6.4
              if (response.data?.method_used) {
                const methodInfo = response.data.method_used;
                if (methodInfo.per_platform && methodInfo.per_platform[platform]) {
                  methodUsed.value.perPlatform[platform] = methodInfo.per_platform[platform];
                }
                if (methodInfo.fallback_used) {
                  methodUsed.value.fallbackUsed = true;
                }
              }

              // 累计成本 - 需求 6.4
              if (response.data?.cost !== undefined) {
                actualCost.value = (actualCost.value || 0) + response.data.cost;
              }

              // 解析搜索结果元数据 - 需求 1.4, 3.1
              _parseSearchResultMetadata(response.data, keywordsArray, collected);

              // 累积临时结果 - 需求 5.1, 3.1
              // [DEBUG] 记录响应数据结构 - 需求 3.1 诊断
              console.log('[DEBUG] 多平台采集响应数据:', {
                platform,
                is_temp: response.data?.is_temp,
                session_id: response.data?.session_id,
                items_count: response.data?.items?.length,
                collected_count: response.data?.collected_count,
                response_data_keys: response.data ? Object.keys(response.data) : []
              });
              
              // 修复: 确保临时结果正确累积
              // 条件1: 后端明确标记为临时结果 (is_temp: true)
              // 条件2: 有实际的采集项目 (items 数组非空)
              const hasItems = response.data?.items && response.data.items.length > 0;
              if (response.data?.is_temp && hasItems) {
                allTempItems = allTempItems.concat(response.data.items);
                // 使用后端返回的 session_id，如果没有则生成一个
                lastSessionId = response.data.session_id || lastSessionId || Date.now().toString();
              } else if (hasItems && !response.data?.is_temp) {
                // 即使后端没有标记 is_temp，如果有 items 也应该累积
                // 这是为了兼容可能的后端响应格式变化
                console.log('[DEBUG] 多平台采集 - 后端未标记 is_temp 但有 items，仍然累积');
                allTempItems = allTempItems.concat(response.data.items);
                lastSessionId = response.data.session_id || lastSessionId || Date.now().toString();
              }
            } catch (err) {
              // 单个平台失败，继续其他平台
              platformProgress.value[i].status = 'exception';
              platformProgress.value[i].percentage = 0;
              console.error(`平台 ${platform} 采集失败:`, err);
              
              // 记录失败原因 - 需求 6.3
              if (!failureReason.value) {
                failureReason.value = err.response?.data?.message || err.message || "采集失败";
              }
              
              // 检查是否有备用方式 - 需求 6.3
              if (err.response?.data?.fallback_available) {
                fallbackMethod.value = err.response.data.fallback_method || 'crawler';
              }
            }
          }

          // 设置累积的临时结果 - 需求 5.1, 3.1
          // [DEBUG] 设置临时结果前 - 需求 3.1 诊断
          console.log('[DEBUG] 多平台采集 - 设置临时结果前:', {
            allTempItems_length: allTempItems.length,
            lastSessionId,
            current_tempResults_length: tempResults.value?.length
          });
          
          // 修复: 只要有累积的临时结果就设置，sessionId 如果没有则生成
          if (allTempItems.length > 0) {
            const sessionId = lastSessionId || Date.now().toString();
            setTempResults(sessionId, allTempItems);
            
            // [DEBUG] 设置临时结果后 - 需求 3.1 诊断
            console.log('[DEBUG] 多平台采集 - 设置临时结果后:', {
              tempResults_length: tempResults.value?.length,
              hasUnsavedResults: hasUnsavedResults.value,
              currentSessionId: currentSessionId.value
            });
          } else {
            console.log('[DEBUG] 多平台采集 - 无临时结果需要设置');
          }
        } else {
          // 单平台采集
          const response = await api.dataCollection.collect(collectParams);
          
          // [DEBUG] 完整响应数据结构 - 需求 3.1 诊断
          console.log('[DEBUG] 单平台采集 - 完整响应:', {
            response_type: typeof response,
            response_keys: response ? Object.keys(response) : [],
            response_status: response?.status,
            response_data_type: typeof response?.data,
            response_data_keys: response?.data ? Object.keys(response.data) : [],
            response_data_items_length: response?.data?.items?.length,
            response_data_is_temp: response?.data?.is_temp,
            response_data_session_id: response?.data?.session_id
          });

          // 平滑更新进度条
          const steps = 20;
          for (let step = 0; step < steps; step++) {
            await new Promise((resolve) => setTimeout(resolve, 50));
            collectionProgress.value.percentage = Math.min(
              100,
              ((step + 1) / steps) * 100,
            );
            collectionProgress.value.current = Math.floor(
              (collectionProgress.value.percentage / 100) *
                collectionForm.value.count,
            );
            
            // 更新单平台进度
            if (platformProgress.value.length > 0) {
              platformProgress.value[0].percentage = collectionProgress.value.percentage;
              platformProgress.value[0].status = 'active';
            }
          }

          totalCollected = response.data?.collected_count || 0;
          
          // 标记单平台完成
          if (platformProgress.value.length > 0) {
            platformProgress.value[0].status = 'success';
            platformProgress.value[0].percentage = 100;
            platformProgress.value[0].collected = totalCollected;
          }

          // 提取采集方式信息 - 需求 6.1, 6.4
          if (response.data?.method_used) {
            const methodInfo = response.data.method_used;
            methodUsed.value.primary = methodInfo.primary || methodUsed.value.primary;
            methodUsed.value.fallbackUsed = methodInfo.fallback_used || false;
            methodUsed.value.perPlatform = methodInfo.per_platform || {};
          }

          // 记录实际成本 - 需求 6.4
          if (response.data?.cost !== undefined) {
            actualCost.value = response.data.cost;
          }

          // 解析搜索结果元数据 - 需求 1.4, 3.1
          _parseSearchResultMetadata(response.data, keywordsArray, totalCollected);

          // 设置临时结果 - 需求 5.1, 3.1
          // [DEBUG] 单平台采集响应数据 - 需求 3.1 诊断
          console.log('[DEBUG] 单平台采集响应数据:', {
            is_temp: response.data?.is_temp,
            session_id: response.data?.session_id,
            items_count: response.data?.items?.length,
            collected_count: response.data?.collected_count,
            response_data_keys: response.data ? Object.keys(response.data) : []
          });
          
          // [DEBUG] 设置临时结果前 - 需求 3.1 诊断
          const hasItems = response.data?.items && response.data.items.length > 0;
          console.log('[DEBUG] 单平台采集 - 设置临时结果前:', {
            current_tempResults_length: tempResults.value?.length,
            hasItems,
            is_temp: response.data?.is_temp,
            will_set: hasItems
          });
          
          // 修复: 只要有 items 就设置临时结果
          // 条件放宽: 不再强制要求 is_temp 为 true，因为有 items 就意味着需要用户审核
          if (hasItems) {
            const sessionId = response.data.session_id || Date.now().toString();
            setTempResults(sessionId, response.data.items);
            
            // [DEBUG] 设置临时结果后 - 需求 3.1 诊断
            console.log('[DEBUG] 单平台采集 - 设置临时结果后:', {
              tempResults_length: tempResults.value?.length,
              hasUnsavedResults: hasUnsavedResults.value,
              currentSessionId: currentSessionId.value
            });
          } else {
            console.log('[DEBUG] 单平台采集 - 无临时结果需要设置 (items 为空)');
          }
        }
      } catch (err) {
        error.value = err;
        
        // 记录错误信息
        collectionMetadata.value.errorMessage = 
          err.response?.data?.message || err.message || "采集过程中发生未知错误";
        
        // 记录失败原因 - 需求 6.3
        failureReason.value = err.response?.data?.detail || err.response?.data?.message || err.message || "采集过程中发生未知错误";
        
        // 检查是否有备用方式 - 需求 6.3
        if (err.response?.data?.fallback_available) {
          fallbackMethod.value = err.response.data.fallback_method || 'crawler';
        }
        
        handleApiError(err, "数据采集");

        await notificationService.notifySystemError(
          `数据采集失败: ${err.message}`,
          "数据采集",
          { platforms, error: err.message },
        );
        throw err;
      }

      // 记录结束时间和持续时间
      collectionMetadata.value.endTime = Date.now();
      collectionMetadata.value.duration = 
        collectionMetadata.value.endTime - collectionMetadata.value.startTime;
      collectionMetadata.value.completedAt = new Date();

      // 采集完成
      collecting.value = false;
      collectionProgress.value.status = "success";
      collectionProgress.value.percentage = 100.0;
      collectionProgress.value.current = collectionForm.value.count;
      
      // 需求 2.1: 确保显示的数量与实际采集数量一致
      // 优先使用 tempResults.length（实际采集的项目数），如果没有则使用 totalCollected
      const actualCollectedCount = tempResults.value.length > 0 ? tempResults.value.length : totalCollected;
      
      // 设置成功消息
      collectionMetadata.value.successMessage = 
        `成功采集 ${actualCollectedCount} 条数据，用时 ${formatDuration(collectionMetadata.value.duration)}`;

      ElMessage.success(`数据采集完成！成功采集 ${actualCollectedCount} 条数据`);

      // 发送通知
      await notificationService.notifyDataCollectionComplete(
        actualCollectedCount,
        platforms.join(", "),
        {
          platforms: platforms,
          keywords: collectionForm.value.keywords,
          mode: collectionForm.value.mode,
        },
      );

      // 使缓存失效并刷新数据列表
      dataCollectionCache.invalidatePattern(/^collection-list-/);
      await loadCollectionData();
      
      // 注意：临时结果的设置需要在组件层面处理
      // 因为后端返回的 session_id 和 items 需要在调用 startCollection 的地方获取
      // 组件可以通过监听 collectionMetadata.completedAt 变化来触发结果审核面板
    } catch (err) {
      collecting.value = false;
      collectionProgress.value.status = "exception";
      error.value = err;
      
      // 记录结束时间
      if (collectionMetadata.value.startTime) {
        collectionMetadata.value.endTime = Date.now();
        collectionMetadata.value.duration = 
          collectionMetadata.value.endTime - collectionMetadata.value.startTime;
      }
      
      throw err;
    }
  };

  /**
   * 解析搜索结果元数据 - 需求 1.4, 3.1, 1.2
   * @param {Object} responseData - API响应数据
   * @param {Array<string>} keywords - 搜索关键词
   * @param {number} resultCount - 结果数量
   */
  const _parseSearchResultMetadata = (responseData, keywords, resultCount) => {
    // 判断是否为关键词搜索
    const isKeywordSearch = keywords && keywords.length > 0;
    
    // 更新搜索结果元数据
    searchResultMetadata.value.searchKeywords = keywords || [];
    searchResultMetadata.value.isKeywordSearch = isKeywordSearch;
    searchResultMetadata.value.resultCount = resultCount;
    searchResultMetadata.value.hasResults = resultCount > 0;
    
    // 从API响应中提取额外的元数据
    if (responseData) {
      // 如果API返回了搜索相关字段，优先使用
      if (responseData.search_keywords !== undefined) {
        searchResultMetadata.value.searchKeywords = responseData.search_keywords || [];
      }
      if (responseData.is_keyword_search !== undefined) {
        searchResultMetadata.value.isKeywordSearch = responseData.is_keyword_search;
      }
      // 需求 1.2: 提取关键词搜索降级警告信息
      if (responseData.keyword_search_supported !== undefined) {
        searchResultMetadata.value.keywordSearchSupported = responseData.keyword_search_supported;
      }
      if (responseData.fallback_warning !== undefined && responseData.fallback_warning !== null) {
        searchResultMetadata.value.fallbackWarning = responseData.fallback_warning;
        // 需求 1.2: 从降级警告中提取平台名称
        // 警告格式: "平台 {platform} 不支持关键词搜索..."
        const platformMatch = responseData.fallback_warning.match(/平台\s*(\S+)\s*不支持/);
        if (platformMatch && platformMatch[1]) {
          searchResultMetadata.value.platformName = _getPlatformDisplayName(platformMatch[1]);
        }
      } else {
        searchResultMetadata.value.fallbackWarning = "";
        searchResultMetadata.value.platformName = "";
      }
      // 需求 1.2: 如果响应中直接包含平台名称，优先使用
      if (responseData.platform) {
        searchResultMetadata.value.platformName = _getPlatformDisplayName(responseData.platform);
      }
    }
    
    // 生成无结果时的友好提示 - 需求 1.4
    if (!searchResultMetadata.value.hasResults) {
      if (isKeywordSearch) {
        const keywordStr = keywords.join('、');
        searchResultMetadata.value.noResultsMessage = 
          `未找到与关键词"${keywordStr}"相关的内容，请尝试其他关键词或调整搜索条件`;
      } else {
        searchResultMetadata.value.noResultsMessage = 
          "暂无热门话题数据，请稍后重试或尝试其他平台";
      }
    } else {
      searchResultMetadata.value.noResultsMessage = "";
    }
  };

  /**
   * 获取平台显示名称 - 需求 1.2
   * @param {string} platformCode - 平台代码
   * @returns {string} 平台显示名称
   */
  const _getPlatformDisplayName = (platformCode) => {
    const platformNames = {
      weibo: '微博',
      zhihu: '知乎',
      baidu: '百度',
      '36kr': '36氪',
      huxiu: '虎嗅',
      sspai: '少数派',
      ithome: 'IT之家',
      wallstreetcn: '华尔街见闻',
      cls: '财联社',
      wechat: '微信公众号',
      douban: '豆瓣'
    };
    return platformNames[platformCode] || platformCode;
  };

  /**
   * 获取无结果提示信息 - 需求 1.4
   * @returns {string} 无结果提示信息
   */
  const getNoResultsMessage = () => {
    return searchResultMetadata.value.noResultsMessage;
  };

  /**
   * 检查是否为关键词搜索 - 需求 3.1
   * @returns {boolean} 是否为关键词搜索
   */
  const isKeywordSearchResult = () => {
    return searchResultMetadata.value.isKeywordSearch;
  };

  /**
   * 获取搜索使用的关键词 - 需求 3.1
   * @returns {Array<string>} 关键词列表
   */
  const getSearchKeywords = () => {
    return searchResultMetadata.value.searchKeywords;
  };

  /**
   * 格式化持续时间
   * @param {number} ms - 毫秒数
   * @returns {string} 格式化后的时间文本
   */
  const formatDuration = (ms) => {
    if (!ms) return '0秒';
    
    const seconds = Math.floor(ms / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    
    if (hours > 0) {
      return `${hours}小时${minutes % 60}分钟`;
    } else if (minutes > 0) {
      return `${minutes}分钟${seconds % 60}秒`;
    } else {
      return `${seconds}秒`;
    }
  };

  /**
   * 获取平台标签
   * @param {string} platformValue - 平台值
   * @returns {string} 平台标签
   */
  const getPlatformLabel = (platformValue) => {
    const labelMap = {
      weibo: "微博",
      zhihu: "知乎",
      baidu: "百度",
      toutiao: "今日头条",
      douyin: "抖音",
      xiaohongshu: "小红书",
      bilibili: "B站",
      kuaishou: "快手",
    };
    return labelMap[platformValue] || platformValue || "未知平台";
  };

  /**
   * 获取平台图标
   * @param {string} platformValue - 平台值
   * @returns {string} 平台图标
   */
  const getPlatformIcon = (platformValue) => {
    const iconMap = {
      weibo: "🔥",
      zhihu: "💡",
      baidu: "🔍",
      toutiao: "📰",
      douyin: "🎵",
      xiaohongshu: "📕",
      bilibili: "📺",
      kuaishou: "⚡",
    };
    return iconMap[platformValue] || "📱";
  };

  /**
   * 获取平台颜色
   * @param {string} platformValue - 平台值
   * @returns {string} 平台颜色
   */
  const getPlatformColor = (platformValue) => {
    const colorMap = {
      weibo: "#ff8200",
      zhihu: "#0084ff",
      baidu: "#2932e1",
      toutiao: "#d9001b",
      douyin: "#000000",
      xiaohongshu: "#ff2442",
      bilibili: "#00a1d6",
      kuaishou: "#ff6600",
    };
    return colorMap[platformValue] || "#667eea";
  };

  /**
   * 停止采集
   */
  const stopCollection = () => {
    collecting.value = false;
    collectionProgress.value.status = "exception";
    collectionProgress.value.percentage = 0;
    collectionProgress.value.current = 0;
    ElMessage.warning("采集已停止");
  };

  /**
   * 加载采集数据 - 内部实现（带缓存）
   * @returns {Promise<void>}
   */
  const _loadCollectionData = async () => {
    loading.value = true;
    error.value = null;

    try {
      const params = {
        page: pagination.value.currentPage,
        size: pagination.value.pageSize,
      };

      // 添加筛选条件
      if (filters.value.platform) {
        params.source = filters.value.platform;
      }

      if (filters.value.status) {
        params.status = filters.value.status;
      }

      // 添加日期筛选
      if (filters.value.dateRange && filters.value.dateRange.length === 2) {
        const startDate = new Date(filters.value.dateRange[0]);
        const endDate = new Date(filters.value.dateRange[1]);

        startDate.setHours(0, 0, 0, 0);
        endDate.setHours(23, 59, 59, 999);

        params.start_date = startDate.toISOString();
        params.end_date = endDate.toISOString();
      }

      // 生成缓存键
      const cacheKey = `collection-list-${JSON.stringify(params)}`;
      
      // 使用缓存管理器获取数据（缓存优先，后台刷新）
      const response = await dataCollectionCache.get(
        cacheKey,
        () => api.dataCollection.getList(params)
      );

      if (response && response.items) {
        collectionData.value = response.items || [];
        pagination.value.total = response.total || 0;

        if (collectionData.value.length === 0) {
          ElMessage.info("暂无采集数据，请先进行数据采集");
        }
      } else if (response && response.data) {
        collectionData.value = response.data.items || [];
        pagination.value.total = response.data.total || 0;

        if (collectionData.value.length === 0) {
          ElMessage.info("暂无采集数据，请先进行数据采集");
        }
      } else {
        console.warn("响应数据结构不符合预期:", response);
        collectionData.value = [];
        pagination.value.total = 0;
        ElMessage.warning("数据格式异常，请联系管理员");
      }
    } catch (err) {
      error.value = err;
      handleApiError(err, "刷新数据", loadCollectionData);
      collectionData.value = [];
      pagination.value.total = 0;
    } finally {
      loading.value = false;
    }
  };

  /**
   * 加载采集数据 - 防抖版本 (300ms)
   * 用于搜索和筛选场景，避免频繁请求
   */
  const loadCollectionData = useDebounceFn(_loadCollectionData, 300);

  /**
   * 删除数据
   * @param {Object} row - 要删除的数据行
   * @returns {Promise<void>}
   */
  const deleteData = async (row) => {
    try {
      await ElMessageBox.confirm(
        `确定要删除数据 "${row.title}" 吗？`,
        "删除确认",
        {
          confirmButtonText: "确定",
          cancelButtonText: "取消",
          type: "warning",
          customClass: "data-collection-delete-confirm",
        },
      );

      // 检查网络连接
      if (!navigator.onLine) {
        // 离线状态：将删除操作加入队列
        const operationId = offlineHandler.queueOperation({
          type: OperationType.API_CALL,
          name: `删除数据 - ${row.title}`,
          fn: async () => {
            await api.dataCollection.delete(row.id);
            dataCollectionCache.invalidatePattern(/^collection-list-/);
            await loadCollectionData();
          },
          args: [],
          maxRetries: 3
        });

        if (operationId) {
          ElMessage.warning("网络离线，删除操作已加入队列，网络恢复后将自动执行");
          return;
        }
      }

      // 在线状态：直接执行删除
      await api.dataCollection.delete(row.id);
      ElMessage.success("删除成功");
      
      // 使缓存失效并刷新
      dataCollectionCache.invalidatePattern(/^collection-list-/);
      await loadCollectionData();
    } catch (err) {
      if (err !== "cancel") {
        error.value = err;
        handleApiError(err, "删除数据", () => deleteData(row));
        ElMessage.error(
          "删除失败: " + (err.response?.data?.message || err.message),
        );
      }
    }
  };

  /**
   * 批量删除
   * @param {Array} ids - 要删除的ID数组
   * @returns {Promise<void>}
   */
  const batchDelete = async (ids) => {
    if (ids.length === 0) {
      ElMessage.warning("请先选择要删除的数据");
      return;
    }

    try {
      await ElMessageBox.confirm(
        `确定要删除选中的 ${ids.length} 项数据吗？`,
        "批量删除确认",
        {
          confirmButtonText: "确定",
          cancelButtonText: "取消",
          type: "warning",
          customClass: "data-collection-delete-confirm",
        },
      );

      loading.value = true;

      // 检查网络连接
      if (!navigator.onLine) {
        // 离线状态：将批量删除操作加入队列
        const operationId = offlineHandler.queueOperation({
          type: OperationType.API_CALL,
          name: `批量删除 - ${ids.length}条数据`,
          fn: async () => {
            await api.dataCollection.batchDelete(ids);
            dataCollectionCache.invalidatePattern(/^collection-list-/);
            await loadCollectionData();
          },
          args: [],
          maxRetries: 3
        });

        if (operationId) {
          ElMessage.warning("网络离线，删除操作已加入队列，网络恢复后将自动执行");
          selectedData.value = [];
          loading.value = false;
          return;
        }
      }

      // 在线状态：直接执行批量删除
      await api.dataCollection.batchDelete(ids);

      showSuccess("批量删除成功", [`已删除 ${ids.length} 条采集数据`]);
      selectedData.value = [];
      
      // 使缓存失效并刷新
      dataCollectionCache.invalidatePattern(/^collection-list-/);
      await loadCollectionData();
    } catch (err) {
      if (err !== "cancel") {
        error.value = err;
        handleApiError(err, "批量删除");
        ElMessage.error(
          "删除失败: " + (err.response?.data?.message || err.message),
        );
      }
    } finally {
      loading.value = false;
    }
  };

  /**
   * 从自定义URL采集
   * @param {Array} urls - URL数组
   * @returns {Promise<void>}
   */
  const collectFromUrl = async (urls) => {
    collectingUrl.value = true;
    error.value = null;

    try {
      showSuccess("开始从自定义URL采集", [
        `正在采集 ${urls.length} 个URL`,
        "使用Jina Reader智能提取内容",
      ]);

      let successCount = 0;
      let failCount = 0;

      for (const url of urls) {
        try {
          const response = await api.dataCollection.collectFromUrl({
            url: url.trim(),
            use_ai_optimization: collectionForm.value.useAIOptimization,
          });

          if (response && response.status === "success") {
            successCount++;
          } else {
            failCount++;
          }
        } catch (err) {
          console.error(`采集URL失败: ${url}`, err);
          failCount++;
        }
      }

      // 使缓存失效并刷新
      dataCollectionCache.invalidatePattern(/^collection-list-/);
      await loadCollectionData();

      if (failCount === 0) {
        showSuccess("URL采集完成", [
          `成功采集 ${successCount} 个URL`,
          "数据已添加到列表中",
        ]);
      } else {
        showWarning("URL采集部分完成", [
          `成功: ${successCount} 个`,
          `失败: ${failCount} 个`,
        ]);
      }

      // 清空URL输入框
      collectionForm.value.customUrl = "";
    } catch (err) {
      error.value = err;
      handleApiError(err, "URL采集");
    } finally {
      collectingUrl.value = false;
    }
  };

  // ==================== 创作中心集成方法 ====================

  /**
   * 获取最近采集项目（最多5条）
   * 用于创作中心的紧凑历史记录显示
   * @returns {Array} 最近采集项目列表
   */
  const getRecentItems = () => {
    return collectionData.value.slice(0, 5);
  };

  /**
   * 检查是否有选中的数据
   * 用于启用/禁用"发送到生成"按钮
   * @returns {boolean} 是否有选中数据
   */
  const hasSelectedData = () => {
    return selectedData.value.length > 0;
  };

  /**
   * 获取选中的数据项
   * @returns {Array} 选中的数据项列表
   */
  const getSelectedItems = () => {
    return collectionData.value.filter(item => 
      selectedData.value.includes(item.id)
    );
  };

  /**
   * 重置表单到默认状态
   */
  const resetForm = () => {
    collectionForm.value = {
      platforms: ["weibo"],
      count: 10,
      keywords: "",
      customUrl: "",
      mode: "trending",
      formats: ["title", "content", "author"],
      strategy: "auto",
      useAIOptimization: false,
      dateRange: null,
      contentTypes: ["article"],
      sortBy: "hot",
      qualityThreshold: 0,
    };
  };

  /**
   * 清理资源
   * 在组件卸载时调用
   */
  const cleanup = () => {
    // 停止任何正在进行的采集
    if (collecting.value) {
      collecting.value = false;
    }
    
    // 清除选中状态
    selectedData.value = [];
    
    // 重置进度
    collectionProgress.value = {
      percentage: 0,
      status: "active",
      current: 0,
      total: 0,
      platform: "",
    };
  };

  // 如果启用了与 workflow store 的同步，设置监听器
  if (syncWithWorkflowStore) {
    // 动态导入 workflow store 以避免循环依赖
    import('@/stores/workflow').then(({ useWorkflowStore }) => {
      const workflowStore = useWorkflowStore();
      
      // 监听采集状态变化，同步到 workflow store
      watch(collecting, (isCollecting) => {
        workflowStore.updateCollectionState({ isCollecting });
      });
      
      // 监听选中数据变化，同步到 workflow store
      watch(selectedData, (ids) => {
        workflowStore.updateCollectionState({ selectedIds: [...ids] });
      }, { deep: true });
      
      // 监听采集数据变化，更新最近项目
      watch(collectionData, (data) => {
        workflowStore.updateCollectionState({ 
          recentItems: data.slice(0, 5) 
        });
      }, { deep: true });
    });
  }

  /**
   * 切换到备用采集方式 - 需求 6.3
   * @param {string} method - 备用采集方式
   */
  const switchToFallbackMethod = async (method) => {
    if (!method) return;
    
    // 更新采集方式
    collectionForm.value.sourceType = method;
    methodUsed.value.primary = method;
    
    // 重新开始采集
    await startCollection();
  };

  // ==================== 相关度排序功能 - 需求 1.4 ====================

  /**
   * 按相关度排序采集结果
   * 将与关键词匹配度高的结果排在前面
   * 
   * @param {Array} items - 采集结果列表
   * @param {string} order - 排序顺序 ('desc' 降序 | 'asc' 升序)
   * @returns {Array} 排序后的结果列表
   * 
   * Requirements: 1.4
   */
  const sortByRelevance = (items, order = 'desc') => {
    if (!items || !Array.isArray(items) || items.length === 0) {
      return items;
    }
    
    // 创建副本以避免修改原数组
    const sortedItems = [...items];
    
    sortedItems.sort((a, b) => {
      const scoreA = a.relevance_score ?? 0;
      const scoreB = b.relevance_score ?? 0;
      
      if (order === 'desc') {
        return scoreB - scoreA;
      } else {
        return scoreA - scoreB;
      }
    });
    
    return sortedItems;
  };

  /**
   * 对当前采集数据按相关度排序
   * 直接修改 collectionData 的顺序
   * 
   * @param {string} order - 排序顺序 ('desc' 降序 | 'asc' 升序)
   * 
   * Requirements: 1.4
   */
  const sortCollectionDataByRelevance = (order = 'desc') => {
    if (collectionData.value && collectionData.value.length > 0) {
      collectionData.value = sortByRelevance(collectionData.value, order);
    }
  };

  /**
   * 获取按相关度排序后的采集数据（不修改原数据）
   * 
   * @param {string} order - 排序顺序 ('desc' 降序 | 'asc' 升序)
   * @returns {Array} 排序后的数据副本
   * 
   * Requirements: 1.4
   */
  const getSortedByRelevance = (order = 'desc') => {
    return sortByRelevance(collectionData.value, order);
  };

  // ==================== 临时结果保留相关方法 - 需求 5.3, 5.4, 5.5 ====================

  /**
   * 保留选中的采集结果
   * 将选中的临时结果转移到正式采集历史表
   * 
   * @param {Array<number>} ids - 要保留的项目ID列表
   * @returns {Promise<Object>} 保留结果
   * 
   * Requirements: 5.3
   */
  const retainSelected = async (ids) => {
    if (!currentSessionId.value) {
      ElMessage.warning("没有可保留的采集会话");
      return { success: false, retainedCount: 0 };
    }

    if (!ids || ids.length === 0) {
      ElMessage.warning("请先选择要保留的数据");
      return { success: false, retainedCount: 0 };
    }

    retaining.value = true;
    error.value = null;

    try {
      const response = await api.dataCollection.retain({
        sessionId: currentSessionId.value,
        itemIds: ids,
        retainAll: false,
      });

      if (response && response.status === "success") {
        const retainedCount = response.data?.retained_count || 0;
        
        // 从临时结果中移除已保留的项目
        tempResults.value = tempResults.value.filter(
          item => !ids.includes(item.id)
        );
        
        // 清除选中状态
        selectedTempIds.value = selectedTempIds.value.filter(
          id => !ids.includes(id)
        );
        
        // 更新未保存状态
        hasUnsavedResults.value = tempResults.value.length > 0;
        
        // 如果所有临时结果都已保留，清除会话ID
        if (tempResults.value.length === 0) {
          currentSessionId.value = null;
        }

        showSuccess("保留成功", [`已保留 ${retainedCount} 条采集数据`]);
        
        // 使缓存失效并刷新采集历史
        dataCollectionCache.invalidatePattern(/^collection-list-/);
        await loadCollectionData();

        return { success: true, retainedCount };
      } else {
        throw new Error(response?.message || "保留操作失败");
      }
    } catch (err) {
      error.value = err;
      handleApiError(err, "保留数据");
      return { success: false, retainedCount: 0, error: err };
    } finally {
      retaining.value = false;
    }
  };

  /**
   * 保留全部采集结果
   * 将当前会话的所有临时结果转移到正式采集历史表
   * 
   * @returns {Promise<Object>} 保留结果
   * 
   * Requirements: 5.4
   */
  const retainAll = async () => {
    if (!currentSessionId.value) {
      ElMessage.warning("没有可保留的采集会话");
      return { success: false, retainedCount: 0 };
    }

    if (tempResults.value.length === 0) {
      ElMessage.warning("没有可保留的采集结果");
      return { success: false, retainedCount: 0 };
    }

    retaining.value = true;
    error.value = null;

    try {
      const response = await api.dataCollection.retain({
        sessionId: currentSessionId.value,
        retainAll: true,
      });

      if (response && response.status === "success") {
        const retainedCount = response.data?.retained_count || 0;
        
        // 清空临时结果
        tempResults.value = [];
        selectedTempIds.value = [];
        hasUnsavedResults.value = false;
        currentSessionId.value = null;

        showSuccess("保留成功", [`已保留全部 ${retainedCount} 条采集数据`]);
        
        // 使缓存失效并刷新采集历史
        dataCollectionCache.invalidatePattern(/^collection-list-/);
        await loadCollectionData();

        return { success: true, retainedCount };
      } else {
        throw new Error(response?.message || "保留操作失败");
      }
    } catch (err) {
      error.value = err;
      handleApiError(err, "保留全部数据");
      return { success: false, retainedCount: 0, error: err };
    } finally {
      retaining.value = false;
    }
  };

  /**
   * 丢弃全部临时结果
   * 删除当前会话的所有临时结果，不保存到采集历史
   * 
   * @param {boolean} showConfirm - 是否显示确认对话框
   * @returns {Promise<Object>} 丢弃结果
   * 
   * Requirements: 5.5
   */
  const discardAll = async (showConfirm = true) => {
    if (!currentSessionId.value) {
      return { success: true, discardedCount: 0 };
    }

    if (tempResults.value.length === 0) {
      currentSessionId.value = null;
      hasUnsavedResults.value = false;
      return { success: true, discardedCount: 0 };
    }

    // 显示确认对话框
    if (showConfirm) {
      try {
        await ElMessageBox.confirm(
          `确定要丢弃全部 ${tempResults.value.length} 条采集结果吗？此操作不可恢复。`,
          "丢弃确认",
          {
            confirmButtonText: "确定丢弃",
            cancelButtonText: "取消",
            type: "warning",
            customClass: "data-collection-discard-confirm",
          }
        );
      } catch {
        // 用户取消
        return { success: false, cancelled: true };
      }
    }

    loading.value = true;
    error.value = null;

    try {
      const response = await api.dataCollection.discardTemp(currentSessionId.value);

      if (response && response.status === "success") {
        const discardedCount = response.data?.discarded_count || tempResults.value.length;
        
        // 清空临时结果
        tempResults.value = [];
        selectedTempIds.value = [];
        hasUnsavedResults.value = false;
        currentSessionId.value = null;

        ElMessage.info(`已丢弃 ${discardedCount} 条采集结果`);

        return { success: true, discardedCount };
      } else {
        throw new Error(response?.message || "丢弃操作失败");
      }
    } catch (err) {
      error.value = err;
      handleApiError(err, "丢弃数据");
      return { success: false, discardedCount: 0, error: err };
    } finally {
      loading.value = false;
    }
  };

  /**
   * 切换临时结果的选中状态
   * 
   * @param {number} id - 项目ID
   */
  const toggleTempSelection = (id) => {
    const index = selectedTempIds.value.indexOf(id);
    if (index === -1) {
      selectedTempIds.value.push(id);
    } else {
      selectedTempIds.value.splice(index, 1);
    }
  };

  /**
   * 全选/取消全选临时结果
   * 
   * @param {boolean} selectAll - 是否全选
   */
  const toggleAllTempSelection = (selectAll) => {
    if (selectAll) {
      selectedTempIds.value = tempResults.value.map(item => item.id);
    } else {
      selectedTempIds.value = [];
    }
  };

  /**
   * 检查是否有未保留的临时结果
   * 用于离开页面时的提示
   * 
   * @returns {boolean} 是否有未保留的结果
   * 
   * Requirements: 5.7
   */
  const checkUnsavedResults = () => {
    return hasUnsavedResults.value && tempResults.value.length > 0;
  };

  /**
   * 设置临时采集结果
   * 在采集完成后调用，用于设置临时结果供用户审核
   * 
   * @param {string} sessionId - 会话ID
   * @param {Array} items - 采集结果列表
   */
  const setTempResults = (sessionId, items) => {
    // [DEBUG] setTempResults 调用 - 需求 3.1 诊断
    console.log('[DEBUG] setTempResults 被调用:', {
      sessionId,
      items_length: items?.length,
      items_is_array: Array.isArray(items),
      items_sample: items?.slice(0, 2).map(item => ({ id: item.id, title: item.title?.substring(0, 30) }))
    });
    
    // 确保 items 是数组
    const safeItems = Array.isArray(items) ? items : [];
    
    currentSessionId.value = sessionId;
    tempResults.value = safeItems;
    hasUnsavedResults.value = safeItems.length > 0;
    selectedTempIds.value = [];
    
    // [DEBUG] setTempResults 完成后状态 - 需求 3.1 诊断
    console.log('[DEBUG] setTempResults 完成后状态:', {
      currentSessionId: currentSessionId.value,
      tempResults_length: tempResults.value?.length,
      tempResults_is_array: Array.isArray(tempResults.value),
      hasUnsavedResults: hasUnsavedResults.value,
      // 验证 Vue 响应式
      tempResults_value_type: typeof tempResults.value,
      tempResults_ref_type: typeof tempResults
    });
  };

  /**
   * 清除临时结果状态
   * 在保留或丢弃后调用
   */
  const clearTempResults = () => {
    currentSessionId.value = null;
    tempResults.value = [];
    hasUnsavedResults.value = false;
    selectedTempIds.value = [];
  };

  return {
    // 状态
    collecting,
    loading,
    collectingUrl,
    error,
    collectionForm,
    collectionProgress,
    collectionMetadata,
    platformProgress,
    filters,
    pagination,
    collectionData,
    selectedData,
    
    // 采集方式相关状态 - 需求 6.1, 6.2, 6.3, 6.4
    methodUsed,
    actualCost,
    failureReason,
    fallbackMethod,
    methodProgressData,

    // 搜索结果元数据 - 需求 1.4, 3.1
    searchResultMetadata,

    // 临时结果保留相关状态 - 需求 5.1, 5.3, 5.4, 5.5
    currentSessionId,
    tempResults,
    hasUnsavedResults,
    retaining,
    selectedTempIds,

    // 方法
    startCollection,
    stopCollection,
    loadCollectionData,
    deleteData,
    batchDelete,
    collectFromUrl,
    switchToFallbackMethod,
    
    // 创作中心集成方法
    getRecentItems,
    hasSelectedData,
    getSelectedItems,
    resetForm,
    cleanup,

    // 搜索结果元数据方法 - 需求 1.4, 3.1
    getNoResultsMessage,
    isKeywordSearchResult,
    getSearchKeywords,

    // 相关度排序方法 - 需求 1.4
    sortByRelevance,
    sortCollectionDataByRelevance,
    getSortedByRelevance,

    // 临时结果保留相关方法 - 需求 5.3, 5.4, 5.5
    retainSelected,
    retainAll,
    discardAll,
    toggleTempSelection,
    toggleAllTempSelection,
    checkUnsavedResults,
    setTempResults,
    clearTempResults,
  };
}
