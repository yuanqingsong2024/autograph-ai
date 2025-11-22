/**
 * Unit Tests for PlatformInfoPanel Component
 *
 * Tests verify:
 * - Component renders correctly with different providers
 * - Links have correct attributes
 * - Missing platform info is handled
 * - Collapse/expand functionality works
 */

import { describe, it, expect, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import PlatformInfoPanel from "@/components/PlatformInfoPanel.vue";
import {
  platformInfoConfig,
  defaultPlatformInfo,
} from "@/config/platformInfoConfig";

describe("PlatformInfoPanel", () => {
  describe("Component Rendering", () => {
    it("should render platform info for valid provider", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      expect(wrapper.find(".platform-info-panel").exists()).toBe(true);
      expect(wrapper.text()).toContain("通义千问");
      expect(wrapper.text()).toContain("阿里云推出的大语言模型");
    });

    it("should render all 14 providers correctly", () => {
      const providers = Object.keys(platformInfoConfig);

      providers.forEach((provider) => {
        const wrapper = mount(PlatformInfoPanel, {
          props: { provider },
        });

        const config = platformInfoConfig[provider];
        expect(wrapper.text()).toContain(config.name);
        expect(wrapper.text()).toContain(config.description);
      });
    });

    it("should show default info for unknown provider", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "unknown-provider",
        },
      });

      expect(wrapper.text()).toContain(defaultPlatformInfo.name);
      expect(wrapper.text()).toContain(defaultPlatformInfo.description);
    });

    it("should not render when provider is empty", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "",
        },
      });

      // Component should not render without provider
      expect(wrapper.find(".platform-info-panel").exists()).toBe(false);
    });
  });

  describe("Link Attributes", () => {
    it("should have correct attributes for external links", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      const links = wrapper.findAll("a.info-link");

      links.forEach((link) => {
        expect(link.attributes("target")).toBe("_blank");
        expect(link.attributes("rel")).toBe("noopener noreferrer");
      });
    });

    it("should display correct number of links for provider with all URLs", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      const links = wrapper.findAll("a.info-link");
      expect(links.length).toBe(3); // Official, API Key, Documentation
    });

    it("should not display links for custom provider (empty URLs)", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "custom",
        },
      });

      const linksSection = wrapper.find(".links-grid");
      expect(linksSection.exists()).toBe(false);
    });

    it("should have primary class on API key link", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      const apiKeyLink = wrapper
        .findAll("a.info-link")
        .find((link) => link.text().includes("获取API密钥"));

      expect(apiKeyLink.classes()).toContain("primary");
    });
  });

  describe("Features Display", () => {
    it("should display features list", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      const features = wrapper.findAll(".features-list li");
      expect(features.length).toBeGreaterThan(0);
      expect(features.length).toBeLessThanOrEqual(4);
    });

    it("should display all features for each provider", () => {
      const providers = Object.keys(platformInfoConfig);

      providers.forEach((provider) => {
        const wrapper = mount(PlatformInfoPanel, {
          props: { provider },
        });

        const config = platformInfoConfig[provider];
        if (config.features && config.features.length > 0) {
          const features = wrapper.findAll(".features-list li");
          expect(features.length).toBe(config.features.length);
        }
      });
    });
  });

  describe("Collapse Functionality", () => {
    it("should be expanded by default", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      // Check if activeNames includes 'platform-info'
      expect(wrapper.vm.activeNames).toContain("platform-info");
    });

    it("should have collapse item with correct name", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      const collapseItem = wrapper.find(".el-collapse-item");
      expect(collapseItem.exists()).toBe(true);
    });
  });

  describe("Custom Platform Info", () => {
    it("should use custom platformInfo prop when provided", () => {
      const customInfo = {
        name: "Custom AI",
        description: "Custom description",
        officialWebsite: "https://custom.ai",
        apiKeyUrl: "https://custom.ai/keys",
        documentationUrl: "https://custom.ai/docs",
        features: ["Feature 1", "Feature 2"],
      };

      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
          platformInfo: customInfo,
        },
      });

      expect(wrapper.text()).toContain("Custom AI");
      expect(wrapper.text()).toContain("Custom description");
    });
  });

  describe("Content Verification", () => {
    it("should display platform name in title", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "openai",
        },
      });

      expect(wrapper.find(".panel-title").text()).toContain("OpenAI");
      expect(wrapper.find(".panel-title").text()).toContain("平台信息");
    });

    it("should display description in description section", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "anthropic",
        },
      });

      const description = wrapper.find(".description");
      expect(description.exists()).toBe(true);
      expect(description.text()).toContain("Claude");
    });

    it("should display section titles", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      const sectionTitles = wrapper.findAll(".section-title");
      expect(sectionTitles.length).toBeGreaterThan(0);

      const titles = sectionTitles.map((t) => t.text());
      expect(titles).toContain("快速链接");
      expect(titles).toContain("主要特点");
    });
  });

  describe("Provider-Specific Tests", () => {
    const testCases = [
      { provider: "qwen", name: "通义千问", hasLinks: true },
      { provider: "wenxin", name: "文心一言", hasLinks: true },
      { provider: "zhipu", name: "智谱AI", hasLinks: true },
      { provider: "deepseek", name: "DeepSeek", hasLinks: true },
      { provider: "moonshot", name: "月之暗面", hasLinks: true },
      { provider: "openai", name: "OpenAI", hasLinks: true },
      { provider: "anthropic", name: "Anthropic", hasLinks: true },
      { provider: "google", name: "Google", hasLinks: true },
      { provider: "custom", name: "自定义", hasLinks: false },
    ];

    testCases.forEach(({ provider, name, hasLinks }) => {
      it(`should correctly display ${provider} provider`, () => {
        const wrapper = mount(PlatformInfoPanel, {
          props: { provider },
        });

        expect(wrapper.text()).toContain(name);

        const linksSection = wrapper.find(".links-grid");
        if (hasLinks) {
          expect(linksSection.exists()).toBe(true);
        } else {
          expect(linksSection.exists()).toBe(false);
        }
      });
    });
  });

  describe("Accessibility", () => {
    it("should have proper semantic structure", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      // Check for proper list structure
      expect(wrapper.find("ul.features-list").exists()).toBe(true);

      // Check for links
      const links = wrapper.findAll("a");
      expect(links.length).toBeGreaterThan(0);
    });

    it("should have icons for visual enhancement", () => {
      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "qwen",
        },
      });

      const icons = wrapper.findAll(".el-icon");
      expect(icons.length).toBeGreaterThan(0);
    });
  });

  describe("Edge Cases", () => {
    it("should handle provider with empty features array", () => {
      const customInfo = {
        name: "Test Provider",
        description: "Test description",
        officialWebsite: "https://test.com",
        apiKeyUrl: "https://test.com/keys",
        documentationUrl: "https://test.com/docs",
        features: [],
      };

      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "test",
          platformInfo: customInfo,
        },
      });

      const featuresSection = wrapper.find(".features-list");
      expect(featuresSection.exists()).toBe(false);
    });

    it("should handle provider with only some URLs", () => {
      const customInfo = {
        name: "Partial Provider",
        description: "Has only some URLs",
        officialWebsite: "https://partial.com",
        apiKeyUrl: "",
        documentationUrl: "https://partial.com/docs",
        features: ["Feature 1"],
      };

      const wrapper = mount(PlatformInfoPanel, {
        props: {
          provider: "partial",
          platformInfo: customInfo,
        },
      });

      const links = wrapper.findAll("a.info-link");
      expect(links.length).toBe(2); // Only official and documentation
    });
  });
});

