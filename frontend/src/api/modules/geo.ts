/**
 * GEO AI 内容分析 API 模块
 *
 * 支持 14 个主流 AI 平台的适配度分析，包括：
 * - 国内平台：豆包、文心一言、Kimi、通义千问、腾讯元宝、讯飞星火、天工 AI、海螺 AI、秘塔搜索、DeepSeek
 * - 国际平台：ChatGPT、Claude、Gemini、Perplexity
 */
import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

// ============================================================================
// 类型定义
// ============================================================================

/** AI 平台配置 */
export interface AIPlatformConfig {
  id: string;
  name: string;
  region: "CN" | "GLOBAL";
  icon?: string;
  category?: string; // '国内' | '国际'
  provider?: string; // 提供方
  description?: string; // 平台描述
  weights: {
    entity: number;
    structure: number;
    citation: number;
    readability: number;
  };
  prefers: string[];
  features?: string[];
}

/** GEO 分析请求 */
export interface GEOAnalyzeRequest {
  content: string;
  title?: string;
  platform?: string;
  target_platform?: string;
  content_type?: "article" | "tutorial" | "news" | "product" | "faq" | "other";
  analysis_depth?: "basic" | "standard" | "deep";
}

/** GEO 分析响应 */
export interface GEOResponse {
  success: boolean;
  data: {
    overall_score: number;
    platform_scores: PlatformScore[];
    entity_analysis: EntityAnalysis;
    structure_analysis: StructureAnalysis;
    suggestions: Suggestion[];
  };
}

/** 平台得分 */
export interface PlatformScore {
  platform_id: string;
  name: string;
  score: number;
  fit: "high" | "medium" | "low";
  region: "CN" | "GLOBAL";
  prefers: string[];
  tips: string[];
}

/** 实体分析 */
export interface EntityAnalysis {
  score: number;
  entities: {
    type: string;
    value: string;
    count: number;
  }[];
  total_entities: number;
  type_coverage: number;
  density: number;
}

/** 结构分析 */
export interface StructureAnalysis {
  score: number;
  has_title: boolean;
  has_hierarchy: boolean;
  has_lists: boolean;
  has_code: boolean;
  has_images: boolean;
  has_tables: boolean;
  avg_heading_length: number;
  issues: string[];
  headings?: { h1?: number; h2?: number; h3?: number };
  lists?: number;
}

/** 优化建议 */
export interface Suggestion {
  type: string;
  priority: "high" | "medium" | "low";
  category: string;
  message: string;
  title?: string; // 建议标题
  description?: string; // 建议描述
  action: string;
  impact?: string;
  example?: string; // 单个示例
  examples?: string[]; // 示例列表
}

// ============================================================================
// 平台配置（14 个平台，所有 ID 均唯一）
// ============================================================================

