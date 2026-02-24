/**
 * Error Logger System
 * 错误日志系统 - 详细错误日志记录、用户友好的通用消息、错误报告机制
 *
 * 功能：
 * - 详细的错误日志记录（包含堆栈、上下文、用户环境）
 * - 用户友好的通用错误消息
 * - 错误报告机制（本地存储、远程上报）
 * - 错误统计和分析
 * - 错误日志导出
 *
 * Validates: Requirements 7.4
 */

import { createLogger } from "./logger";

/**
 * 日志级别
 */
export const LogLevel = {
  DEBUG: "debug",
  INFO: "info",
  WARN: "warn",
  ERROR: "error",
  CRITICAL: "critical",
};

/**
 * 错误日志条目的状态
 */
export const ErrorLogStatus = {
  PENDING: "pending", // 待处理
  REPORTED: "reported", // 已报告
  ACKNOWLEDGED: "acknowledged", // 已确认
  RESOLVED: "resolved", // 已解决
};

/**
 * 错误日志系统类
 */
export class ErrorLogger {
  constructor(options = {}) {
    this.logger = createLogger("ErrorLogger");

    // 配置
    this.maxLogSize = options.maxLogSize || 500;
    this.enableRemoteReporting = options.enableRemoteReporting !== false;
    this.reportEndpoint = options.reportEndpoint || "/api/error-reports";
    this.batchReportSize = options.batchReportSize || 10;
    this.batchReportInterval = options.batchReportInterval || 60000; // 1分钟
    this.enableLocalStorage = options.enableLocalStorage !== false;
    this.storageKey = options.storageKey || "error_logs";

    // 日志存储
    this.errorLogs = [];
    this.pendingReports = [];

    // 统计信息
    this.stats = {
      total: 0,
      byLevel: {},
      byCategory: {},
      byModule: {},
      reported: 0,
      failed: 0,
    };

    // 定时器
    this.reportTimer = null;

    // 初始化
    this.initialize();
  }

  /**
   * 初始化错误日志系统
   */
  initialize() {
    // 从localStorage恢复日志
    if (this.enableLocalStorage) {
      this.restoreFromStorage();
    }

    // 启动定时报告
    if (this.enableRemoteReporting) {
      this.startBatchReporting();
    }

    // 监听全局错误
    this.setupGlobalErrorHandlers();

    this.logger.info("Error logger initialized");
  }

  /**
   * 设置全局错误处理器
   */
  setupGlobalErrorHandlers() {
    // 捕获未处理的Promise拒绝
    window.addEventListener("unhandledrejection", (event) => {
      this.logError(event.reason, {
        context: "Unhandled Promise Rejection",
        module: "global",
        level: LogLevel.CRITICAL,
      });
    });

    // 捕获全局错误
    window.addEventListener("error", (event) => {
      this.logError(event.error || new Error(event.message), {
        context: "Global Error",
        module: "global",
        level: LogLevel.CRITICAL,
        filename: event.filename,
        lineno: event.lineno,
        colno: event.colno,
      });
    });
  }

