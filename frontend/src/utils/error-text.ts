/**
 * 错误文本序列化 — A-S2 前端兜底
 *
 * 后端错误详情可能是 string / { detail, msg, ... } / [{...},{...}] / Error。
 * 直接 String(err) 或模板插值对象会渲染成 `[object Object],[object Object]`。
 * 本模块把任意形状收敛成「可读、可操作」的中文文字，且保证：
 *  - 永不出现 `[object Object]` / `[object Promise]`
 *  - 嵌套对象/数组被逐字段提取成 `key: value` 片段
 *  - 空结果回落到 fallback（而非空串）
 */

/** 判断是否为「可读」的原始标量（字符串/数字/布尔） */
function isScalar(v: unknown): v is string | number | boolean {
  return (
    typeof v === "string" || typeof v === "number" || typeof v === "boolean"
  );
}

/** 提取单个错误对象里的可读字段（跳过 null/空串/嵌套对象的无意义字段） */
function extractFromErrorObject(obj: Record<string, unknown>): string {
  // 常见后端字段优先
  const preferred = [
    "detail",
    "message",
    "msg",
    "error",
    "reason",
    "description",
    "field",
    "loc",
  ];
  const parts: string[] = [];

  for (const key of preferred) {
    const v = obj[key];
    if (v === undefined || v === null || v === "") continue;
    if (isScalar(v)) {
      parts.push(String(v));
    } else if (Array.isArray(v)) {
      // loc: ["body", "brand_name"] → body.brand_name
      parts.push(
        v
          .map((x) => (isScalar(x) ? String(x) : ""))
          .filter(Boolean)
          .join("."),
      );
    } else if (typeof v === "object") {
      parts.push(extractFromErrorObject(v as Record<string, unknown>));
    }
  }

  // 兜底：遍历剩余字段（避免后端用非标准字段名时丢失信息）
  if (parts.length === 0) {
    for (const [key, v] of Object.entries(obj)) {
      if (v === undefined || v === null || v === "") continue;
      if (isScalar(v)) parts.push(`${key}: ${String(v)}`);
      else if (Array.isArray(v)) parts.push(`${key}: ${v.length} 项`);
    }
  }

  return parts.filter(Boolean).join("；");
}

/**
 * 把任意错误形状序列化成可读中文文字。
 * @param err 任意抛出的错误
 * @param fallback 全部字段为空时的兜底文案
 */
export function serializeErrorText(
  err: unknown,
  fallback = "未知错误",
): string {
  if (err === undefined || err === null) return fallback;

  // 原始标量
  if (isScalar(err)) {
    const s = String(err).trim();
    return s || fallback;
  }

  if (typeof err === "object") {
    // axios 形状的错误：真实后端详情在 err.response.data（detail / message），
    // 而 err.message 是 axios 的英文「Request failed with status code 422」。
    // 必须优先读 response.data，否则丢失后端具体原因、退回无意义英文串。
    // 注：不依赖 instanceof Error —— 部分拦截器/包装会丢原型链，这里按形状兜。
    const anyErr = err as {
      response?: { data?: { detail?: unknown; message?: unknown } };
    };
    const backendData = anyErr.response?.data;
    if (backendData && typeof backendData === "object") {
      const detail = backendData.detail ?? backendData.message;
      if (detail !== undefined && detail !== null) {
        const s = serializeErrorText(detail, "");
        if (s) return s;
      }
    }
  }

  // Error 实例：优先取 response.data.detail / message（axios 形状）
  if (err instanceof Error) {
    const anyErr = err as unknown as {
      response?: { data?: { detail?: unknown; message?: unknown } };
    };
    const detail =
      anyErr.response?.data?.detail ?? anyErr.response?.data?.message;
    if (detail !== undefined && detail !== null) {
      const s = serializeErrorText(detail, "");
      if (s) return s;
    }
    return err.message?.trim() || fallback;
  }

  // 数组：逐项序列化后拼接（修复 `[object Object],[object Object]`）
  if (Array.isArray(err)) {
    const parts = err
      .map((item) => serializeErrorText(item, ""))
      .filter(Boolean);
    return parts.length ? parts.join("；") : fallback;
  }

  // 普通对象：提取可读字段
  if (typeof err === "object") {
    const s = extractFromErrorObject(err as Record<string, unknown>);
    return s || fallback;
  }

  return fallback;
}

/**
 * 防御性检查：序列化结果不得再包含 `[object` 字样（变异测试用）。
 */
export function assertNoObjectPlaceholder(text: string): boolean {
  return !/\[object\s+\w+\]/.test(text);
}

/**
 * axios 形状的兜底渲染（JS 文件 / 组件 catch 块用）。
 * 优先 `error.response?.data?.detail` / `.message` / `.error_message`，
 * 序列化后仍不出现 `[object Object]`；完全取不到时回落 fallback。
 */
export function renderAxiosError(
  error: unknown,
  fallback = "未知错误",
): string {
  const anyErr = error as
    | {
        response?: {
          data?: {
            detail?: unknown;
            message?: unknown;
            error_message?: unknown;
            error?: unknown;
          };
        };
        message?: unknown;
      }
    | null
    | undefined;

  const candidates = [
    anyErr?.response?.data?.detail,
    anyErr?.response?.data?.message,
    anyErr?.response?.data?.error_message,
    anyErr?.response?.data?.error,
    anyErr?.message,
  ];

  for (const candidate of candidates) {
    if (candidate === undefined || candidate === null) continue;
    const text = serializeErrorText(candidate, "");
    if (text) return text;
  }
  return fallback;
}
