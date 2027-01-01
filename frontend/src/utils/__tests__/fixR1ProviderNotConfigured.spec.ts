/**
 * FIX-R1 · N-C C-S5 未配置态被包装成「服务器错误」
 *
 * 缺陷现象（QA 复验报告 §二 P0 表 C-S5 行）：
 *   后端 Jina 未配置 ⇒ 返回 503 + error_code=CITATION_PROVIDER_UNAVAILABLE
 *   + message「未配置 Jina 检索服务，无法进行引用检测。请在部署配置中提供
 *   Jina Reader API Key（JINA_READER_API_KEY）后重试」。
 *   前端 error-handler 按 HTTP 503 ⇒ SERVER_ERROR ⇒ 弹出
 *   「服务器错误…建议操作：1. 稍后重试 2. 如果问题持续，请联系技术支持」
 *   ⇒ **误导**：未配置 ≠ 服务器错误，且未配置时重试永远不会成功。
 *   QA 取证：qa-r1-evidence/act-citation-check.json 的 toasts[0]
 *
 * 修复契约（编排方口径）：
 *   - 未配置 / 鉴权失败 = **配置问题** ⇒ 文案指向「去哪配」；
 *   - 超时 / 5xx 上游故障 = 暂时故障 ⇒ 才适用「稍后重试」。
 *   ⛔ 未配置态的文案里不得出现「稍后重试」。
 *
 * 鉴别力（变异 → 打红 → 还原转绿）：
 *   M1 从 SERVER_ERROR_CODE_MAP 删掉 CITATION_PROVIDER_UNAVAILABLE ⇒ 打红；
 *   M2 把 PROVIDER_NOT_CONFIGURED 的 actions 改回含「稍后重试」⇒ 打红；
 *   M3 删掉 extractDetailMessage 调用 ⇒ 打红（JSON 整坨泄漏）。
 */
import { describe, it, expect, vi, beforeEach } from "vitest";

vi.mock("element-plus", () => ({
  ElMessage: vi.fn(),
  ElMessageBox: { confirm: vi.fn() },
  ElNotification: vi.fn(),
}));

import { ElNotification } from "element-plus";
import { showFriendlyError } from "@/utils/error-handler";
import {
  describeProviderConfigIssue,
  extractProviderErrorCode,
  PROVIDER_UNCONFIGURED_CODES,
  PROVIDER_AUTH_FAILED_CODES,
} from "@/views/GEO/citationProviderErrors";
import { extractDetailMessage, serializeErrorDetail } from "@/utils/api-error";

/** 后端未配置时的真实响应形状（QA 取证 act-citation-check.json） */
const unconfiguredResponse = {
  response: {
    status: 503,
    data: {
      status: "error",
      error_code: "CITATION_PROVIDER_UNAVAILABLE",
      message:
        "未配置 Jina 检索服务，无法进行引用检测。请在部署配置中提供 Jina Reader API Key（JINA_READER_API_KEY）后重试",
      timestamp: "2026-12-13T18:04:17.572076",
      detail: {
        error_code: "CITATION_PROVIDER_UNAVAILABLE",
        message:
          "未配置 Jina 检索服务，无法进行引用检测。请在部署配置中提供 Jina Reader API Key（JINA_READER_API_KEY）后重试",
      },
    },
  },
};

