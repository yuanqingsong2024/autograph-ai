import { describe, it, expect, vi, beforeEach } from "vitest";
import { mount } from "@vue/test-utils";
import Publishing from "@/views/Publishing/index.vue";
import { nextTick } from "vue";

// Mock API
vi.mock("@/api", () => ({
  default: {
    publishing: {
      publish: vi.fn(),
      getList: vi.fn(() => Promise.resolve({ data: { items: [], total: 0 } })),
      deleteRecord: vi.fn(),
      saveDraft: vi.fn(),
      getStats: vi.fn(() =>
        Promise.resolve({
          data: {
            todayPublished: 0,
            monthlyPublished: 0,
            successRate: 0,
            totalPublished: 0,
          },
        }),
      ),
      getPlatforms: vi.fn(() => Promise.resolve({ data: [] })),
    },
    aiGeneration: {
      getList: vi.fn(() => Promise.resolve({ data: { items: [], total: 0 } })),
      getContent: vi.fn(),
    },
  },
}));

// Mock Element Plus
vi.mock("element-plus", async () => {
  const actual = await vi.importActual("element-plus");
  return {
    ...actual,
    ElMessage: {
      success: vi.fn(),
      warning: vi.fn(),
      error: vi.fn(),
      info: vi.fn(),
    },
    ElMessageBox: {
      confirm: vi.fn(),
    },
  };
});

// Mock error handler
vi.mock("@/utils/error-handler", () => ({
  handleApiError: vi.fn(),
  showSuccess: vi.fn(),
  showWarning: vi.fn(),
}));

// Mock batch operations
vi.mock("@/composables/useBatchOperations", () => ({
  useBatchOperations: () => ({
    selectedCount: { value: 0 },
    hasSelection: { value: false },
    selectItem: vi.fn(),
    selectAll: vi.fn(),
    clearSelection: vi.fn(),
    batchDelete: vi.fn(),
    executing: { value: false },
  }),
}));

describe("Publishing Integration Tests", () => {
  let wrapper;

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("应该正确渲染Publishing组件", async () => {
    wrapper = mount(Publishing, {
      global: {
        stubs: {
          "el-button": true,
          "el-icon": true,
          "el-card": true,
          "el-form": true,
          "el-form-item": true,
          "el-row": true,
          "el-col": true,
          "el-statistic": true,
          "el-dialog": true,
          "el-tabs": true,
          "el-tab-pane": true,
          QuickActionPanel: true,
          BatchActionBar: true,
          BatchConfirmDialog: true,
          VersionHistory: true,
          PlatformSelector: true,
          ContentEditor: true,
          PublishPreview: true,
          PublishHistory: true,
        },
      },
    });

    await nextTick();

    expect(wrapper.find(".publishing").exists()).toBe(true);
    expect(wrapper.find(".page-header").exists()).toBe(true);
  });

  it("应该显示统计数据", async () => {
    wrapper = mount(Publishing, {
      global: {
        stubs: {
          "el-button": true,
          "el-icon": true,
          "el-card": true,
          "el-form": true,
          "el-row": true,
          "el-col": true,
          "el-statistic": true,
          QuickActionPanel: true,
          PlatformSelector: true,
          ContentEditor: true,
          PublishHistory: true,
        },
      },
    });

    await nextTick();

    expect(wrapper.find(".header-stats").exists()).toBe(true);
    expect(wrapper.find(".stats-row").exists()).toBe(true);
  });
});