describe("platformInfoConfig", () => {
  it("should have all required providers", () => {
    const requiredProviders = [
      "qwen",
      "wenxin",
      "zhipu",
      "deepseek",
      "moonshot",
      "baichuan",
      "minimax",
      "openai",
      "anthropic",
      "google",
      "meta",
      "mistral",
      "cohere",
      "custom",
    ];

    requiredProviders.forEach((provider) => {
      expect(platformInfoConfig[provider]).toBeDefined();
    });
  });

  it("should have all required fields for each provider", () => {
    const requiredFields = [
      "name",
      "description",
      "officialWebsite",
      "apiKeyUrl",
      "documentationUrl",
      "features",
    ];

    Object.values(platformInfoConfig).forEach((config) => {
      requiredFields.forEach((field) => {
        expect(config).toHaveProperty(field);
      });
    });
  });

  it("should have descriptions within 100 characters", () => {
    Object.values(platformInfoConfig).forEach((config) => {
      expect(config.description.length).toBeLessThanOrEqual(100);
    });
  });

  it("should have 2-4 features for each provider", () => {
    Object.values(platformInfoConfig).forEach((config) => {
      expect(config.features.length).toBeGreaterThanOrEqual(2);
      expect(config.features.length).toBeLessThanOrEqual(4);
    });
  });
});