/** 支持的 AI 平台列表 */
export const AI_PLATFORMS: AIPlatformConfig[] = [
  // ----- 国内主流 AI 助手 -----
  {
    id: "doubao",
    name: "豆包",
    category: "国内",
    provider: "字节跳动",
    description: "字节跳动推出的智能助手，支持对话、写作、翻译等",
    region: "CN",
    icon: "🍅",
    weights: { entity: 0.35, structure: 0.3, citation: 0.2, readability: 0.15 },
    prefers: ["列表", "简洁表达", "实用建议"],
    features: ["智能问答", "内容创作", "学习助手"],
  },
  {
    id: "wenxin",
    name: "文心一言",
    category: "国内",
    provider: "百度",
    description: "百度推出的生成式 AI 产品，支持文学创作、商业文案等",
    region: "CN",
    icon: "🖌️",
    weights: {
      entity: 0.35,
      structure: 0.25,
      citation: 0.25,
      readability: 0.15,
    },
    prefers: ["中文语境", "结构化", "文化背景"],
    features: ["中文创作", "知识问答", "文案撰写"],
  },
  {
    id: "kimi",
    name: "Kimi",
    category: "国内",
    provider: "月之暗面",
    description: "支持超长上下文的国产大模型，可处理 20 万字长文",
    region: "CN",
    icon: "🌙",
    weights: { entity: 0.3, readability: 0.3, citation: 0.25, structure: 0.15 },
    prefers: ["长文本", "详细分析", "深度解读"],
    features: ["超长上下文", "文件阅读", "联网搜索"],
  },
  {
    id: "qwen",
    name: "通义千问",
    category: "国内",
    provider: "阿里云",
    description: "阿里云推出的大语言模型，支持多轮对话和代码生成",
    region: "CN",
    icon: "🔮",
    weights: { entity: 0.3, citation: 0.3, structure: 0.2, readability: 0.2 },
    prefers: ["技术内容", "逻辑清晰", "代码示例"],
    features: ["技术问答", "代码助手", "创意写作"],
  },
  {
    id: "yuanbao",
    name: "腾讯元宝",
    category: "国内",
    provider: "腾讯",
    description: "腾讯推出的 AI 智能助手，集成微信生态能力",
    region: "CN",
    icon: "💎",
    weights: { entity: 0.3, citation: 0.25, structure: 0.25, readability: 0.2 },
    prefers: ["腾讯生态", "时效性", "社交属性"],
    features: ["微信生态", "腾讯文档", "智能搜索"],
  },
  {
    id: "spark",
    name: "讯飞星火",
    category: "国内",
    provider: "科大讯飞",
    description: "科大讯飞推出的认知大模型，支持语音交互",
    region: "CN",
    icon: "✨",
    weights: { entity: 0.3, citation: 0.25, structure: 0.25, readability: 0.2 },
    prefers: ["语音交互", "知识问答", "行业专业"],
    features: ["语音识别", "行业报告", "智能客服"],
  },
  {
    id: "tiangong",
    name: "天工 AI",
    category: "国内",
    provider: "昆仑万维",
    description: "昆仑万维推出的国产大语言模型，擅长搜索增强",
    region: "CN",
    icon: "🏛️",
    weights: { entity: 0.3, citation: 0.3, structure: 0.2, readability: 0.2 },
    prefers: ["搜索增强", "智能写作", "知识图谱"],
    features: ["AI 搜索", "知识图谱", "内容创作"],
  },
  {
    id: "metaso",
    name: "秘塔搜索",
    category: "国内",
    provider: "秘塔科技",
    description: "AI 搜索引擎，擅长学术搜索和信息聚合",
    region: "CN",
    icon: "🔍",
    weights: { entity: 0.35, citation: 0.3, structure: 0.2, readability: 0.15 },
    prefers: ["学术引用", "数据支撑", "信息来源"],
    features: ["学术搜索", "信息聚合", "知识整理"],
  },
  {
    id: "claude",
    name: "Claude",
    category: "国内",
    provider: "深度求索",
    description: "专注于深度推理和技术领域的国产大模型",
    region: "CN",
    icon: "🔭",
    weights: { entity: 0.3, citation: 0.3, structure: 0.2, readability: 0.2 },
    prefers: ["数据支撑", "逻辑清晰", "深度推理"],
    features: ["深度推理", "代码能力", "数学解题"],
  },
  // ----- 国际主流 AI 助手 -----
  {
    id: "chatgpt",
    name: "ChatGPT",
    category: "国际",
    provider: "OpenAI",
    description: "OpenAI 开发的对话 AI 模型，支持多模态交互",
    region: "GLOBAL",
    icon: "🤖",
    weights: { entity: 0.25, citation: 0.3, readability: 0.25, structure: 0.2 },
    prefers: ["结构化", "数据引用", "实用示例"],
    features: ["通用对话", "代码编写", "内容创作"],
  },
  {
    id: "claude",
    name: "Claude",
    category: "国际",
    provider: "Anthropic",
    description: "Anthropic 开发的 AI 助手，擅长分析和创意写作",
    region: "GLOBAL",
    icon: "🧠",
    weights: { entity: 0.3, readability: 0.3, citation: 0.25, structure: 0.15 },
    prefers: ["详细解释", "清晰逻辑", "深度分析"],
    features: ["长文本处理", "分析推理", "创意协作"],
  },
  {
    id: "gemini",
    name: "Gemini",
    category: "国际",
    provider: "Google",
    description: "Google 推出的多模态 AI 模型，集成 Google 生态",
    region: "GLOBAL",
    icon: "🌟",
    weights: { entity: 0.3, citation: 0.25, structure: 0.25, readability: 0.2 },
    prefers: ["多媒体", "结构化", "最新信息"],
    features: ["多模态", "Google 集成", "实时信息"],
  },
  {
    id: "perplexity",
    name: "Perplexity",
    category: "国际",
    provider: "Perplexity AI",
    description: "AI 驱动的答案引擎，提供实时信息溯源",
    region: "GLOBAL",
    icon: "🌐",
    weights: {
      entity: 0.35,
      citation: 0.35,
      structure: 0.15,
      readability: 0.15,
    },
    prefers: ["最新数据", "来源标注", "实时信息"],
    features: ["实时搜索", "来源追溯", "学术引用"],
  },
  {
    id: "youcom",
    name: "You.com",
    category: "国际",
    provider: "You.com",
    description: "个性化 AI 搜索引擎，支持知识整理",
    region: "GLOBAL",
    icon: "🔎",
    weights: { entity: 0.3, citation: 0.3, structure: 0.2, readability: 0.2 },
    prefers: ["搜索增强", "知识图谱", "个性化"],
    features: ["AI 搜索", "知识整理", "创意写作"],
  },
];

