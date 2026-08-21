/**
 * 验证工具模块
 * 统一导出所有验证相关的工具函数和规则
 */

// 导出验证器
export {
  isValidEmail,
  isValidUrl,
  isValidPhone,
  validatePasswordStrength,
} from "./validators";

// 导出验证规则
export {
  baseRules,
  commonRules,
  platformRules,
  customValidators,
} from "./rules";

// 默认导出
import validatorsDefault from "./validators";
import rulesDefault from "./rules";

export default {
  ...validatorsDefault,
  ...rulesDefault,
};
