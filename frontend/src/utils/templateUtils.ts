/**
 * 模板工具函数
 *
 * 提供模板筛选、搜索、应用和历史管理等功能
 *
 * @module utils/templateUtils
 */

import { SYSTEM_TEMPLATES } from "@/config/systemTemplates";

/** 模板对象 */
interface Template {
  id?: string;
  name?: string;
  description?: string;
  category?: string;
  tags?: string[];
  scenarios?: string[];
  type?: string;
  usageCount?: number;
  rating?: number;
  contentType?: string;
  style?: string;
  platform?: string;
  templateContent?: string;
}

/** 表单数据 */
type FormData = Record<string, unknown>;

/** 模板变量 */
type TemplateVariables = Record<string, string>;

export const filterTemplatesByCategory = (
  templates: Template[],
  category: string,
): Template[] => {
  if (!templates || !Array.isArray(templates)) {
    return [];
  }

  if (!category || category === "all") {
    return templates;
  }

  return templates.filter((template) => template.category === category);
};

/**
 * 搜索模板
 * 同时搜索系统模板和用户模板
 *
 * @param {Array<Template>} templates - 模板列表（包含系统和用户模板）
 * @param {string} keyword - 搜索关键词
 * @returns {Array<Template>} 匹配的模板列表
 */
export const searchTemplates = (
  templates: Template[],
  keyword: string,
): Template[] => {
  if (!templates || !Array.isArray(templates)) {
    return [];
  }

  if (!keyword || typeof keyword !== "string") {
    return templates;
  }

  const lowerKeyword = keyword.toLowerCase().trim();

  if (!lowerKeyword) {
    return templates;
  }

  return templates.filter((template) => {
    // 搜索名称
    if (template.name && template.name.toLowerCase().includes(lowerKeyword)) {
      return true;
    }

    // 搜索描述
    if (
      template.description &&
      template.description.toLowerCase().includes(lowerKeyword)
    ) {
      return true;
    }

    // 搜索标签
    if (template.tags && Array.isArray(template.tags)) {
      if (
        template.tags.some((tag: string) =>
          tag.toLowerCase().includes(lowerKeyword),
        )
      ) {
        return true;
      }
    }

    // 搜索分类
    if (
      template.category &&
      template.category.toLowerCase().includes(lowerKeyword)
    ) {
      return true;
    }

    // 搜索适用场景
    if (template.scenarios && Array.isArray(template.scenarios)) {
      if (
        template.scenarios.some((s: string) =>
          s.toLowerCase().includes(lowerKeyword),
        )
      ) {
        return true;
      }
    }

    return false;
  });
};

/**
 * 应用模板到表单
 *
 * @param {Template} template - 要应用的模板
 * @param {Object} formData - 当前表单数据
 * @param {Object} variables - 模板变量值
 * @returns {Object} 更新后的表单数据
 */
export const applyTemplateToForm = (
  template: Template,
  formData: FormData = {},
  variables: TemplateVariables = {},
): FormData => {
  if (!template) {
    return formData;
  }

  const updatedForm = { ...formData };

  // 应用内容类型
  if (template.contentType) {
    updatedForm.contentType = template.contentType;
  }

  // 应用写作风格
  if (template.style) {
    updatedForm.writingStyle = template.style;
  }

  // 应用目标平台
  if (template.platform) {
    updatedForm.targetPlatform = template.platform;
  }

  // 应用关键词（从标签）
  if (template.tags && Array.isArray(template.tags)) {
    updatedForm.keywords = template.tags.join(", ");
  }

  // 构建内容要求
  const requirementsParts = [];

  if (template.description) {
    requirementsParts.push(`模板说明: ${template.description}`);
  }

  // 处理模板变量
  if (variables && Object.keys(variables).length > 0) {
    const variablesText = Object.entries(variables)
      .filter(([_, value]) => value) // 过滤空值
      .map(([key, value]) => `${key}: ${value}`)
      .join("\n");

    if (variablesText) {
      requirementsParts.push(variablesText);
    }
  }

  // 添加模板内容
  if (template.templateContent) {
    let content = template.templateContent;

    // 替换变量占位符
    if (variables) {
      Object.entries(variables).forEach(([key, value]) => {
        const placeholder = new RegExp(`\\{\\{${key}\\}\\}`, "g");
        content = content.replace(placeholder, value || "");
      });
    }

    requirementsParts.push(content);
  }

  if (requirementsParts.length > 0) {
    updatedForm.requirements = requirementsParts.join("\n\n");
  }

  return updatedForm;
};

