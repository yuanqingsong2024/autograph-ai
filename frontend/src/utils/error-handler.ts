/**
 * 友好的错误处理工具
 * 提供清晰的错误提示和操作指引
 */

import { ElMessage, ElMessageBox, ElNotification } from "element-plus";
import { getPlanName } from "@/utils/planNames";
import { serializeErrorDetail, extractDetailMessage } from "@/utils/api-error";
import {
  isSessionExpiredError,
  isUnauthenticatedError,
} from "@/utils/auth-expiry";

/**
 * 格式化额度重置时间（reset_at）。
 * 后端契约（P2 §四）：甲方案 = 填真实重置时间 ISO 串；未配置时仍可能为空串。
 * 前端安全处理：空串/非法值 → 返回 null 不展示；ISO 串 → 格式化为「M 月 D 日」。
 */
function formatResetAt(resetAt?: string): string | null {
  if (!resetAt) return null;
  const date = new Date(resetAt);
  if (Number.isNaN(date.getTime())) return null;
  return `${date.getMonth() + 1} 月 ${date.getDate()} 日`;
}

// ==================== 类型定义 ====================

/** HTTP 状态码映射 */
type HttpStatus = 400 | 401 | 403 | 404 | 422 | 429 | 500 | 502 | 503 | 504;

/** 错误代码 */
type ErrorCode =
  | "ECONNABORTED"
  | "NETWORK_ERROR"
  | "ERR_NETWORK"
  | "ERR_TIMEOUT";

/** 服务端业务错误码（P1a 额度/套餐契约，见 api_response.py AppException） */
type ServerErrorCode =
  | "PLAN_QUOTA_EXCEEDED"
  | "PLAN_LIMIT_EXCEEDED"
  | "PLAN_FREEZED"
  | "PLAN_NO_ORG"
  | "PLAN_IDENTITY_MISSING"
  /**
   * N-C：检索/观察服务「未配置」类错误码（后端 citation_tracker.py）。
   * 语义是**配置问题**（重试永远不会成功），⛔ 不得套用「服务器错误 + 稍后重试」。
   */
  | "CITATION_PROVIDER_UNAVAILABLE"
  | "OBSERVATION_PROVIDER_UNAVAILABLE";

/** 错误消息配置 */
interface ErrorMessageConfig {
  title: string;
  message: string;
  actions: string[];
  type: string;
  duration: number;
}

/** P1a 额度错误附带数据（后端 data 字段） */
interface QuotaErrorData {
  quota_type?: string;
  limit?: number;
  current?: number;
  reset_at?: string;
  plan?: string;
  plan_id?: string;
  upgrade_url?: string;
  contact_sales?: string | null;
}

/** HTTP 错误（axios 形状） */
interface HttpErrorLike {
  response?: {
    status?: number;
    data?: {
      detail?: string;
      message?: string;
      /** 服务端业务错误码（P1a 契约，顶层） */
      error_code?: string;
      /** P1a 额度错误附带数据（可在顶层或嵌在 data 内） */
      data?: QuotaErrorData;
    };
  };
  code?: string;
  message?: string;
}

/** showFriendlyError 选项 */
interface FriendlyErrorOptions {
  context?: string;
  showActions?: boolean;
  onRetry?: (() => void) | null;
}

/** showSuccess 选项 */
interface ShowSuccessOptions {
  duration?: number;
  showClose?: boolean;
}

/** ElNotification 选项 */
interface ElNotificationOptions {
  title?: string;
  message?: string;
  type?: string;
  duration?: number;
  position?: string;
  dangerouslyUseHTMLString?: boolean;
  [key: string]: unknown;
}

/** ElMessage 选项 */
interface ElMessageOptions {
  message?: string;
  type?: string;
  duration?: number;
  showClose?: boolean;
  [key: string]: unknown;
}

/** showConfirm 选项 */
interface ShowConfirmOptions {
  title?: string;
  confirmButtonText?: string;
  cancelButtonText?: string;
  type?: string;
  dangerouslyUseHTMLString?: boolean;
}

/** 全局扩展 window */
declare global {
  interface Window {
    retryLastOperation?: () => void;
  }
}

/**
 * 错误类型映射 - 提供友好的错误消息和操作建议
 */
