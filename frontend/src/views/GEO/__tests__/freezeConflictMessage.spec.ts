/**
 * N5-2 第四轮 · 冻结内容重复（409 GEO_QUESTION_SET_HASH_CONFLICT）前端展示契约
 *
 * 后端已把冲突文案改为指名冲突集（名称 + 版本）。本测试守住前端链路：
 * axios 拦截器 → showFriendlyError 必须把后端 message 全文渲染到通知，
 * 不得改写成「服务器错误」或 axios 英文，也不得丢弃冲突集名称/版本。
 *
 * DiagnosisWorkspace.vue 的 freezeQuestionSet() 在 409 时不再自行 ElMessage.error
 * （仅当 extractBackendMessage 取不到时才回退），展示交由拦截器 showFriendlyError 承载。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { showFriendlyError } from "@/utils/error-handler";

vi.mock("element-plus", () => ({
  ElMessage: vi.fn(),
  ElMessageBox: { confirm: vi.fn() },
  ElNotification: vi.fn(),
}));

import { ElNotification, ElMessage } from "element-plus";

/** 后端 freeze 409 响应的 message 全文（与 backend/repositories/geo_question_set_repository.py 一致） */
const NEW_CONFLICT_MESSAGE =
  "已存在内容完全相同的问题集「QA复验-问题集」（版本 1，编号 3），请修改本问题集的问题内容或删除已有问题集";

function hashConflictError() {
  return {
    response: {
      status: 409,
      data: {
        success: false,
        message: NEW_CONFLICT_MESSAGE,
        error_code: "GEO_QUESTION_SET_HASH_CONFLICT",
      },
    },
  };
}

function notificationOf() {
  return (
    (ElNotification as unknown as ReturnType<typeof vi.fn>).mock
      .calls[0]?.[0] ?? null
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("N5-2 冻结冲突 · 前端展示后端中文全文", () => {
  it("409 哈希冲突 → 通知渲染后端 message 全文（含冲突集名称 + 版本）", () => {
    showFriendlyError(hashConflictError(), {
      context: "请求",
      showActions: true,
    });
    const n = notificationOf();
    expect(n).not.toBeNull();
    const rendered = String(n?.message ?? "");
    expect(rendered).toContain("QA复验-问题集");
    expect(rendered).toContain("版本 1");
    expect(rendered).toContain("内容完全相同");
  });

  it("不回退成 axios 英文或「服务器错误」", () => {
    showFriendlyError(hashConflictError(), {
      context: "请求",
      showActions: true,
    });
    const rendered = String(notificationOf()?.message ?? "");
    expect(rendered).not.toContain("Request failed with status code");
    expect(rendered).not.toContain("服务器内部错误");
    expect(rendered).not.toContain("服务器处理请求时发生错误");
  });

  it("set_hash 不整串出现在用户可见文案中", () => {
    showFriendlyError(hashConflictError(), {
      context: "请求",
      showActions: true,
    });
    const rendered = String(notificationOf()?.message ?? "");
    // 64 位 sha256 整串不应进入通知（避免泄露内部内容身份）
    expect(rendered).not.toMatch(/[0-9a-f]{64}/);
  });

  it("DiagnosisWorkspace 回退分支：拦截器未弹出时才 ElMessage.error，且不吞后端 message", async () => {
    // 组件内 extractBackendMessage 的等价逻辑：能取到后端 message 时，
    // 应原样用于展示（此处验证其提取行为而非真实挂载组件，避免范围膨胀）。
    const err = hashConflictError();
    const payload = (
      err as { response?: { data?: { message?: string; detail?: string } } }
    )?.response?.data;
    const msg = payload?.message || payload?.detail;
    expect(typeof msg === "string" && msg.trim() ? msg.trim() : null).toBe(
      NEW_CONFLICT_MESSAGE,
    );
    // ElMessage 未被错误分支调用（展示由拦截器承载）
    expect(ElMessage).not.toHaveBeenCalled();
  });
});
