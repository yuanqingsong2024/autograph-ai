/**
 * Platform Configuration
 * 定义支持的数据采集平台及其属性
 */

export const availablePlatforms = [
  {
    label: "微博",
    value: "weibo",
    icon: "weibo",
    color: "#ff8200",
    available: true,
    badge: "热门",
    badgeType: "danger",
    // 采集方式支持信息
    supportsApi: true,
    supportsCrawler: true,
    supportsAi: true,
    recommendedMethod: "crawler",
  },
  {
    label: "知乎",
    value: "zhihu",
    icon: "zhihu",
    color: "#0084ff",
    available: true,
    badge: "推荐",
    badgeType: "primary",
    supportsApi: true,
    supportsCrawler: true,
    supportsAi: true,
    recommendedMethod: "crawler",
  },
  {
    label: "百度",
    value: "baidu",
    icon: "baidu",
    color: "#2932e1",
    available: true,
    // 百度热搜：RSSHub 不支持，仅 API 和 AI 可用
    supportsApi: true,
    supportsCrawler: false,
    supportsAi: true,
    recommendedMethod: "api",
  },
  {
    label: "36氪",
    value: "36kr",
    icon: "36kr",
    color: "#0078ff",
    available: true,
    badge: "科技",
    badgeType: "primary",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler",
  },
  {
    label: "虎嗅",
    value: "huxiu",
    icon: "huxiu",
    color: "#ff6600",
    available: true,
    badge: "商业",
    badgeType: "warning",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler",
  },
  {
    label: "少数派",
    value: "sspai",
    icon: "sspai",
    color: "#da282a",
    available: true,
    badge: "数码",
    badgeType: "danger",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler",
  },
  {
    label: "IT之家",
    value: "ithome",
    icon: "ithome",
    color: "#d32f2f",
    available: true,
    badge: "科技",
    badgeType: "danger",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler",
  },
  {
    label: "华尔街见闻",
    value: "wallstreetcn",
    icon: "wallstreetcn",
    color: "#1a73e8",
    available: true,
    badge: "财经",
    badgeType: "primary",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler",
  },
  {
    label: "财联社",
    value: "cls",
    icon: "cls",
    color: "#c41230",
    available: true,
    badge: "财经",
    badgeType: "danger",
    supportsApi: false,
    supportsCrawler: true,
    supportsAi: false,
    recommendedMethod: "crawler",
  },
];

/**
 * 获取平台标签
 * @param {string} platformValue - 平台值的标识符
 * @returns {string} 平台显示名称
 */
export const getPlatformLabel = (platformValue: string): string => {
  if (!platformValue) return "未知平台";

  const platform = availablePlatforms.find((p) => p.value === platformValue);
  if (platform) return platform.label;

  const labelMap: Record<string, string> = {
    weibo: "微博",
    zhihu: "知乎",
    baidu: "百度",
    "36kr": "36氪",
    huxiu: "虎嗅",
    sspai: "少数派",
    ithome: "IT之家",
    wallstreetcn: "华尔街见闻",
    cls: "财联社",
  };

  return labelMap[platformValue] || platformValue || "未知平台";
};

/**
 * 获取平台对应的颜色
 * @param {string} platformValue
 * @returns {string} color hex
 */
export const getPlatformColor = (platformValue: string): string => {
  const platform = availablePlatforms.find((p) => p.value === platformValue);
  return platform ? platform.color : "#909399";
};

/**
 * 获取平台图标名称
 * @param {string} platformValue
 * @returns {string} icon name
 */
export const getPlatformIcon = (platformValue: string): string => {
  const platform = availablePlatforms.find((p) => p.value === platformValue);
  return platform ? platform.icon : "document";
};
