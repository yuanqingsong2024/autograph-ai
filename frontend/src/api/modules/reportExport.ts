/**
 * 报告导出 API 模块
 */
import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

/**
 * 获取报告摘要
 */
export async function getReportSummary(reportId: number) {
  const response = await axios.get(`${BASE_URL}/reports/${reportId}/summary`);
  return response.data;
}

/**
 * 导出报告为 JSON 格式
 */
export async function exportReportJson(reportId: number) {
  const response = await axios.get(`${BASE_URL}/reports/${reportId}/export`, {
    params: { format: "json" },
  });
  return response.data;
}

/**
 * 导出报告为 Markdown 格式
 */
export async function exportReportMarkdown(reportId: number) {
  const response = await axios.get(`${BASE_URL}/reports/${reportId}/export`, {
    params: { format: "markdown" },
  });
  return response.data;
}

/**
 * 导出报告为 Excel 格式（返回 blob）
 */
export async function exportReportExcel(reportId: number): Promise<Blob> {
  const response = await axios.get(
    `${BASE_URL}/reports/${reportId}/export/excel`,
    {
      responseType: "blob",
    },
  );
  return response.data;
}

/**
 * 导出报告为 PDF 格式（返回 blob）
 */
export async function exportReportPdf(reportId: number): Promise<Blob> {
  const response = await axios.get(
    `${BASE_URL}/reports/${reportId}/export/pdf`,
    {
      responseType: "blob",
    },
  );
  return response.data;
}

/**
 * 下载文件工具函数
 */
export function downloadBlob(blob: Blob, filename: string) {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
}

/**
 * 报告导出 API
 */
export const reportExportApi = {
  getSummary: getReportSummary,
  exportJson: exportReportJson,
  exportMarkdown: exportReportMarkdown,
  exportExcel: exportReportExcel,
  exportPdf: exportReportPdf,
  downloadBlob,
};
