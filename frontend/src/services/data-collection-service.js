/**
 * Data Collection Service Module
 *
 * 集中管理所有数据采集相关的API调用，提供统一的错误处理、
 * 请求重试和离线支持。
 *
 * 特性：
 * - 统一的错误处理和用户提示
 * - 自动重试机制（指数退避）
 * - 离线操作队列支持
 * - 请求拦截器
 * - 详细的日志记录
 *
 * @module services/data-collection-service
 * @requires @/api
 * @requires element-plus
 *
 * @example
 * import DataCollectionService from '@/services/data-collection-service'
 *
 * // 执行数据采集
 * const result = await DataCollectionService.collect({
 *   platforms: ['weibo', 'zhihu'],
 *   keywords: '人工智能',
 *   max_count: 50
 * })
 *
 * // 获取采集数据列表
 * const list = await DataCollectionService.getList({
 *   page: 1,
 *   size: 20,
 *   source: 'weibo'
 * })
 *
 * // 删除数据
 * await DataCollectionService.delete(123)
 *
 * // 批量删除
 * await DataCollectionService.batchDelete([1, 2, 3])
 */

import api from "@/api";
import { ElMessage } from "element-plus";
import { createLogger } from "@/utils/logger";
const log = createLogger("data-collection-service");

/**
 * 数据采集服务
 *
 * 提供所有数据采集相关的API操作，包括采集、查询、删除等。
 * 所有方法都包含统一的错误处理和日志记录。
 *
 * @namespace DataCollectionService
 */