const ERROR_MESSAGES = {
  // 网络相关错误
  NETWORK_ERROR: {
    title: "网络连接失败",
    message: "无法连接到服务器，请检查您的网络连接",
    actions: [
      "检查网络连接是否正常",
      "尝试刷新页面",
      "如果问题持续，请联系技术支持",
    ],
    type: "error",
    duration: 8000,
  },

  TIMEOUT_ERROR: {
    title: "请求超时",
    message: "服务器响应时间过长，请稍后重试",
    actions: [
      "检查网络连接速度",
      "稍后再试",
      "如果是AI生成任务，可能需要更长时间，请耐心等待",
    ],
    type: "warning",
    duration: 6000,
  },

  // 认证相关错误
  AUTH_EXPIRED: {
    title: "登录已过期",
    message: "您的登录状态已过期，请重新登录",
    actions: ["点击确定跳转到登录页面", "重新登录后可继续操作"],
    type: "warning",
    duration: 5000,
  },

  AUTH_FAILED: {
    title: "认证失败",
    message: "用户名或密码错误",
    actions: [
      "检查用户名和密码是否正确",
      "确认大小写是否正确",
      "如果忘记密码，请联系管理员重置",
    ],
    type: "error",
    duration: 6000,
  },

  /**
   * A4：**本来就没登录**（401 且请求未携带 token）。
   *
   * 与 AUTH_EXPIRED 区分开是本卡的核心：把「没登录」说成「登录状态已过期」，
   * 会让未登录访客一打开登录页就看到一条莫名其妙的过期提示。
   */
  NOT_AUTHENTICATED: {
    title: "需要登录",
    message: "请先登录后再进行此操作",
    actions: ["登录后即可继续操作"],
    type: "info",
    duration: 4000,
  },

  /**
   * A4：**会话确实过期**，但提示已由登录页常驻横幅承载 ⇒ 这里**静默**。
   *
   * 不静默的话，同一条过期信息会出现两次：一次是登录页横幅（常驻、读得完），
   * 一次是这里的 toast（5 秒消失）—— 重复且割裂。
   */
  SESSION_EXPIRED_HANDLED: {
    title: "登录已过期",
    message: "",
    actions: [],
    type: "warning",
    duration: 0,
  },

  PERMISSION_DENIED: {
    title: "权限不足",
    message: "您没有权限执行此操作",
    actions: ["请联系管理员申请相应权限", "确认您的账户角色是否正确"],
    type: "warning",
    duration: 5000,
  },

  // 数据验证错误
  VALIDATION_ERROR: {
    title: "数据验证失败",
    message: "提交的数据不符合要求",
    actions: [
      "检查必填字段是否已填写",
      "确认数据格式是否正确",
      "查看表单中的错误提示",
    ],
    type: "warning",
    duration: 6000,
  },

  // 资源相关错误
  NOT_FOUND: {
    title: "资源不存在",
    message: "请求的资源未找到",
    actions: ["检查资源是否已被删除", "刷新页面重新加载", "返回上一页重新操作"],
    type: "warning",
    duration: 5000,
  },

  // 服务器错误
  SERVER_ERROR: {
    title: "服务器错误",
    message: "服务器处理请求时发生错误",
    actions: ["稍后重试", "如果问题持续，请联系技术支持", "您可以尝试刷新页面"],
    type: "error",
    duration: 8000,
  },

  /**
   * N-C：检索服务「未配置」（Jina Reader API Key 缺失）。
   *
   * 根因：后端返回 503 + error_code=CITATION_PROVIDER_UNAVAILABLE，此前前端按
   * HTTP 状态码归类成 SERVER_ERROR ⇒ 弹出「服务器错误 / 稍后重试」。
   * 但「未配置」是**配置问题**，重试永远不会成功 ⇒ 那条建议是误导。
   *
   * 契约：未配置 / 鉴权失败 = 配置问题（文案指向「去哪配」）；
   *       超时 / 5xx = 暂时故障（才适用「稍后重试」）。
   */
  PROVIDER_NOT_CONFIGURED: {
    title: "检索服务未配置",
    message:
      "未配置 Jina 检索服务（引用检测 / AI 引用观察）无法运行，请在「设置 → API 服务」中填入 JINA_READER_API_KEY 后重试",
    actions: [
      "前往「设置 → API 服务」填写 JINA_READER_API_KEY",
      "保存后重新发起检测",
    ],
    type: "warning",
    duration: 8000,
  },

  // 业务逻辑错误
  BUSINESS_ERROR: {
    title: "操作失败",
    message: "业务处理失败",
    actions: [
      "检查操作条件是否满足",
      "查看详细错误信息",
      "如需帮助，请联系技术支持",
    ],
    type: "warning",
    duration: 6000,
  },

  // AI相关错误
  AI_GENERATION_ERROR: {
    title: "AI生成失败",
    message: "AI内容生成过程中出现错误",
    actions: [
      "检查AI模型配置是否正确",
      "确认API密钥是否有效",
      "尝试使用其他AI模型",
      "减少生成内容的长度或复杂度",
    ],
    type: "error",
    duration: 8000,
  },

  AI_QUOTA_EXCEEDED: {
    title: "AI配额不足",
    message: "AI服务配额已用完",
    actions: [
      "等待配额重置（通常在每月初）",
      "升级您的AI服务套餐",
      "联系管理员增加配额",
    ],
    type: "warning",
    duration: 8000,
  },

  // P1a 套餐额度错误（后端 error_code 细分，见 api_response.py AppException）
  QUOTA_EXCEEDED: {
    title: "本月额度已用完",
    message: "您当前套餐的本月额度已用完",
    actions: ["升级套餐以立即提升额度"],
    type: "warning",
    duration: 10000,
  },

  PLAN_LIMIT_EXCEEDED: {
    title: "资源总量超限",
    message: "您的套餐资源总量已达上限",
    actions: ["升级套餐以增加资源额度"],
    type: "warning",
    duration: 8000,
  },

  PLAN_FREEZED: {
    title: "套餐已冻结",
    message:
      "您的套餐已冻结：存量数据仍可查看、编辑和删除，但无法新增或发布。升级套餐可解锁全部能力",
    actions: ["升级套餐以解锁全部资源"],
    type: "warning",
    duration: 8000,
  },

  PLAN_NO_ORG: {
    title: "尚未加入组织",
    message: "您当前没有所属组织，无法执行此操作",
    actions: ["请联系管理员将您加入组织"],
    type: "warning",
    duration: 8000,
  },

  PLAN_IDENTITY_MISSING: {
    title: "身份信息缺失",
    message: "当前请求缺少用户身份，无法进行额度校验，请重新登录后重试",
    actions: ["点击重新登录，恢复会话后重试"],
    type: "warning",
    duration: 8000,
  },

  // 数据采集错误
  COLLECTION_ERROR: {
    title: "数据采集失败",
    message: "从平台采集数据时出现错误",
    actions: [
      "检查平台配置是否正确",
      "确认平台API是否可用",
      "尝试减少采集数量",
      "稍后重试",
    ],
    type: "error",
    duration: 8000,
  },

  // 发布相关错误
  PUBLISH_ERROR: {
    title: "内容发布失败",
    message: "发布内容到平台时出现错误",
    actions: [
      "检查平台账号配置",
      "确认平台API权限",
      "检查内容格式是否符合平台要求",
      "稍后重试",
    ],
    type: "error",
    duration: 8000,
  },

  // 文件操作错误
  FILE_UPLOAD_ERROR: {
    title: "文件上传失败",
    message: "上传文件时出现错误",
    actions: [
      "检查文件大小是否超出限制",
      "确认文件格式是否支持",
      "检查网络连接",
      "重新选择文件上传",
    ],
    type: "error",
    duration: 6000,
  },

  FILE_SIZE_ERROR: {
    title: "文件过大",
    message: "文件大小超出限制",
    actions: ["压缩文件后重新上传", "选择较小的文件", "联系管理员提高上传限制"],
    type: "warning",
    duration: 5000,
  },

  // 配置相关错误
  CONFIG_ERROR: {
    title: "配置错误",
    message: "系统配置不正确",
    actions: [
      "检查配置项是否完整",
      "确认配置格式是否正确",
      "参考配置文档进行修改",
      "恢复默认配置",
    ],
    type: "error",
    duration: 8000,
  },
};

