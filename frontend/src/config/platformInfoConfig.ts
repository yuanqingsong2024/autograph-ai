/**
 * AI Platform Information Configuration
 *
 * This file contains detailed information about various AI service providers
 * including official websites, API key acquisition URLs, documentation links,
 * and key features.
 */

/**
 * @typedef {Object} PlatformInfo
 * @property {string} name - Platform name
 * @property {string} description - Platform description (max 100 characters)
 * @property {string} officialWebsite - Official website URL
 * @property {string} apiKeyUrl - API key acquisition URL
 * @property {string} documentationUrl - API documentation URL
 * @property {string[]} features - List of key features (2-4 items)
 */

/**
 * Platform information configuration for all supported AI providers
 * @type {Record<string, PlatformInfo>}
 */
export const platformInfoConfig = {
  qwen: {
    name: "通义千问",
    description:
      "阿里云推出的大语言模型，具有强大的中文理解和生成能力，支持多种应用场景。",
    officialWebsite: "https://tongyi.aliyun.com/",
    apiKeyUrl: "https://dashscope.console.aliyun.com/apiKey",
    documentationUrl: "https://help.aliyun.com/zh/dashscope/",
    features: [
      "强大的中文理解能力",
      "支持多轮对话和上下文理解",
      "提供多种模型规格选择",
      "稳定的API服务和技术支持",
    ],
  },
  wenxin: {
    name: "文心一言",
    description:
      "百度推出的知识增强大语言模型，基于飞桨深度学习平台，具有强大的知识理解和生成能力。",
    officialWebsite: "https://yiyan.baidu.com/",
    apiKeyUrl:
      "https://console.bce.baidu.com/qianfan/ais/console/applicationConsole/application",
    documentationUrl: "https://cloud.baidu.com/doc/WENXINWORKSHOP/index.html",
    features: [
      "知识增强的语言理解",
      "支持多种专业领域应用",
      "完善的企业级服务",
      "丰富的预训练模型",
    ],
  },
  zhipu: {
    name: "智谱AI",
    description: "清华大学技术成果转化的人工智能公司，提供GLM系列大模型服务。",
    officialWebsite: "https://www.zhipuai.cn/",
    apiKeyUrl: "https://open.bigmodel.cn/usercenter/apikeys",
    documentationUrl: "https://open.bigmodel.cn/dev/api",
    features: [
      "基于清华技术的GLM模型",
      "支持超长上下文",
      "多模态能力",
      "灵活的API调用方式",
    ],
  },
  deepseek: {
    name: "DeepSeek",
    description: "专注于AI技术研发的公司，提供高性能的大语言模型服务。",
    officialWebsite: "https://www.deepseek.com/",
    apiKeyUrl: "https://platform.deepseek.com/api_keys",
    documentationUrl: "https://platform.deepseek.com/api-docs/",
    features: [
      "高性价比的模型服务",
      "快速的响应速度",
      "支持代码生成",
      "简洁的API接口",
    ],
  },
  doubao: {
    name: "火山引擎(豆包)",
    description: "字节跳动推出的大模型服务平台，提供豆包等多形态模型。",
    officialWebsite: "https://www.volcengine.com/product/ark",
    apiKeyUrl: "https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
    documentationUrl: "https://www.volcengine.com/docs/82379/1099475",
    features: [
      "高性价比字节模型",
      "提供视觉与长文本支持",
      "火山引擎生态",
      "国内领先的大规模推理",
    ],
  },
  moonshot: {
    name: "月之暗面 (Kimi)",
    description: "月之暗面科技推出的大语言模型，以超长上下文处理能力著称。",
    officialWebsite: "https://www.moonshot.cn/",
    apiKeyUrl: "https://platform.moonshot.cn/console/api-keys",
    documentationUrl: "https://platform.moonshot.cn/docs",
    features: [
      "超长上下文窗口（200K+）",
      "优秀的长文本理解能力",
      "支持文件上传和分析",
      "稳定的API服务",
    ],
  },
  baichuan: {
    name: "百川智能",
    description: "专注于大模型研发的人工智能公司，提供高质量的中文语言模型。",
    officialWebsite: "https://www.baichuan-ai.com/",
    apiKeyUrl: "https://platform.baichuan-ai.com/console/apikey",
    documentationUrl: "https://platform.baichuan-ai.com/docs/api",
    features: [
      "优秀的中文处理能力",
      "多种模型规格",
      "企业级服务支持",
      "灵活的定价方案",
    ],
  },
  minimax: {
    name: "MiniMax",
    description: "MiniMax推出的通用大模型，支持文本生成、对话等多种应用。",
    officialWebsite: "https://www.minimaxi.com/",
    apiKeyUrl:
      "https://api.minimax.chat/user-center/basic-information/interface-key",
    documentationUrl: "https://api.minimax.chat/document/introduction",
    features: ["多模态能力", "支持语音合成", "灵活的API接口", "完善的开发文档"],
  },
  openai: {
    name: "OpenAI",
    description: "全球领先的AI研究公司，提供GPT系列大语言模型服务。",
    officialWebsite: "https://openai.com/",
    apiKeyUrl: "https://platform.openai.com/api-keys",
    documentationUrl: "https://platform.openai.com/docs/api-reference",
    features: [
      "业界领先的模型能力",
      "丰富的模型选择",
      "完善的生态系统",
      "持续的技术创新",
    ],
  },
  anthropic: {
    name: "Anthropic (Claude)",
    description: "Anthropic推出的Claude系列模型，注重安全性和可靠性。",
    officialWebsite: "https://www.anthropic.com/",
    apiKeyUrl: "https://console.anthropic.com/settings/keys",
    documentationUrl: "https://docs.anthropic.com/",
    features: [
      "注重AI安全性",
      "优秀的推理能力",
      "支持超长上下文",
      "可靠的输出质量",
    ],
  },
  google: {
    name: "Google (Gemini)",
    description: "Google推出的多模态大语言模型，具有强大的理解和生成能力。",
    officialWebsite: "https://ai.google.dev/",
    apiKeyUrl: "https://makersuite.google.com/app/apikey",
    documentationUrl: "https://ai.google.dev/docs",
    features: [
      "多模态处理能力",
      "Google生态集成",
      "强大的搜索增强",
      "免费额度支持",
    ],
  },
  meta: {
    name: "Meta (Llama)",
    description: "Meta开源的大语言模型系列，支持商业使用。",
    officialWebsite: "https://llama.meta.com/",
    apiKeyUrl: "https://llama.meta.com/llama-downloads/",
    documentationUrl: "https://llama.meta.com/docs/overview",
    features: ["开源模型", "支持本地部署", "商业友好许可", "活跃的社区支持"],
  },
  mistral: {
    name: "Mistral AI",
    description: "欧洲领先的AI公司，提供高效的开源和商业大语言模型。",
    officialWebsite: "https://mistral.ai/",
    apiKeyUrl: "https://console.mistral.ai/api-keys/",
    documentationUrl: "https://docs.mistral.ai/",
    features: [
      "高效的模型架构",
      "开源与商业结合",
      "优秀的性价比",
      "欧洲数据合规",
    ],
  },
  cohere: {
    name: "Cohere",
    description: "专注于企业级NLP解决方案的AI公司，提供多种语言模型服务。",
    officialWebsite: "https://cohere.com/",
    apiKeyUrl: "https://dashboard.cohere.com/api-keys",
    documentationUrl: "https://docs.cohere.com/",
    features: [
      "企业级NLP服务",
      "多语言支持",
      "嵌入和检索能力",
      "灵活的部署选项",
    ],
  },
  custom: {
    name: "自定义",
    description: "配置自定义的AI模型服务，支持兼容OpenAI API格式的第三方服务。",
    officialWebsite: "",
    apiKeyUrl: "",
    documentationUrl: "",
    features: [
      "支持自定义API端点",
      "兼容OpenAI API格式",
      "灵活的配置选项",
      "适用于私有部署",
    ],
  },
};

/**
 * Get platform information for a specific provider
 * @param {string} provider - Provider identifier
 * @returns {PlatformInfo|null} Platform information or null if not found
 */
export function getPlatformInfo(provider: string) {
  return platformInfoConfig[provider as keyof typeof platformInfoConfig] || null;
}

/**
 * Default platform information for unknown providers
 * @type {PlatformInfo}
 */
export const defaultPlatformInfo = {
  name: "未知平台",
  description: "请选择一个AI服务提供商以查看详细信息。",
  officialWebsite: "",
  apiKeyUrl: "",
  documentationUrl: "",
  features: [],
};

/**
 * Get all available provider keys
 * @returns {string[]} Array of provider identifiers
 */
export function getAllProviders() {
  return Object.keys(platformInfoConfig);
}

/**
 * Check if a provider exists in the configuration
 * @param {string} provider - Provider identifier
 * @returns {boolean} True if provider exists
 */
export function hasProvider(provider: string): boolean {
  return provider in platformInfoConfig;
}
