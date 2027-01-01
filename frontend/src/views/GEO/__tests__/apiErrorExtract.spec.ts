/**
 * api-error 工具单测（验收 C 核心行为）
 *
 * 送审被后端以 GEO_CORE_EEAT_BLOCKED(409) 拒绝时，extractApiErrorMessage
 * 必须取出后端返回的 message 与 error_code，前端据此以 ElMessage.error 展示，
 * 不吞错误。
 */
import { describe, expect, it } from "vitest";
import { extractApiErrorMessage } from "@/utils/api-error";

describe("extractApiErrorMessage（送审 BLOCK 拒绝展示）", () => {
  it("409 GEO_CORE_EEAT_BLOCKED 响应 → 展示后端消息 + 错误码", () => {
    const err = {
      response: {
        status: 409,
        data: {
          success: false,
          message: "CORE-EEAT 存在 2 个及以上否决项，禁止提交审核",
          error_code: "GEO_CORE_EEAT_BLOCKED",
        },
      },
    };
    const shown = extractApiErrorMessage(err, "提交审核失败");
    expect(shown).toContain("CORE-EEAT 存在 2 个及以上否决项，禁止提交审核");
    expect(shown).toContain("GEO_CORE_EEAT_BLOCKED");
  });

  it("有 message 无 error_code → 只展示 message", () => {
    const err = {
      response: {
        status: 409,
        data: { message: "质量门未通过，不能提交审核" },
      },
    };
    expect(extractApiErrorMessage(err, "提交审核失败")).toBe(
      "质量门未通过，不能提交审核",
    );
  });

  it("无 response 形状 → 回退 Error.message / 兜底文案", () => {
    expect(
      extractApiErrorMessage(
        new Error("Request failed with status code 500"),
        "提交审核失败",
      ),
    ).toBe("Request failed with status code 500");
    expect(extractApiErrorMessage(null, "提交审核失败")).toBe("提交审核失败");
  });

  it("网络错误（无 response）→ 回退兜底", () => {
    expect(
      extractApiErrorMessage({ code: "ERR_NETWORK" }, "提交审核失败"),
    ).toBe("提交审核失败");
  });
});
