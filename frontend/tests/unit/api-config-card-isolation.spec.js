/**
 * API Config Card Style Isolation Tests
 *
 * Tests to verify that service cards are properly isolated and don't affect each other
 * when expanded or collapsed.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import APIConfig from "@/components/APIConfig.vue";
import { ElMessage } from "element-plus";

// Mock the service API
vi.mock("@/api", () => ({
  service: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
}));

// Mock Element Plus Message
vi.mock("element-plus", () => ({
  ElMessage: {
    success: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
    info: vi.fn(),
  },
  ElMessageBox: {
    confirm: vi.fn(),
  },
}));

describe("APIConfig Card Style Isolation", () => {
  let wrapper;

  beforeEach(() => {
    // Reset mocks
    vi.clearAllMocks();

    // Mount component
    wrapper = mount(APIConfig, {
      global: {
        stubs: {
          "el-tabs": true,
          "el-tab-pane": true,
          "el-button": true,
          "el-icon": true,
          "el-tag": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-badge": true,
          "el-collapse": true,
          "el-collapse-item": true,
          "el-dialog": true,
          "el-input-number": true,
          "el-result": true,
          CrawlerTable: true,
        },
      },
    });
  });

  it("should render all 3 service cards", () => {
    const cards = wrapper.findAll(".api-service-card");
    expect(cards.length).toBe(3);
  });

  it("should apply contain property for layout isolation", () => {
    const cards = wrapper.findAll(".api-service-card");

    cards.forEach((card) => {
      const element = card.element;
      const computedStyle = window.getComputedStyle(element);

      // Check if contain property is applied (may be 'layout style' or individual values)
      const containValue = computedStyle.contain;
      expect(containValue).toBeTruthy();
    });
  });

  it("should apply grid-column: span 1 to each card", () => {
    const cards = wrapper.findAll(".api-service-card");

    cards.forEach((card) => {
      const element = card.element;
      const computedStyle = window.getComputedStyle(element);

      // Check grid-column property
      const gridColumn = computedStyle.gridColumn;
      expect(gridColumn).toContain("span 1");
    });
  });

  it("should maintain card positions when one card is expanded", async () => {
    const cards = wrapper.findAll(".api-service-card");

    // Get initial positions
    const initialPositions = cards.map((card) => {
      const rect = card.element.getBoundingClientRect();
      return { left: rect.left, top: rect.top };
    });

    // Expand first card
    const firstCardHeader = cards[0].find(".service-header");
    await firstCardHeader.trigger("click");
    await wrapper.vm.$nextTick();

    // Get new positions
    const newPositions = cards.map((card) => {
      const rect = card.element.getBoundingClientRect();
      return { left: rect.left, top: rect.top };
    });

    // Check that horizontal positions remain the same (cards don't shift horizontally)
    // Vertical positions may change due to grid row height adjustment
    expect(newPositions[1].left).toBe(initialPositions[1].left);
    expect(newPositions[2].left).toBe(initialPositions[2].left);
  });

  it("should have independent expanded states", async () => {
    const cards = wrapper.findAll(".api-service-card");

    // Expand first card
    await cards[0].find(".service-header").trigger("click");
    await wrapper.vm.$nextTick();

    // Check that only first card has expanded class
    expect(cards[0].classes()).toContain("expanded");
    expect(cards[1].classes()).not.toContain("expanded");
    expect(cards[2].classes()).not.toContain("expanded");

    // Expand second card (should close first due to accordion mode)
    await cards[1].find(".service-header").trigger("click");
    await wrapper.vm.$nextTick();

    // Check that only second card is expanded
    expect(cards[0].classes()).not.toContain("expanded");
    expect(cards[1].classes()).toContain("expanded");
    expect(cards[2].classes()).not.toContain("expanded");
  });
});
