/**
 * Data Collection Error Handler
 * 数据采集模块统一错误处理系统
 *
 * 提供错误分类、用户友好的错误消息和建议操作
 * Validates: Requirements 7.1
 */

import { ElMessage, ElNotification } from "element-plus";
import { logError, LogLevel } from "./error-logger";

/**
 * 错误类别枚举
 */
export const ErrorCategory = {
  NETWORK: "network", // 网络错误
  VALIDATION: "validation", // 验证错误
  BUSINESS: "business", // 业务逻辑错误
  SYSTEM: "system", // 系统错误
  API_CONFIG: "api_config", // API配置错误
  COLLECTION: "collection", // 采集错误
  PERMISSION: "permission", // 权限错误
};

/**
 * 错误严重程度
 */
export const ErrorSeverity = {
  LOW: "low",
  MEDIUM: "medium",
  HIGH: "high",
  CRITICAL: "critical",
};

/**
 * 数据采集错误配置
 * 每个错误类型包含：标题、消息、建议操作、严重程度
 */
const DATA_COLLECTION_ERRORS: Record<string, ErrorConfig> = {
  // 网络相关错误
  NETWORK_TIMEOUT: {
    category: ErrorCategory.NETWORK,
    severity: ErrorSeverity.MEDIUM,
    title: "网络请求超时",
    message: "数据采集请求超时，服务器响应时间过长",
    actions: [
      "检查网络连接是否稳定",
      "尝试减少采集数量",
      "稍后重试",
      "如果问题持续，请联系技术支持",
    ],
    retryable: true,
  },

  NETWORK_OFFLINE: {
    category: ErrorCategory.NETWORK,
    severity: ErrorSeverity.HIGH,
    title: "网络连接断开",
    message: "检测到网络连接已断开",
    actions: [
      "检查网络连接",
      "确认WiFi或移动数据已开启",
      "网络恢复后系统将自动重试",
    ],
    retryable: true,
    autoRetry: true,
  },

  NETWORK_ERROR: {
    category: ErrorCategory.NETWORK,
    severity: ErrorSeverity.MEDIUM,
    title: "网络请求失败",
    message: "无法连接到数据采集服务",
    actions: [
      "检查网络连接",
      "确认服务器地址配置正确",
      "尝试刷新页面",
      "稍后重试",
    ],
    retryable: true,
  },

  // API配置错误
  API_NOT_CONFIGURED: {
    category: ErrorCategory.API_CONFIG,
    severity: ErrorSeverity.HIGH,
    title: "API未配置",
    message: "数据采集API尚未配置",
    actions: [
      "前往设置页面配置API",
      "填写必要的API密钥和参数",
      "测试API连接是否正常",
      "保存配置后重试",
    ],
    retryable: false,
    redirectTo: "/settings?tab=data-collection",
  },

  API_KEY_INVALID: {
    category: ErrorCategory.API_CONFIG,
    severity: ErrorSeverity.HIGH,
    title: "API密钥无效",
    message: "API密钥验证失败或已过期",
    actions: [
      "检查API密钥是否正确",
      "确认API密钥是否已过期",
      "重新生成API密钥",
      "更新配置后重试",
    ],
    retryable: false,
    redirectTo: "/settings?tab=data-collection",
  },

  API_QUOTA_EXCEEDED: {
    category: ErrorCategory.API_CONFIG,
    severity: ErrorSeverity.HIGH,
    title: "API配额已用完",
    message: "数据采集API的配额已达到上限",
    actions: [
      "等待配额重置（通常在每日或每月初）",
      "升级API服务套餐",
      "使用其他数据源",
      "联系服务提供商增加配额",
    ],
    retryable: false,
  },

  API_CONNECTION_FAILED: {
    category: ErrorCategory.API_CONFIG,
    severity: ErrorSeverity.MEDIUM,
    title: "API连接失败",
    message: "无法连接到配置的API服务",
    actions: [
      "检查API服务地址是否正确",
      "确认API服务是否可用",
      "测试API连接",
      "查看API服务状态页面",
    ],
    retryable: true,
  },

  // 采集相关错误
  PLATFORM_NOT_AVAILABLE: {
    category: ErrorCategory.COLLECTION,
    severity: ErrorSeverity.MEDIUM,
    title: "平台不可用",
    message: "选择的采集平台当前不可用",
    actions: ["选择其他可用平台", "稍后重试", "检查平台配置", "查看平台状态"],
    retryable: true,
  },

  COLLECTION_FAILED: {
    category: ErrorCategory.COLLECTION,
    severity: ErrorSeverity.MEDIUM,
    title: "数据采集失败",
    message: "从平台采集数据时发生错误",
    actions: [
      "检查关键词是否有效",
      "尝试减少采集数量",
      "更换采集平台",
      "稍后重试",
    ],
    retryable: true,
  },

  NO_DATA_FOUND: {
    category: ErrorCategory.COLLECTION,
    severity: ErrorSeverity.LOW,
    title: "未找到数据",
    message: "根据当前条件未找到任何数据",
    actions: [
      "尝试使用不同的关键词",
      "调整搜索条件",
      "扩大日期范围",
      "选择其他平台",
    ],
    retryable: false,
  },

  RATE_LIMIT_EXCEEDED: {
    category: ErrorCategory.COLLECTION,
    severity: ErrorSeverity.MEDIUM,
    title: "请求频率过高",
    message: "采集请求过于频繁，已被限流",
    actions: [
      "等待一段时间后重试",
      "减少采集频率",
      "使用批量采集功能",
      "升级服务套餐",
    ],
    retryable: true,
    retryDelay: 60000, // 60秒后重试
  },

  INVALID_KEYWORDS: {
    category: ErrorCategory.VALIDATION,
    severity: ErrorSeverity.LOW,
    title: "关键词无效",
    message: "输入的关键词不符合要求",
    actions: [
      "检查关键词格式",
      "避免使用特殊字符",
      "确保关键词长度在限制范围内",
      "参考关键词输入提示",
    ],
    retryable: false,
  },

  INVALID_PLATFORM_SELECTION: {
    category: ErrorCategory.VALIDATION,
    severity: ErrorSeverity.LOW,
    title: "平台选择无效",
    message: "请至少选择一个采集平台",
    actions: ["选择至少一个平台", "确认平台已启用", "检查平台配置"],
    retryable: false,
  },

  // 权限错误
  PERMISSION_DENIED: {
    category: ErrorCategory.PERMISSION,
    severity: ErrorSeverity.HIGH,
    title: "权限不足",
    message: "您没有权限执行此数据采集操作",
    actions: ["联系管理员申请权限", "确认账户角色", "检查账户状态"],
    retryable: false,
  },

  // 系统错误
  SYSTEM_ERROR: {
    category: ErrorCategory.SYSTEM,
    severity: ErrorSeverity.CRITICAL,
    title: "系统错误",
    message: "数据采集系统发生未预期的错误",
    actions: [
      "刷新页面重试",
      "清除浏览器缓存",
      "如果问题持续，请联系技术支持",
      "提供错误ID以便快速定位问题",
    ],
    retryable: true,
  },

  STORAGE_ERROR: {
    category: ErrorCategory.SYSTEM,
    severity: ErrorSeverity.HIGH,
    title: "存储错误",
    message: "保存采集数据时发生错误",
    actions: [
      "检查浏览器存储空间",
      "清理不必要的数据",
      "重试保存操作",
      "联系技术支持",
    ],
    retryable: true,
  },
};