/** 平台分类 */
export const PLATFORM_CATEGORIES = {
  CN: {
    label: "🇨🇳 国内平台",
    platforms: AI_PLATFORMS.filter((p) => p.region === "CN"),
  },
  GLOBAL: {
    label: "🌍 国际平台",
    platforms: AI_PLATFORMS.filter((p) => p.region === "GLOBAL"),
  },
};

// ============================================================================
// API 函数
// ============================================================================

/**
 * GEO 内容分析
 */
export async function analyzeGEO(
  request: GEOAnalyzeRequest,
): Promise<GEOResponse> {
  const response = await axios.post(`${BASE_URL}/geo/analyze`, request);
  return response.data;
}

/**
 * 批量 GEO 分析
 */
export async function batchAnalyzeGEO(
  contents: string[],
  target_platform?: string,
  content_type?: string,
): Promise<GEOResponse[]> {
  const requests = contents.map((content) =>
    axios.post(`${BASE_URL}/geo/analyze`, {
      content,
      target_platform,
      content_type,
    }),
  );
  const responses = await Promise.all(requests);
  return responses.map((r) => r.data);
}

/**
 * 获取支持的平台列表
 */
export function getPlatforms() {
  return {
    all: AI_PLATFORMS,
    byCategory: PLATFORM_CATEGORIES,
    byId: (id: string) => AI_PLATFORMS.find((p) => p.id === id),
  };
}

/**
 * 根据地区筛选平台
 */
export function getPlatformsByRegion(region: "CN" | "GLOBAL" | "all") {
  if (region === "all") return AI_PLATFORMS;
  return AI_PLATFORMS.filter((p) => p.region === region);
}

/**
 * 获取平台推荐（基于内容特征）
 */
export function recommendPlatforms(
  analysis: GEOResponse["data"],
): PlatformScore[] {
  // 按得分排序
  const sorted = [...analysis.platform_scores].sort(
    (a, b) => b.score - a.score,
  );

  // 返回 Top 5
  return sorted.slice(0, 5);
}

/**
 * 生成平台对比报告
 */
