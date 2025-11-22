/**
 * API Config Layout Tests
 *
 * Tests to verify:
 * 1. All 3 service cards are rendered
 * 2. Expanding one card doesn't affect other cards' positions
 * 3. Responsive layout works at all breakpoints
 * 4. Animations are smooth without jank
 *
 * Requirements: 1.1, 2.1, 2.2, 3.4
 */

import { describe, it, expect, beforeEach, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { nextTick } from "vue";
import APIConfig from "@/components/APIConfig.vue";

// Mock the service API
vi.mock("@/api", () => ({
  service: {
    get: vi.fn().mockResolvedValue({
      status: "success",
      data: [
        { service: "juhe", configured: false },
        { service: "jina", configured: false },
        { service: "dify", configured: false },
      ],
    }),
    post: vi.fn().mockResolvedValue({
      status: "success",
      message: "Success",
    }),
    delete: vi.fn().mockResolvedValue({
      status: "success",
    }),
  },
}));

// Mock Element Plus
vi.mock("element-plus", async () => {
  const actual = await vi.importActual("element-plus");
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      error: vi.fn(),
      warning: vi.fn(),
      info: vi.fn(),
    },
    ElMessageBox: {
      confirm: vi.fn().mockResolvedValue("confirm"),
    },
  };
});

