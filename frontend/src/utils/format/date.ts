/**
 * 日期格式化工具
 * 提供各种日期格式化功能
 */

/**
 * 格式化日期时间
 * @param {Date|string|number} date - 日期
 * @param {string} format - 格式化字符串
 * @returns {string} 格式化后的日期字符串
 */
export function formatDate(date: Date | string | number, format = "YYYY-MM-DD HH:mm:ss"): string {
  if (!date) return "";

  const d = new Date(date);
  if (isNaN(d.getTime())) return "";

  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  const hours = String(d.getHours()).padStart(2, "0");
  const minutes = String(d.getMinutes()).padStart(2, "0");
  const seconds = String(d.getSeconds()).padStart(2, "0");

  return format
    .replace("YYYY", String(year))
    .replace("MM", month)
    .replace("DD", day)
    .replace("HH", hours)
    .replace("mm", minutes)
    .replace("ss", seconds);
}

/**
 * 格式化相对时间
 * @param {Date|string|number} date - 日期
 * @returns {string} 相对时间字符串
 */
export function formatRelativeTime(date: Date | string | number): string {
  if (!date) return "";

  const d = new Date(date);
  if (isNaN(d.getTime())) return "";

  const now = new Date();
  const diff = now.getTime() - d.getTime();

  const minute = 60 * 1000;
  const hour = 60 * minute;
  const day = 24 * hour;
  const week = 7 * day;
  const month = 30 * day;
  const year = 365 * day;

  if (diff < minute) {
    return "刚刚";
  } else if (diff < hour) {
    return `${Math.floor(diff / minute)}分钟前`;
  } else if (diff < day) {
    return `${Math.floor(diff / hour)}小时前`;
  } else if (diff < week) {
    return `${Math.floor(diff / day)}天前`;
  } else if (diff < month) {
    return `${Math.floor(diff / week)}周前`;
  } else if (diff < year) {
    return `${Math.floor(diff / month)}个月前`;
  } else {
    return `${Math.floor(diff / year)}年前`;
  }
}

/**
 * 获取中文日期格式
 * @param {Date|string|number} date - 日期
 * @returns {string} 中文日期字符串
 */
export function formatChineseDate(date: Date | string | number): string {
  if (!date) return "";
  const d = new Date(date);
  if (isNaN(d.getTime())) return "";
  return d.toLocaleString("zh-CN");
}

/**
 * 获取简短日期格式
 * @param {Date|string|number} date - 日期
 * @returns {string} 简短日期字符串
 */
export function formatShortDate(date: Date | string | number): string {
  return formatDate(date, "YYYY-MM-DD");
}

/**
 * 获取时间格式
 * @param {Date|string|number} date - 日期
 * @returns {string} 时间字符串
 */
export function formatTime(date: Date | string | number): string {
  return formatDate(date, "HH:mm:ss");
}

export default {
  formatDate,
  formatRelativeTime,
  formatChineseDate,
  formatShortDate,
  formatTime,
};
