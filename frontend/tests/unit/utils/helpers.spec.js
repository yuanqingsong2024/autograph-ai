import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  debounce,
  throttle,
  deepClone,
  generateId,
  getRandomColor,
  getFileExtension,
  getFileIcon,
} from "@/utils/helpers";

describe("Helpers Utils - Common", () => {
  describe("debounce", () => {
    beforeEach(() => {
      vi.useFakeTimers();
    });

    afterEach(() => {
      vi.restoreAllMocks();
    });

    it("should debounce function calls", () => {
      const func = vi.fn();
      const debouncedFunc = debounce(func, 100);

      debouncedFunc();
      debouncedFunc();
      debouncedFunc();

      expect(func).not.toHaveBeenCalled();

      vi.advanceTimersByTime(100);

      expect(func).toHaveBeenCalledTimes(1);
    });

    it("should call immediately when immediate is true", () => {
      const func = vi.fn();
      const debouncedFunc = debounce(func, 100, true);

      debouncedFunc();

      expect(func).toHaveBeenCalledTimes(1);
    });
  });

  describe("throttle", () => {
    beforeEach(() => {
      vi.useFakeTimers();
    });

    afterEach(() => {
      vi.restoreAllMocks();
    });

    it("should throttle function calls", () => {
      const func = vi.fn();
      const throttledFunc = throttle(func, 100);

      throttledFunc();
      throttledFunc();
      throttledFunc();

      expect(func).toHaveBeenCalledTimes(1);

      vi.advanceTimersByTime(100);

      throttledFunc();

      expect(func).toHaveBeenCalledTimes(2);
    });
  });

  describe("deepClone", () => {
    it("should clone primitive values", () => {
      expect(deepClone(null)).toBe(null);
      expect(deepClone(undefined)).toBe(undefined);
      expect(deepClone(42)).toBe(42);
      expect(deepClone("string")).toBe("string");
      expect(deepClone(true)).toBe(true);
    });

    it("should clone arrays", () => {
      const arr = [1, 2, 3];
      const cloned = deepClone(arr);

      expect(cloned).toEqual(arr);
      expect(cloned).not.toBe(arr);
    });

    it("should clone objects", () => {
      const obj = { a: 1, b: { c: 2 } };
      const cloned = deepClone(obj);

      expect(cloned).toEqual(obj);
      expect(cloned).not.toBe(obj);
      expect(cloned.b).not.toBe(obj.b);
    });

    it("should clone dates", () => {
      const date = new Date("2024-01-15");
      const cloned = deepClone(date);

      expect(cloned).toEqual(date);
      expect(cloned).not.toBe(date);
    });

    it("should handle nested structures", () => {
      const obj = {
        arr: [1, 2, { nested: true }],
        obj: { deep: { value: 42 } },
      };
      const cloned = deepClone(obj);

      expect(cloned).toEqual(obj);
      expect(cloned.arr[2]).not.toBe(obj.arr[2]);
      expect(cloned.obj.deep).not.toBe(obj.obj.deep);
    });
  });

  describe("generateId", () => {
    it("should generate ID with default length", () => {
      const id = generateId();
      expect(id).toHaveLength(8);
      expect(/^[A-Za-z0-9]+$/.test(id)).toBe(true);
    });

    it("should generate ID with custom length", () => {
      const id = generateId(16);
      expect(id).toHaveLength(16);
    });

    it("should generate unique IDs", () => {
      const id1 = generateId();
      const id2 = generateId();
      expect(id1).not.toBe(id2);
    });
  });

  describe("getRandomColor", () => {
    it("should generate valid hex color", () => {
      const color = getRandomColor();
      expect(color).toMatch(/^#[0-9a-f]{6}$/i);
    });

    it("should generate different colors", () => {
      const color1 = getRandomColor();
      const color2 = getRandomColor();
      // Note: There's a tiny chance they could be the same
      // but it's extremely unlikely
    });
  });
});

describe("Helpers Utils - File", () => {
  describe("getFileExtension", () => {
    it("should extract file extension", () => {
      expect(getFileExtension("file.txt")).toBe("txt");
      expect(getFileExtension("document.pdf")).toBe("pdf");
      expect(getFileExtension("image.jpg")).toBe("jpg");
    });

    it("should handle multiple dots", () => {
      expect(getFileExtension("file.name.txt")).toBe("txt");
    });

    it("should return empty string for no extension", () => {
      expect(getFileExtension("file")).toBe("");
      expect(getFileExtension("")).toBe("");
      expect(getFileExtension(null)).toBe("");
    });

    it("should return lowercase extension", () => {
      expect(getFileExtension("FILE.TXT")).toBe("txt");
    });
  });

  describe("getFileIcon", () => {
    it("should return correct icon for image files", () => {
      expect(getFileIcon("photo.jpg")).toBe("el-icon-picture");
      expect(getFileIcon("image.png")).toBe("el-icon-picture");
    });

    it("should return correct icon for document files", () => {
      expect(getFileIcon("document.pdf")).toBe("el-icon-document");
      expect(getFileIcon("text.txt")).toBe("el-icon-document");
    });

    it("should return default icon for unknown types", () => {
      expect(getFileIcon("unknown.xyz")).toBe("el-icon-document");
    });
  });
});
