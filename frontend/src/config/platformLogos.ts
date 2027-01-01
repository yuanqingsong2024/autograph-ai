/**
 * AI Platform Logos Configuration
 * AI 平台 Logo 配置
 */

export const platformLogos = {
  // 中国平台
  doubao: {
    name: "豆包",
    provider: "字节跳动",
    logo: "/logos/doubao.svg",
    color: "#fe2c55",
    status: "active",
  },
  wenxin: {
    name: "文心一言",
    provider: "百度",
    logo: "/logos/wenxin.svg",
    color: "#5439ff",
    status: "active",
  },
  qwen: {
    name: "通义千问",
    provider: "阿里云",
    logo: "/logos/qwen.svg",
    color: "#00c9a7",
    status: "active",
  },
  kimi: {
    name: "Kimi",
    provider: "月之暗面",
    logo: "/logos/kimi.svg",
    color: "#667eea",
    status: "coming_soon",
  },

  // 国际平台
  chatgpt: {
    name: "ChatGPT",
    provider: "OpenAI",
    logo: "/logos/chatgpt.svg",
    color: "#10a37f",
    status: "active",
  },
  claude: {
    name: "Claude",
    provider: "Anthropic",
    logo: "/logos/claude.svg",
    color: "#d4a017",
    status: "active",
  },
  gemini: {
    name: "Gemini",
    provider: "Google",
    logo: "/logos/gemini.svg",
    color: "#4285f4",
    status: "development",
  },
  perplexity: {
    name: "Perplexity",
    provider: "Perplexity AI",
    logo: "/logos/perplexity.svg",
    color: "#e63946",
    status: "coming_soon",
  },
};

// 获取状态标签
export const statusLabels = {
  active: { text: "可用", type: "success" },
  coming_soon: { text: "即将上线", type: "warning" },
  development: { text: "开发中", type: "info" },
  inactive: { text: "停用", type: "info" },
};

export default platformLogos;
