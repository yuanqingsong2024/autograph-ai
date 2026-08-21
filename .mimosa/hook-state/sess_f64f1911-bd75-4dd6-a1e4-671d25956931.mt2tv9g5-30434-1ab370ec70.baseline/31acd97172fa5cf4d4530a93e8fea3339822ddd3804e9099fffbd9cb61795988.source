/**
 * URL解析和验证工具函数
 *
 * 需求 7.2: 批量URL解析
 * 需求 7.3: URL格式验证
 */

// URL正则表达式
const urlPattern =
  /^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$/;

/**
 * 验证单个URL是否有效
 * @param {string} url - URL字符串
 * @returns {boolean} 是否有效
 */
export const isValidUrl = (url: unknown): boolean => {
  if (!url || typeof url !== "string") return false;
  const trimmed = url.trim();
  return urlPattern.test(trimmed);
};

/**
 * 解析批量URL输入
 * 支持多种分隔符：换行符(\n, \r\n, \r)、逗号、分号
 *
 * @param {string} input - 输入字符串
 * @returns {string[]} 解析后的URL数组（去重）
 */
export const parseUrlsFromInput = (input: unknown): string[] => {
  if (!input || typeof input !== "string") return [];

  // 支持多种分隔符：换行符、回车符、逗号、分号
  // 首先按换行符分割（支持 \n, \r\n, \r）
  const lines = input.split(/[\r\n]+/);

  // 对每行进行处理，支持逗号和分号分隔
  const urls = [];
  for (const line of lines) {
    // 如果行内包含逗号或分号，进一步分割
    const parts = line
      .split(/[,;]/)
      .map((part) => part.trim())
      .filter(Boolean);
    urls.push(...parts);
  }

  // 去重并过滤空值
  const uniqueUrls = [...new Set(urls)].filter((url) => url.length > 0);

  return uniqueUrls;
};

/**
 * 获取URL验证错误详情
 * @param {string} url - URL字符串
 * @returns {string} 错误描述，空字符串表示无错误
 */
export const getUrlValidationError = (url: unknown): string => {
  if (!url || typeof url !== "string") return "URL不能为空";

  const trimmed = url.trim();

  if (!trimmed) return "URL不能为空";

  // 检查协议
  if (!trimmed.startsWith("http://") && !trimmed.startsWith("https://")) {
    return "URL必须以 http:// 或 https:// 开头";
  }

  // 检查域名
  const domainMatch = trimmed.match(/^https?:\/\/([^\/]+)/);
  if (!domainMatch || !domainMatch[1]) {
    return "URL缺少有效的域名";
  }

  const domain = domainMatch[1];
  if (!domain.includes(".")) {
    return "域名格式无效，缺少顶级域名";
  }

  // 使用正则进行完整验证
  if (!urlPattern.test(trimmed)) {
    return "URL格式无效";
  }

  return "";
};

/**
 * 解析并验证URL列表
 * @param {string} input - 输入字符串
 * @returns {Array<{url: string, valid: boolean, error?: string}>} 解析结果
 */
export const parseAndValidateUrls = (input: unknown) => {
  const urls = parseUrlsFromInput(input);

  return urls.map((url) => {
    const valid = isValidUrl(url);
    return {
      url,
      valid,
      error: valid ? undefined : getUrlValidationError(url),
    };
  });
};

export default {
  isValidUrl,
  parseUrlsFromInput,
  getUrlValidationError,
  parseAndValidateUrls,
};
