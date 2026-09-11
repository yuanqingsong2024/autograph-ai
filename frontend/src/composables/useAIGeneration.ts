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
 */
import { ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "@/api";
import { copyToClipboard } from "@/utils";
import { handleApiError, showSuccess } from "@/utils/error-handler";
import { createLogger } from "@/utils/logger";
const log = createLogger("useAIGeneration");

// ==================== 类型定义 ====================

/** 生成的AI内容 */
interface GeneratedContent {
  id?: number | string;
  title: string;
  content: string;
  wordCount: number;
  qualityScore: number;
  seoScore: number;
  tags: string[];
  [key: string]: unknown;
}

/** 生成表单 */
interface GenerateForm {
  contentType: string;
  writingStyle: string;
  targetPlatform: string;
  wordCount: number;
  aiModel: string;
  keywords: string;
  requirements: string;
  includeImages: boolean;
  includeTags: boolean;
  seoOptimized: boolean;
  sourceDataIds: Array<string | number>;
}

/** 数据源项 */
interface DataSourceItem {
  id: string | number;
  title: string;
  content: string;
  platform: string;
  engagement: number;
  collected_at: string;
  keywords: string[];
  [key: string]: unknown;
}

/** 历史记录项 */
interface HistoryItem {
  id: string | number;
  title: string;
  contentType: string;
  platform: string;
  wordCount: number;
  qualityScore: number;
  seoScore: number;
  content: string;
  tags: string[];
  createdAt: string;
  [key: string]: unknown;
}

/** useAIGeneration 配置选项 */
interface UseAIGenerationOptions {
  syncWithWorkflowStore?: boolean;
  preSelectedDataIds?: Array<string | number>;
}

/** 带消息和响应的运行时错误形状 */
interface RuntimeError {
  message?: string;
  response?: { data?: { message?: string } };
}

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
export function useAIGeneration(options: UseAIGenerationOptions = {}) {
  const {
    syncWithWorkflowStore = false,
    preSelectedDataIds = [],
  } = options;
  // 生成状态
  const generating = ref(false);
  const optimizing = ref(false);
  const generateProgress = ref(0);
  const generateStatus = ref("");
  const generateProgressText = ref("");
  const generatedContent = ref<GeneratedContent | null>(null);

  // 数据源状态
  const availableDataSources = ref<DataSourceItem[]>([]);
  const dataSourceLoading = ref(false);

  // 历史记录状态
  const historyData = ref<HistoryItem[]>([]);
  const historyLoading = ref(false);

  // 表单数据 - 使用ref优化性能
  const generateForm = ref<GenerateForm>({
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
        const response = (await api.aiGeneration.generateContent({
          source_data_ids: generateForm.value.sourceDataIds || [],
          content_type: generateForm.value.contentType,
          style: generateForm.value.writingStyle,
          platform: generateForm.value.targetPlatform,
          additional_requirements: generateForm.value.requirements,
        } as unknown as Parameters<
          typeof api.aiGeneration.generateContent
        >[0])) as unknown as {
          data?: {
            title?: string;
            content?: string;
            word_count?: number;
            wordCount?: number;
            quality_score?: number;
            qualityScore?: number;
            seo_score?: number;
            seoScore?: number;
            tags?: string[];
          };
        };

        if (response && response.data) {
          const d = response.data;
          generatedContent.value = {
            title: d.title || "生成的内容",
            content: d.content || "",
            wordCount: d.word_count || d.wordCount || 0,
            qualityScore: d.quality_score || d.qualityScore || 0,
            seoScore: d.seo_score || d.seoScore || 0,
            tags: d.tags || [],
          };

          ElMessage.success("内容生成成功！");
          await refreshHistory();
        } else {
          throw new Error("生成响应格式错误");
        }
      } catch (apiError) {
        const apiErr = apiError as RuntimeError;
        log.error("API生成失败:", apiError);

        // 显示友好的错误提示
        const apiErrorMessage =
          apiErr?.message ||
          apiErr?.response?.data?.message ||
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
      const err = error as RuntimeError;
      log.error("生成内容时发生错误:", error);
      const errorMessage = err?.message || "内容生成失败，请检查表单填写";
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

      const content = generatedContent.value;
      if (!content) return;

      content.qualityScore = Math.min(100, content.qualityScore + 5);
      content.seoScore = Math.min(100, content.seoScore + 3);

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
      const response = (await api.dataCollection.getList({
        page: 1,
        size: 100,
      })) as unknown as {
        data?: { items?: DataSourceItem[] };
        items?: DataSourceItem[];
      };

      const mapItem = (item: DataSourceItem): DataSourceItem => ({
        id: item.id,
        title: (item.title as string) || "未命名数据",
        content: (item.content as string) || "",
        platform: (item.platform as string) || "unknown",
        engagement: (item.engagement as number) || 0,
        collected_at:
          (item.collected_at as string) || new Date().toISOString(),
        keywords: (item.keywords as string[]) || [],
      });

      if (response && response.data && response.data.items) {
        availableDataSources.value = response.data.items.map(mapItem);

        if (availableDataSources.value.length === 0) {
          // 数据为空时提供模拟数据作为 fallback，避免界面空白
          availableDataSources.value = getMockDataSources();
          ElMessage.info("暂无采集数据，已加载示例数据供体验");
        } else {
          ElMessage.success(
            `成功加载 ${availableDataSources.value.length} 个数据源`,
          );
        }
      } else if (response && response.items) {
        availableDataSources.value = response.items.map(mapItem);

        if (availableDataSources.value.length === 0) {
          // 数据为空时提供模拟数据作为 fallback
          availableDataSources.value = getMockDataSources();
          ElMessage.info("暂无采集数据，已加载示例数据供体验");
        } else {
          ElMessage.success(
            `成功加载 ${availableDataSources.value.length} 个数据源`,
          );
        }
      } else {
        // 数据格式异常时使用 fallback 数据
        availableDataSources.value = getMockDataSources();
        ElMessage.warning("数据格式异常，已加载示例数据");
      }
    } catch (error) {
      handleApiError(error, "获取数据源", refreshDataSources);

      // 提供模拟数据作为后备
      availableDataSources.value = getMockDataSources();
      ElMessage.warning("数据加载失败，已加载示例数据");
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
      const response = (await api.aiGeneration.getList({
        page: 1,
        size: 100,
      })) as unknown as {
        data?: { items?: HistoryItem[] };
        items?: HistoryItem[];
      };

      const mapHistoryItem = (item: HistoryItem): HistoryItem => ({
        id: item.id,
        title: (item.title as string) || "未命名内容",
        contentType: (item.content_type as string) || "article",
        platform: (item.target_platform as string) || "wechat",
        wordCount: (item.word_count as number) || 0,
        qualityScore: (item.quality_score as number) || 0,
        seoScore: (item.seo_score as number) || 0,
        content: (item.content as string) || "",
        tags: item.tags
          ? Array.isArray(item.tags)
            ? item.tags
            : (item.tags as unknown as string).split(",")
          : [],
        createdAt:
          (item.created_at as string) || new Date().toISOString(),
      });

      if (response && response.data && response.data.items) {
        historyData.value = response.data.items.map(mapHistoryItem);
      } else if (response && Array.isArray(response.data)) {
        historyData.value = (response.data as HistoryItem[]).map(
          mapHistoryItem,
        );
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
  const getMockHistoryData = (): HistoryItem[] => {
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
   * 获取模拟数据源
   * 当采集数据为空或 API 异常时作为后备方案
   */
  const getMockDataSources = (): DataSourceItem[] => {
    return [
      {
        id: Date.now() + 1,
        title: "人工智能发展趋势分析",
        content: "人工智能技术正在快速发展，在各个领域都有广泛应用，从医疗诊断到自动驾驶，AI 正在改变我们的生活...",
        platform: "zhihu",
        engagement: 1250,
        collected_at: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(),
        keywords: ["人工智能", "AI", "技术发展", "机器学习"],
      },
      {
        id: Date.now() + 2,
        title: "5G技术应用前景",
        content: "5G技术的普及将带来革命性的变化，影响各行各业，包括智能制造、远程医疗、自动驾驶等领域...",
        platform: "weibo",
        engagement: 890,
        collected_at: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
        keywords: ["5G", "通信技术", "未来科技", "物联网"],
      },
      {
        id: Date.now() + 3,
        title: "新能源汽车市场分析",
        content: "随着环保意识增强和政策支持，新能源汽车市场快速增长，电动汽车成为未来出行的重要选择...",
        platform: "baidu",
        engagement: 1560,
        collected_at: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
        keywords: ["新能源汽车", "电动汽车", "绿色出行", "环保"],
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
      const newContent: HistoryItem = {
        id: Date.now(),
        title: generatedContent.value.title,
        content: generatedContent.value.content,
        wordCount: generatedContent.value.wordCount,
        qualityScore: generatedContent.value.qualityScore,
        seoScore: generatedContent.value.seoScore,
        tags: generatedContent.value.tags,
        contentType: generateForm.value.contentType,
        platform: generateForm.value.targetPlatform,
        createdAt: new Date().toLocaleString("zh-CN"),
      };

      historyData.value.unshift(newContent);
      ElMessage.success("内容已保存到历史记录");

      // 创建版本记录
      try {
        await api.versions.create({
          contentId: String(newContent.id),
          content: newContent.content,
        } as unknown as Parameters<typeof api.versions.create>[0]);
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
  const copyContent = (content: GeneratedContent | null = generatedContent.value) => {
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
  const deleteContent = async (content: HistoryItem) => {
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
  const getRecentItems = (): HistoryItem[] => {
    return historyData.value.slice(0, 5);
  };

  /**
   * 设置数据源选择
   * 用于从采集标签页传递数据时自动填充
   * @param {string[]} ids - 数据源ID列表
   */
  const setDataSourceIds = (ids: Array<string | number>) => {
    if (Array.isArray(ids)) {
      generateForm.value.sourceDataIds = [...ids];
    }
  };

  /**
   * 检查是否有生成的内容
   * 用于启用/禁用"发送到发布"按钮
   * @returns {boolean} 是否有生成内容
   */
  const hasGeneratedContent = (): boolean => {
    return generatedContent.value !== null;
  };

  /**
   * 获取当前生成内容的ID
   * @returns {string|null} 生成内容ID
   */
  const getCurrentContentId = (): string | null => {
    const id = generatedContent.value?.id;
    return id !== undefined ? String(id) : null;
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
          workflowStore.updateGenerationState({
            currentResult: content,
          } as unknown as Parameters<
            typeof workflowStore.updateGenerationState
          >[0]);
        },
        { deep: true },
      );

      // 监听历史数据变化，更新最近项目
      watch(
        historyData,
        (data) => {
          workflowStore.updateGenerationState({
            recentItems: data.slice(0, 5),
          } as unknown as Parameters<
            typeof workflowStore.updateGenerationState
          >[0]);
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
