/**
 * 工具函数统一导出
 *
 * 此文件保持向后兼容，所有函数都从新的模块化结构中导入
 * 新代码建议直接从子模块导入，例如：
 * - import { formatDate } from '@/utils/format'
 * - import { isValidEmail } from '@/utils/validation'
 * - import { debounce } from '@/utils/helpers'
 */

// 导出格式化工具
export {
  formatDate,
  formatRelativeTime,
  formatChineseDate,
  formatShortDate,
  formatTime,
  formatFileSize,
  formatNumber,
  formatPercentage,
} from "./format";

// 导出验证工具
export { isValidEmail, isValidUrl } from "./validation/validators";

// 导出辅助函数
export {
  debounce,
  throttle,
  deepClone,
  generateId,
  getRandomColor,
  getFileExtension,
  getFileIcon,
  downloadFile,
  isMobile,
  getBrowserInfo,
  copyToClipboard,
  confirmDialog,
  getQueryParam,
  setQueryParams,
  scrollToTop,
} from "./helpers";

// 默认导出（保持向后兼容）
import * as formatUtils from "./format";
import * as validationUtils from "./validation";
import * as helperUtils from "./helpers";

export default {
  ...formatUtils,
  ...validationUtils,
  ...helperUtils,
};
