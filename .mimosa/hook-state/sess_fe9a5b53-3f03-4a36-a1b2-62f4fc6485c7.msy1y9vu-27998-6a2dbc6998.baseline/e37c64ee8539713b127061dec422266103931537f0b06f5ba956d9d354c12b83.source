/**
 * error-logger - 统一错误日志记录
 *
 * 供 data-collection-error-handler 等模块使用，将结构化错误信息
 * 输出到控制台，并对接可选的全局错误追踪系统（window.errorTracker）。
 *
 * 设计为轻量、零依赖，避免与 utils/logger.ts 的业务日志混淆职责。
 */

/** 日志级别枚举值 */
export const LogLevel = {
  DEBUG: "debug",
  INFO: "info",
  WARN: "warn",
  ERROR: "error",
  CRITICAL: "critical",
} as const;

export type LogLevelValue = (typeof LogLevel)[keyof typeof LogLevel];

/** 结构化错误日志的附加信息 */
export interface ErrorLogOptions {
  /** 错误发生的上下文描述（如模块名 + 操作） */
  context?: string;
  /** 所属模块标识 */
  module?: string;
  /** 日志级别，默认 ERROR */
  level?: LogLevelValue;
  /** 错误分类（业务自定义，如 network / validation） */
  category?: string;
  /** 附加元数据 */
  metadata?: Record<string, unknown>;
}

/**
 * 记录一条结构化错误日志
 *
 * 行为：
 * 1. 按 level 映射到 console 的对应方法输出
 * 2. 若存在 window.errorTracker，则转发（不阻塞、失败静默）
 *
 * @param error - 原始错误对象（可为 Error 实例或任意值）
 * @param options - 结构化附加信息
 */
export function logError(error: unknown, options: ErrorLogOptions = {}): void {
  const {
    context = "",
    module = "app",
    level = LogLevel.ERROR,
    category,
    metadata,
  } = options;

  const errorInfo = {
    context,
    module,
    level,
    category,
    metadata,
    message: error instanceof Error ? error.message : String(error),
    stack: error instanceof Error ? error.stack : undefined,
    timestamp: new Date().toISOString(),
  };

  // 1. 控制台输出（按级别选择方法）
  const consoleMethod =
    level === LogLevel.CRITICAL || level === LogLevel.ERROR
      ? "error"
      : level === LogLevel.WARN
        ? "warn"
        : level === LogLevel.INFO
          ? "info"
          : "log";
  console[consoleMethod](`[${module}] ${context}`, error, errorInfo);

  // 2. 转发到全局错误追踪系统（如已注入）
  try {
    const tracker = (window as unknown as { errorTracker?: unknown }).errorTracker;
    if (tracker && typeof (tracker as { trackError?: Function }).trackError === "function") {
      (tracker as { trackError: Function }).trackError(error, errorInfo);
    }
  } catch {
    // 追踪系统不可用不应影响主流程，静默忽略
  }
}

/** 便捷：记录 DEBUG 级别 */
export function logDebug(error: unknown, options: ErrorLogOptions = {}): void {
  logError(error, { ...options, level: LogLevel.DEBUG });
}

/** 便捷：记录 INFO 级别 */
export function logInfo(error: unknown, options: ErrorLogOptions = {}): void {
  logError(error, { ...options, level: LogLevel.INFO });
}

/** 便捷：记录 WARN 级别 */
export function logWarn(error: unknown, options: ErrorLogOptions = {}): void {
  logError(error, { ...options, level: LogLevel.WARN });
}

/** 便捷：记录 CRITICAL 级别 */
export function logCritical(error: unknown, options: ErrorLogOptions = {}): void {
  logError(error, { ...options, level: LogLevel.CRITICAL });
}

export default { logError, LogLevel };