export function generatePlatformComparison(analysis: GEOResponse["data"]) {
  const platforms = analysis.platform_scores;

  return {
    summary: {
      total: platforms.length,
      highFit: platforms.filter((p) => p.fit === "high").length,
      mediumFit: platforms.filter((p) => p.fit === "medium").length,
      lowFit: platforms.filter((p) => p.fit === "low").length,
    },
    topPlatforms: platforms.slice(0, 3),
    recommendedPlatforms: recommendPlatforms(analysis),
    regionStats: {
      CN: {
        avgScore: calculateRegionAvg(platforms, "CN"),
        count: platforms.filter((p) => p.region === "CN").length,
      },
      GLOBAL: {
        avgScore: calculateRegionAvg(platforms, "GLOBAL"),
        count: platforms.filter((p) => p.region === "GLOBAL").length,
      },
    },
  };
}

/**
 * 计算区域平均分
 */
function calculateRegionAvg(
  platforms: PlatformScore[],
  region: "CN" | "GLOBAL",
) {
  const regionPlatforms = platforms.filter((p) => p.region === region);
  if (regionPlatforms.length === 0) return 0;
  return (
    regionPlatforms.reduce((sum, p) => sum + p.score, 0) /
    regionPlatforms.length
  );
}

// ============================================================================
// GEO API 导出
// ============================================================================

export const geoApi = {
  analyze: analyzeGEO,
  batchAnalyze: batchAnalyzeGEO,
  getPlatforms: async () => {
    const response = await axios.get(`${BASE_URL}/geo/platforms`);
    return response.data;
  },
  getPlatformsByRegion,
  recommendPlatforms,
  generatePlatformComparison,
  optimizeLocal,
  optimizeAI,
  // 真实 HTTP（对接 backend/routers/geo.py；失败由 axios 抛出，禁止假成功）
  compare: async (content: string, platformIds: string[]) => {
    const platforms = (platformIds || []).filter(Boolean).join(",");
    const response = await axios.get(`${BASE_URL}/geo/compare`, {
      params: { content, platforms },
    });
    return response.data;
  },
  generatePdfReport: async (params: {
    content?: string;
    title?: string;
    content_type?: string;
    platform?: string;
    reportId?: number;
    format?: string;
  }) => {
    if (!params.content) {
      throw new Error("generatePdfReport requires content");
    }
    const response = await axios.post(
      `${BASE_URL}/geo/report/pdf`,
      {
        content: params.content,
        title: params.title || "",
        content_type: params.content_type || "article",
        platform: params.platform || undefined,
      },
      { responseType: "blob" },
    );
    return response.data as Blob;
  },
  getDetailedReport: async (params: {
    content?: string;
    title?: string;
    content_type?: string;
    platform?: string;
    include_raw_data?: boolean;
    reportId?: number;
  }) => {
    if (!params.content) {
      throw new Error("getDetailedReport requires content");
    }
    const response = await axios.post(`${BASE_URL}/geo/report/detailed`, {
      content: params.content,
      title: params.title || "",
      content_type: params.content_type || "article",
      platform: params.platform || undefined,
      include_raw_data: params.include_raw_data === true,
    });
    return response.data;
  },
  getReportTemplate: async (params: {
    reportId?: number;
    content_type?: string;
    contentType?: string;
  }) => {
    const contentType = params.content_type || params.contentType || "article";
    const response = await axios.get(
      `${BASE_URL}/geo/report/template/${encodeURIComponent(contentType)}`,
    );
    return response.data;
  },
  listMonitoredBrands: async () => {
    const response = await axios.get(`${BASE_URL}/geo/brand/list`);
    return response.data;
  },
  getBrandMentions: async (params: {
    brand_id?: number;
    brand_name?: string;
    platform?: string;
    limit?: number;
    offset?: number;
  }) => {
    if (!params.brand_name) {
      throw new Error("getBrandMentions requires brand_name");
    }
    const response = await axios.get(`${BASE_URL}/geo/brand/mentions`, {
      params: {
        brand_name: params.brand_name,
        platform: params.platform,
        limit: params.limit ?? 50,
        offset: params.offset ?? 0,
      },
    });
    return response.data;
  },
  getBrandStats: async (params: { brand_id?: number; brand_name?: string }) => {
    if (!params.brand_name) {
      throw new Error("getBrandStats requires brand_name");
    }
    const response = await axios.get(`${BASE_URL}/geo/brand/stats`, {
      params: { brand_name: params.brand_name },
    });
    return response.data;
  },
  addBrandMention: async (params: {
    brand_name: string;
    platform: string;
    mention_type?: string;
    context?: string;
    source_url?: string;
    sentiment?: string;
  }) => {
    const response = await axios.post(`${BASE_URL}/geo/brand/add`, {
      brand_name: params.brand_name,
      platform: params.platform,
      mention_type: params.mention_type || "direct",
      context: params.context || "",
      source_url: params.source_url || "",
    });
    return response.data;
  },
  deleteBrandMention: async (params: {
    brand_id?: number;
    mention_id: number;
  }) => {
    const response = await axios.delete(
      `${BASE_URL}/geo/brand/mentions/${params.mention_id}`,
    );
    return response.data;
  },
};

