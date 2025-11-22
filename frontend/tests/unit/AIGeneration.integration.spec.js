import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import { nextTick } from "vue";
import AIGeneration from "@/views/AIGeneration/index.vue";
import DataSourceSelector from "@/views/AIGeneration/components/DataSourceSelector.vue";
import GenerationForm from "@/views/AIGeneration/components/GenerationForm.vue";
import GenerationResult from "@/views/AIGeneration/components/GenerationResult.vue";
import GenerationHistory from "@/views/AIGeneration/components/GenerationHistory.vue";

// Mock dependencies
vi.mock("@/api", () => ({
  default: {
    aiGeneration: {
      generateContent: vi.fn(),
      getList: vi.fn(),
    },
    dataCollection: {
      getList: vi.fn(),
    },
    versions: {
      create: vi.fn(),
    },
    templates: {
      create: vi.fn(),
    },
  },
}));

vi.mock("@/utils", () => ({
  formatDate: vi.fn((date) => date),
  copyToClipboard: vi.fn(),
  downloadFile: vi.fn(),
}));

vi.mock("@/utils/error-handler", () => ({
  handleApiError: vi.fn(),
  showSuccess: vi.fn(),
  showWarning: vi.fn(),
}));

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
      confirm: vi.fn(),
      prompt: vi.fn(),
    },
  };
});