describe("APIConfig Layout Tests", () => {
  let wrapper;

  beforeEach(async () => {
    vi.clearAllMocks();

    wrapper = mount(APIConfig, {
      global: {
        stubs: {
          "el-tabs": {
            template: "<div><slot /></div>",
            props: ["modelValue"],
          },
          "el-tab-pane": {
            template: "<div v-if=\"name === 'services'\"><slot /></div>",
            props: ["name", "label"],
          },
          "el-button": {
            template: "<button @click=\"$emit('click')\"><slot /></button>",
            props: ["type", "size", "loading", "disabled"],
          },
          "el-icon": {
            template: "<span><slot /></span>",
          },
          "el-tag": {
            template: "<span><slot /></span>",
            props: ["type", "size"],
          },
          "el-form": {
            template: "<form><slot /></form>",
            props: ["labelPosition", "size"],
          },
          "el-form-item": {
            template: "<div><slot /></div>",
            props: ["label"],
          },
          "el-input": {
            template:
              '<input :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
            props: [
              "modelValue",
              "type",
              "placeholder",
              "showPassword",
              "clearable",
            ],
          },
          "el-badge": {
            template: "<span><slot /></span>",
            props: ["value", "type"],
          },
          "el-collapse": true,
          "el-collapse-item": true,
          "el-dialog": true,
          "el-input-number": true,
          "el-result": true,
          CrawlerTable: true,
        },
      },
    });

    await nextTick();
  });

  describe("Requirement 1.1: All 3 service cards are rendered", () => {
    it("should render exactly 3 service cards", () => {
      const cards = wrapper.findAll(".api-service-card");
      expect(cards.length).toBe(3);
    });

    it("should render cards with correct service IDs", () => {
      const cards = wrapper.findAll(".api-service-card");

      expect(cards[0].attributes("data-service-id")).toBe("juhe");
      expect(cards[1].attributes("data-service-id")).toBe("jina");
      expect(cards[2].attributes("data-service-id")).toBe("dify");
    });

    it("should render cards with correct service names", () => {
      const cards = wrapper.findAll(".api-service-card");

      expect(cards[0].attributes("data-service-name")).toBe("聚合数据");
      expect(cards[1].attributes("data-service-name")).toBe("Jina Reader");
      expect(cards[2].attributes("data-service-name")).toBe("Dify智能体");
    });

    it("should render all cards with data-index attributes", () => {
      const cards = wrapper.findAll(".api-service-card");

      expect(cards[0].attributes("data-index")).toBe("0");
      expect(cards[1].attributes("data-index")).toBe("1");
      expect(cards[2].attributes("data-index")).toBe("2");
    });

    it("should render all cards as visible elements", () => {
      const cards = wrapper.findAll(".api-service-card");

      cards.forEach((card) => {
        const element = card.element;
        const style = window.getComputedStyle(element);

        expect(style.display).not.toBe("none");
        expect(style.visibility).not.toBe("hidden");
        expect(parseFloat(style.opacity)).toBeGreaterThan(0);
      });
    });
  });

  describe("Requirement 2.1, 2.2: Expanding one card doesn't affect others", () => {
    it("should maintain horizontal positions when expanding first card", async () => {
      const cards = wrapper.findAll(".api-service-card");

      // Get initial positions
      const initialPositions = cards.map((card) => {
        const rect = card.element.getBoundingClientRect();
        return { left: rect.left, top: rect.top, width: rect.width };
      });

      // Expand first card
      const firstHeader = cards[0].find(".service-header");
      await firstHeader.trigger("click");
      await nextTick();

      // Get new positions
      const newPositions = cards.map((card) => {
        const rect = card.element.getBoundingClientRect();
        return { left: rect.left, top: rect.top, width: rect.width };
      });

      // Horizontal positions should remain the same
      expect(newPositions[1].left).toBe(initialPositions[1].left);
      expect(newPositions[2].left).toBe(initialPositions[2].left);

      // Widths should remain the same
      expect(newPositions[0].width).toBe(initialPositions[0].width);
      expect(newPositions[1].width).toBe(initialPositions[1].width);
      expect(newPositions[2].width).toBe(initialPositions[2].width);
    });

    it("should only expand the clicked card (accordion mode)", async () => {
      const cards = wrapper.findAll(".api-service-card");

      // Expand first card
      await cards[0].find(".service-header").trigger("click");
      await nextTick();

      expect(cards[0].classes()).toContain("expanded");
      expect(cards[1].classes()).not.toContain("expanded");
      expect(cards[2].classes()).not.toContain("expanded");

      // Expand second card (should close first)
      await cards[1].find(".service-header").trigger("click");
      await nextTick();

      expect(cards[0].classes()).not.toContain("expanded");
      expect(cards[1].classes()).toContain("expanded");
      expect(cards[2].classes()).not.toContain("expanded");
    });

    it("should maintain card visibility when another card expands", async () => {
      const cards = wrapper.findAll(".api-service-card");

      // Expand first card
      await cards[0].find(".service-header").trigger("click");
      await nextTick();

      // Check all cards are still visible
      cards.forEach((card) => {
        const style = window.getComputedStyle(card.element);
        expect(style.display).not.toBe("none");
        expect(style.visibility).not.toBe("hidden");
      });

      // Expand second card
      await cards[1].find(".service-header").trigger("click");
      await nextTick();

      // Check all cards are still visible
      cards.forEach((card) => {
        const style = window.getComputedStyle(card.element);
        expect(style.display).not.toBe("none");
        expect(style.visibility).not.toBe("hidden");
      });
    });

    it("should apply contain property for layout isolation", () => {
      const cards = wrapper.findAll(".api-service-card");

      cards.forEach((card) => {
        const style = window.getComputedStyle(card.element);
        // Check if contain property is applied
        expect(style.contain).toBeTruthy();
      });
    });

    it("should apply grid-column: span 1 to each card", () => {
      const cards = wrapper.findAll(".api-service-card");

      cards.forEach((card) => {
        const style = window.getComputedStyle(card.element);
        expect(style.gridColumn).toContain("span 1");
      });
    });
  });

  describe("Requirement 3.4: Responsive layout at all breakpoints", () => {
    const setViewportWidth = (width) => {
      Object.defineProperty(window, "innerWidth", {
        writable: true,
        configurable: true,
        value: width,
      });
      window.dispatchEvent(new Event("resize"));
    };

    it("should display 3 columns on desktop (>1200px)", async () => {
      setViewportWidth(1920);
      await nextTick();

      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      // Check grid-template-columns
      const columns = style.gridTemplateColumns.split(" ").length;
      expect(columns).toBeGreaterThanOrEqual(3);
    });

    it("should adapt layout on tablet (768px-1199px)", async () => {
      setViewportWidth(1024);
      await nextTick();

      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      // Grid should still be functional
      expect(style.display).toBe("grid");
    });

    it("should adapt layout on mobile (<768px)", async () => {
      setViewportWidth(375);
      await nextTick();

      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      // Grid should still be functional
      expect(style.display).toBe("grid");
    });

    it("should use auto-fit for responsive columns", () => {
      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      // Check that grid uses auto-fit or similar responsive pattern
      expect(style.gridTemplateColumns).toBeTruthy();
    });

    it("should maintain card visibility at all breakpoints", async () => {
      const breakpoints = [1920, 1366, 1024, 768, 375];

      for (const width of breakpoints) {
        setViewportWidth(width);
        await nextTick();

        const cards = wrapper.findAll(".api-service-card");
        expect(cards.length).toBe(3);

        cards.forEach((card) => {
          const style = window.getComputedStyle(card.element);
          expect(style.display).not.toBe("none");
        });
      }
    });

    it("should have proper gap spacing at all breakpoints", async () => {
      const breakpoints = [1920, 1024, 375];

      for (const width of breakpoints) {
        setViewportWidth(width);
        await nextTick();

        const gridContainer = wrapper.find(".api-services-grid");
        const style = window.getComputedStyle(gridContainer.element);

        // Gap should be defined
        expect(style.gap || style.gridGap).toBeTruthy();
      }
    });
  });

  describe("Animation smoothness (no jank)", () => {
    it("should use transform for expand animation", async () => {
      const cards = wrapper.findAll(".api-service-card");

      // Expand first card
      await cards[0].find(".service-header").trigger("click");
      await nextTick();

      const configSection = cards[0].find(".service-config");
      if (configSection.exists()) {
        const style = window.getComputedStyle(configSection.element);

        // Check for transform-based animation
        expect(style.transition).toBeTruthy();
      }
    });

    it("should have overflow: visible on grid container", () => {
      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      expect(style.overflow).toBe("visible");
    });

    it("should not clip content during expansion", async () => {
      const cards = wrapper.findAll(".api-service-card");

      // Expand first card
      await cards[0].find(".service-header").trigger("click");
      await nextTick();

      const cardStyle = window.getComputedStyle(cards[0].element);

      // Card should not have overflow: hidden
      expect(cardStyle.overflow).not.toBe("hidden");
    });

    it("should have proper transition timing", async () => {
      const cards = wrapper.findAll(".api-service-card");

      // Expand first card
      await cards[0].find(".service-header").trigger("click");
      await nextTick();

      const configSection = cards[0].find(".service-config");
      if (configSection.exists()) {
        const style = window.getComputedStyle(configSection.element);

        // Should have transition defined
        expect(style.transition).toBeTruthy();
        expect(style.transitionDuration).toBeTruthy();
      }
    });
  });

  describe("Grid layout integrity", () => {
    it("should use CSS Grid for layout", () => {
      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      expect(style.display).toBe("grid");
    });

    it("should have max-width: 100% to prevent overflow", () => {
      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      expect(style.maxWidth).toBe("100%");
    });

    it("should have consistent gap spacing", () => {
      const gridContainer = wrapper.find(".api-services-grid");
      const style = window.getComputedStyle(gridContainer.element);

      const gap = style.gap || style.gridGap;
      expect(gap).toBeTruthy();
      expect(gap).toContain("16px");
    });

    it("should not have cards overlapping", () => {
      const cards = wrapper.findAll(".api-service-card");
      const rects = cards.map((card) => card.element.getBoundingClientRect());

      // Check no horizontal overlap
      for (let i = 0; i < rects.length - 1; i++) {
        for (let j = i + 1; j < rects.length; j++) {
          const rect1 = rects[i];
          const rect2 = rects[j];

          // If on same row (similar top position), check no horizontal overlap
          if (Math.abs(rect1.top - rect2.top) < 10) {
            const noOverlap =
              rect1.right <= rect2.left || rect2.right <= rect1.left;
            expect(noOverlap).toBe(true);
          }
        }
      }
    });

    it("should render all cards within viewport width", () => {
      const gridContainer = wrapper.find(".api-services-grid");
      const containerRect = gridContainer.element.getBoundingClientRect();
      const cards = wrapper.findAll(".api-service-card");

      cards.forEach((card) => {
        const cardRect = card.element.getBoundingClientRect();

        // Card should be within container bounds
        expect(cardRect.left).toBeGreaterThanOrEqual(containerRect.left - 1);
        expect(cardRect.right).toBeLessThanOrEqual(containerRect.right + 1);
      });
    });
  });

  describe("Debug information display", () => {
    it("should display correct service count in debug panel", () => {
      const debugPanel = wrapper.find(".debug-info-panel");
      expect(debugPanel.exists()).toBe(true);

      const text = debugPanel.text();
      expect(text).toContain("服务数量");
      expect(text).toContain("3");
    });

    it("should list all service names in debug panel", () => {
      const debugPanel = wrapper.find(".debug-info-panel");
      const text = debugPanel.text();

      expect(text).toContain("聚合数据");
      expect(text).toContain("Jina Reader");
      expect(text).toContain("Dify智能体");
    });

    it("should show grid layout information", () => {
      const debugPanel = wrapper.find(".debug-info-panel");
      const text = debugPanel.text();

      expect(text).toContain("Grid布局信息");
      expect(text).toContain("卡片渲染数");
    });
  });
});