/**
 * 更新最近使用的模板列表
 *
 * @param {Array<string>} recentIds - 当前最近使用的模板 ID 列表
 * @param {string} templateId - 新使用的模板 ID
 * @param {number} maxCount - 最大保存数量，默认 3
 * @returns {Array<string>} 更新后的最近使用列表
 */
export const updateRecentTemplates = (
  recentIds: string[] = [],
  templateId: string,
  maxCount = 3,
): string[] => {
  if (!templateId) {
    return recentIds;
  }

  // 移除已存在的相同 ID
  const filtered = recentIds.filter((id) => id !== templateId);

  // 添加到列表开头
  const updated = [templateId, ...filtered];

  // 限制数量
  return updated.slice(0, maxCount);
};

/**
 * 合并系统模板和用户模板
 *
 * @param {Array<Template>} userTemplates - 用户模板列表
 * @returns {Array<Template>} 合并后的模板列表
 */
export const mergeTemplates = (userTemplates: Template[] = []): Template[] => {
  // 系统模板在前，用户模板在后
  return [...SYSTEM_TEMPLATES, ...userTemplates];
};

/**
 * 增加模板使用次数
 *
 * @param {Template} template - 模板对象
 * @returns {Template} 更新后的模板对象
 */
export const incrementUsageCount = (template: Template): Template => {
  if (!template) {
    return template;
  }

  return {
    ...template,
    usageCount: (template.usageCount || 0) + 1,
  };
};

/**
 * 检查是否为系统模板
 *
 * @param {Template} template - 模板对象
 * @returns {boolean}
 */
export const isSystemTemplate = (template: Template): boolean => {
  return template && template.type === "system";
};

/**
 * 验证模板数据完整性
 *
 * @param {Template} template - 模板对象
 * @returns {Object} { valid: boolean, missingFields: string[] }
 */
export const validateTemplateCompleteness = (
  template: Template,
): { valid: boolean; missingFields: string[] } => {
  const requiredFields = ["id", "name", "description", "category"];
  const missingFields: string[] = [];

  if (!template) {
    return { valid: false, missingFields: requiredFields };
  }

  requiredFields.forEach((field) => {
    if (!(template as Record<string, unknown>)[field]) {
      missingFields.push(field);
    }
  });

  return {
    valid: missingFields.length === 0,
    missingFields,
  };
};

/**
 * 按使用次数排序模板
 *
 * @param {Array<Template>} templates - 模板列表
 * @param {string} order - 排序方向 'asc' | 'desc'
 * @returns {Array<Template>} 排序后的模板列表
 */
export const sortTemplatesByUsage = (
  templates: Template[],
  order: "asc" | "desc" = "desc",
): Template[] => {
  if (!templates || !Array.isArray(templates)) {
    return [];
  }

  return [...templates].sort((a, b) => {
    const countA = a.usageCount || 0;
    const countB = b.usageCount || 0;
    return order === "desc" ? countB - countA : countA - countB;
  });
};

/**
 * 按评分排序模板
 *
 * @param {Array<Template>} templates - 模板列表
 * @param {string} order - 排序方向 'asc' | 'desc'
 * @returns {Array<Template>} 排序后的模板列表
 */
export const sortTemplatesByRating = (
  templates: Template[],
  order: "asc" | "desc" = "desc",
): Template[] => {
  if (!templates || !Array.isArray(templates)) {
    return [];
  }

  return [...templates].sort((a, b) => {
    const ratingA = a.rating || 0;
    const ratingB = b.rating || 0;
    return order === "desc" ? ratingB - ratingA : ratingA - ratingB;
  });
};

export default {
  filterTemplatesByCategory,
  searchTemplates,
  applyTemplateToForm,
  updateRecentTemplates,
  mergeTemplates,
  incrementUsageCount,
  isSystemTemplate,
  validateTemplateCompleteness,
  sortTemplatesByUsage,
  sortTemplatesByRating,
};
