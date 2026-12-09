/**
 * A-S2 · error-text 工具回归：后端校验详情（对象/数组/dict）必须序列化成可读文字。
 *
 * 缺陷根因：后端 FastAPI 422 的 detail 是 dict/array，前端用 String(e.message) 会渲染成
 * [object Object]。本工具递归提取 detail.msg / message / detail 字符串。
 *
 * 断言全部基于纯函数输入输出，无快照、无源码文本扫描。
 */
import { describe, expect, it } from "vitest";
import { serializeErrorText } from "./error-text";

/** 构造 axios 风格错误（error.response.data 承载后端响应体） */
const axiosLikeError = (data: unknown) => ({
  response: { status: 422, data },
  message: "Request failed with status code 422",
});

describe("serializeErrorText（A-S2 回归）", () => {
  it("字符串 detail 原样返回", () => {
    expect(serializeErrorText(axiosLikeError({ detail: "问题集未冻结" }))).toBe(
      "问题集未冻结",
    );
  });

  it("对象 detail 提取 msg，不出现 [object Object]", () => {
    const out = serializeErrorText(
      axiosLikeError({ detail: [{ msg: "Field required" }] }),
    );
    expect(out).toContain("Field required");
    expect(out).not.toContain("[object Object]");
  });

  it("多字段 detail 全部展开", () => {
    const out = serializeErrorText(
      axiosLikeError({
        detail: [
          { msg: "品牌名称不能为空" },
          { msg: "采样查询词至少一个" },
        ],
      }),
    );
    expect(out).toContain("品牌名称不能为空");
    expect(out).toContain("采样查询词至少一个");
    expect(out).not.toContain("[object Object]");
  });

  it("后端 dict 业务错误（message 字段）可读", () => {
    const out = serializeErrorText(
      axiosLikeError({ message: "该问题集已冻结，无法采样" }),
    );
    expect(out).toBe("该问题集已冻结，无法采样");
    expect(out).not.toContain("[object Object]");
  });

  it("Error 实例回退 message", () => {
    expect(serializeErrorText(new Error("网络中断"))).toBe("网络中断");
  });

  it("完全无法解析时使用兜底文案且不出现 [object Object]", () => {
    const out = serializeErrorText({ weird: {} }, "采样失败，请稍后重试");
    expect(out).not.toContain("[object Object]");
    expect(out.length).toBeGreaterThan(0);
  });

  it("顶层兜底文案兜住空 detail", () => {
    const out = serializeErrorText(axiosLikeError({ detail: "" }), "采样失败");
    expect(out).not.toContain("[object Object]");
  });
});
