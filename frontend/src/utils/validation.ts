/**
 * 公共表单验证规则
 */

// 导入工具函数
import { isValidEmail, isValidUrl } from "./validation/validators";
import type { FormItemRule } from "element-plus";

/** Element Plus 表单校验回调 */
type FormValidatorCallback = (error?: Error) => void;

/** 表单校验器函数签名 */
type FormValidator = (
  rule: unknown,
  value: string,
  callback: FormValidatorCallback,
) => void;

/** 自定义校验规则项 */
interface ValidatorRule extends FormItemRule {
  validator: FormValidator;
}

// 验证规则
export const validationRules: Record<string, ValidatorRule> = {
  // 必填验证
  required: {
    required: true,
    message: "此字段为必填项",
    trigger: "blur",
  } as ValidatorRule,

  // 邮箱验证
  email: {
    validator: (_rule: unknown, value: string, callback: FormValidatorCallback) => {
      if (!value) {
        callback();
      } else if (!isValidEmail(value)) {
        callback(new Error("请输入有效的邮箱地址"));
      } else {
        callback();
      }
    },
    trigger: "blur",
  },

  // URL验证
  url: {
    validator: (_rule: unknown, value: string, callback: FormValidatorCallback) => {
      if (!value) {
        callback();
      } else if (!isValidUrl(value)) {
        callback(new Error("请输入有效的URL地址"));
      } else {
        callback();
      }
    },
    trigger: "blur",
  },

  // 手机号验证
  phone: {
    validator: (_rule: unknown, value: string, callback: FormValidatorCallback) => {
      if (!value) {
        callback();
      } else if (!/^1[3-9]\d{9}$/.test(value)) {
        callback(new Error("请输入有效的手机号"));
      } else {
        callback();
      }
    },
    trigger: "blur",
  },

  // 密码验证
  password: {
    validator: (_rule: unknown, value: string, callback: FormValidatorCallback) => {
      if (!value) {
        callback();
      } else if (value.length < 6) {
        callback(new Error("密码长度不能少于6位"));
      } else {
        callback();
      }
    },
    trigger: "blur",
  },
};

// 基础验证规则接口
interface BaseRules {
  required: (message?: string) => FormItemRule;
  requiredSelect: (message?: string) => FormItemRule;
  email: FormItemRule;
  minLength: (min: number, message?: string) => FormItemRule;
  maxLength: (max: number, message?: string) => FormItemRule;
  pattern: (pattern: RegExp, message: string) => FormItemRule;
}

// 基础验证规则
export const baseRules: BaseRules = {
  required: (message = "此项为必填项"): FormItemRule => ({
    required: true,
    message,
    trigger: "blur",
  }),

  requiredSelect: (message = "请选择"): FormItemRule => ({
    required: true,
    message,
    trigger: "change",
  }),

  email: {
    type: "email",
    message: "请输入正确的邮箱格式",
    trigger: "blur",
  },

  minLength: (min: number, message?: string): FormItemRule => ({
    min,
    message: message || `长度不能少于${min}个字符`,
    trigger: "blur",
  }),

  maxLength: (max: number, message?: string): FormItemRule => ({
    max,
    message: message || `长度不能超过${max}个字符`,
    trigger: "blur",
  }),

  pattern: (pattern: RegExp, message: string): FormItemRule => ({
    pattern,
    message,
    trigger: "blur",
  }),
};

