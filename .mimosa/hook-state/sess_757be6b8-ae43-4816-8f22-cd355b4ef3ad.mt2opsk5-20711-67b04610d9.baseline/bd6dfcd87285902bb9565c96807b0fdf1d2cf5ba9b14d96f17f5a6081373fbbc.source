/**
 * 表单验证规则
 * 提供Element Plus表单验证规则
 */

import { isValidEmail, isValidUrl, isValidPhone } from "./validators";
import type { FormItemRule } from "element-plus";

type ValidatorCallback = (error?: Error) => void;
type ValidatorFn = (rule: unknown, value: unknown, callback: ValidatorCallback) => void;

interface BaseRules {
  required: (message?: string) => Pick<FormItemRule, "required" | "message" | "trigger">;
  requiredSelect: (message?: string) => Pick<FormItemRule, "required" | "message" | "trigger">;
  email: Pick<FormItemRule, "type" | "message" | "trigger">;
  minLength: (min: number, message?: string) => Pick<FormItemRule, "min" | "message" | "trigger">;
  maxLength: (max: number, message?: string) => Pick<FormItemRule, "max" | "message" | "trigger">;
  pattern: (pattern: RegExp, message?: string) => Pick<FormItemRule, "pattern" | "message" | "trigger">;
}

interface CommonValidators {
  passwordStrength: ValidatorFn;
  url: ValidatorFn;
  phone: ValidatorFn;
  email: ValidatorFn;
}

interface CommonRules {
  username: unknown[];
  email: unknown[];
  password: unknown[];
  confirmPassword: (passwordField?: string) => unknown[];
  apiKey: unknown[];
  keywords: unknown[];
  requirements: unknown[];
  count: unknown[];
  wordCount: unknown[];
}

interface PlatformRules {
  platforms: unknown[];
  contentType: unknown[];
  writingStyle: unknown[];
  targetPlatform: unknown[];
  provider: unknown[];
  defaultModel: unknown[];
  databaseType: unknown[];
  contentId: unknown[];
}

interface ConfirmPasswordRule {
  validator: ValidatorFn;
  trigger: string;
}

// 基础验证规则
export const baseRules: BaseRules = {
  required: (message = "此项为必填项") => ({
    required: true,
    message,
    trigger: "blur",
  }),

  requiredSelect: (message = "请选择") => ({
    required: true,
    message,
    trigger: "change",
  }),

  email: {
    type: "email",
    message: "请输入正确的邮箱格式",
    trigger: "blur",
  },

  minLength: (min: number, message?: string) => ({
    min,
    message: message || `长度不能少于${min}个字符`,
    trigger: "blur",
  }),

  maxLength: (max: number, message?: string) => ({
    max,
    message: message || `长度不能超过${max}个字符`,
    trigger: "blur",
  }),

  pattern: (pattern: RegExp, message?: string) => ({
    pattern,
    message,
    trigger: "blur",
  }),
};

// 常用组合验证规则
export const commonRules = {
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
  confirmPassword: (passwordField = "password") => [
    baseRules.required("请确认密码"),
    {
      validator: (rule: unknown, value: unknown, callback: (error?: Error) => void) => {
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
export const platformRules = {
  // 选择平台
  platforms: [baseRules.requiredSelect("请选择平台")],

  // 内容类型
  contentType: [baseRules.requiredSelect("请选择内容类型")],

  // 写作风格
  writingStyle: [baseRules.requiredSelect("请选择写作风格")],

  // 目标平台
  targetPlatform: [baseRules.requiredSelect("请选择目标平台")],

  // AI服务商
  provider: [baseRules.requiredSelect("请选择AI服务商")],

  // 默认模型
  defaultModel: [baseRules.requiredSelect("请选择默认模型")],

  // 数据库类型
  databaseType: [baseRules.requiredSelect("请选择数据库类型")],

  // 内容ID
  contentId: [baseRules.requiredSelect("请选择要发布的内容")],
};

// 自定义验证器
export const customValidators = {
  // 密码强度验证
  passwordStrength: (rule: unknown, value: unknown, callback: (error?: Error) => void) => {
    if (!value) {
      callback();
      return;
    }

    const str = value as string;
    const hasLetter = /[a-zA-Z]/.test(str);
    const hasNumber = /\d/.test(str);
    const hasSpecial = /[!@#$%^&*(),.?":{}|<>]/.test(str);

    if (str.length < 8) {
      callback(new Error("密码至少8个字符"));
    } else if (!hasLetter || !hasNumber) {
      callback(new Error("密码必须包含字母和数字"));
    } else {
      callback();
    }
  },

  // URL验证
  url: (rule: unknown, value: unknown, callback: (error?: Error) => void) => {
    if (!value) {
      callback();
      return;
    }

    if (!isValidUrl(value as string)) {
      callback(new Error("请输入有效的URL地址"));
    } else {
      callback();
    }
  },

  // 手机号验证
  phone: (rule: unknown, value: unknown, callback: (error?: Error) => void) => {
    if (!value) {
      callback();
      return;
    }

    if (!isValidPhone(value as string)) {
      callback(new Error("请输入有效的手机号"));
    } else {
      callback();
    }
  },

  // 邮箱验证
  email: (rule: unknown, value: unknown, callback: (error?: Error) => void) => {
    if (!value) {
      callback();
      return;
    }

    if (!isValidEmail(value as string)) {
      callback(new Error("请输入有效的邮箱地址"));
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