/**
 * 根据HTTP状态码获取错误类型
 */
function getErrorTypeByStatus(status: number): string {
  const statusMap: Record<number, string> = {
    400: "VALIDATION_ERROR",
    401: "AUTH_EXPIRED",
    403: "PERMISSION_DENIED",
    404: "NOT_FOUND",
    422: "VALIDATION_ERROR",
    429: "QUOTA_EXCEEDED",
    500: "SERVER_ERROR",
    502: "SERVER_ERROR",
    503: "SERVER_ERROR",
    504: "TIMEOUT_ERROR",
  };
  return statusMap[status] || "BUSINESS_ERROR";
}

/**
 * 按服务端业务错误码映射错误类型（P1a 额度/套餐契约）
 *
 * 优先级高于 HTTP 状态码：后端错误响应形如
 * { error_code, data: { quota_type, limit, current, upgrade_url, ... } }，
 * 同一状态码（如 403）可能承载多种产品语义，必须按 error_code 细分。
 */
const SERVER_ERROR_CODE_MAP: Record<ServerErrorCode, string> = {
  PLAN_QUOTA_EXCEEDED: "QUOTA_EXCEEDED",
  PLAN_LIMIT_EXCEEDED: "PLAN_LIMIT_EXCEEDED",
  PLAN_FREEZED: "PLAN_FREEZED",
  PLAN_NO_ORG: "PLAN_NO_ORG",
  PLAN_IDENTITY_MISSING: "PLAN_IDENTITY_MISSING",
  // N-C：检索服务未配置 —— 是「配置问题」不是「服务器故障」。
  // ⛔ 不得让它落到 getErrorTypeByStatus(503) ⇒ SERVER_ERROR（那会给出无效的「稍后重试」）。
  CITATION_PROVIDER_UNAVAILABLE: "PROVIDER_NOT_CONFIGURED",
  OBSERVATION_PROVIDER_UNAVAILABLE: "PROVIDER_NOT_CONFIGURED",
};

