/**
 * GEO Schema 生成器 API 模块
 *
 * 对应后端路由：/api/v1/geo/schema/*
 */
import { service } from "../client";

// ============================================================================
// 类型定义
// ============================================================================

export interface FAQItem {
  question: string;
  answer: string;
}

export interface HowToStep {
  name: string;
  text: string;
}

export interface GenerateSchemaRequest {
  type: "FAQPage" | "Article" | "HowTo" | "BlogPosting";
  title?: string;
  faqs?: FAQItem[];
  steps?: HowToStep[];
  author_name?: string;
  date_published?: string;
  date_modified?: string;
  url?: string;
  source?: string;
}

export interface ValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
}

export interface SchemaResult {
  type: string;
  jsonld: Record<string, any>;
  jsonld_string: string;
  html_script_tag: string;
  validation: ValidationResult;
}

export interface SchemaTypeInfo {
  type: string;
  name: string;
  description: string;
  required_fields: string[];
}

export interface ExtractedFaqItem {
  question: string;
  answer: string;
}

export interface ExtractedFaqResult {
  faqs: ExtractedFaqItem[];
  method: string;
}

// ============================================================================
// API 函数
// ============================================================================

export const geoSchema = {
  /**
   * 生成 Schema 结构化数据
   */
  generate: (payload: GenerateSchemaRequest) =>
    service.post<{
      success: boolean;
      data: SchemaResult;
    }>("/geo/schema/generate", payload),

  /**
   * 获取支持的 Schema 类型列表
   */
  getTypes: () =>
    service.get<{
      success: boolean;
      data: {
        types: SchemaTypeInfo[];
      };
    }>("/geo/schema/types"),

  /**
   * 校验 JSON-LD Schema
   */
  validate: (payload: {
    jsonld: Record<string, any> | string;
    expected_type?: string;
  }) =>
    service.post<{
      success: boolean;
      data: ValidationResult;
    }>("/geo/schema/validate", payload),

  /**
   * 从正文抽取 FAQ（启发式）
   */
  extractFaq: (content: string) =>
    service.post<{
      success: boolean;
      data: ExtractedFaqResult;
    }>("/geo/schema/extract-faq", { content }),
};

/**
 * 预填参数类型
 */
export interface SchemaPrefill {
  /** Schema 类型 */
  type?: "FAQPage" | "Article" | "HowTo" | "BlogPosting";
  /** 文章标题 */
  title?: string;
  /** 文章 URL */
  url?: string;
  /** 发布日期 */
  date_published?: string;
  /** 修改日期 */
  date_modified?: string;
  /** 作者名 */
  author_name?: string;
  /** FAQ 列表（从 Brief 或抽取来） */
  faqs?: FAQItem[];
  /** HowTo 步骤列表 */
  steps?: HowToStep[];
  /** 关联的 Brief ID */
  brief_id?: number;
  /** 关联的 handoff key */
  handoff?: string;
  /** 来源标识 */
  source?: string;
}