/**
 * 数据采集错误处理器类
 */
/** 单条错误日志记录 */
interface ErrorLogEntry {
  timestamp: string;
  context: string;
  errorCode: string;
  category: string;
  severity: string;
  message: string;
  originalError: {
    message?: string;
    stack?: string;
    code?: string;
    response: { status: number; data: unknown } | null;
  };
  userAgent: string;
  url: string;
}

/** 错误配置（DATA_COLLECTION_ERRORS 单项） */
interface ErrorConfig {
  category: string;
  severity: string;
  title: string;
  message: string;
  actions: string[];
  retryable: boolean;
  autoRetry?: boolean;
  redirectTo?: string;
  retryDelay?: number;
}

/** 带错误代码的错误信息（getErrorConfig 返回） */
interface ErrorInfo extends ErrorConfig {
  code: string;
}

/** 原始错误（axios 错误形状） */
interface RawError {
  message?: string;
  code?: string;
  errorCode?: string;
  stack?: string;
  response?: { status: number; data?: { code?: string } };
}

/** classifyError 上下文 */
interface ClassifyContext {
  context?: string;
}

/** handleError 选项 */
interface HandleErrorOptions {
  context?: string;
  showNotification?: boolean;
  onRetry?: (() => void) | null;
  silent?: boolean;
}