function getErrorTypeByServerCode(code: string | undefined): string | null {
  if (!code) return null;
  return SERVER_ERROR_CODE_MAP[code as ServerErrorCode] || null;
}

/**
 * 根据错误代码获取错误类型
 */
function getErrorTypeByCode(code: string): string | null {
  const codeMap: Record<string, string> = {
    ECONNABORTED: "TIMEOUT_ERROR",
    NETWORK_ERROR: "NETWORK_ERROR",
    ERR_NETWORK: "NETWORK_ERROR",
    ERR_TIMEOUT: "TIMEOUT_ERROR",
  };
  return codeMap[code] || null;
}

/**
 * 显示友好的错误消息
 * @param {Error} error - 错误对象
 * @param {Object} options - 配置选项
 * @param {string} options.context - 错误上下文（如：'数据采集'、'内容发布'）
 * @param {boolean} options.showActions - 是否显示操作建议
 * @param {Function} options.onRetry - 重试回调函数
 */
/**
 * A-S4：全局错误提示句柄追踪 + 切页清除。
 *
 * 缺陷三连：
 *  1) 不自动收敛 → 通知/消息带 showClose 但部分场景 duration 长，用户切页后仍在；
 *  2) 跨页残留 → 切到仪表盘，右上角还挂着创作中心发起的采样/审计错误；
 *  3) 文案漂移 → 错误文案是「发起该请求的操作」上下文，残留到别的页面就成了
 *     「与当前页面无关」的突兀报错（走查看到的「审计任务已失败」正是采样/审计通道残留）。
 *
 * 解法：showError 创建提示时把句柄推入 pendingGlobalNotices；
 * 路由切换（router.afterEach）调用 closeAllErrorNotifications() 统一关闭仍在的提示。
 * 同时保留各自 duration 的自动消失（时限未变的场景不破坏原有自动收敛）。
 */
type GlobalNoticeHandle = { close?: () => void } | null | undefined;

/** 提示句柄 + 其所属的「提示会话世代」 */
interface TrackedNotice {
  handle: GlobalNoticeHandle;
  epoch: number;
}

/**
 * A-S4：提示的最长存活时间（ms）。
 *
 * 缺陷里那条 Toast「约 15 秒后才消失」就是没有任何时长上限的后果：
 * 提示的 duration 由错误类型决定（6000~10000），叠加操作建议面板后观感更久，
 * 用户切页后它仍挂在右上角。这里给所有提示一个硬上限，超过即关闭。
 */
export const MAX_NOTICE_LIFETIME_MS = 12000;