// 常用组合验证规则
export const commonRules: Record<string, unknown> = {
  // 用户名验证
  username: [
    baseRules.required("请输入用户名"),
    baseRules.minLength(3, "用户名至少3个字符"),
    baseRules.maxLength(20, "用户名不能超过20个字符"),
    baseRules.pattern(
      /^[a-zA-Z0-9_\u4e00-\u9fa5]+$/,
      "用户名只能包含字母、数字、下划线和中文",
    ),
  ],

  // 邮箱验证
  email: [baseRules.required("请输入邮箱"), baseRules.email],

  // 密码验证
  password: [
    baseRules.required("请输入密码"),
    baseRules.minLength(6, "密码至少6个字符"),
  ],

  // 确认密码验证
  confirmPassword: (passwordField = "password"): FormItemRule[] => [
    baseRules.required("请确认密码"),
    {
      validator: (
        _rule: unknown,
        value: string,
        callback: FormValidatorCallback,
      ) => {
        if (value !== passwordField) {
          callback(new Error("两次输入的密码不一致"));
        } else {
          callback();
        }
      },
      trigger: "blur",
    },
  ],

  // API密钥验证
  apiKey: [
    baseRules.required("请输入API密钥"),
    baseRules.minLength(10, "API密钥长度不能少于10个字符"),
  ],

  // 关键词验证
  keywords: [
    baseRules.required("请输入关键词"),
    baseRules.maxLength(200, "关键词不能超过200个字符"),
  ],

  // 内容要求验证
  requirements: [
    baseRules.required("请输入内容要求"),
    baseRules.maxLength(500, "内容要求不能超过500个字符"),
  ],

  // 数量验证
  count: [
    baseRules.required("请输入数量"),
    {
      type: "number",
      min: 1,
      max: 100,
      message: "数量必须在1-100之间",
      trigger: "blur",
    },
  ],

  // 字数验证
  wordCount: [
    baseRules.required("请输入字数要求"),
    {
      type: "number",
      min: 50,
      max: 5000,
      message: "字数必须在50-5000之间",
      trigger: "blur",
    },
  ],
};

// 平台相关验证规则
export const platformRules: Record<string, FormItemRule[]> = {
  // 选择平台
  platforms: [baseRules.requiredSelect("请选择平台") as FormItemRule],

  // 内容类型
  contentType: [baseRules.requiredSelect("请选择内容类型") as FormItemRule],

  // 写作风格
  writingStyle: [baseRules.requiredSelect("请选择写作风格") as FormItemRule],

  // 目标平台
  targetPlatform: [baseRules.requiredSelect("请选择目标平台") as FormItemRule],

  // AI服务商
  provider: [baseRules.requiredSelect("请选择AI服务商") as FormItemRule],

  // 默认模型
  defaultModel: [baseRules.requiredSelect("请选择默认模型") as FormItemRule],

  // 数据库类型
  databaseType: [baseRules.requiredSelect("请选择数据库类型") as FormItemRule],

  // 内容ID
  contentId: [baseRules.requiredSelect("请选择要发布的内容") as FormItemRule],
};

// 自定义验证器
export const customValidators: Record<string, FormValidator> = {
  // 密码强度验证
  passwordStrength: (
    _rule: unknown,
    value: string,
    callback: FormValidatorCallback,
  ) => {
    if (!value) {
      callback();
      return;
    }

    const hasLetter = /[a-zA-Z]/.test(value);
    const hasNumber = /\d/.test(value);
    const hasSpecial = /[!@#$%^&*(),.?":{}|<>]/.test(value);

    if (value.length < 8) {
      callback(new Error("密码至少8个字符"));
    } else if (!hasLetter || !hasNumber) {
      callback(new Error("密码必须包含字母和数字"));
    } else if (!hasSpecial) {
      callback(new Error("密码必须包含特殊字符"));
    } else {
      callback();
    }
  },

  // URL验证
  url: (_rule: unknown, value: string, callback: FormValidatorCallback) => {
    if (!value) {
      callback();
      return;
    }

    const urlPattern = /^https?:\/\/.+/;
    if (!urlPattern.test(value)) {
      callback(new Error("请输入有效的URL地址"));
    } else {
      callback();
    }
  },

  // 手机号验证
  phone: (_rule: unknown, value: string, callback: FormValidatorCallback) => {
    if (!value) {
      callback();
      return;
    }

    const phonePattern = /^1[3-9]\d{9}$/;
    if (!phonePattern.test(value)) {
      callback(new Error("请输入有效的手机号"));
    } else {
      callback();
    }
  },
};

export default {
  baseRules,
  commonRules,
  platformRules,
  customValidators,
};