  /**
   * 记录错误
   * @param {Error|string} error - 错误对象或消息
   * @param {Object} options - 选项
   */
  logError(error, options = {}) {
    const {
      context = "Unknown",
      module = "unknown",
      level = LogLevel.ERROR,
      category = "system",
      userId = null,
      sessionId = this.getSessionId(),
      metadata = {},
    } = options;

    // 创建日志条目
    const logEntry = {
      id: this.generateLogId(),
      timestamp: new Date().toISOString(),
      level,
      category,
      module,
      context,

      // 错误信息
      error: {
        message: error?.message || String(error),
        stack: error?.stack || "",
        code: error?.code || null,
        name: error?.name || "Error",
      },

      // 用户和会话信息
      userId,
      sessionId,

      // 环境信息
      environment: {
        userAgent: navigator.userAgent,
        url: window.location.href,
        viewport: {
          width: window.innerWidth,
          height: window.innerHeight,
        },
        timestamp: new Date().toISOString(),
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      },

      // 额外元数据
      metadata,

      // 报告状态
      status: ErrorLogStatus.PENDING,
      reportAttempts: 0,
      lastReportTime: null,
    };

    // 添加到日志
    this.errorLogs.unshift(logEntry);

    // 限制日志大小
    if (this.errorLogs.length > this.maxLogSize) {
      this.errorLogs = this.errorLogs.slice(0, this.maxLogSize);
    }

    // 更新统计
    this.updateStats(logEntry);

    // 保存到localStorage
    if (this.enableLocalStorage) {
      this.saveToStorage();
    }

    // 添加到待报告队列
    if (this.enableRemoteReporting && level !== LogLevel.DEBUG) {
      this.pendingReports.push(logEntry.id);
    }

    // 输出到控制台（开发环境）
    if (import.meta.env.DEV) {
      this.logToConsole(logEntry);
    }

    return logEntry;
  }

  /**
   * 更新统计信息
   * @param {Object} logEntry - 日志条目
   */
  updateStats(logEntry) {
    this.stats.total++;

    // 按级别统计
    this.stats.byLevel[logEntry.level] =
      (this.stats.byLevel[logEntry.level] || 0) + 1;

    // 按类别统计
    this.stats.byCategory[logEntry.category] =
      (this.stats.byCategory[logEntry.category] || 0) + 1;

    // 按模块统计
    this.stats.byModule[logEntry.module] =
      (this.stats.byModule[logEntry.module] || 0) + 1;
  }

  /**
   * 输出到控制台
   * @param {Object} logEntry - 日志条目
   */
  logToConsole(logEntry) {
    const style = this.getConsoleStyle(logEntry.level);
    const prefix = `%c[${logEntry.level.toUpperCase()}] ${logEntry.module}:${logEntry.context}`;

    console.log(prefix, style, logEntry.error.message, logEntry);
  }

  /**
   * 获取控制台样式
   * @param {string} level - 日志级别
   * @returns {string} CSS样式
   */
  getConsoleStyle(level) {
    const styles = {
      [LogLevel.DEBUG]: "color: #999; font-weight: normal;",
      [LogLevel.INFO]: "color: #0066cc; font-weight: normal;",
      [LogLevel.WARN]: "color: #ff9900; font-weight: bold;",
      [LogLevel.ERROR]: "color: #cc0000; font-weight: bold;",
      [LogLevel.CRITICAL]:
        "color: #cc0000; font-weight: bold; background: #ffcccc;",
    };
    return styles[level] || styles[LogLevel.ERROR];
  }

  /**
   * 启动批量报告
   */
  startBatchReporting() {
    this.reportTimer = setInterval(() => {
      this.reportPendingErrors();
    }, this.batchReportInterval);
  }

  /**
   * 停止批量报告
   */
  stopBatchReporting() {
    if (this.reportTimer) {
      clearInterval(this.reportTimer);
      this.reportTimer = null;
    }
  }

  /**
   * 报告待处理的错误
   */
  async reportPendingErrors() {
    if (this.pendingReports.length === 0) {
      return;
    }

    // 获取待报告的日志
    const logsToReport = this.pendingReports
      .slice(0, this.batchReportSize)
      .map((id) => this.errorLogs.find((log) => log.id === id))
      .filter(Boolean);

    if (logsToReport.length === 0) {
      return;
    }

    try {
      // 发送报告
      await this.sendErrorReport(logsToReport);

      // 更新状态
      logsToReport.forEach((log) => {
        log.status = ErrorLogStatus.REPORTED;
        log.reportAttempts++;
        log.lastReportTime = new Date().toISOString();
        this.stats.reported++;
      });

      // 从待报告队列中移除
      this.pendingReports = this.pendingReports.filter(
        (id) => !logsToReport.find((log) => log.id === id),
      );

      this.logger.info(`Reported ${logsToReport.length} errors`);
    } catch (error) {
      this.logger.error("Failed to report errors:", error);
      this.stats.failed++;

      // 重试次数限制
      logsToReport.forEach((log) => {
        if (log.reportAttempts >= 3) {
          this.pendingReports = this.pendingReports.filter(
            (id) => id !== log.id,
          );
        }
      });
    }
  }