/** showErrorNotification 选项 */
interface ShowErrorOptions {
  context?: string;
  onRetry?: (() => void) | null;
}

/** getErrorLog 过滤条件 */
interface ErrorLogFilters {
  category?: string;
  severity?: string;
  startTime?: string;
  endTime?: string;
}

/** showDataCollectionSuccess 选项 */
interface ShowSuccessOptions {
  duration?: number;
  showClose?: boolean;
}

/** DataCollectionErrorHandler 构造选项 */
interface DataCollectionErrorHandlerOptions {
  debug?: boolean;
  onRetry?: (() => void) | null;
  maxLogSize?: number;
}

export class DataCollectionErrorHandler {
  /** 是否开启调试输出 */
  debug: boolean;
  /** 全局重试回调（点击"重试"时调用） */
  onRetry: (() => void) | null;
  /** 错误日志（最新在前，超出 maxLogSize 截断） */
  errorLog: ErrorLogEntry[];
  /** 错误日志最大条数 */
  maxLogSize: number;

  constructor(options: DataCollectionErrorHandlerOptions = {}) {
    this.debug = options.debug || false;
    this.onRetry = options.onRetry || null;
    this.errorLog = [];
    this.maxLogSize = options.maxLogSize || 100;
  }

  /**
   * 分类错误
   * @param {Error} error - 原始错误对象
   * @param {Object} context - 错误上下文
   * @returns {Object} 分类后的错误信息
   */
  classifyError(error: RawError, context: ClassifyContext = {}): ErrorInfo {
    // 检查是否是网络错误
    if (this.isNetworkError(error)) {
      if (error.code === "ECONNABORTED" || error.message?.includes("timeout")) {
        return this.getErrorConfig("NETWORK_TIMEOUT");
      }
      if (!navigator.onLine) {
        return this.getErrorConfig("NETWORK_OFFLINE");
      }
      return this.getErrorConfig("NETWORK_ERROR");
    }

    // 检查HTTP状态码
    if (error.response) {
      const status = error.response.status;
      const data = error.response.data;

      switch (status) {
        case 400:
          // 根据错误消息细分
          if (data?.code === "INVALID_KEYWORDS") {
            return this.getErrorConfig("INVALID_KEYWORDS");
          }
          if (data?.code === "INVALID_PLATFORM") {
            return this.getErrorConfig("INVALID_PLATFORM_SELECTION");
          }
          return this.getErrorConfig("COLLECTION_FAILED");

        case 401:
          return this.getErrorConfig("API_KEY_INVALID");

        case 403:
          return this.getErrorConfig("PERMISSION_DENIED");

        case 404:
          return this.getErrorConfig("NO_DATA_FOUND");

        case 429:
          return this.getErrorConfig("RATE_LIMIT_EXCEEDED");

        case 503:
          return this.getErrorConfig("PLATFORM_NOT_AVAILABLE");

        default:
          if (status >= 500) {
            return this.getErrorConfig("SYSTEM_ERROR");
          }
      }
    }

    // 检查业务错误代码
    const bizCode = error.code || error.errorCode;
    if (bizCode) {
      if (DATA_COLLECTION_ERRORS[bizCode]) {
        return this.getErrorConfig(bizCode);
      }
    }

    // 检查错误消息关键词
    const message = error.message || "";
    if (message.includes("API") && message.includes("not configured")) {
      return this.getErrorConfig("API_NOT_CONFIGURED");
    }
    if (message.includes("quota") || message.includes("limit")) {
      return this.getErrorConfig("API_QUOTA_EXCEEDED");
    }
    if (message.includes("storage") || message.includes("quota")) {
      return this.getErrorConfig("STORAGE_ERROR");
    }

    // 默认系统错误
    return this.getErrorConfig("SYSTEM_ERROR");
  }

