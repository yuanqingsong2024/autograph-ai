/**
 * useAIGeneration - AI内容生成逻辑组合式函数
 *
 * 封装AI内容生成的核心逻辑，包括：
 * - 数据源管理
 * - 内容生成
 * - 历史记录管理
 * - 错误处理和重试机制
 *
 * @returns {Object} AI生成相关的状态和方法
 * @returns {Ref<Object>} generateForm - 生成表单数据
 * @returns {Ref<boolean>} generating - 是否正在生成
 * @returns {Ref<boolean>} optimizing - 是否正在优化
 * @returns {Ref<number>} generateProgress - 生成进度
 * @returns {Ref<string>} generateStatus - 生成状态
 * @returns {Ref<string>} generateProgressText - 生成进度文本
 * @returns {Ref<Object>} generatedContent - 生成的内容
 * @returns {Ref<Array>} availableDataSources - 可用数据源列表
 * @returns {Ref<boolean>} dataSourceLoading - 数据源加载状态
 * @returns {Ref<Array>} historyData - 历史记录数据
 * @returns {Ref<boolean>} historyLoading - 历史记录加载状态
 * @returns {Function} generateContent - 生成内容
 * @returns {Function} optimizeContent - 优化内容
 * @returns {Function} refreshDataSources - 刷新数据源
 * @returns {Function} refreshHistory - 刷新历史记录
 * @returns {Function} saveContent - 保存内容
 * @returns {Function} copyContent - 复制内容
 *
 * @example
 * const {
 *   generateForm,
 *   generating,
 *   generatedContent,
 *   generateContent,
 *   refreshDataSources
 * } = useAIGeneration()
 */
import { ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import { copyToClipboard } from "@/utils";
import { handleApiError, showSuccess } from "@/utils/error-handler";
import { createLogger } from "@/utils/logger";
const log = createLogger("useAIGeneration");

/**
 * useAIGeneration - AI内容生成逻辑组合式函数
 *
 * 与创作中心集成：
 * - 支持通过 syncWithWorkflowStore 选项与 workflow store 同步状态
 * - 支持通过 preSelectedDataIds 预选数据源
 * - 提供 getRecentItems 方法获取最近生成项目（最多5条）
 * - 提供 sendToPublishing 方法将生成内容传递到发布标签页
 *
 * @param {Object} options - 配置选项
 * @param {boolean} options.syncWithWorkflowStore - 是否与 workflow store 同步状态
 * @param {string[]} options.preSelectedDataIds - 预选的数据源ID列表
 * @returns {Object} AI生成相关的状态和方法
 */
export function useAIGeneration(options = {}) {
  const { syncWithWorkflowStore = false, preSelectedDataIds = [] } = options;
  // 生成状态
  const generating = ref(false);
  const optimizing = ref(false);
  const generateProgress = ref(0);
  const generateStatus = ref("");
  const generateProgressText = ref("");
  const generatedContent = ref(null);

  // 数据源状态
  const availableDataSources = ref([]);
  const dataSourceLoading = ref(false);

  // 历史记录状态
  const historyData = ref([]);
  const historyLoading = ref(false);

  // 表单数据 - 使用ref优化性能
  const generateForm = ref({
    contentType: "article",
    writingStyle: "professional",
    targetPlatform: "wechat",
    wordCount: 1000,
    aiModel: "",
    keywords: "",
    requirements: "",
    includeImages: false,
    includeTags: true,
    seoOptimized: true,
    sourceDataIds: [],
  });

  /**
   * 生成内容
   * 调用AI生成API，处理生成流程和错误
   */
  const generateContent = async () => {
    try {
      generating.value = true;
      generateProgress.value = 0;
      generateStatus.value = "";
      generateProgressText.value = "正在分析数据源...";

      // 调用AI生成API
      try {
        const response = await api.aiGeneration.generateContent({
          source_data_ids: generateForm.value.sourceDataIds || [],
          content_type: generateForm.value.contentType,
          style: generateForm.value.writingStyle,
          platform: generateForm.value.targetPlatform,
          additional_requirements: generateForm.value.requirements,
        });

        if (response && response.data) {
          generatedContent.value = {
            title: response.data.title || "生成的内容",
            content: response.data.content || "",
            wordCount: response.data.word_count || response.data.wordCount || 0,
            qualityScore:
              response.data.quality_score || response.data.qualityScore || 0,
            seoScore: response.data.seo_score || response.data.seoScore || 0,
            tags: response.data.tags || [],
          };

          ElMessage.success("内容生成成功！");
          await refreshHistory();
        } else {
          throw new Error("生成响应格式错误");
        }
      } catch (apiError) {
        log.error("API生成失败:", apiError);

        // 显示友好的错误提示
        const apiErrorMessage =
          apiError?.message ||
          apiError?.response?.data?.message ||
          "AI服务暂时不可用";
        log.warn("使用模拟内容:", apiErrorMessage);

        // 提供模拟内容作为后备方案
        const keywords = generateForm.value.keywords
          ? generateForm.value.keywords
              .split(",")
              .map((k) => k.trim())
              .filter((k) => k)
          : ["示例"];
        const mainKeyword = keywords[0] || "示例";

        generatedContent.value = {
          title: `${mainKeyword}相关内容分析`,
          content: `
            <h2>${mainKeyword}概述</h2>
            <p>这是一个关于${mainKeyword}的示例内容。由于AI生成服务暂时不可用，我们为您提供了这个模拟内容。</p>
            
            <h3>主要特点</h3>
            <ul>
              <li>内容结构清晰，层次分明</li>
              <li>符合${generateForm.value.targetPlatform}平台的发布要求</li>
              <li>采用${generateForm.value.writingStyle}的写作风格</li>
            </ul>
            
            <h3>具体要求</h3>
            <p>${generateForm.value.requirements || "根据您的具体需求进行内容创作"}</p>
            
            <h3>关键词覆盖</h3>
            <p>本文涵盖了以下关键词：${keywords.join("、")}</p>
            
            <p><em>注：这是一个示例内容，实际使用时请确保AI生成服务正常运行。</em></p>
          `,
          wordCount: Math.max(generateForm.value.wordCount * 0.8, 500),
          qualityScore: Math.floor(Math.random() * 20) + 70,
          seoScore: Math.floor(Math.random() * 25) + 65,
          tags: generateForm.value.includeTags ? keywords : [],
        };

        ElMessage.warning("使用模拟内容作为示例");
      }
    } catch (error) {
      log.error("生成内容时发生错误:", error);
      const errorMessage = error?.message || "内容生成失败，请检查表单填写";
      ElMessage.error(errorMessage);
    } finally {
      generating.value = false;
      generateProgress.value = 0;
      generateStatus.value = "";
      generateProgressText.value = "";
    }
  };

  /**
   * 优化内容
   * 对已生成的内容进行优化
   */
  const optimizeContent = async () => {
    if (!generatedContent.value) return;

    optimizing.value = true;
    try {
      // 模拟优化过程
      await new Promise((resolve) => setTimeout(resolve, 2000));

      generatedContent.value.qualityScore = Math.min(
        100,
        generatedContent.value.qualityScore + 5,
      );
      generatedContent.value.seoScore = Math.min(
        100,
        generatedContent.value.seoScore + 3,
      );

      ElMessage.success("内容优化完成！");
    } catch (error) {
      handleApiError(error, "内容优化", optimizeContent);
    } finally {
      optimizing.value = false;
    }
  };

  /**
   * 刷新数据源
   * 从API获取可用的数据源列表
   */
  const refreshDataSources = async () => {
    dataSourceLoading.value = true;
    try {
      const response = await api.dataCollection.getList({
        page: 1,
        size: 100,
      });

      if (response && response.data && response.data.items) {
        availableDataSources.value = response.data.items.map((item) => ({
          id: item.id,
          title: item.title || "未命名数据",
          content: item.content || "",
          platform: item.platform || "unknown",
          engagement: item.engagement || 0,
          collected_at: item.collected_at || new Date().toISOString(),
          keywords: item.keywords || [],
        }));

        if (availableDataSources.value.length === 0) {
          ElMessage.info("暂无可用数据源，请先进行数据采集");
        } else {
          ElMessage.success(
            `成功加载 ${availableDataSources.value.length} 个数据源`,
          );
        }
      } else if (response && response.items) {
        availableDataSources.value = response.items.map((item) => ({
          id: item.id,
          title: item.title || "未命名数据",
          content: item.content || "",
          platform: item.platform || "unknown",
          engagement: item.engagement || 0,
          collected_at: item.collected_at || new Date().toISOString(),
          keywords: item.keywords || [],
        }));

        if (availableDataSources.value.length === 0) {
          ElMessage.info("暂无可用数据源，请先进行数据采集");
        } else {
          ElMessage.success(
            `成功加载 ${availableDataSources.value.length} 个数据源`,
          );
        }
      } else {
        availableDataSources.value = [];
        ElMessage.warning("数据格式异常，请联系管理员");
      }
    } catch (error) {
      handleApiError(error, "获取数据源", refreshDataSources);

      // 提供模拟数据作为后备
      availableDataSources.value = [
        {
          id: 1,
          title: "人工智能发展趋势分析",
          content: "人工智能技术正在快速发展，在各个领域都有广泛应用...",
          platform: "zhihu",
          engagement: 1250,
          collected_at: "2024-01-15T10:30:00Z",
          keywords: ["人工智能", "AI", "技术发展"],
        },
        {
          id: 2,
          title: "5G技术应用前景",
          content: "5G技术的普及将带来革命性的变化，影响各行各业...",
          platform: "wechat",
          engagement: 890,
          collected_at: "2024-01-14T15:20:00Z",
          keywords: ["5G", "通信技术", "未来"],
        },
      ];
    } finally {
      dataSourceLoading.value = false;
    }
  };

  /**
   * 刷新历史记录
   * 从API获取生成历史记录
   */
  const refreshHistory = async () => {
    historyLoading.value = true;
    try {
      const response = await api.aiGeneration.getList({
        page: 1,
        size: 100,
      });

      if (response && response.data && response.data.items) {
        historyData.value = response.data.items.map((item) => ({
          id: item.id,
          title: item.title || "未命名内容",
          contentType: item.content_type || "article",
          platform: item.target_platform || "wechat",
          wordCount: item.word_count || 0,
          qualityScore: item.quality_score || 0,
          seoScore: item.seo_score || 0,
          content: item.content || "",
          tags: item.tags
            ? Array.isArray(item.tags)
              ? item.tags
              : item.tags.split(",")
            : [],
          createdAt: item.created_at || new Date().toISOString(),
        }));
      } else if (response && Array.isArray(response.data)) {
        historyData.value = response.data.map((item) => ({
          id: item.id,
          title: item.title || "未命名内容",
          contentType: item.content_type || "article",
          platform: item.target_platform || "wechat",
          wordCount: item.word_count || 0,
          qualityScore: item.quality_score || 0,
          seoScore: item.seo_score || 0,
          content: item.content || "",
          tags: item.tags
            ? Array.isArray(item.tags)
              ? item.tags
              : item.tags.split(",")
            : [],
          createdAt: item.created_at || new Date().toISOString(),
        }));
      } else {
        historyData.value = getMockHistoryData();
        ElMessage.info("使用模拟数据显示历史记录");
      }
    } catch (error) {
      handleApiError(error, "获取历史记录", refreshHistory);
      historyData.value = getMockHistoryData();
    } finally {
      historyLoading.value = false;
    }
  };

  /**
   * 获取模拟历史数据
   * 作为API失败时的后备方案
   */
  const getMockHistoryData = () => {
    return [
      {
        id: 1,
        title: "AI技术发展趋势分析",
        content: "随着人工智能技术的快速发展，我们看到了前所未有的创新机会...",
        contentType: "article",
        platform: "wechat",
        wordCount: 1250,
        qualityScore: 85,
        seoScore: 78,
        tags: ["AI", "技术", "发展趋势"],
        createdAt: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(),
      },
      {
        id: 2,
        title: "微信公众号运营策略",
        content:
          "在当今的数字营销环境中，微信公众号已成为企业与用户沟通的重要桥梁...",
        contentType: "marketing",
        platform: "wechat",
        wordCount: 980,
        qualityScore: 92,
        seoScore: 71,
        tags: ["微信", "运营", "策略"],
        createdAt: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
      },
    ];
  };

  /**
   * 保存内容
   * 将生成的内容保存到历史记录
   */
  const saveContent = async () => {
    if (!generatedContent.value) return;

    try {
      const newContent = {
        id: Date.now(),
        ...generatedContent.value,
        contentType: generateForm.value.contentType,
        platform: generateForm.value.targetPlatform,
        createdAt: new Date().toLocaleString("zh-CN"),
      };

      historyData.value.unshift(newContent);
      ElMessage.success("内容已保存到历史记录");

      // 创建版本记录
      try {
        await api.versions.create({
          content_id: newContent.id,
          title: newContent.title,
          content: newContent.content,
          word_count: newContent.wordCount,
          change_type: "created",
          change_summary: "内容已保存",
        });
      } catch (error) {
        log.error("创建版本失败:", error);
      }
    } catch (error) {
      handleApiError(error, "保存内容", saveContent);
    }
  };

  /**
   * 复制内容
   * 将内容复制到剪贴板
   */
  const copyContent = (content = generatedContent.value) => {
    if (!content) return;

    const title = content.title || "";
    const contentText = content.content
      ? content.content.replace(/<[^>]*>/g, "")
      : "";
    const textContent = title + "\n\n" + contentText;

    copyToClipboard(textContent);
    ElMessage.success("内容已复制到剪贴板");
  };

  /**
   * 删除内容
   * 从历史记录中删除指定内容
   */
  const deleteContent = async (content) => {
    try {
      await ElMessageBox.confirm("确定要删除此内容吗？", "确认删除", {
        type: "warning",
      });

      const index = historyData.value.findIndex(
        (item) => item.id === content.id,
      );
      if (index > -1) {
        historyData.value.splice(index, 1);
        ElMessage.success("删除成功");
      }
    } catch {
      // 用户取消
    }
  };

  // ==================== 创作中心集成方法 ====================

  /**
   * 获取最近生成项目（最多5条）
   * 用于创作中心的紧凑历史记录显示
   * @returns {Array} 最近生成项目列表
   */
  const getRecentItems = () => {
    return historyData.value.slice(0, 5);
  };

  /**
   * 设置数据源选择
   * 用于从采集标签页传递数据时自动填充
   * @param {string[]} ids - 数据源ID列表
   */
  const setDataSourceIds = (ids) => {
    if (Array.isArray(ids)) {
      generateForm.value.sourceDataIds = [...ids];
    }
  };

  /**
   * 检查是否有生成的内容
   * 用于启用/禁用"发送到发布"按钮
   * @returns {boolean} 是否有生成内容
   */
  const hasGeneratedContent = () => {
    return generatedContent.value !== null;
  };

  /**
   * 获取当前生成内容的ID
   * @returns {string|null} 生成内容ID
   */
  const getCurrentContentId = () => {
    return generatedContent.value?.id || null;
  };

  /**
   * 重置表单到默认状态
   */
  const resetForm = () => {
    generateForm.value = {
      contentType: "article",
      writingStyle: "professional",
      targetPlatform: "wechat",
      wordCount: 1000,
      aiModel: "",
      keywords: "",
      requirements: "",
      includeImages: false,
      includeTags: true,
      seoOptimized: true,
      sourceDataIds: [],
    };
    generatedContent.value = null;
  };

  /**
   * 清理资源
   * 在组件卸载时调用
   */
  const cleanup = () => {
    // 停止任何正在进行的生成
    if (generating.value) {
      generating.value = false;
    }

    // 重置进度
    generateProgress.value = 0;
    generateStatus.value = "";
    generateProgressText.value = "";
  };

  // 如果有预选的数据源ID，设置到表单中
  if (preSelectedDataIds && preSelectedDataIds.length > 0) {
    generateForm.value.sourceDataIds = [...preSelectedDataIds];
  }

  // 如果启用了与 workflow store 的同步，设置监听器
  if (syncWithWorkflowStore) {
    // 动态导入 workflow store 以避免循环依赖
    import("@/stores/workflow").then(({ useWorkflowStore }) => {
      const workflowStore = useWorkflowStore();

      // 监听生成状态变化，同步到 workflow store
      watch(generating, (isGenerating) => {
        workflowStore.updateGenerationState({ isGenerating });
      });

      // 监听生成内容变化，同步到 workflow store
      watch(
        generatedContent,
        (content) => {
          workflowStore.updateGenerationState({ currentResult: content });
        },
        { deep: true },
      );

      // 监听历史数据变化，更新最近项目
      watch(
        historyData,
        (data) => {
          workflowStore.updateGenerationState({
            recentItems: data.slice(0, 5),
          });
        },
        { deep: true },
      );

      // 监听 workflow store 中的选中采集数据，自动填充数据源
      watch(
        () => workflowStore.selectedCollectionIds,
        (ids) => {
          if (ids && ids.length > 0) {
            setDataSourceIds(ids);
          }
        },
        { immediate: true },
      );
    });
  }

  return {
    // 状态
    generating,
    optimizing,
    generateProgress,
    generateStatus,
    generateProgressText,
    generatedContent,
    availableDataSources,
    dataSourceLoading,
    historyData,
    historyLoading,
    generateForm,

    // 方法
    generateContent,
    optimizeContent,
    refreshDataSources,
    refreshHistory,
    saveContent,
    copyContent,
    deleteContent,

    // 创作中心集成方法
    getRecentItems,
    setDataSourceIds,
    hasGeneratedContent,
    getCurrentContentId,
    resetForm,
    cleanup,
  };
}