/**
 * A-S4：提示会话世代。
 *
 * 「Toast 只存活当前会话」——登录 / 登出 / 换号即视为新会话，
 * 世代 +1 后旧世代的提示一律作废（不再显示，已显示的立即关闭）。
 */
let noticeEpoch = 0;

const pendingGlobalNotices: TrackedNotice[] = [];

/** 记录一个全局提示句柄（内部：自动清理已关闭的引用，避免数组无限增长） */
function trackGlobalNotice(handle: GlobalNoticeHandle): void {
  if (!handle) return;
  pendingGlobalNotices.push({ handle, epoch: noticeEpoch });
  if (pendingGlobalNotices.length > 20) {
    // 只保留最近 20 条，足够覆盖一屏内的提示，防极端情况下数组膨胀
    pendingGlobalNotices.splice(0, pendingGlobalNotices.length - 20);
  }
  // A-S4：硬上限兜底——即使 duration 很长（或为 0），也会在 MAX_NOTICE_LIFETIME_MS 后关闭
  setTimeout(() => {
    try {
      handle?.close?.();
    } catch (e) {
      // 已关闭 / 组件已卸载时忽略
    }
  }, MAX_NOTICE_LIFETIME_MS);
}

/** 当前提示会话世代（测试断言用） */
export function getNoticeEpoch(): number {
  return noticeEpoch;
}

/**
 * A-S4：开启一个新的提示会话（登录 / 登出 / 换号时调用）。
 *
 * 契约：Toast 只存活当前会话 ⇒ 世代 +1，并把上一个会话遗留的提示全部关闭。
 * 返回新的世代号。
 */
export function startNotificationSession(): number {
  noticeEpoch += 1;
  closeAllErrorNotifications();
  return noticeEpoch;
}

/**
 * A-S4：清理**非当前世代**的提示。
 *
 * 用于异步请求在会话切换后才返回的竞态：迟到的错误属于旧会话，不应弹给新会话的用户。
 * @returns 本次关闭的数量
 */
export function pruneStaleSessionNotices(): number {
  let closed = 0;
  for (let i = pendingGlobalNotices.length - 1; i >= 0; i -= 1) {
    const tracked = pendingGlobalNotices[i];
    if (tracked.epoch === noticeEpoch) continue;
    pendingGlobalNotices.splice(i, 1);
    try {
      tracked.handle?.close?.();
      closed += 1;
    } catch (e) {
      // 忽略
    }
  }
  return closed;
}

/**
 * 关闭当前所有仍在的全局错误提示。供路由切换 / 页面卸载时调用。
 * @returns 本次实际调用 close 的提示数量（测试断言用）
 */
export function closeAllErrorNotifications(): number {
  let closed = 0;
  while (pendingGlobalNotices.length > 0) {
    const tracked = pendingGlobalNotices.pop();
    try {
      tracked?.handle?.close?.();
      closed += 1;
    } catch (e) {
      // 已被用户手动关闭或组件已卸载时 close 可能抛错，忽略即可（目标是不残留）
    }
  }
  return closed;
}

/**
 * A-S4：提示文案兜底——把 `[object Object]` 之类的不可读占位换成可读说明。
 *
 * 缺陷文案「数据验证失败 [object Object] 详情：审计任务已失败…」正是 detail 被
 * 直接字符串化（String({...}) === "[object Object]"）的产物。正常路径已走
 * serializeErrorDetail，这里是最后一道防线：任何漏网的占位都不许渲染给用户。
 */
export function sanitizeNoticeText(text: string): string {
  return text
    .replace(/\[object Object\]/g, "（错误详情无法解析）")
    .replace(/\[object Array\]/g, "（错误详情无法解析）")
    .replace(/undefined/g, "（未知）");
}

