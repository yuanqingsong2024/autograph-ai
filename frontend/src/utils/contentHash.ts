/**
 * content_hash - 统一正文 Hash 算法（F11）
 *
 * 前后端使用同一算法：
 * sha256(' '.join(content.split()))
 *
 * 前端使用 Web Crypto API 实现
 */

/**
 * 计算正文 SHA256 Hash
 *
 * @param content 正文文本
 * @returns SHA256 十六进制字符串
 */
export async function computeContentHash(content: string): Promise<string> {
  if (!content) {
    // 空内容返回空字符串的 hash
    content = "";
  }

  // 归一化：压缩空白
  const normalized = content.replace(/\s+/g, " ").trim();

  // 使用 Web Crypto API 计算 SHA256
  const encoder = new TextEncoder();
  const data = encoder.encode(normalized);
  const hashBuffer = await crypto.subtle.digest("SHA-256", data);

  // 转换为十六进制字符串
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  const hashHex = hashArray
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");

  return hashHex;
}

/**
 * 同步版本（使用简单实现，非加密）
 * 仅用于测试对比，实际使用 async 版本
 */
export function computeContentHashSync(content: string): string {
  if (!content) {
    return "";
  }

  // 归一化
  const normalized = content.replace(/\s+/g, " ").trim();

  // 简化的哈希（用于测试）
  // 实际生产应使用 async 版本
  let hash = 0;
  for (let i = 0; i < normalized.length; i++) {
    const char = normalized.charCodeAt(i);
    hash = (hash << 5) - hash + char;
    hash = hash & hash; // Convert to 32bit integer
  }

  // 转换为 16 进制并补零到 64 位（模拟 SHA256 长度）
  return Math.abs(hash).toString(16).padStart(16, "0").repeat(4);
}
