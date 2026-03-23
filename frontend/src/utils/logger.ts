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
};

/**
 * 日志工具类
 */
class Logger {
  constructor(context = "") {
    this.context = context;
  }

  /**
   * 格式化日志消息
   */
  _format(level, message, ...args) {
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
  debug(message, ...args) {
    if (isDevelopment) {
      console.log(...this._format(LogLevel.DEBUG, message, ...args));
    }
  }

  /**
   * Info级别日志
   */
  info(message, ...args) {
    if (isDevelopment) {
      console.info(...this._format(LogLevel.INFO, message, ...args));
    }
  }

  /**
   * Warning级别日志
   */
  warn(message, ...args) {
    if (isDevelopment) {
      console.warn(...this._format(LogLevel.WARN, message, ...args));
    }
  }

  /**
   * Error级别日志 - 生产环境也会记录
   */
  error(message, ...args) {
    console.error(...this._format(LogLevel.ERROR, message, ...args));
  }

  /**
   * 创建子logger
   */
  child(subContext) {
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
export function createLogger(context) {
  return new Logger(context);
}

/**
 * 便捷方法
 */
export default {
  debug: (...args) => logger.debug(...args),
  info: (...args) => logger.info(...args),
  warn: (...args) => logger.warn(...args),
  error: (...args) => logger.error(...args),
  createLogger,
};