function extractNotification() {
  const call = (ElNotification as unknown as ReturnType<typeof vi.fn>).mock
    .calls[0]?.[0];
  return call ?? null;
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("N-C · 全局错误提示：未配置 ≠ 服务器错误", () => {
  it("CITATION_PROVIDER_UNAVAILABLE 映射为「检索服务未配置」而非「服务器错误」", () => {
    showFriendlyError(unconfiguredResponse);
    const n = extractNotification();
    // ⛔ 变异鉴别：从 SERVER_ERROR_CODE_MAP 删掉该 error_code ⇒ 本条打红
    expect(n?.title).toBe("检索服务未配置");
    expect(n?.title).not.toBe("服务器错误");
  });

  it("未配置态不得出现「稍后重试」（对未配置无效的建议）", () => {
    showFriendlyError(unconfiguredResponse);
    const n = extractNotification();
    // ⛔ 变异鉴别：actions 里加回「稍后重试」⇒ 本条打红
    expect(n?.message).not.toContain("稍后重试");
    expect(n?.message).not.toContain("服务器错误");
  });

  it("未配置态文案指向「去哪配」（设置 → API 服务 / JINA_READER_API_KEY）", () => {
    showFriendlyError(unconfiguredResponse);
    const n = extractNotification();
    expect(n?.message).toContain("API 服务");
    expect(n?.message).toContain("JINA_READER_API_KEY");
  });

  it("不得把后端 JSON 整坨甩给用户（读取 detail.message 中文原因）", () => {
    showFriendlyError(unconfiguredResponse);
    const n = extractNotification();
    // ⛔ 变异鉴别：删掉 extractDetailMessage ⇒ 本条打红
    expect(n?.message).not.toContain('{"error_code"');
    expect(n?.message).not.toContain('CITATION_PROVIDER_UNAVAILABLE","message');
    expect(n?.message).toContain("未配置 Jina 检索服务");
  });

  it("观察通道的未配置码同样按配置问题处理", () => {
    showFriendlyError({
      response: {
        status: 503,
        data: {
          error_code: "OBSERVATION_PROVIDER_UNAVAILABLE",
          message: "未配置 Jina 检索服务",
          detail: {
            error_code: "OBSERVATION_PROVIDER_UNAVAILABLE",
            message: "未配置 Jina 检索服务",
          },
        },
      },
    });
    expect(extractNotification()?.title).toBe("检索服务未配置");
  });

  it("上游真故障（502 + CITATION_PROVIDER_ERROR）仍是服务器错误（保留「稍后重试」）", () => {
    showFriendlyError({
      response: {
        status: 502,
        data: {
          error_code: "CITATION_PROVIDER_ERROR",
          message: "检索服务暂时不可用，请稍后重试",
          detail: {
            error_code: "CITATION_PROVIDER_ERROR",
            message: "检索服务暂时不可用，请稍后重试",
          },
        },
      },
    });
    const n = extractNotification();
    // ⛔ 变异鉴别：把「所有 CITATION_* 错误码」都映射成未配置 ⇒ 本条打红
    expect(n?.title).toBe("服务器错误");
    expect(n?.message).toContain("稍后重试");
  });

  it("裸 503（无 error_code）行为不变，仍是服务器错误", () => {
    showFriendlyError({ response: { status: 503, data: { detail: "boom" } } });
    expect(extractNotification()?.title).toBe("服务器错误");
  });
});

describe("N-C · 页面局部文案（CitationTracker）", () => {
  it("未配置 ⇒ 可操作文案（指向设置页 + Key 名）", () => {
    // ⛔ 变异鉴别：从 PROVIDER_UNCONFIGURED_CODES 删掉该码 ⇒ 本条打红
    const text = describeProviderConfigIssue(unconfiguredResponse);
    expect(text).toBeTruthy();
    expect(text).toContain("设置 → API 服务");
    expect(text).toContain("JINA_READER_API_KEY");
    expect(text).not.toContain("稍后重试");
  });

  it("鉴权失败 ⇒ 可操作文案（检查 Key 是否有效）", () => {
    const text = describeProviderConfigIssue({
      response: {
        status: 502,
        data: {
          error_code: "CITATION_PROVIDER_AUTH_FAILED",
          detail: {
            error_code: "CITATION_PROVIDER_AUTH_FAILED",
            message: "Jina 鉴权失败",
          },
        },
      },
    });
    expect(text).toContain("鉴权失败");
    expect(text).toContain("JINA_READER_API_KEY");
    expect(text).not.toContain("稍后重试");
  });

  it("上游故障 / 其它错误 ⇒ 返回 null（走原有路径）", () => {
    expect(
      describeProviderConfigIssue({
        response: {
          status: 502,
          data: { error_code: "CITATION_PROVIDER_ERROR" },
        },
      }),
    ).toBeNull();
    expect(describeProviderConfigIssue(new Error("network"))).toBeNull();
  });

  it("extractProviderErrorCode 顶层与 detail 内都能取到", () => {
    expect(extractProviderErrorCode(unconfiguredResponse)).toBe(
      "CITATION_PROVIDER_UNAVAILABLE",
    );
    expect(
      extractProviderErrorCode({
        response: {
          data: { detail: { error_code: "CITATION_PROVIDER_AUTH_FAILED" } },
        },
      }),
    ).toBe("CITATION_PROVIDER_AUTH_FAILED");
    expect(extractProviderErrorCode({})).toBe("");
  });

  it("受控错误码清单包含引用与观察两套路由", () => {
    expect(PROVIDER_UNCONFIGURED_CODES).toContain(
      "CITATION_PROVIDER_UNAVAILABLE",
    );
    expect(PROVIDER_UNCONFIGURED_CODES).toContain(
      "OBSERVATION_PROVIDER_UNAVAILABLE",
    );
    expect(PROVIDER_AUTH_FAILED_CODES).toContain(
      "CITATION_PROVIDER_AUTH_FAILED",
    );
    expect(PROVIDER_AUTH_FAILED_CODES).toContain(
      "OBSERVATION_PROVIDER_AUTH_FAILED",
    );
  });
});

describe("N-C · extractDetailMessage 行为", () => {
  it("字典形态 detail 取 message 字段", () => {
    expect(extractDetailMessage({ error_code: "X", message: "可读中文" })).toBe(
      "可读中文",
    );
  });

  it("字符串形态返回 null（既有行为不变，仍走 serializeErrorDetail）", () => {
    expect(extractDetailMessage("纯字符串")).toBeNull();
    expect(serializeErrorDetail("纯字符串")).toBe("纯字符串");
  });

  it("数组形态（FastAPI 422）返回 null（既有行为不变）", () => {
    const detail = [{ loc: ["body", "message"], msg: "field required" }];
    expect(extractDetailMessage(detail)).toBeNull();
    expect(serializeErrorDetail(detail)).toContain("field required");
  });

  it("对象形态但无 message 字段 ⇒ null（回落到序列化，不丢信息）", () => {
    expect(
      extractDetailMessage({ task: "audit", reason: "审计任务已失败" }),
    ).toBeNull();
    expect(
      serializeErrorDetail({ task: "audit", reason: "审计任务已失败" }),
    ).toContain("审计任务已失败");
  });
});
