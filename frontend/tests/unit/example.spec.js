import { describe, it, expect } from "vitest";
import { createWrapper } from "../helpers";

/**
 * Example test to verify test environment setup
 * This test demonstrates that Vitest and test utilities are working correctly
 */
describe("Test Environment Setup", () => {
  describe("Basic Test Functionality", () => {
    it("should run basic assertions", () => {
      expect(true).toBe(true);
      expect(1 + 1).toBe(2);
      expect("hello").toContain("ell");
    });

    it("should handle async operations", async () => {
      const promise = Promise.resolve("success");
      await expect(promise).resolves.toBe("success");
    });

    it("should support array and object assertions", () => {
      const arr = [1, 2, 3];
      const obj = { name: "test", value: 42 };

      expect(arr).toHaveLength(3);
      expect(arr).toContain(2);
      expect(obj).toHaveProperty("name");
      expect(obj.value).toBe(42);
    });
  });

  describe("Test Helpers", () => {
    it("should have access to test helper utilities", () => {
      expect(createWrapper).toBeDefined();
      expect(typeof createWrapper).toBe("function");
    });
  });

  describe("Vue Test Utils", () => {
    it("should be able to create a simple component", () => {
      const SimpleComponent = {
        template: '<div class="test">Hello Test</div>',
      };

      const wrapper = createWrapper(SimpleComponent);

      expect(wrapper.exists()).toBe(true);
      expect(wrapper.find(".test").exists()).toBe(true);
      expect(wrapper.text()).toContain("Hello Test");
    });
  });
});