  /**
   * 发送错误报告
   * @param {Array} logs - 日志数组
   */
  async sendErrorReport(logs) {
    if (!this.enableRemoteReporting) {
      return;
    }

    const response = await fetch(this.reportEndpoint, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        errors: logs,
        timestamp: new Date().toISOString(),
        stats: this.stats,
      }),
    });

    if (!response.ok) {
      throw new Error(`Failed to report errors: ${response.statusText}`);
    }

    return response.json();
  }

  /**
   * 获取错误日志
   * @param {Object} filters - 过滤条件
   * @returns {Array} 日志数组
   */
  getErrorLogs(filters = {}) {
    let logs = [...this.errorLogs];

    if (filters.level) {
      logs = logs.filter((log) => log.level === filters.level);
    }

    if (filters.category) {
      logs = logs.filter((log) => log.category === filters.category);
    }

    if (filters.module) {
      logs = logs.filter((log) => log.module === filters.module);
    }

    if (filters.startTime) {
      const startTime = new Date(filters.startTime);
      logs = logs.filter((log) => new Date(log.timestamp) >= startTime);
    }

    if (filters.endTime) {
      const endTime = new Date(filters.endTime);
      logs = logs.filter((log) => new Date(log.timestamp) <= endTime);
    }

    if (filters.status) {
      logs = logs.filter((log) => log.status === filters.status);
    }

    if (filters.limit) {
      logs = logs.slice(0, filters.limit);
    }

    return logs;
  }

  /**
   * 获取错误统计
   * @returns {Object} 统计信息
   */
  getStats() {
    return {
      ...this.stats,
      totalLogs: this.errorLogs.length,
      pendingReports: this.pendingReports.length,
      recentErrors: this.errorLogs.slice(0, 10),
    };
  }

  /**
   * 清除错误日志
   * @param {Object} filters - 过滤条件
   */
  clearErrorLogs(filters = {}) {
    if (Object.keys(filters).length === 0) {
      // 清除所有日志
      this.errorLogs = [];
      this.pendingReports = [];
      this.stats = {
        total: 0,
        byLevel: {},
        byCategory: {},
        byModule: {},
        reported: 0,
        failed: 0,
      };
    } else {
      // 清除符合条件的日志
      const logsToKeep = this.errorLogs.filter((log) => {
        if (filters.level && log.level === filters.level) return false;
        if (filters.category && log.category === filters.category) return false;
        if (filters.module && log.module === filters.module) return false;
        if (filters.before) {
          const beforeTime = new Date(filters.before);
          if (new Date(log.timestamp) < beforeTime) return false;
        }
        return true;
      });

      this.errorLogs = logsToKeep;
      this.pendingReports = this.pendingReports.filter((id) =>
        logsToKeep.find((log) => log.id === id),
      );
    }

    if (this.enableLocalStorage) {
      this.saveToStorage();
    }
  }

  /**
   * 导出错误日志
   * @param {Object} filters - 过滤条件
   * @returns {string} JSON字符串
   */
  exportErrorLogs(filters = {}) {
    const logs = this.getErrorLogs(filters);
    return JSON.stringify(
      {
        exportTime: new Date().toISOString(),
        stats: this.getStats(),
        logs,
      },
      null,
      2,
    );
  }

  /**
   * 下载错误日志
   * @param {Object} filters - 过滤条件
   */
  downloadErrorLogs(filters = {}) {
    const data = this.exportErrorLogs(filters);
    const blob = new Blob([data], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `error-logs-${new Date().toISOString().split("T")[0]}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  /**
   * 保存到localStorage
   */
  saveToStorage() {
    try {
      const data = {
        logs: this.errorLogs.slice(0, 100), // 只保存最近100条
        stats: this.stats,
        timestamp: new Date().toISOString(),
      };
      localStorage.setItem(this.storageKey, JSON.stringify(data));
    } catch (error) {
      this.logger.error("Failed to save error logs to storage:", error);
    }
  }

  /**
   * 从localStorage恢复
   */
  restoreFromStorage() {
    try {
      const data = localStorage.getItem(this.storageKey);
      if (data) {
        const parsed = JSON.parse(data);
        this.errorLogs = parsed.logs || [];
        this.stats = parsed.stats || this.stats;
      }
    } catch (error) {
      this.logger.error("Failed to restore error logs from storage:", error);
    }
  }

  /**
   * 生成日志ID
   * @returns {string} 日志ID
   */
  generateLogId() {
    const timestamp = Date.now().toString(36);
    const random = Math.random().toString(36).substring(2, 8);
    return `LOG-${timestamp}-${random}`.toUpperCase();
  }

  /**
   * 获取会话ID
   * @returns {string} 会话ID
   */
  getSessionId() {
    let sessionId = sessionStorage.getItem("error_logger_session_id");
    if (!sessionId) {
      sessionId =
        `SESSION-${Date.now()}-${Math.random().toString(36).substring(2, 8)}`.toUpperCase();
      sessionStorage.setItem("error_logger_session_id", sessionId);
    }
    return sessionId;
  }

  /**
   * 销毁错误日志系统
   */
  destroy() {
    this.stopBatchReporting();
    this.saveToStorage();
    this.logger.info("Error logger destroyed");
  }
}

/**
 * 创建全局错误日志系统实例
 */
export const errorLogger = new ErrorLogger({
  maxLogSize: 500,
  enableRemoteReporting: true,
  reportEndpoint: "/api/error-reports",
  batchReportSize: 10,
  batchReportInterval: 60000,
  enableLocalStorage: true,
  storageKey: "error_logs",
});

/**
 * 便捷方法：记录错误
 * @param {Error|string} error - 错误对象或消息
 * @param {Object} options - 选项
 */
export function logError(error, options = {}) {
  return errorLogger.logError(error, options);
}

/**
 * 便捷方法：记录警告
 * @param {string} message - 警告消息
 * @param {Object} options - 选项
 */
export function logWarning(message, options = {}) {
  return errorLogger.logError(new Error(message), {
    level: LogLevel.WARN,
    ...options,
  });
}

/**
 * 便捷方法：记录信息
 * @param {string} message - 信息消息
 * @param {Object} options - 选项
 */
export function logInfo(message, options = {}) {
  return errorLogger.logError(new Error(message), {
    level: LogLevel.INFO,
    ...options,
  });
}

/**
 * 便捷方法：获取错误统计
 * @returns {Object} 统计信息
 */
export function getErrorStats() {
  return errorLogger.getStats();
}

/**
 * 便捷方法：获取错误日志
 * @param {Object} filters - 过滤条件
 * @returns {Array} 日志数组
 */
export function getErrorLogs(filters = {}) {
  return errorLogger.getErrorLogs(filters);
}

/**
 * 便捷方法：导出错误日志
 * @param {Object} filters - 过滤条件
 * @returns {string} JSON字符串
 */
export function exportErrorLogs(filters = {}) {
  return errorLogger.exportErrorLogs(filters);
}

/**
 * 便捷方法：下载错误日志
 * @param {Object} filters - 过滤条件
 */
export function downloadErrorLogs(filters = {}) {
  return errorLogger.downloadErrorLogs(filters);
}

export default {
  LogLevel,
  ErrorLogStatus,
  ErrorLogger,
  errorLogger,
  logError,
  logWarning,
  logInfo,
  getErrorStats,
  getErrorLogs,
  exportErrorLogs,
  downloadErrorLogs,
};