export function showFriendlyError(
  error: unknown,
  options: FriendlyErrorOptions = {},
) {
  const { context = "", showActions = true, onRetry = null } = options;

  // 确定错误类型
  let errorType = "BUSINESS_ERROR";
  let customMessage: string | null = null;
  let quotaData: QuotaErrorData | null = null;

  const err = error as HttpErrorLike;

  if (err.response) {
    // HTTP错误
    const status = err.response.status;
    const data = err.response.data;
    // P1a 契约：error_code 优先于 HTTP status（同一状态码承载多种产品语义，
    // 如 403 可能是 PLAN_LIMIT_EXCEEDED / PLAN_FREEZED / PLAN_NO_ORG）
    const serverCode = data?.error_code;
    const serverType = getErrorTypeByServerCode(serverCode);
    errorType = serverType || getErrorTypeByStatus(status ?? 0);
    // C-S1 / C-S2 / C-S3：后端 detail 可能是 dict/list（FastAPI 422 校验错误、
    // 业务路由的 details 对象）。直接 String() 会渲染成 `[object Object]`，
    // 用户读不出原因 ⇒ 统一走 serializeErrorDetail 转成可读 JSON 文本。
    // N-C：字典形态的 detail 若带 message，先取后端已写好的中文原因，
    //      避免把 {"error_code":…,"message":…} 整坨 JSON 甩给用户。
    customMessage =
      extractDetailMessage(data?.detail) ??
      extractDetailMessage(data?.message) ??
      serializeErrorDetail(data?.detail) ??
      serializeErrorDetail(data?.message);
    quotaData = data?.data || null;

    // A4：401 的两种语义由拦截器打标记区分（见 utils/auth-expiry.ts）。
    // - 本来就没登录（请求没带 token）⇒ 不能说成「登录状态已过期」，
    //   否则未登录访客打开登录页就会看到这句假提示（本卡的原始缺陷）。
    // - 会话确实过期 ⇒ 提示已由**登录页常驻横幅**承载，这里**不再**重复弹 toast，
    //   否则同一条过期提示会出现两次（一短一长），观感割裂。
    if (status === 401 && !serverType) {
      if (isUnauthenticatedError(error)) {
        errorType = "NOT_AUTHENTICATED";
      } else if (isSessionExpiredError(error)) {
        errorType = "SESSION_EXPIRED_HANDLED";
      }
    }
  } else if (err.code) {
    // 网络错误
    errorType = getErrorTypeByCode(err.code) || "NETWORK_ERROR";
  } else if (err.message) {
    // 自定义错误
    if (err.message.includes("timeout")) {
      errorType = "TIMEOUT_ERROR";
    } else if (err.message.includes("network")) {
      errorType = "NETWORK_ERROR";
    }
    customMessage = err.message;
  }

  // 获取错误配置
  const errorConfig =
    (ERROR_MESSAGES as Record<string, ErrorMessageConfig>)[errorType] ||
    ERROR_MESSAGES.BUSINESS_ERROR;

  // A4：会话确实过期 ⇒ 提示已由**登录页常驻横幅**承载，这里**静默**。
  // 只记日志，不弹任何 toast / notification：
  // 否则同一条过期信息会出现两次（横幅常驻 + toast 5 秒），重复且割裂。
  if (errorType === "SESSION_EXPIRED_HANDLED") {
    console.error("[AUTH_EXPIRED]", {
      context,
      url: err.response?.status,
      message: "会话已过期，提示由登录页横幅承载，此处不再重复弹出",
    });
    return;
  }

  // 构建完整的错误消息
  let fullMessage = errorConfig.message;
  if (context) {
    fullMessage = `${context}：${fullMessage}`;
  }
  if (customMessage && customMessage !== errorConfig.message) {
    fullMessage += `\n详细信息：${customMessage}`;
  }

  // A-S4：最后一道防线——任何漏网的 `[object Object]` / `undefined` 都不许渲染给用户。
  fullMessage = sanitizeNoticeText(fullMessage);

  // P1a 额度语境：填入 data 字段（已用 x/y、套餐名、重置时间）
  if (quotaData) {
    const detailParts: string[] = [];
    if (
      typeof quotaData.current === "number" &&
      typeof quotaData.limit === "number"
    ) {
      detailParts.push(`已用 ${quotaData.current}/${quotaData.limit}`);
    }
    // 套餐名：优先用 plan_id 经 getPlanName 映射（机器码 → 中文名，契约 §72：
    // 前端映射靠 plan_id 而非 data.plan——后端 details.plan 可能为机器码待改），
    // fallback 后端已给中文名（data.plan）
    const planCn = quotaData.plan_id
      ? getPlanName(quotaData.plan_id)
      : quotaData.plan;
    if (planCn) {
      detailParts.push(`当前套餐：${planCn}`);
    }
    const resetAtText = formatResetAt(quotaData.reset_at);
    if (resetAtText) {
      detailParts.push(`额度将于 ${resetAtText} 重置`);
    }
    if (detailParts.length > 0) {
      fullMessage += `\n${detailParts.join("；")}`;
    }
  }

  // 升级 / 联系销售 / 重新登录 按钮（P1a 引导）
  // 注1：PLAN_NO_ORG 是「加入组织」场景，不走升级引导
  // 注2：仅升级类错误（额度/资源/冻结）读取 data.upgrade_url——后端在
  //      PLAN_IDENTITY_MISSING 等非升级错误里也会统一填 upgrade_url="/pricing"，
  //      但该语义是「认证问题」，不应生成升级按钮（避免误导用户去升级）
  const isUpgradeError = [
    "QUOTA_EXCEEDED",
    "PLAN_LIMIT_EXCEEDED",
    "PLAN_FREEZED",
  ].includes(errorType);
  const upgradeUrl = isUpgradeError
    ? quotaData?.upgrade_url || "/pricing"
    : null;
  const contactSales = quotaData?.contact_sales;
  // PLAN_IDENTITY_MISSING：认证问题 → 重新登录（非升级、非加入组织），
  // 与现有 Navbar 的登录跳转同款（window.location.href = "/login"），
  // 不依赖 router/store 避免 utils 层循环依赖
  const isLoginRequired = errorType === "PLAN_IDENTITY_MISSING";

  // 显示错误通知
  if (showActions && errorConfig.actions && errorConfig.actions.length > 0) {
    // 使用通知显示，包含操作建议
    const actionsHtml = errorConfig.actions
      .map((action: string, index: number) => `${index + 1}. ${action}`)
      .join("<br>");

    const actionBarHtml = [
      upgradeUrl
        ? `<a class="el-button el-button--primary el-button--small" data-testid="upgrade-link" href="${upgradeUrl}" style="text-decoration:none; margin-right:8px;">升级套餐</a>`
        : "",
      contactSales
        ? `<a class="el-button el-button--default el-button--small" data-testid="contact-sales-link" href="mailto:${contactSales}" style="text-decoration:none; margin-right:8px;">联系销售</a>`
        : "",
      isLoginRequired
        ? '<a class="el-button el-button--primary el-button--small" data-testid="relogin-link" href="/login" style="text-decoration:none; margin-right:8px;">重新登录</a>'
        : "",
      onRetry
        ? '<button class="el-button el-button--default el-button--small" onclick="window.retryLastOperation()">重试</button>'
        : "",
    ]
      .filter(Boolean)
      .join("");

    const notificationHandle = (
      ElNotification as unknown as (
        opts: ElNotificationOptions
      ) => { close: () => void }
    )({
      title: errorConfig.title,
      dangerouslyUseHTMLString: true,
      message: `
        <div style="margin-bottom: 10px;">${fullMessage}</div>
        <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #eee;">
          <strong>建议操作：</strong><br>
          <div style="margin-top: 5px; font-size: 12px; line-height: 1.6;">
            ${actionsHtml}
          </div>
          <div style="margin-top: 10px;">
            ${actionBarHtml}
          </div>
        </div>
      `,
      type: errorConfig.type,
      duration: errorConfig.duration,
      position: "top-right",
    });

    // A-S4：记录全局通知句柄，供「切换页面时统一清除」使用（closeAllErrorNotifications）。
    // 根因：top-right 的 ElNotification 若带操作建议且用户不及时关，切换路由后仍挂在右上角，
    // 且其文案是发起该请求时的上下文 ⇒ 进入仪表盘后看到的是「采样/审计」的旧错误（跨页残留 + 文案漂移）。
    trackGlobalNotice(notificationHandle);
    // 如果有重试回调，设置全局重试函数
    if (onRetry) {
      window.retryLastOperation = onRetry;
    }
  } else {
    // 简单的消息提示
    const messageHandle = (
      ElMessage as unknown as (opts: ElMessageOptions) => { close: () => void }
    )({
      message: fullMessage,
      type: errorConfig.type,
      duration: errorConfig.duration,
      showClose: true,
    });
    // A-S4：ElMessage 一般有时限会自消，但为杜绝个别 duration=0 的长驻消息跨页残留，同样追踪。
    trackGlobalNotice(messageHandle);
  }

  // 记录错误日志
  console.error(`[${errorType}]`, {
    context,
    error,
    message: fullMessage,
    quotaData,
  });
}

