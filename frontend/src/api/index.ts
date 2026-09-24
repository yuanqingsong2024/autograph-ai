/**
 * API 聚合层 — 统一导出所有业务域 API
 *
 * 各模块按业务域拆分在 ./modules/ 目录下：
 *   - dataCollection.js  数据采集
 *   - ai.js              AI 生成 + AI 模型管理
 *   - content.js         发布 + 模板 + 版本控制
 *   - user.js            用户认证 + 通知
 *   - system.js          配置 + 批量 + 排序 + 成本 + 统计 + 热门话题 + 文件
 *
 * 基础设施（Axios 实例 + 拦截器）在 ./client.js
 */

// 业务域模块
import { dataCollection } from "./modules/dataCollection";
import { aiGeneration, aiModels } from "./modules/ai";
import { publishing, templates, versions } from "./modules/content";
import { user, notification } from "./modules/user";
import {
  config,
  batch,
  sort,
  cost,
  statistics,
  trending,
  file,
} from "./modules/system";
import { seo } from "./modules/seo";
import { geo } from "./modules/geo";
import { rankTracking } from "./modules/rankTracking";
import { brandProfiles } from "./modules/brandProfiles";
import { marketing } from "./modules/marketing";
import { storage } from "./modules/storage";
import { billing } from "./modules/billing";
import { gsc } from "./modules/gsc";
import { monitoring } from "./modules/monitoringApi";
import { geoWorkflow } from "./modules/geoWorkflow";
import { batchPublish } from "./modules/batchPublish";
import { dashboard } from "./modules/dashboard";

// 基础设施（供外部直接使用 service 实例的场景）
import { service, request } from "./client";

// 聚合 API 对象 — 保持与旧版完全一致的 api.xxx.yyy() 调用方式
// 响应体：所有业务 endpoint 通过 client.ts 拦截器返回 {success, message, data}
const api = {
  dataCollection,
  aiGeneration,
  aiModels,
  publishing,
  templates,
  versions,
  user,
  notification,
  config,
  batch,
  sort,
  cost,
  statistics,
  trending,
  seo,
  geo,
  rankTracking,
  brandProfiles,
  marketing,
  storage,
  billing,
  gsc,
  monitoring,
  geoWorkflow,
  batchPublish,
  dashboard,
};

export { geo, rankTracking, brandProfiles, marketing };

export default api;

// 向后兼容导出
export { service, request };

// 文件操作（独立导出，因为旧代码使用 named import）
export const uploadFile = file.upload;
export const uploadMultipleFiles = file.uploadMultiple;
export const downloadFile = file.download;
export const deleteFile = file.delete;
export const getFileList = file.getList;
export const getFileInfo = file.getInfo;
export const generatePresignedUrl = file.getPresignedUrl;
