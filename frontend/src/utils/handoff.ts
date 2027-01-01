/**
 * Handoff 工具 - 跨页面一次性传递正文/标题等数据
 *
 * 设计理由：正文不能放 URL query（长度/隐私），也不值得为跨页一次性传参新建 Pinia store
 * 与 workflowStore.consumeTopicDraftSeed 的「一次性消费」语义一致
 *
 * @see §10.3 设计文档
 */

export interface HandoffPayload {
  /** 正文内容 */
  content: string;
  /** 标题（可选） */
  title?: string;
  /** URL（可选） */
  url?: string;
  /** 来源标识 */
  source: string;
  /** 关联内容 ID（可选） */
  contentId?: string | number;
}

const HANDOFF_PREFIX = "handoff:";
const MAX_SIZE_BYTES = 200 * 1024; // 200KB
const TTL_MS = 30 * 60 * 1000; // 30 分钟

interface StoredHandoff {
  payload: HandoffPayload;
  expiresAt: number;
}

/**
 * 生成 UUID v4
 */
function generateUUID(): string {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

/**
 * 检查 payload 大小是否超过限制
 */
function isOverSizeLimit(payload: HandoffPayload): boolean {
  try {
    const json = JSON.stringify(payload);
    const bytes = new Blob([json]).size;
    return bytes > MAX_SIZE_BYTES;
  } catch {
    return true;
  }
}

/**
 * 清理过期的 handoff 条目
 */
function cleanExpiredHandoffs(): void {
  const now = Date.now();
  const keysToDelete: string[] = [];

  for (let i = 0; i < sessionStorage.length; i++) {
    const key = sessionStorage.key(i);
    if (key && key.startsWith(HANDOFF_PREFIX)) {
      try {
        const stored: StoredHandoff = JSON.parse(
          sessionStorage.getItem(key) || "{}",
        );
        if (stored.expiresAt && stored.expiresAt < now) {
          keysToDelete.push(key);
        }
      } catch {
        // 无效数据，直接删除
        keysToDelete.push(key);
      }
    }
  }

  keysToDelete.forEach((key) => sessionStorage.removeItem(key));
}

/**
 * 启动时清理过期条目（懒清理，下次调用时触发）
 */
cleanExpiredHandoffs();

/**
 * 存入 handoff 数据
 *
 * @param payload 要传递的数据
 * @returns sessionStorage key（包含 prefix），用于后续跳转
 * @throws 如果 payload 超过 200KB
 */
export function putHandoff(payload: HandoffPayload): string {
  if (isOverSizeLimit(payload)) {
    console.warn("[handoff] Payload exceeds 200KB limit:", payload);
    throw new Error("正文过长，请手动粘贴");
  }

  const key = HANDOFF_PREFIX + generateUUID();
  const stored: StoredHandoff = {
    payload,
    expiresAt: Date.now() + TTL_MS,
  };

  sessionStorage.setItem(key, JSON.stringify(stored));
  return key;
}

/**
 * 取出并消费 handoff 数据（读后即删）
 *
 * @param key putHandoff 返回的 key
 * @returns payload 或 null（不存在/已过期/已被消费）
 */
export function takeHandoff(key: string): HandoffPayload | null {
  if (!key || !key.startsWith(HANDOFF_PREFIX)) {
    return null;
  }

  const raw = sessionStorage.getItem(key);
  if (!raw) {
    return null;
  }

  try {
    const stored: StoredHandoff = JSON.parse(raw);

    // 检查过期
    if (stored.expiresAt && stored.expiresAt < Date.now()) {
      sessionStorage.removeItem(key);
      return null;
    }

    // 取出后立即删除（一次性消费）
    sessionStorage.removeItem(key);
    return stored.payload || null;
  } catch {
    sessionStorage.removeItem(key);
    return null;
  }
}

/**
 * 尝试消费 handoff，但如果不存在也不报错
 * 用于页面 onMounted 时尝试消费 URL 中的 handoff 参数
 *
 * @param keyOrNull key 或 null
 * @returns payload 或 null
 */
export function tryTakeHandoff(
  keyOrNull: string | null | undefined,
): HandoffPayload | null {
  if (!keyOrNull) return null;
  return takeHandoff(keyOrNull);
}

/**
 * 获取当前所有有效的 handoff keys（调试用）
 */
export function listHandoffKeys(): string[] {
  const keys: string[] = [];
  for (let i = 0; i < sessionStorage.length; i++) {
    const key = sessionStorage.key(i);
    if (key && key.startsWith(HANDOFF_PREFIX)) {
      keys.push(key);
    }
  }
  return keys;
}
