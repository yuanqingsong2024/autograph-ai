import { describe, it, expect } from "vitest";
import {
  isValidEmail,
  isValidUrl,
  isValidPhone,
  validatePasswordStrength,
} from "@/utils/validation/validators";

describe("Validation Utils", () => {
  describe("isValidEmail", () => {
    it("should validate correct email addresses", () => {
      expect(isValidEmail("test@example.com")).toBe(true);
      expect(isValidEmail("user.name@domain.co.uk")).toBe(true);
      expect(isValidEmail("user+tag@example.com")).toBe(true);
    });

    it("should reject invalid email addresses", () => {
      expect(isValidEmail("invalid")).toBe(false);
      expect(isValidEmail("invalid@")).toBe(false);
      expect(isValidEmail("@example.com")).toBe(false);
      expect(isValidEmail("test@")).toBe(false);
      expect(isValidEmail("")).toBe(false);
    });
  });

  describe("isValidUrl", () => {
    it("should validate correct URLs", () => {
      expect(isValidUrl("https://example.com")).toBe(true);
      expect(isValidUrl("http://example.com")).toBe(true);
      expect(isValidUrl("https://example.com/path")).toBe(true);
      expect(isValidUrl("https://example.com:8080")).toBe(true);
    });

    it("should reject invalid URLs", () => {
      expect(isValidUrl("invalid")).toBe(false);
      expect(isValidUrl("example.com")).toBe(false);
      expect(isValidUrl("")).toBe(false);
    });
  });

  describe("isValidPhone", () => {
    it("should validate correct Chinese phone numbers", () => {
      expect(isValidPhone("13800138000")).toBe(true);
      expect(isValidPhone("15912345678")).toBe(true);
      expect(isValidPhone("18888888888")).toBe(true);
    });

    it("should reject invalid phone numbers", () => {
      expect(isValidPhone("12345678901")).toBe(false); // starts with 2
      expect(isValidPhone("1380013800")).toBe(false); // too short
      expect(isValidPhone("138001380000")).toBe(false); // too long
      expect(isValidPhone("abcdefghijk")).toBe(false);
      expect(isValidPhone("")).toBe(false);
    });
  });

  describe("validatePasswordStrength", () => {
    it("should accept strong passwords", () => {
      const result = validatePasswordStrength("Password123");
      expect(result.valid).toBe(true);
    });

    it("should reject empty passwords", () => {
      const result = validatePasswordStrength("");
      expect(result.valid).toBe(false);
      expect(result.message).toContain("不能为空");
    });

    it("should reject short passwords", () => {
      const result = validatePasswordStrength("Pass1");
      expect(result.valid).toBe(false);
      expect(result.message).toContain("至少8个字符");
    });

    it("should reject passwords without letters", () => {
      const result = validatePasswordStrength("12345678");
      expect(result.valid).toBe(false);
      expect(result.message).toContain("必须包含字母和数字");
    });

    it("should reject passwords without numbers", () => {
      const result = validatePasswordStrength("Password");
      expect(result.valid).toBe(false);
      expect(result.message).toContain("必须包含字母和数字");
    });
  });
});
