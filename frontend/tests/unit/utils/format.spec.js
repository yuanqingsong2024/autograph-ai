import { describe, it, expect } from "vitest";
import {
  formatDate,
  formatRelativeTime,
  formatChineseDate,
  formatShortDate,
  formatTime,
  formatFileSize,
  formatNumber,
  formatPercentage,
} from "@/utils/format";

describe("Format Utils - Date", () => {
  describe("formatDate", () => {
    it("should format date with default format", () => {
      const date = new Date("2024-01-15 10:30:45");
      const result = formatDate(date);
      expect(result).toBe("2024-01-15 10:30:45");
    });

    it("should format date with custom format", () => {
      const date = new Date("2024-01-15 10:30:45");
      const result = formatDate(date, "YYYY-MM-DD");
      expect(result).toBe("2024-01-15");
    });

    it("should return empty string for invalid date", () => {
      expect(formatDate(null)).toBe("");
      expect(formatDate(undefined)).toBe("");
      expect(formatDate("invalid")).toBe("");
    });
  });

  describe("formatRelativeTime", () => {
    it('should return "刚刚" for recent time', () => {
      const now = new Date();
      const result = formatRelativeTime(now);
      expect(result).toBe("刚刚");
    });

    it("should return minutes ago", () => {
      const date = new Date(Date.now() - 5 * 60 * 1000);
      const result = formatRelativeTime(date);
      expect(result).toBe("5分钟前");
    });

    it("should return hours ago", () => {
      const date = new Date(Date.now() - 2 * 60 * 60 * 1000);
      const result = formatRelativeTime(date);
      expect(result).toBe("2小时前");
    });

    it("should return empty string for invalid date", () => {
      expect(formatRelativeTime(null)).toBe("");
    });
  });

  describe("formatShortDate", () => {
    it("should format date as YYYY-MM-DD", () => {
      const date = new Date("2024-01-15 10:30:45");
      const result = formatShortDate(date);
      expect(result).toBe("2024-01-15");
    });
  });

  describe("formatTime", () => {
    it("should format time as HH:mm:ss", () => {
      const date = new Date("2024-01-15 10:30:45");
      const result = formatTime(date);
      expect(result).toBe("10:30:45");
    });
  });
});

describe("Format Utils - Number", () => {
  describe("formatFileSize", () => {
    it("should format 0 bytes", () => {
      expect(formatFileSize(0)).toBe("0 Bytes");
    });

    it("should format bytes", () => {
      expect(formatFileSize(500)).toBe("500 Bytes");
    });

    it("should format KB", () => {
      expect(formatFileSize(1024)).toBe("1 KB");
    });

    it("should format MB", () => {
      expect(formatFileSize(1024 * 1024)).toBe("1 MB");
    });

    it("should format GB", () => {
      expect(formatFileSize(1024 * 1024 * 1024)).toBe("1 GB");
    });

    it("should respect decimal places", () => {
      expect(formatFileSize(1536, 2)).toBe("1.5 KB");
    });
  });

  describe("formatNumber", () => {
    it("should format number with default decimals", () => {
      expect(formatNumber(1000)).toContain("1");
    });

    it("should format number with decimals", () => {
      const result = formatNumber(1234.567, 2);
      expect(result).toContain("1");
      expect(result).toContain("234");
    });

    it('should return "0" for NaN', () => {
      expect(formatNumber(NaN)).toBe("0");
    });
  });

  describe("formatPercentage", () => {
    it("should format percentage", () => {
      expect(formatPercentage(0.5)).toBe("50.0%");
      expect(formatPercentage(0.123)).toBe("12.3%");
    });

    it("should respect decimal places", () => {
      expect(formatPercentage(0.12345, 2)).toBe("12.35%");
    });

    it('should return "0%" for NaN', () => {
      expect(formatPercentage(NaN)).toBe("0%");
    });
  });
});
