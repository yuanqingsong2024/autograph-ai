/**
 * 基础验证器
 * 提供常用的验证函数
 */

/**
 * 验证邮箱格式
 * @param {string} email - 邮箱地址
 * @returns {boolean} 是否有效
 */
export function isValidEmail(email: string): boolean {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
}

/**
 * 验证URL格式
 * @param {string} url - URL地址
 * @returns {boolean} 是否有效
 */
export function isValidUrl(url: string): boolean {
  try {
    new URL(url);
    return true;
  } catch {
    return false;
  }
}

/**
 * 验证手机号格式
 * @param {string} phone - 手机号
 * @returns {boolean} 是否有效
 */
export function isValidPhone(phone: string): boolean {
  const phonePattern = /^1[3-9]\d{9}$/;
  return phonePattern.test(phone);
}

/**
 * 验证密码强度
 * @param {string} password - 密码
 * @returns {Object} 验证结果 {valid: boolean, message: string}
 */
export function validatePasswordStrength(password: string): { valid: boolean; message: string } {
  if (!password) {
    return { valid: false, message: "密码不能为空" };
  }

  const hasLetter = /[a-zA-Z]/.test(password);
  const hasNumber = /\d/.test(password);
  const hasSpecial = /[!@#$%^&*(),.?":{}|<>]/.test(password);

  if (password.length < 8) {
    return { valid: false, message: "密码至少8个字符" };
  } else if (!hasLetter || !hasNumber) {
    return { valid: false, message: "密码必须包含字母和数字" };
  }

  return { valid: true, message: "密码强度合格" };
}

export default {
  isValidEmail,
  isValidUrl,
  isValidPhone,
  validatePasswordStrength,
};