/**
 * 显示成功消息
 * @param {string} message - 成功消息
 * @param {Object} options - 配置选项
 */
export function showSuccess(message: string, options: ShowSuccessOptions = {}) {
  const { duration = 3000, showClose = true } = options;

  ElMessage({
    message,
    type: "success",
    duration,
    showClose,
  });
}

/**
 * 显示警告消息
 * @param {string} message - 警告消息
 * @param {Array} actions - 操作建议
 */
export function showWarning(message: string, actions: string[] = []) {
  if (actions.length > 0) {
    const actionsHtml = actions
      .map((action: string, index: number) => `${index + 1}. ${action}`)
      .join("<br>");

    ElNotification({
      title: "注意",
      dangerouslyUseHTMLString: true,
      message: `
        <div style="margin-bottom: 10px;">${message}</div>
        <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #eee;">
          <strong>建议：</strong><br>
          <div style="margin-top: 5px; font-size: 12px; line-height: 1.6;">
            ${actionsHtml}
          </div>
        </div>
      `,
      type: "warning",
      duration: 6000,
      position: "top-right",
    });
  } else {
    (ElMessage as unknown as (opts: ElMessageOptions) => void)({
      message,
      type: "warning",
      duration: 4000,
      showClose: true,
    });
  }
}

/**
 * 显示确认对话框
 * @param {string} message - 确认消息
 * @param {Object} options - 配置选项
 */