  /**
   * 获取错误配置
   * @param {string} errorCode - 错误代码
   * @returns {Object} 错误配置对象
   */
  getErrorConfig(errorCode: string): ErrorInfo {
    const config = DATA_COLLECTION_ERRORS[errorCode];
    if (!config) {
      return { code: "SYSTEM_ERROR", ...DATA_COLLECTION_ERRORS.SYSTEM_ERROR };
    }
    return {
      code: errorCode,
      ...config,
    };
  }

  /**
   * 判断是否是网络错误
   * @param {Error} error - 错误对象
   * @returns {boolean}
   */
  isNetworkError(error: RawError): boolean {
    return Boolean(
      !error.response &&
        (error.code === "ERR_NETWORK" ||
          error.code === "ECONNABORTED" ||
          error.message?.includes("Network Error") ||
          error.message?.includes("network")),
    );
  }

  /**
   * 处理错误并显示用户友好的消息
   * @param {Error} error - 原始错误
   * @param {Object} options - 处理选项
   */
  handleError(error: RawError, options: HandleErrorOptions = {}): ErrorInfo {
    const {
      context = "数据采集",
      showNotification = true,
      onRetry = null,
      silent = false,
    } = options;

    // 分类错误
    const errorInfo = this.classifyError(error, { context });

    // 记录错误日志
    this.logError(error, errorInfo, context);

    // 如果是静默模式，不显示通知
    if (silent) {
      return errorInfo;
    }

    // 显示错误通知
    if (showNotification) {
      this.showErrorNotification(errorInfo, {
        context,
        onRetry: onRetry || this.onRetry,
      });
    }

    return errorInfo;
  }

  /**
   * 显示错误通知
   * @param {Object} errorInfo - 错误信息
   * @param {Object} options - 显示选项
   */
  showErrorNotification(errorInfo: ErrorInfo, options: ShowErrorOptions = {}) {
    const { context = "", onRetry = null } = options;

    // 构建操作建议HTML
    const actionsHtml = errorInfo.actions
      .map((action, index) => `${index + 1}. ${action}`)
      .join("<br>");

    // 构建完整消息
    let fullMessage = errorInfo.message;
    if (context) {
      fullMessage = `${context}失败：${fullMessage}`;
    }

    // 添加错误ID（用于技术支持）
    const errorId = this.generateErrorId();

    // 根据严重程度选择通知类型
    const notificationType = this.getNotificationType(errorInfo.severity);

    // 显示通知
    ElNotification({
      title: errorInfo.title as string,
      dangerouslyUseHTMLString: true,
      message: `
        <div style="margin-bottom: 10px;">${fullMessage}</div>
        <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #eee;">
          <strong>建议操作：</strong><br>
          <div style="margin-top: 5px; font-size: 12px; line-height: 1.6; color: #666;">
            ${actionsHtml}
          </div>
        </div>
        ${
          errorInfo.retryable && onRetry
            ? `
          <div style="margin-top: 12px; padding-top: 10px; border-top: 1px solid #eee;">
            <button 
              class="el-button el-button--primary el-button--small" 
              onclick="window.__dataCollectionRetry && window.__dataCollectionRetry()"
              style="width: 100%;"
            >
              <i class="el-icon-refresh"></i> 重试
            </button>
          </div>
        `
            : ""
        }
        ${
          errorInfo.redirectTo
            ? `
          <div style="margin-top: 12px; padding-top: 10px; border-top: 1px solid #eee;">
            <button 
              class="el-button el-button--primary el-button--small" 
              onclick="window.location.href='${errorInfo.redirectTo}'"
              style="width: 100%;"
            >
              <i class="el-icon-setting"></i> 前往配置
            </button>
          </div>
        `
            : ""
        }
        <div style="margin-top: 10px; font-size: 11px; color: #999;">
          错误ID: ${errorId}
        </div>
      `,
      type: notificationType,
      duration: this.getNotificationDuration(errorInfo.severity),
      position: "top-right",
      customClass: "data-collection-error-notification",
    });

    // 设置重试回调
    if (errorInfo.retryable && onRetry) {
      (window as Window & { __dataCollectionRetry?: () => void }).__dataCollectionRetry =
        () => {
          if (errorInfo.retryDelay) {
            ElMessage.info(`将在 ${errorInfo.retryDelay / 1000} 秒后重试...`);
            setTimeout(() => onRetry(), errorInfo.retryDelay);
          } else {
            onRetry();
          }
        };
    }
  }