// ============================================================================
// 向后兼容的导出（保留）
// ============================================================================

/** GEO 平台类型（向后兼容） */
export interface GEOPlatform {
  id: string;
  name: string;
  category?: string;
  region: "CN" | "GLOBAL";
  tier?: string;
  provider?: string;
  description?: string;
  weights?: {
    entity: number;
    structure: number;
    citation: number;
    readability: number;
  };
  prefers?: string[];
  features?: string[];
}

/** GEO 分析结果（向后兼容） */
export interface GEOAnalysisResult {
  score: number;
  grade: string;
  summary: string;
  platform_scores: PlatformScore[];
  entity_score: EntityAnalysis;
  citation_score: any;
  structure_score: StructureAnalysis;
  readability_score: any;
  suggestions: Suggestion[];
}

// ============================================================================
// GEO 优化 API 函数
// ============================================================================

/** GEO 优化请求 */
export interface GEOOptimizeRequest {
  content: string;
  title?: string;
  target_platform?: string;
  mode?: "local" | "ai";
  enable_enhancement?: boolean;
}

/** GEO 优化结果（本地模式） */
export interface GEOOptimizationResult {
  original_score: number;
  optimized_score: number;
  improvement: number;
  suggestions: Suggestion[];
  before_after: {
    entity: { before: number; after: number; key_action: string };
    citation: { before: number; after: number; key_action: string };
    structure: { before: number; after: number; key_action: string };
    readability: { before: number; after: number; key_action: string };
  };
  platform_specific?: {
    platform: string;
    platform_name: string;
    tips: string[];
    priority_fixes: string[];
  };
  enhancement: EnhancementResult;
  analysis?: {
    entity_score?: { score: number; total_entities?: number };
    citation_score?: {
      score: number;
      faq_count?: number;
      data_references?: number;
      source_annotations?: number;
    };
    structure_score?: any;
    readability_score?: any;
  };
}

/** GEO AI 优化结果 */
export interface GEOAIOptimizationResult {
  original_score: number;
  optimized_score: number;
  improvement: number;
  optimized_content: string;
  analysis: {
    entity_score?: { score: number; total_entities?: number };
    citation_score?: {
      score: number;
      faq_count?: number;
      data_references?: number;
      source_annotations?: number;
    };
    structure_score?: any;
    readability_score?: any;
  };
  tokens_used: number;
  cost: number;
  model: string;
  enhancement: EnhancementResult;
}

/** 增强分析结果（所有新 GEO 增强模块汇总） */
export interface EnhancementResult {
  /** E-E-A-T 四维度评估 */
  eeat?: EEATResult;
  /** Schema 结构化数据建议 */
  schema?: SchemaSuggestionResult;
  /** 主题集群分析 */
  topic_cluster?: TopicClusterResult;
  /** 权威性来源评分 */
  authority?: AuthorityResult;
  /** 内容时效性检测 */
  timeliness?: TimelinessResult;
  /** 语义关键词覆盖 */
  semantic_keywords?: SemanticKeywordResult;
  /** 多媒体适配分析 */
  multimedia?: MultimediaResult;
  /** 竞品 GEO 对比 */
  competitor?: CompetitorResult;
}

