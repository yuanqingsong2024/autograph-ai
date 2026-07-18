/**
 * 文件相关辅助函数
 */

/**
 * 获取文件扩展名
 * @param {string} filename - 文件名
 * @returns {string} 扩展名
 */
export function getFileExtension(filename: string): string {
  if (!filename) return "";
  const lastDot = filename.lastIndexOf(".");
  return lastDot === -1 ? "" : filename.substring(lastDot + 1).toLowerCase();
}

/**
 * 获取文件类型图标
 * @param {string} filename - 文件名
 * @returns {string} 图标类名
 */
export function getFileIcon(filename: string): string {
  const ext = getFileExtension(filename);
  const iconMap = {
    // 图片
    jpg: "el-icon-picture",
    jpeg: "el-icon-picture",
    png: "el-icon-picture",
    gif: "el-icon-picture",
    bmp: "el-icon-picture",
    svg: "el-icon-picture",

    // 文档
    doc: "el-icon-document",
    docx: "el-icon-document",
    pdf: "el-icon-document",
    txt: "el-icon-document",

    // 表格
    xls: "el-icon-s-grid",
    xlsx: "el-icon-s-grid",
    csv: "el-icon-s-grid",

    // 压缩包
    zip: "el-icon-folder-opened",
    rar: "el-icon-folder-opened",
    "7z": "el-icon-folder-opened",

    // 视频
    mp4: "el-icon-video-play",
    avi: "el-icon-video-play",
    mov: "el-icon-video-play",

    // 音频
    mp3: "el-icon-headset",
    wav: "el-icon-headset",
    flac: "el-icon-headset",
  };

  return iconMap[ext as keyof typeof iconMap] || "el-icon-document";
}

/**
 * 下载文件
 * @param {string} url - 文件URL
 * @param {string} filename - 文件名
 */
export function downloadFile(url: string, filename?: string): void {
  const link = document.createElement("a");
  link.href = url;
  link.download = filename || "download";
  link.style.display = "none";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

export default {
  getFileExtension,
  getFileIcon,
  downloadFile,
};