  /**
   * 获取通知类型
   * @param {string} severity - 严重程度
   * @returns {string} Element Plus通知类型
   */
  getNotificationType(severity: string): "warning" | "error" {
    const typeMap: Record<string, "warning" | "error"> = {
      [ErrorSeverity.LOW]: "warning",
      [ErrorSeverity.MEDIUM]: "warning",
      [ErrorSeverity.HIGH]: "error",
      [ErrorSeverity.CRITICAL]: "error",
    };
    return typeMap[severity] || "error";
  }

  /**
   * 获取通知显示时长
   * @param {string} severity - 严重程度
   * @returns {number} 显示时长（毫秒）
   */
  getNotificationDuration(severity: string): number {
    const durationMap: Record<string, number> = {
      [ErrorSeverity.LOW]: 5000,
      [ErrorSeverity.MEDIUM]: 8000,
      [ErrorSeverity.HIGH]: 10000,
      [ErrorSeverity.CRITICAL]: 0, // 不自动关闭
    };
    return durationMap[severity] || 8000;
  }

  /**
   * 记录错误日志
   * @param {Error} originalError - 原始错误
   * @param {Object} errorInfo - 分类后的错误信息
   * @param {string} context - 错误上下文
   */
  logError(
    originalError: RawError,
    errorInfo: ErrorInfo,
    context: string,
  ) {
    const logEntry: ErrorLogEntry = {
      timestamp: new Date().toISOString(),
      context,
      errorCode: errorInfo.code,
      category: errorInfo.category,
      severity: errorInfo.severity,
      message: errorInfo.message,
      originalError: {
        message: originalError.message,
        stack: originalError.stack,
        code: originalError.code,
        response: originalError.response
          ? {
              status: originalError.response.status,
              data: originalError.response.data,
            }
          : null,
      },
      userAgent: navigator.userAgent,
      url: window.location.href,
    };

    // 添加到日志
    this.errorLog.unshift(logEntry);

    // 限制日志大小
    if (this.errorLog.length > this.maxLogSize) {
      this.errorLog = this.errorLog.slice(0, this.maxLogSize);
    }

    // 调试模式下输出到控制台
    if (this.debug) {
      console.group(`[DataCollectionError] ${errorInfo.code}`);
      console.error("Error Info:", errorInfo);
      console.error("Original Error:", originalError);
      console.error("Context:", context);
      console.groupEnd();
    }

    // 使用全局错误日志系统记录错误
    // 将严重程度映射到日志级别
    const levelMap: Record<string, (typeof LogLevel)[keyof typeof LogLevel]> = {
      low: LogLevel.INFO,
      medium: LogLevel.WARN,
      high: LogLevel.ERROR,
      critical: LogLevel.CRITICAL,
    };

    logError(originalError, {
      context: `DataCollection: ${context}`,
      module: "data_collection",
      level: levelMap[errorInfo.severity] || LogLevel.ERROR,
      category: errorInfo.category,
      metadata: {
        errorCode: errorInfo.code,
        userMessage: errorInfo.message,
        actions: errorInfo.actions,
        retryable: errorInfo.retryable,
      },
    });

    // 发送到错误追踪系统（如果存在）
    const w = window as Window & {
      errorTracker?: { trackError: (err: unknown, meta: unknown) => void };
    };
    if (w.errorTracker) {
      w.errorTracker.trackError(originalError, {
        module: "data_collection",
        context,
        errorCode: errorInfo.code,
        category: errorInfo.category,
        severity: errorInfo.severity,
      });
    }
  }

