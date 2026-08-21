/**
 * 格式化工具模块
 * 统一导出所有格式化相关的工具函数
 */

// 日期格式化
export {
  formatDate,
  formatRelativeTime,
  formatChineseDate,
  formatShortDate,
  formatTime,
} from "./date";

// 数字格式化
export { formatFileSize, formatNumber, formatPercentage } from "./number";

// 默认导出
import * as dateUtils from "./date";
import * as numberUtils from "./number";

export default {
  ...dateUtils,
  ...numberUtils,
};
