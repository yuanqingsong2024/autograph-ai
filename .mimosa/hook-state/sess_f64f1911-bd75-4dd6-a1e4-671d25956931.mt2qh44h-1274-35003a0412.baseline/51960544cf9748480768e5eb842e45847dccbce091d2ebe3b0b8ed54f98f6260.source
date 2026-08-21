/**
 * 辅助函数模块
 * 统一导出所有辅助工具函数
 */

// 通用辅助函数
export {
  debounce,
  throttle,
  deepClone,
  generateId,
  getRandomColor,
} from "./common";

// 文件相关
export { getFileExtension, getFileIcon, downloadFile } from "./file";

// 浏览器相关
export {
  isMobile,
  getBrowserInfo,
  copyToClipboard,
  confirmDialog,
  getQueryParam,
  setQueryParams,
  scrollToTop,
} from "./browser";

// 默认导出
import * as common from "./common";
import * as file from "./file";
import * as browser from "./browser";

export default {
  ...common,
  ...file,
  ...browser,
};