  /**
   * 生成错误ID
   * @returns {string} 错误ID
   */
  generateErrorId() {
    const timestamp = Date.now().toString(36);
    const random = Math.random().toString(36).substring(2, 8);
    return `DC-${timestamp}-${random}`.toUpperCase();
  }

  /**
   * 获取错误日志
   * @param {Object} filters - 过滤条件
   * @returns {Array} 错误日志数组
   */
  getErrorLog(filters: ErrorLogFilters = {}): ErrorLogEntry[] {
    let logs = [...this.errorLog];

    if (filters.category) {
      logs = logs.filter((log) => log.category === filters.category);
    }

    if (filters.severity) {
      logs = logs.filter((log) => log.severity === filters.severity);
    }

    if (filters.startTime) {
      logs = logs.filter(
        (log) => new Date(log.timestamp) >= new Date(filters.startTime!),
      );
    }

    if (filters.endTime) {
      logs = logs.filter(
        (log) => new Date(log.timestamp) <= new Date(filters.endTime!),
      );
    }

    return logs;
  }

  /**
   * 清除错误日志
   */
  clearErrorLog() {
    this.errorLog = [];
  }

  /**
   * 获取错误统计
   * @returns {Object} 错误统计信息
   */
  getErrorStats() {
    const stats: {
      total: number;
      byCategory: Record<string, number>;
      bySeverity: Record<string, number>;
      recent: ErrorLogEntry[];
    } = {
      total: this.errorLog.length,
      byCategory: {},
      bySeverity: {},
      recent: this.errorLog.slice(0, 10),
    };

    this.errorLog.forEach((log) => {
      // 按类别统计
      stats.byCategory[log.category] =
        (stats.byCategory[log.category] || 0) + 1;

      // 按严重程度统计
      stats.bySeverity[log.severity] =
        (stats.bySeverity[log.severity] || 0) + 1;
    });

    return stats;
  }
}

/**
 * 创建默认错误处理器实例
 */
export const dataCollectionErrorHandler = new DataCollectionErrorHandler({
  debug: import.meta.env.DEV,
});

/**
 * 便捷方法：处理数据采集错误
 * @param {Error} error - 错误对象
 * @param {Object} options - 选项
 */
export function handleDataCollectionError(
  error: RawError,
  options: HandleErrorOptions = {},
): ErrorInfo {
  return dataCollectionErrorHandler.handleError(error, options);
}

/**
 * 便捷方法：显示成功消息
 * @param {string} message - 成功消息
 * @param {Object} options - 选项
 */
export function showDataCollectionSuccess(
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
 * 便捷方法：显示警告消息
 * @param {string} message - 警告消息
 * @param {Array} actions - 建议操作
 */
export function showDataCollectionWarning(message: string, actions: string[] = []) {
  if (actions.length > 0) {
    const actionsHtml = actions
      .map((action, index) => `${index + 1}. ${action}`)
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
    ElMessage({
      message,
      type: "warning",
      duration: 4000,
      showClose: true,
    });
  }
}

export default {
  ErrorCategory,
  ErrorSeverity,
  DataCollectionErrorHandler,
  dataCollectionErrorHandler,
  handleDataCollectionError,
  showDataCollectionSuccess,
  showDataCollectionWarning,
};