/** E-E-A-T 评估结果 */
export interface EEATResult {
  overall_score: number;
  grade: string;
  experience: { score: number; level: string; evidence: any[] };
  expertise: { score: number; level: string; evidence: any[] };
  authoritativeness: { score: number; level: string; evidence: any[] };
  trustworthiness: { score: number; level: string; evidence: any[] };
  summary: string;
  // 索引签名支持动态访问
  [key: string]: any;
}

/** Schema 建议结果 */
export interface SchemaSuggestionResult {
  suggestions: { schema_type: string; action: string; example: string }[];
  has_faq: boolean;
}

/** 主题集群分析结果 */
export interface TopicClusterResult {
  cluster_coverage: number;
  cluster_score: number;
  cluster_grade: string;
  semantic_gaps: any[];
  is_good_fit: boolean;
  suggestions: any[];
}

/** 权威性评分结果 */
export interface AuthorityResult {
  overall_score: number;
  grade: string;
  sources: {
    text: string;
    source_type: string;
    authority_level: number;
    authority_name: string;
  }[];
  source_distribution: Record<string, number>;
  recommendations: { action: string; example: string }[];
}

/** 时效性检测结果 */
export interface TimelinessResult {
  status: "fresh" | "stale" | "outdated";
  score: number;
  dated_references: {
    text: string;
    date: string;
    year: number;
    age_years: number;
    issue_level: string;
  }[];
  update_suggestions: string[];
}

/** 语义关键词结果 */
export interface SemanticKeywordResult {
  seed_keyword: string;
  semantic_coverage: number;
  overall_score: number;
  semantic_gaps: string[];
  over_optimization_risks: any[];
}

/** 多媒体适配结果 */
export interface MultimediaResult {
  overall_score: number;
  image_score: number;
  video_score: number;
  structure_score: number;
  image_analysis?: {
    score: number;
    total_images: number;
    described_images: number;
    alt_quality_score: number;
  };
  video_analysis?: {
    score: number;
    has_captions: boolean;
    has_description: boolean;
  };
}

/** 竞品对比结果 */
export interface CompetitorResult {
  overall_comparison: {
    ranking: number;
    your_score: number;
    avg_competitor_score: number;
  };
  metric_comparisons: Record<string, any>;
  improvement_priorities: any[];
  advantages: any[];
}

/**
 * GEO 本地优化（无需 AI）
 */
export async function optimizeLocal(
  request: Omit<GEOOptimizeRequest, "mode">,
): Promise<{ success: boolean; message: string; data: GEOOptimizationResult }> {
  const response = await axios.post(`${BASE_URL}/geo/optimize/local`, {
    content: request.content,
    title: request.title || "",
    target_platform: request.target_platform || undefined,
    enable_enhancement: request.enable_enhancement !== false,
  });
  return response.data as {
    success: boolean;
    message: string;
    data: GEOOptimizationResult;
  };
}

/**
 * GEO AI 优化（需要 AI 模型）
 */
export async function optimizeAI(
  request: Omit<GEOOptimizeRequest, "mode">,
): Promise<{
  success: boolean;
  message: string;
  data: GEOAIOptimizationResult;
}> {
  const response = await axios.post(`${BASE_URL}/geo/optimize/ai`, {
    content: request.content,
    title: request.title || "",
    target_platform: request.target_platform || undefined,
    enable_enhancement: request.enable_enhancement !== false,
  });
  return response.data as {
    success: boolean;
    message: string;
    data: GEOAIOptimizationResult;
  };
}

// ============================================================================
// 聚合导出
// ============================================================================

/** 导出 geo 对象（向后兼容） */
export const geo = {
  ...geoApi,
  optimizeLocal,
  optimizeAI,
};
