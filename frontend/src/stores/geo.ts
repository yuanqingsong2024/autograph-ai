/**
 * GEO（生成式引擎优化）Store
 *
 * 管理 GEO 分析、平台列表、多平台对比等共享状态。
 */
import { defineStore } from "pinia";
import { ref, computed } from "vue";
import { ElMessage } from "element-plus";
import api from "@/api";
import { createLogger } from "@/utils/logger";
import { handleApiError } from "@/utils/error-handler";
import type {
  GEOPlatform,
  GEOAnalysisResult
} from "@/api/modules/geo";
import { geoApi as geo } from "@/api/modules/geo";
import { saveAs } from "@/utils/download";

const log = createLogger("geo");

export const useGeoStore = defineStore("geo", () => {
  // ==================== State ====================
  const analyzeResult = ref<GEOAnalysisResult | null>(null);
  const platforms = ref<GEOPlatform[]>([]);
  const selectedPlatforms = ref<string[]>(["doubao", "chatgpt", "claude", "gemini"]);
  const compareResults = ref<Array<{
    platform: string;
    name: string;
    score: number;
    grade: string;
    fit: string;
  }>>([]);

  // 品牌监控状态
  const monitoredBrands = ref<Array<{ brand_name: string; mention_count: number; last_update: string }>>([]);
  const currentBrandMentions = ref<any[]>([]);
  const currentBrandStats = ref<any>(null);

  const loadingAnalyze = ref(false);
  const loadingPlatforms = ref(false);
  const loadingCompare = ref(false);
  const loadingBrands = ref(false);
  const loadingMentions = ref(false);
  const loadingReport = ref(false);

  const error = ref<string | null>(null);

  // ==================== Getters ====================
  const hasAnalyzeResult = computed(() => analyzeResult.value !== null);

  const domesticPlatforms = computed(() =>
    platforms.value.filter(p => p.category === "国内")
  );

  const internationalPlatforms = computed(() =>
    platforms.value.filter(p => p.category === "国际")
  );

  const essentialPlatforms = computed(() =>
    platforms.value.filter(p => p.tier === "essential")
  );

  // ==================== Actions ====================

  /**
   * 获取支持的 AI 平台列表
   */
  async function fetchPlatforms(): Promise<void> {
    if (platforms.value.length > 0) return; // 缓存

    loadingPlatforms.value = true;
    error.value = null;
    try {
      const response = await api.geo.getPlatforms() as unknown as {
        success: boolean;
        data?: { platforms: GEOPlatform[] };
        message?: string;
      };
      if (response?.success && response.data?.platforms) {
        // 后端返回 region 字段，补充 category（国内/国际）供 UI 分类过滤
        platforms.value = response.data.platforms.map((p) => ({
          ...p,
          category: p.category || (p.region === "CN" ? "国内" : "国际"),
        }));
      } else {
        throw new Error(response?.message || "获取平台列表失败");
      }
    } catch (err) {
      log.error("[GeoStore] 获取平台列表失败:", err);
      error.value = (err as Error).message || "获取平台列表失败";
      // 使用默认平台列表作为后备
      platforms.value = getDefaultPlatforms();
    } finally {
      loadingPlatforms.value = false;
    }
  }

  /**
   * GEO 内容分析
   */
  async function runAnalyze(params: {
    content: string;
    title?: string;
    platform?: string;
    content_type?: string;
  }): Promise<boolean> {
    if (!params.content?.trim()) {
      ElMessage.warning("请输入要分析的内容");
      return false;
    }

    loadingAnalyze.value = true;
    error.value = null;
    try {
      const response = await api.geo.analyze({
        content: params.content,
        title: params.title,
        platform: params.platform,
        content_type: params.content_type as 'article' | 'tutorial' | 'news' | 'product' | 'faq' | 'other' | undefined,
      }) as unknown as {
        success: boolean;
        data?: GEOAnalysisResult;
        message?: string;
      };
      if (response?.success && response.data) {
        analyzeResult.value = response.data;
        return true;
      }
      throw new Error(response?.message || "GEO 分析失败");
    } catch (err) {
      log.error("[GeoStore] GEO 分析失败:", err);
      error.value = (err as Error).message || "GEO 分析失败";
      handleApiError(err as Error, "GEO 内容分析");
      return false;
    } finally {
      loadingAnalyze.value = false;
    }
  }

  /**
   * 多平台对比分析
   */
  async function runCompare(content: string, platformIds: string[]): Promise<boolean> {
    if (!content?.trim()) {
      ElMessage.warning("请输入要分析的内容");
      return false;
    }

    if (platformIds.length === 0) {
      ElMessage.warning("请选择至少一个目标平台");
      return false;
    }

    loadingCompare.value = true;
    error.value = null;
    try {
      const response = await api.geo.compare(content, platformIds) as unknown as {
        success: boolean;
        data?: {
          results: Array<{
            platform: string;
            name: string;
            score: number;
            grade: string;
            fit: string;
          }>;
          summary: string;
        };
        message?: string;
      };
      if (response?.success && response.data?.results) {
        compareResults.value = response.data.results;
        return true;
      }
      throw new Error(response?.message || "平台对比失败");
    } catch (err) {
      log.error("[GeoStore] 平台对比失败:", err);
      error.value = (err as Error).message || "平台对比失败";
      handleApiError(err as Error, "多平台对比");
      return false;
    } finally {
      loadingCompare.value = false;
    }
  }

  /**
   * 重置分析结果
   */
  function resetResult(): void {
    analyzeResult.value = null;
    compareResults.value = [];
    error.value = null;
  }

  /**
   * 切换平台选择
   */
  function togglePlatform(platformId: string): void {
    const index = selectedPlatforms.value.indexOf(platformId);
    if (index > -1) {
      selectedPlatforms.value.splice(index, 1);
    } else {
      selectedPlatforms.value.push(platformId);
    }
  }

  // ==================== 报告生成 Actions ====================

  /**
   * 生成 PDF 报告
   */
  async function generatePdfReport(params: {
    content: string;
    title?: string;
    content_type?: string;
    platform?: string;
  }): Promise<boolean> {
    loadingReport.value = true;
    error.value = null;
    try {
      const blob = await api.geo.generatePdfReport(params) as unknown as Blob;
      const filename = `geo_report_${Date.now()}.pdf`;
      saveAs(blob, filename);
      ElMessage.success("PDF 报告已生成并下载");
      return true;
    } catch (err) {
      log.error("[GeoStore] PDF 报告生成失败:", err);
      error.value = (err as Error).message || "PDF 报告生成失败";
      handleApiError(err as Error, "PDF 报告生成");
      return false;
    } finally {
      loadingReport.value = false;
    }
  }

  /**
   * 获取详细分析报告（JSON）
   */
  async function fetchDetailedReport(params: {
    content: string;
    title?: string;
    content_type?: string;
    platform?: string;
    include_raw_data?: boolean;
  }): Promise<any | null> {
    loadingReport.value = true;
    error.value = null;
    try {
      const response = await api.geo.getDetailedReport(params) as unknown as {
        success: boolean;
        data?: any;
        message?: string;
      };
      if (response?.success && response.data) {
        return response.data;
      }
      throw new Error(response?.message || "获取详细报告失败");
    } catch (err) {
      log.error("[GeoStore] 获取详细报告失败:", err);
      error.value = (err as Error).message || "获取详细报告失败";
      handleApiError(err as Error, "获取详细报告");
      return null;
    } finally {
      loadingReport.value = false;
    }
  }

  /**
   * 获取内容类型模板
   */
  async function fetchReportTemplate(contentType: string): Promise<any | null> {
    loadingReport.value = true;
    error.value = null;
    try {
      const response = await api.geo.getReportTemplate({ content_type: contentType }) as unknown as {
        success: boolean;
        data?: any;
        message?: string;
      };
      if (response?.success && response.data) {
        return response.data;
      }
      throw new Error(response?.message || "获取模板失败");
    } catch (err) {
      log.error("[GeoStore] 获取模板失败:", err);
      error.value = (err as Error).message || "获取模板失败";
      handleApiError(err as Error, "获取模板");
      return null;
    } finally {
      loadingReport.value = false;
    }
  }

  // ==================== 品牌监控 Actions ====================

  /**
   * 获取监控的品牌列表
   */
  async function fetchMonitoredBrands(): Promise<void> {
    loadingBrands.value = true;
    error.value = null;
    try {
      const response = await api.geo.listMonitoredBrands() as unknown as {
        success: boolean;
        data?: { brands: any[] };
        message?: string;
      };
      if (response?.success && response.data?.brands) {
        monitoredBrands.value = response.data.brands;
      }
    } catch (err) {
      log.error("[GeoStore] 获取品牌列表失败:", err);
    } finally {
      loadingBrands.value = false;
    }
  }

  /**
   * 获取品牌提及记录
   */
  async function fetchBrandMentions(
    brandName: string,
    platform?: string
  ): Promise<void> {
    loadingMentions.value = true;
    try {
      const response = await api.geo.getBrandMentions({
        brand_name: brandName,
      }) as unknown as {
        success: boolean;
        data?: { mentions: any[] };
        message?: string;
      };
      if (response?.success && response.data?.mentions) {
        currentBrandMentions.value = response.data.mentions;
      }
    } catch (err) {
      log.error("[GeoStore] 获取品牌提及失败:", err);
    } finally {
      loadingMentions.value = false;
    }
  }

  /**
   * 获取品牌统计
   */
  async function fetchBrandStats(brandName: string): Promise<void> {
    try {
      const response = await api.geo.getBrandStats({
        brand_name: brandName,
      }) as unknown as {
        success: boolean;
        data?: any;
        message?: string;
      };
      if (response?.success && response.data) {
        currentBrandStats.value = response.data;
      }
    } catch (err) {
      log.error("[GeoStore] 获取品牌统计失败:", err);
    }
  }

  /**
   * 添加品牌提及记录
   */
  async function addBrandMention(params: {
    brand_name: string;
    platform: string;
    mention_type?: string;
    context?: string;
    source_url?: string;
    sentiment?: string;
  }): Promise<boolean> {
    try {
      const response = await api.geo.addBrandMention(params) as unknown as {
        success: boolean;
        message?: string;
      };
      if (response?.success) {
        ElMessage.success("品牌提及记录添加成功");
        // 刷新列表
        await fetchMonitoredBrands();
        await fetchBrandMentions(params.brand_name);
        return true;
      }
      ElMessage.error(response?.message || "添加失败");
      return false;
    } catch (err) {
      log.error("[GeoStore] 添加品牌提及失败:", err);
      handleApiError(err as Error, "添加品牌提及");
      return false;
    }
  }

  /**
   * 删除品牌提及记录
   */
  async function deleteBrandMention(
    mentionId: number,
    brandName: string
  ): Promise<boolean> {
    try {
      const response = await api.geo.deleteBrandMention({
        brand_id: 0,
        mention_id: mentionId,
      }) as unknown as {
        success: boolean;
        message?: string;
      };
      if (response?.success) {
        ElMessage.success("删除成功");
        // 刷新列表
        await fetchBrandMentions(brandName);
        return true;
      }
      return false;
    } catch (err) {
      log.error("[GeoStore] 删除品牌提及失败:", err);
      handleApiError(err as Error, "删除品牌提及");
      return false;
    }
  }

  /**
   * 默认平台列表（API 不可用时使用）
   */
  function getDefaultPlatforms(): GEOPlatform[] {
    return [
      { id: "doubao", name: "豆包", provider: "字节跳动", description: "字节跳动大模型", category: "国内", tier: "essential", region: "CN" },
      { id: "deepseek", name: "DeepSeek", provider: "深度求索", description: "专注通用人工智能", category: "国内", tier: "essential", region: "CN" },
      { id: "chatgpt", name: "ChatGPT", provider: "OpenAI", description: "全球领先的 AI 对话助手", category: "国际", tier: "essential", region: "GLOBAL" },
      { id: "claude", name: "Claude", provider: "Anthropic", description: "安全且有能力的 AI 助手", category: "国际", tier: "essential", region: "GLOBAL" },
      { id: "gemini", name: "Gemini", provider: "Google", description: "Google 下一代 AI 模型", category: "国际", tier: "essential", region: "GLOBAL" },
      { id: "perplexity", name: "Perplexity", provider: "Perplexity AI", description: "AI 搜索引擎", category: "国际", tier: "recommended", region: "GLOBAL" },
      { id: "kimi", name: "Kimi", provider: "月之暗面", description: "支持超长上下文的大模型", category: "国内", tier: "recommended", region: "CN" },
      { id: "wenxin", name: "文心一言", provider: "百度", description: "百度大语言模型", category: "国内", tier: "recommended", region: "CN" },
      { id: "qwen", name: "通义千问", provider: "阿里", description: "阿里云大模型", category: "国内", tier: "recommended", region: "CN" },
      { id: "yuanbao", name: "腾讯元宝", provider: "腾讯", description: "腾讯混元大模型", category: "国内", tier: "recommended", region: "CN" },
    ];
  }

  return {
    // State
    analyzeResult,
    platforms,
    selectedPlatforms,
    compareResults,
    monitoredBrands,
    currentBrandMentions,
    currentBrandStats,
    loadingAnalyze,
    loadingPlatforms,
    loadingCompare,
    loadingBrands,
    loadingMentions,
    loadingReport,
    error,

    // Getters
    hasAnalyzeResult,
    domesticPlatforms,
    internationalPlatforms,
    essentialPlatforms,

    // Actions
    fetchPlatforms,
    runAnalyze,
    runCompare,
    resetResult,
    togglePlatform,
    getDefaultPlatforms,

    // Brand Actions
    fetchMonitoredBrands,
    fetchBrandMentions,
    fetchBrandStats,
    addBrandMention,
    deleteBrandMention,

    // Report Actions
    generatePdfReport,
    fetchDetailedReport,
    fetchReportTemplate,
  };
});