export function showConfirm(message: string, options: ShowConfirmOptions = {}) {
  const {
    title = "确认操作",
    confirmButtonText = "确定",
    cancelButtonText = "取消",
    type = "warning",
  } = options;

  return (
    ElMessageBox.confirm as unknown as (
      message: string,
      title: string,
      options: ShowConfirmOptions,
    ) => Promise<unknown>
  )(message, title, {
    confirmButtonText,
    cancelButtonText,
    type,
    dangerouslyUseHTMLString: true,
  });
}

/**
 * 处理API错误的通用方法
 * @param error - 错误对象
 * @param context - 操作上下文
 * @param onRetry - 重试回调（点击"重试"时调用）
 */
export function handleApiError(
  error: unknown,
  context: string,
  onRetry: (() => void | Promise<void>) | null = null,
) {
  // 如果是取消操作，不显示错误
  if (error === "cancel") {
    return;
  }
  const errMsg = error instanceof Error ? error.message : String(error ?? "");
  if (errMsg === "cancel") {
    return;
  }

  showFriendlyError(error, {
    context,
    showActions: true,
    onRetry,
  });
}

/**
 * 创建带错误处理的异步函数包装器
 * @param {Function} fn - 异步函数
 * @param {string} context - 操作上下文
 */
export function withErrorHandling(
  fn: (...args: unknown[]) => unknown,
  context: string,
) {
  return async (...args: unknown[]): Promise<unknown> => {
    try {
      return await fn(...args);
    } catch (error) {
      handleApiError(error, context, () => {
        void fn(...args);
      });
      throw error;
    }
  };
}

/**
 * 表单验证错误处理
 * @param {Object} errors - 验证错误对象
 */
export function handleValidationErrors(errors: Record<string, string[]>) {
  if (!errors || Object.keys(errors).length === 0) {
    return;
  }

  const errorMessages = Object.entries(errors)
    .map(([field, messages]) => {
      const fieldName = field.replace(/_/g, " ");
      const errorList = Array.isArray(messages) ? messages : [messages];
      return `• ${fieldName}: ${errorList.join(", ")}`;
    })
    .join("<br>");

  ElNotification({
    title: "表单验证失败",
    dangerouslyUseHTMLString: true,
    message: `
      <div style="margin-bottom: 10px;">请检查以下字段：</div>
      <div style="font-size: 12px; line-height: 1.6;">
        ${errorMessages}
      </div>
    `,
    type: "warning",
    duration: 8000,
    position: "top-right",
  });
}

export default {
  showFriendlyError,
  showSuccess,
  showWarning,
  showConfirm,
  handleApiError,
  withErrorHandling,
  handleValidationErrors,
};
