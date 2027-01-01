/**
 * FE-2 第 2 批（R2）回归用例：内容工作台 A-S5 / A-G6 / A-G7
 *
 * 覆盖三个走查编号，每条用例都标注「变异防线」——
 * 把对应修复点改坏，用例必须转红；还原后转绿。变异后仍绿 = 用例无鉴别力 = 不通过。
 *
 * - A-S5 上传回读：上传成功后必须回显文件名 + 把 data.content 写进正文框。
 *   变异：handleUploadSuccess 不写 contentForm.content / 不写 uploadedFileName ⇒ 对应用例红。
 * - A-G6 结果含输入：handleProcess 产出的平台适配结果必须包含用户输入正文，且不是静态占位文案。
 *   变异：改回硬编码占位文案 ⇒ 对应用例红。
 * - A-G7 提示一次一条：连续两次提示，前一条必须被 close（不堆叠）。
 *   变异：showSingleMessage 不 close 旧实例 ⇒ 对应用例红。
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises } from "@vue/test-utils";

// 只替换 ElMessage，其余 element-plus 导出保持真实（模板自动引入的 ElIcon 等仍可用）。
const { messageInstances, ElMessageMock } = vi.hoisted(() => ({
  messageInstances: [] as Array<{
    type: string;
    message: string;
    close: ReturnType<typeof vi.fn>;
  }>,
  ElMessageMock: vi.fn(),
}));

vi.mock("element-plus", async (importOriginal) => {
  const actual = await importOriginal<Record<string, unknown>>();
  return {
    ...actual,
    ElMessage: ElMessageMock,
    // 服务式确认框不在本用例路径上，给空实现避免真实弹层
    ElMessageBox: { confirm: vi.fn() },
  };
});

// 工作台 SEO/GEO 导入走真实 api 模块 ⇒ mock 掉网络缝
vi.mock("@/api/modules/workspace", () => ({
  getLatestSeoAnalysis: vi.fn(async () => ({ data: null })),
  getLatestGeoAnalysis: vi.fn(async () => ({ data: null })),
  // A-G6：一键处理已改为调用真实接口（POST /workspace/process），
  // 适配结果由后端返回 ⇒ 这里 mock 后端响应，断言「结果来自接口而非本地占位文案」。
  processContent: vi.fn(
    async (payload: { content: string; platforms: string[] }) => {
      const adapted: Record<string, string> = {};
      for (const p of payload.platforms)
        adapted[p] = `【${p} 适配】\n${payload.content}`;
      return {
        data: {
          audit: {
            score: 85,
            issues: [{ id: 1, priority: "low", message: "内容质量良好" }],
          },
          adapted,
        },
      };
    },
  ),
}));

import { shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import Workspace from "@/views/Workspace/index.vue";

beforeEach(() => {
  messageInstances.length = 0;
  ElMessageMock.mockClear();
  const emit = (type: string) => (message: string) => {
    const inst = { type, message, close: vi.fn() };
    messageInstances.push(inst);
    return inst;
  };
  // ElMessage 既是可调用函数 ElMessage({...})，也带 .success/.error/.warning/.info
  (ElMessageMock as any).success = emit("success");
  (ElMessageMock as any).error = emit("error");
  (ElMessageMock as any).warning = emit("warning");
  (ElMessageMock as any).info = emit("info");
  ElMessageMock.mockImplementation((opts: { type: string; message: string }) =>
    emit(opts.type)(opts.message),
  );
  setActivePinia(createPinia());
});

/** 挂载工作台并切到「文件上传」来源（第 2 个来源标签） */
async function openFileTab() {
  const wrapper = shallowMount(Workspace);
  await flushPromises();
  await wrapper.findAll(".source-tab")[1].trigger("click");
  await flushPromises();
  return wrapper;
}

describe("FE-2 R2 · 内容工作台 A-S5 / A-G6 / A-G7", () => {
  it("A-S5：上传成功后回显文件名并把 data.content 写进正文框（变异防线）", async () => {
    const wrapper = await openFileTab();
    const vm = wrapper.vm as any;

    // 契约（BE-7）：POST /api/v1/workspace/upload → { success, message, data:{ content, filename } }
    vm.handleUploadSuccess({
      data: { content: "QA走查-A-S5-正文样本", filename: "qa-fe2.txt" },
    });
    await flushPromises();

    expect(vm.contentForm.content).toBe("QA走查-A-S5-正文样本");
    expect(vm.uploadedFileName).toBe("qa-fe2.txt");

    // 变异防线：把 handleUploadSuccess 里写 contentForm.content 的那行删掉，
    // contentForm.content 将保持 '' ⇒ 上面第一条断言转红。
    // 还原后转绿。
  });

  it("A-G6：处理结果必须包含输入正文，且不是静态占位文案（变异防线）", async () => {
    const wrapper = shallowMount(Workspace);
    await flushPromises();
    const vm = wrapper.vm as any;

    vm.selectedPlatforms = ["weibo", "zhihu"];
    vm.contentForm.content = "这是A-G6的输入正文标记XYZ";

    await vm.handleProcess();
    await flushPromises();

    expect(vm.result).not.toBeNull();
    // 结果必须逐平台包含输入正文（不得只回静态占位文案）
    expect(vm.result.adapted.weibo).toContain("这是A-G6的输入正文标记XYZ");
    expect(vm.result.adapted.zhihu).toContain("这是A-G6的输入正文标记XYZ");
    // 分数语义已统一为「内容质量分」，不再回「风险分」制造语义矛盾
    expect(vm.result.audit.score).toBeTypeOf("number");

    // 变异防线：把 handleProcess 里 adapted[p] 改回硬编码占位文案
    // `'# 微博适配内容\\n这是一条微博...'` ⇒ toContain(输入正文) 转红。还原后转绿。
  });

  it("A-G7：连续提示只显示一条，弹新提示前必须 close 旧实例（变异防线）", async () => {
    const wrapper = shallowMount(Workspace);
    await flushPromises();
    const vm = wrapper.vm as any;

    // 弹两条 —— 第二条弹出时应 close 掉第一条，保证不堆叠
    vm.showSingleMessage("warning", "暂无 SEO 分析数据");
    vm.showSingleMessage("success", "文件上传成功，正文已载入");
    await flushPromises();

    expect(messageInstances.length).toBe(2);
    expect(messageInstances[0].close).toHaveBeenCalledTimes(1);

    // 变异防线：把 showSingleMessage 里 sourceMessageHandler.close() 那段删掉，
    // messageInstances[0].close 将 0 次调用 ⇒ 本用例转红（提示堆叠两条）。还原后转绿。

    wrapper.unmount();
  });
});
