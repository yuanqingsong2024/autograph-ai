/**
 * 友好的错误处理工具
 * 提供清晰的错误提示和操作指引
 */

import { ElMessage, ElMessageBox, ElNotification } from "element-plus";

// ==================== 类型定义 ====================

/** HTTP 状态码映射 */
type HttpStatus = 400 | 401 | 403 | 404 | 422 | 500 | 502 | 503 | 504;

/** 错误代码 */
type ErrorCode = "ECONNABORTED" | "NETWORK_ERROR" | "ERR_NETWORK" | "ERR_TIMEOUT";

/** 错误消息配置 */
interface ErrorMessageConfig {
  title: string;
  message: string;
  actions: string[];
  type: string;
  duration: number;
}

/** HTTP 错误（axios 形状） */
interface HttpErrorLike {
  response?: {
    status?: number;
    data?: { detail?: string; message?: string };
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
    500: "SERVER_ERROR",
    502: "SERVER_ERROR",
    503: "SERVER_ERROR",
    504: "TIMEOUT_ERROR",
  };
  return statusMap[status] || "BUSINESS_ERROR";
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
export function showFriendlyError(
  error: unknown,
  options: FriendlyErrorOptions = {},
) {
  const { context = "", showActions = true, onRetry = null } = options;

  // 确定错误类型
  let errorType = "BUSINESS_ERROR";
  let customMessage: string | null = null;

  const err = error as HttpErrorLike;

  if (err.response) {
    // HTTP错误
    const status = err.response.status;
    const data = err.response.data;
    errorType = getErrorTypeByStatus(status ?? 0);
    customMessage = (data?.detail || data?.message) as string | null;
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

  // 构建完整的错误消息
  let fullMessage = errorConfig.message;
  if (context) {
    fullMessage = `${context}：${fullMessage}`;
  }
  if (customMessage && customMessage !== errorConfig.message) {
    fullMessage += `\n详细信息：${customMessage}`;
  }

  // 显示错误通知
  if (showActions && errorConfig.actions && errorConfig.actions.length > 0) {
    // 使用通知显示，包含操作建议
    const actionsHtml = errorConfig.actions
      .map((action: string, index: number) => `${index + 1}. ${action}`)
      .join("<br>");

    (ElNotification as unknown as (opts: ElNotificationOptions) => void)({
      title: errorConfig.title,
      dangerouslyUseHTMLString: true,
      message: `
        <div style="margin-bottom: 10px;">${fullMessage}</div>
        <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #eee;">
          <strong>建议操作：</strong><br>
          <div style="margin-top: 5px; font-size: 12px; line-height: 1.6;">
            ${actionsHtml}
          </div>
        </div>
        ${onRetry ? '<div style="margin-top: 10px;"><button class="el-button el-button--primary el-button--small" onclick="window.retryLastOperation()">重试</button></div>' : ""}
      `,
      type: errorConfig.type,
      duration: errorConfig.duration,
      position: "top-right",
    });

    // 如果有重试回调，设置全局重试函数
    if (onRetry) {
      window.retryLastOperation = onRetry;
    }
  } else {
    // 简单的消息提示
    (ElMessage as unknown as (opts: ElMessageOptions) => void)({
      message: fullMessage,
      type: errorConfig.type,
      duration: errorConfig.duration,
      showClose: true,
    });
  }

  // 记录错误日志
  console.error(`[${errorType}]`, {
    context,
    error,
    message: fullMessage,
  });
}

/**
 * 显示成功消息
 * @param {string} message - 成功消息
 * @param {Object} options - 配置选项
 */
export function showSuccess(
  message: string,
  options: ShowSuccessOptions = {},
) {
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
export function showConfirm(
  message: string,
  options: ShowConfirmOptions = {},
) {
  const {
    title = "确认操作",
    confirmButtonText = "确定",
    cancelButtonText = "取消",
    type = "warning",
  } = options;

  return (ElMessageBox.confirm as unknown as (
    message: string,
    title: string,
    options: ShowConfirmOptions,
  ) => Promise<unknown>)(message, title, {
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
  const errMsg =
    error instanceof Error ? error.message : String(error ?? "");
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