describe("AIGeneration 集成测试", () => {
  let wrapper;

  beforeEach(async () => {
    vi.clearAllMocks();

    const { default: api } = await import("@/api");

    // Mock API responses
    api.dataCollection.getList.mockResolvedValue({
      data: {
        items: [
          {
            id: 1,
            title: "测试数据源",
            content: "测试内容",
            platform: "wechat",
            engagement: 100,
            collected_at: "2024-01-01T00:00:00Z",
          },
        ],
      },
    });

    api.aiGeneration.getList.mockResolvedValue({
      data: {
        items: [],
      },
    });

    wrapper = mount(AIGeneration, {
      global: {
        stubs: {
          "el-icon": true,
          "el-card": true,
          "el-button": true,
          "el-select": true,
          "el-option": true,
          "el-form": true,
          "el-form-item": true,
          "el-input": true,
          "el-input-number": true,
          "el-checkbox": true,
          "el-table": true,
          "el-table-column": true,
          "el-pagination": true,
          "el-dialog": true,
          "el-tag": true,
          "el-row": true,
          "el-col": true,
          "el-date-picker": true,
          "el-progress": true,
          AIModelSelector: true,
          VersionHistory: true,
          TemplateLibrary: true,
          TemplateEditor: true,
        },
      },
    });

    await nextTick();
  });

  describe("组件渲染", () => {
    it("应该渲染所有子组件", () => {
      expect(wrapper.findComponent(DataSourceSelector).exists()).toBe(true);
      expect(wrapper.findComponent(GenerationForm).exists()).toBe(true);
      expect(wrapper.findComponent(GenerationHistory).exists()).toBe(true);
    });

    it("应该显示页面标题", () => {
      const title = wrapper.find(".header-title");
      expect(title.exists()).toBe(true);
      expect(title.text()).toContain("AI智能内容生成");
    });

    it("应该显示统计卡片", () => {
      const statCards = wrapper.findAll(".stat-card");
      expect(statCards.length).toBeGreaterThan(0);
    });
  });

  describe("数据源管理", () => {
    it("应该加载数据源列表", async () => {
      await nextTick();

      const dataSourceSelector = wrapper.findComponent(DataSourceSelector);
      expect(dataSourceSelector.props("dataSources")).toHaveLength(1);
      expect(dataSourceSelector.props("dataSources")[0].title).toBe(
        "测试数据源",
      );
    });

    it("应该处理数据源刷新", async () => {
      const { default: api } = await import("@/api");

      const dataSourceSelector = wrapper.findComponent(DataSourceSelector);
      await dataSourceSelector.vm.$emit("refresh");
      await nextTick();

      expect(api.dataCollection.getList).toHaveBeenCalled();
    });

    it("应该处理数据源移除", async () => {
      const dataSourceSelector = wrapper.findComponent(DataSourceSelector);

      // 先选择一个数据源
      dataSourceSelector.vm.$emit("update:modelValue", [1]);
      await nextTick();

      // 然后移除它
      dataSourceSelector.vm.$emit("remove", 1);
      await nextTick();

      const { ElMessage } = await import("element-plus");
      expect(ElMessage.success).toHaveBeenCalledWith("已移除数据源");
    });
  });

  describe("内容生成流程", () => {
    it("应该处理内容生成", async () => {
      const { default: api } = await import("@/api");
      api.aiGeneration.generateContent.mockResolvedValue({
        data: {
          title: "生成的内容",
          content: "这是生成的内容",
          word_count: 500,
          quality_score: 85,
          seo_score: 78,
          tags: ["测试"],
        },
      });

      const generationForm = wrapper.findComponent(GenerationForm);
      await generationForm.vm.$emit("generate");
      await nextTick();

      // 等待异步操作完成
      await new Promise((resolve) => setTimeout(resolve, 100));

      expect(api.aiGeneration.generateContent).toHaveBeenCalled();
    });

    it("应该在生成后显示结果组件", async () => {
      const { default: api } = await import("@/api");
      api.aiGeneration.generateContent.mockResolvedValue({
        data: {
          title: "生成的内容",
          content: "这是生成的内容",
          word_count: 500,
          quality_score: 85,
          seo_score: 78,
          tags: ["测试"],
        },
      });

      const generationForm = wrapper.findComponent(GenerationForm);
      await generationForm.vm.$emit("generate");
      await nextTick();

      // 等待异步操作完成
      await new Promise((resolve) => setTimeout(resolve, 100));
      await nextTick();

      const generationResult = wrapper.findComponent(GenerationResult);
      expect(generationResult.exists()).toBe(true);
    });
  });

  describe("历史记录管理", () => {
    it("应该加载历史记录", async () => {
      const { default: api } = await import("@/api");
      api.aiGeneration.getList.mockResolvedValue({
        data: {
          items: [
            {
              id: 1,
              title: "历史内容",
              content_type: "article",
              target_platform: "wechat",
              word_count: 1000,
              quality_score: 85,
              content: "历史内容文本",
              created_at: "2024-01-01T00:00:00Z",
            },
          ],
        },
      });

      const generationHistory = wrapper.findComponent(GenerationHistory);
      await generationHistory.vm.$emit("refresh");
      await nextTick();

      expect(api.aiGeneration.getList).toHaveBeenCalled();
    });

    it("应该处理查看内容", async () => {
      const generationHistory = wrapper.findComponent(GenerationHistory);
      const testContent = {
        id: 1,
        title: "测试内容",
        content: "内容文本",
        contentType: "article",
        platform: "wechat",
      };

      await generationHistory.vm.$emit("view", testContent);
      await nextTick();

      expect(wrapper.vm.contentDialogVisible).toBe(true);
      expect(wrapper.vm.selectedContent).toEqual(testContent);
    });

    it("应该处理编辑内容", async () => {
      const generationHistory = wrapper.findComponent(GenerationHistory);
      const testContent = {
        id: 1,
        title: "测试内容",
        contentType: "article",
        platform: "wechat",
        wordCount: 1000,
      };

      await generationHistory.vm.$emit("edit", testContent);
      await nextTick();

      const { ElMessage } = await import("element-plus");
      expect(ElMessage.info).toHaveBeenCalledWith("内容已加载到编辑器");
    });

    it("应该处理删除内容", async () => {
      const { ElMessageBox } = await import("element-plus");
      ElMessageBox.confirm.mockResolvedValue(true);

      const generationHistory = wrapper.findComponent(GenerationHistory);
      const testContent = { id: 1, title: "测试内容" };

      await generationHistory.vm.$emit("delete", testContent);
      await nextTick();

      expect(ElMessageBox.confirm).toHaveBeenCalled();
    });
  });

  describe("模板功能", () => {
    it("应该打开模板库", async () => {
      const generationForm = wrapper.findComponent(GenerationForm);
      await generationForm.vm.$emit("open-template-library");
      await nextTick();

      expect(wrapper.vm.templateLibraryVisible).toBe(true);
    });

    it("应该打开模板编辑器", async () => {
      const generationForm = wrapper.findComponent(GenerationForm);
      await generationForm.vm.$emit("open-template-editor");
      await nextTick();

      expect(wrapper.vm.templateEditorVisible).toBe(true);
    });

    it("应该处理保存为模板", async () => {
      const { ElMessageBox } = await import("element-plus");
      ElMessageBox.prompt.mockResolvedValueOnce({ value: "测试模板" });
      ElMessageBox.prompt.mockResolvedValueOnce({ value: "模板描述" });

      const { default: api } = await import("@/api");
      api.templates.create.mockResolvedValue({ success: true });

      // 设置表单数据
      wrapper.vm.generateForm.keywords = "测试关键词";
      wrapper.vm.generateForm.requirements = "测试要求";

      const generationForm = wrapper.findComponent(GenerationForm);
      await generationForm.vm.$emit("save-template");
      await nextTick();

      // 等待异步操作完成
      await new Promise((resolve) => setTimeout(resolve, 100));

      expect(ElMessageBox.prompt).toHaveBeenCalled();
    });
  });

  describe("版本控制", () => {
    it("应该切换版本历史侧边栏", async () => {
      const generationResult = wrapper.findComponent(GenerationResult);

      // 设置生成内容以显示结果组件
      wrapper.vm.generatedContent = {
        title: "测试",
        content: "内容",
        wordCount: 500,
      };
      await nextTick();

      await generationResult.vm.$emit("toggle-version");
      await nextTick();

      expect(wrapper.vm.versionSidebarVisible).toBe(true);
    });
  });

  describe("组件交互", () => {
    it("应该在数据源选择后更新表单", async () => {
      const dataSourceSelector = wrapper.findComponent(DataSourceSelector);

      await dataSourceSelector.vm.$emit("update:modelValue", [1, 2]);
      await nextTick();

      expect(wrapper.vm.generateForm.sourceDataIds).toEqual([1, 2]);
    });

    it("应该在表单更新后触发生成", async () => {
      const { default: api } = await import("@/api");
      api.aiGeneration.generateContent.mockResolvedValue({
        data: {
          title: "测试",
          content: "内容",
          word_count: 500,
          quality_score: 85,
          seo_score: 78,
        },
      });

      const generationForm = wrapper.findComponent(GenerationForm);

      // 更新表单数据
      wrapper.vm.generateForm.keywords = "测试";
      wrapper.vm.generateForm.requirements = "要求";
      wrapper.vm.generateForm.sourceDataIds = [1];
      await nextTick();

      // 触发生成
      await generationForm.vm.$emit("generate");
      await nextTick();

      // 等待异步操作
      await new Promise((resolve) => setTimeout(resolve, 100));

      expect(api.aiGeneration.generateContent).toHaveBeenCalled();
    });
  });
});
