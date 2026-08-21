/**
 * 日志工具 - 统一的日志管理
 * 在开发环境输出日志，生产环境静默
 */

const isDevelopment = import.meta.env.MODE === "development";

/**
 * 日志级别
 */
const LogLevel = {
  DEBUG: "debug",
  INFO: "info",
  WARN: "warn",
  ERROR: "error",
} as const;

/** 日志级别值 */
type LogLevelValue = (typeof LogLevel)[keyof typeof LogLevel];

/** 格式化后的日志参数 */
type LogArgs = [string, ...unknown[]];

/**
 * 日志工具类
 */
class Logger {
  context: string;

  constructor(context = "") {
    this.context = context;
  }

  /**
   * 格式化日志消息
   */
  _format(
    level: LogLevelValue,
    message: unknown,
    ...args: unknown[]
  ): LogArgs {
    const timestamp = new Date().toISOString();
    const prefix = this.context ? `[${this.context}]` : "";
    return [
      `[${timestamp}] ${level.toUpperCase()} ${prefix}`,
      message,
      ...args,
    ];
  }

  /**
   * Debug级别日志
   */
  debug(message: unknown, ...args: unknown[]): void {
    if (isDevelopment) {
      console.log(...this._format(LogLevel.DEBUG, message, ...args));
    }
  }

  /**
   * Info级别日志
   */
  info(message: unknown, ...args: unknown[]): void {
    if (isDevelopment) {
      console.info(...this._format(LogLevel.INFO, message, ...args));
    }
  }

  /**
   * Warning级别日志
   */
  warn(message: unknown, ...args: unknown[]): void {
    if (isDevelopment) {
      console.warn(...this._format(LogLevel.WARN, message, ...args));
    }
  }

  /**
   * Error级别日志 - 生产环境也会记录
   */
  error(message: unknown, ...args: unknown[]): void {
    console.error(...this._format(LogLevel.ERROR, message, ...args));
  }

  /**
   * 创建子logger
   */
  child(subContext: string): Logger {
    const newContext = this.context
      ? `${this.context}:${subContext}`
      : subContext;
    return new Logger(newContext);
  }
}

/**
 * 默认logger实例
 */
export const logger = new Logger();

/**
 * 创建带上下文的logger
 */
export function createLogger(context: string): Logger {
  return new Logger(context);
}

/**
 * 便捷方法
 */
export default {
  debug: (...args: [unknown, ...unknown[]]) => logger.debug(...args),
  info: (...args: [unknown, ...unknown[]]) => logger.info(...args),
  warn: (...args: [unknown, ...unknown[]]) => logger.warn(...args),
  error: (...args: [unknown, ...unknown[]]) => logger.error(...args),
  createLogger,
};
