/**
 * API Configuration Service Module
 *
 * 集中管理所有API配置相关的操作，提供统一的错误处理、
 * 请求重试和配置管理。
 *
 * @module services/api-config-service
 */

import { service } from "@/api";
import { ElMessage } from "element-plus";
import { createLogger } from "@/utils/logger";
const log = createLogger("api-config-service");

/**
 * API配置服务
 * @namespace APIConfigService
 */
const APIConfigService = {
  /**
   * 加载所有API配置
   *
   * @async
   * @returns {Promise<Array>} 配置列表
   * @throws {Error} 加载失败时抛出错误
   *
   * @example
   * const configs = await APIConfigService.loadConfigs()
   */
  async loadConfigs() {
    try {
      const response = await service.get("/api/api-config");
      return response?.data || [];
    } catch (error) {
      log.error("加载API配置失败:", error);
      throw error;
    }
  },

  /**
   * 获取单个服务的详细配置
   *
   * @async
   * @param {string} serviceId - 服务ID (juhe, jina, dify)
   * @returns {Promise<Object>} 服务配置详情
   * @throws {Error} 获取失败时抛出错误
   *
   * @example
   * const config = await APIConfigService.getServiceConfig('juhe')
   */
  async getServiceConfig(serviceId) {
    try {
      const response = await service.get(`/api/api-config/${serviceId}`);
      return response?.data || {};
    } catch (error) {
      log.error(`获取${serviceId}配置失败:`, error);
      throw error;
    }
  },

  /**
   * 保存API配置
   *
   * @async
   * @param {Object} params - 配置参数
   * @param {string} params.service - 服务ID
   * @param {string} [params.api_key] - API密钥
   * @param {string} [params.api_secret] - API密钥（聚合数据）
   * @param {string} [params.agent_id] - 智能体ID（Dify）
   * @param {string} [params.base_url] - 基础URL
   * @returns {Promise<Object>} 保存结果
   * @throws {Error} 保存失败时抛出错误
   *
   * @example
   * const result = await APIConfigService.saveConfig({
   *   service: 'juhe',
   *   api_key: 'your-api-key'
   * })
   */
  async saveConfig(params) {
    try {
      const response = await service.post("/api/api-config", params);
      return response;
    } catch (error) {
      log.error(`保存${params.service}配置失败:`, error);
      throw error;
    }
  },

  /**
   * 测试API连接
   *
   * @async
   * @param {string} serviceId - 服务ID
   * @returns {Promise<Object>} 测试结果
   * @throws {Error} 测试失败时抛出错误
   *
   * @example
   * const result = await APIConfigService.testConnection('juhe')
   * if (result.valid) {
   *   log.debug('连接成功')
   * }
   */
  async testConnection(serviceId) {
    try {
      const response = await service.post(`/api/api-config/test/${serviceId}`);
      return response?.data || {};
    } catch (error) {
      log.error(`测试${serviceId}连接失败:`, error);
      throw error;
    }
  },

  /**
   * 删除API配置
   *
   * @async
   * @param {string} serviceId - 服务ID
   * @returns {Promise<Object>} 删除结果
   * @throws {Error} 删除失败时抛出错误
   *
   * @example
   * await APIConfigService.deleteConfig('juhe')
   */
  async deleteConfig(serviceId) {
    try {
      const response = await service.delete(`/api/api-config/${serviceId}`);
      return response;
    } catch (error) {
      log.error(`删除${serviceId}配置失败:`, error);
      throw error;
    }
  },

  /**
   * 验证配置有效性
   *
   * @async
   * @param {string} serviceId - 服务ID
   * @param {Object} config - 配置对象
   * @returns {Promise<Object>} 验证结果
   * @throws {Error} 验证失败时抛出错误
   *
   * @example
   * const result = await APIConfigService.validateConfig('juhe', {
   *   api_key: process.env.SERVICE_API_KEY
   * })
   */
  async validateConfig(serviceId, config) {
    try {
      const response = await service.post(
        `/api/api-config/validate/${serviceId}`,
        config,
      );
      return response?.data || {};
    } catch (error) {
      log.error(`验证${serviceId}配置失败:`, error);
      throw error;
    }
  },

  /**
   * 获取配置历史
   *
   * @async
   * @param {string} serviceId - 服务ID
   * @param {Object} [params] - 查询参数
   * @returns {Promise<Array>} 配置历史列表
   * @throws {Error} 获取失败时抛出错误
   *
   * @example
   * const history = await APIConfigService.getConfigHistory('juhe')
   */
  async getConfigHistory(serviceId, params = {}) {
    try {
      const response = await service.get(
        `/api/api-config/${serviceId}/history`,
        { params },
      );
      return response?.data || [];
    } catch (error) {
      log.error(`获取${serviceId}配置历史失败:`, error);
      throw error;
    }
  },

  /**
   * 恢复配置到指定版本
   *
   * @async
   * @param {string} serviceId - 服务ID
   * @param {string} version - 版本ID
   * @returns {Promise<Object>} 恢复结果
   * @throws {Error} 恢复失败时抛出错误
   *
   * @example
   * await APIConfigService.restoreConfig('juhe', 'v1')
   */
  async restoreConfig(serviceId, version) {
    try {
      const response = await service.post(
        `/api/api-config/${serviceId}/restore`,
        { version },
      );
      return response;
    } catch (error) {
      log.error(`恢复${serviceId}配置失败:`, error);
      throw error;
    }
  },

  /**
   * 获取配置使用统计
   *
   * @async
   * @param {string} serviceId - 服务ID
   * @returns {Promise<Object>} 使用统计
   * @throws {Error} 获取失败时抛出错误
   *
   * @example
   * const stats = await APIConfigService.getUsageStats('juhe')
   */
  async getUsageStats(serviceId) {
    try {
      const response = await service.get(`/api/api-config/${serviceId}/stats`);
      return response?.data || {};
    } catch (error) {
      log.error(`获取${serviceId}使用统计失败:`, error);
      throw error;
    }
  },

  /**
   * 批量测试所有配置
   *
   * @async
   * @returns {Promise<Object>} 测试结果
   * @throws {Error} 测试失败时抛出错误
   *
   * @example
   * const results = await APIConfigService.testAllConfigs()
   */
  async testAllConfigs() {
    try {
      const response = await service.post("/api/api-config/test-all");
      return response?.data || {};
    } catch (error) {
      log.error("批量测试配置失败:", error);
      throw error;
    }
  },
};

export default APIConfigService;