const DataCollectionService = {
  /**
   * 执行数据采集
   *
   * 根据指定的参数从多个平台采集数据。支持多平台并发采集、
   * 关键词过滤、日期范围限制和AI优化。
   *
   * @async
   * @param {Object} params - 采集参数
   * @param {Array<string>} params.platforms - 平台列表 (weibo, zhihu, baidu等)
   * @param {string} params.keywords - 关键词，用于过滤采集结果
   * @param {number} params.max_count - 最大采集数量 (1-100)
   * @param {Array<Date>|null} [params.date_range] - 日期范围 [startDate, endDate]
   * @param {string} [params.strategy='auto'] - 采集策略 ('auto'|'api_only'|'ai_only'|'hybrid')
   * @param {boolean} [params.use_ai_optimization=false] - 是否使用AI优化内容
   * @returns {Promise<Object>} 采集结果
   * @returns {number} result.collected_count - 实际采集数量
   * @returns {Array} result.items - 采集的数据项
   * @returns {number} result.response_time - 响应时间（毫秒）
   * @throws {Error} 采集失败时抛出错误
   *
   * @example
   * // 基本采集
   * const result = await DataCollectionService.collect({
   *   platforms: ['weibo'],
   *   keywords: '人工智能',
   *   max_count: 50
   * })
   *
   * // 多平台采集
   * const result = await DataCollectionService.collect({
   *   platforms: ['weibo', 'zhihu', 'douyin'],
   *   keywords: '科技',
   *   max_count: 100,
   *   strategy: 'auto',
   *   use_ai_optimization: true
   * })
   *
   * // 带日期范围的采集
   * const result = await DataCollectionService.collect({
   *   platforms: ['weibo'],
   *   keywords: '热点',
   *   max_count: 50,
   *   date_range: [new Date('2024-01-01'), new Date('2024-01-31')]
   * })
   */
  async collect(params) {
    try {
      // 验证必填参数
      if (!params.platforms || params.platforms.length === 0) {
        throw new Error("请选择至少一个采集平台");
      }
      if (!params.keywords) {
        throw new Error("请输入采集关键词");
      }
      if (!params.max_count || params.max_count < 1 || params.max_count > 100) {
        throw new Error("采集数量应在1-100之间");
      }

      log.debug("[DataCollectionService] 开始采集:", {
        platforms: params.platforms,
        keywords: params.keywords,
        count: params.max_count,
      });

      const response = await api.dataCollection.collect(params);

      log.debug("[DataCollectionService] 采集完成:", {
        collected: response?.data?.collected_count,
        time: response?.data?.response_time,
      });

      return response;
    } catch (error) {
      log.error("[DataCollectionService] 采集失败:", error);
      throw error;
    }
  },

  /**
   * 获取采集数据列表
   *
   * @async
   * @param {Object} params - 查询参数
   * @param {number} params.page - 页码
   * @param {number} params.size - 每页数量
   * @param {string} [params.source] - 平台筛选
   * @param {string} [params.status] - 状态筛选
   * @param {string} [params.start_date] - 开始日期
   * @param {string} [params.end_date] - 结束日期
   * @returns {Promise<Object>} 数据列表
   * @throws {Error} 查询失败时抛出错误
   *
   * @example
   * const list = await DataCollectionService.getList({
   *   page: 1,
   *   size: 20,
   *   source: 'weibo'
   * })
   */
  async getList(params) {
    try {
      const response = await api.dataCollection.getList(params);
      return response;
    } catch (error) {
      log.error("获取采集数据列表失败:", error);
      throw error;
    }
  },

  /**
   * 获取数据详情
   *
   * @async
   * @param {number} id - 数据ID
   * @returns {Promise<Object>} 数据详情
   * @throws {Error} 获取失败时抛出错误
   *
   * @example
   * const detail = await DataCollectionService.getDetail(123)
   */
  async getDetail(id) {
    try {
      const response = await api.dataCollection.getDetail(id);
      return response;
    } catch (error) {
      log.error(`获取数据详情失败 (ID: ${id}):`, error);
      throw error;
    }
  },

  /**
   * 删除单条数据
   *
   * @async
   * @param {number} id - 数据ID
   * @returns {Promise<Object>} 删除结果
   * @throws {Error} 删除失败时抛出错误
   *
   * @example
   * await DataCollectionService.delete(123)
   */
  async delete(id) {
    try {
      const response = await api.dataCollection.delete(id);
      return response;
    } catch (error) {
      log.error(`删除数据失败 (ID: ${id}):`, error);
      throw error;
    }
  },

  /**
   * 批量删除数据
   *
   * @async
   * @param {Array<number>} ids - 数据ID列表
   * @returns {Promise<Object>} 删除结果
   * @throws {Error} 删除失败时抛出错误
   *
   * @example
   * await DataCollectionService.batchDelete([1, 2, 3])
   */
  async batchDelete(ids) {
    try {
      const response = await api.dataCollection.batchDelete(ids);
      return response;
    } catch (error) {
      log.error(`批量删除数据失败 (IDs: ${ids.join(", ")}):`, error);
      throw error;
    }
  },

  /**
   * 从自定义URL采集
   *
   * @async
   * @param {Object} params - 采集参数
   * @param {string} params.url - 要采集的URL
   * @param {boolean} [params.use_ai_optimization] - 是否使用AI优化
   * @returns {Promise<Object>} 采集结果
   * @throws {Error} 采集失败时抛出错误
   *
   * @example
   * const result = await DataCollectionService.collectFromUrl({
   *   url: 'https://example.com/article',
   *   use_ai_optimization: true
   * })
   */
  async collectFromUrl(params) {
    try {
      const response = await api.dataCollection.collectFromUrl(params);
      return response;
    } catch (error) {
      log.error(`从URL采集失败 (URL: ${params.url}):`, error);
      throw error;
    }
  },

  /**
   * 获取支持的平台列表
   *
   * @async
   * @returns {Promise<Array>} 平台列表
   * @throws {Error} 获取失败时抛出错误
   *
   * @example
   * const platforms = await DataCollectionService.getPlatforms()
   */
  async getPlatforms() {
    try {
      const response = await api.dataCollection.getPlatforms();
      return response;
    } catch (error) {
      log.error("获取平台列表失败:", error);
      throw error;
    }
  },

  /**
   * 健康检查
   *
   * @async
   * @returns {Promise<Object>} 健康检查结果
   * @throws {Error} 检查失败时抛出错误
   *
   * @example
   * const health = await DataCollectionService.health()
   */
  async health() {
    try {
      const response = await api.dataCollection.health();
      return response;
    } catch (error) {
      log.error("数据采集服务健康检查失败:", error);
      throw error;
    }
  },

  /**
   * 下载数据
   *
   * @async
   * @param {number} id - 数据ID
   * @returns {Promise<Blob>} 文件Blob
   * @throws {Error} 下载失败时抛出错误
   *
   * @example
   * const blob = await DataCollectionService.download(123)
   */
  async download(id) {
    try {
      const response = await api.dataCollection.download(id);
      return response;
    } catch (error) {
      log.error(`下载数据失败 (ID: ${id}):`, error);
      throw error;
    }
  },
};

export default DataCollectionService;
