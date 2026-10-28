/**
 * error-handler P1a 错误契约测试
 *
 * 覆盖：
 * - 429 PLAN_QUOTA_EXCEEDED → QUOTA_EXCEEDED（额度型，升级引导）
 * - 403 PLAN_LIMIT_EXCEEDED / PLAN_FREEZED / PLAN_NO_ORG → 细分类型
 * - 裸 403（无 error_code）仍为 PERMISSION_DENIED（不回退既有行为）
 * - error_code 优先级高于 HTTP status
 * - upgrade_url / contact_sales / limit / current / plan / reset_at 渲染
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { showFriendlyError } from "@/utils/error-handler";

// Mock element-plus 通知/消息（不渲染真实 UI）
vi.mock("element-plus", () => ({
  ElMessage: vi.fn(),
  ElMessageBox: { confirm: vi.fn() },
  ElNotification: vi.fn(),
}));

import { ElNotification, ElMessage } from "element-plus";

function extractNotification() {
  const call = (ElNotification as unknown as ReturnType<typeof vi.fn>).mock
    .calls[0]?.[0];
  return call ?? null;
}

function planQuotaError(overrides: Record<string, unknown> = {}) {
  return {
    response: {
      status: 429,
      data: {
        error_code: "PLAN_QUOTA_EXCEEDED",
        title: "本月额度已用完",
        detail: "您专业版本月 30 次 AI 生成额度已用完（已用 30/30）",
        status: 429,
        data: {
          quota_type: "ai_generation",
          limit: 30,
          current: 30,
          reset_at: "",
          plan: "专业版",
          plan_id: "pro",
          upgrade_url: "/pricing?upgrade=pro",
          contact_sales: null,
        },
        ...overrides,
      },
    },
  };
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("P1a 错误契约 · 429 额度超限", () => {
  it("PLAN_QUOTA_EXCEEDED 映射为 QUOTA_EXCEEDED，标题为额度语境", () => {
    showFriendlyError(planQuotaError());
    const n = extractNotification();
    expect(n?.title).toBe("本月额度已用完");
    expect(n?.type).toBe("warning");
  });

  it("升级套餐按钮 href 使用 data.upgrade_url", () => {
    showFriendlyError(planQuotaError());
    const n = extractNotification();
    expect(n?.dangerouslyUseHTMLString).toBe(true);
    expect(n?.message).toContain('data-testid="upgrade-link"');
    expect(n?.message).toContain('href="/pricing?upgrade=pro"');
    expect(n?.message).toContain("升级套餐");
  });

  it("额度语境填入已用 x/y 与套餐名", () => {
    showFriendlyError(planQuotaError());
    const n = extractNotification();
    expect(n?.message).toContain("已用 30/30");
    expect(n?.message).toContain("当前套餐：专业版");
  });

  it("reset_at 非空时提示重置时间", () => {
    showFriendlyError(
      planQuotaError({
        data: {
          ...planQuotaError().response.data.data,
          reset_at: "2026-11-01",
        },
      }),
    );
    const n = extractNotification();
    expect(n?.message).toContain("额度将于 11 月 1 日 重置");
  });

  it("未带 upgrade_url 时降级为 /pricing", () => {
    showFriendlyError(
      planQuotaError({
        data: {
          ...planQuotaError().response.data.data,
          upgrade_url: undefined,
        },
      }),
    );
    const n = extractNotification();
    expect(n?.message).toContain('href="/pricing"');
  });
});

describe("P1a 错误契约 · 403 细分", () => {
  function forbiddenError(
    errorCode: string,
    data: Record<string, unknown> = {},
  ) {
    return {
      response: {
        status: 403,
        data: { error_code: errorCode, detail: "test", data },
      },
    };
  }

  it("PLAN_LIMIT_EXCEEDED → 资源超限型（升级引导）", () => {
    showFriendlyError(
      forbiddenError("PLAN_LIMIT_EXCEEDED", {
        upgrade_url: "/pricing?upgrade=agency",
      }),
    );
    const n = extractNotification();
    expect(n?.title).toBe("资源总量超限");
    expect(n?.message).toContain('href="/pricing?upgrade=agency"');
  });

  it("PLAN_FREEZED → 冻结型（升级解锁）", () => {
    showFriendlyError(
      forbiddenError("PLAN_FREEZED", { upgrade_url: "/pricing?upgrade=pro" }),
    );
    const n = extractNotification();
    expect(n?.title).toBe("套餐已冻结");
    expect(n?.message).toContain("升级套餐");
  });

  it("PLAN_NO_ORG → 无组织型（联系管理员，无升级按钮）", () => {
    showFriendlyError(forbiddenError("PLAN_NO_ORG"));
    const n = extractNotification();
    expect(n?.title).toBe("尚未加入组织");
    expect(n?.message).not.toContain('data-testid="upgrade-link"');
    expect(n?.message).toContain("请联系管理员将您加入组织");
  });

  it("裸 403（无 error_code）仍为 PERMISSION_DENIED", () => {
    showFriendlyError({
      response: { status: 403, data: { detail: "forbidden" } },
    });
    const n = extractNotification();
    expect(n?.title).toBe("权限不足");
  });
});

describe("P1a 错误契约 · 优先级与既有行为", () => {
  it("error_code 优先于 HTTP status（429 账号但错误码为 500 语义 → 走 error_code）", () => {
    // 实测：错误码来自顶层 error_code，status 是 500 也可被细分覆盖
    showFriendlyError({
      response: {
        status: 500,
        data: {
          error_code: "PLAN_QUOTA_EXCEEDED",
          data: { upgrade_url: "/pricing?upgrade=pro" },
        },
      },
    });
    const n = extractNotification();
    expect(n?.title).toBe("本月额度已用完");
  });

  it("非 P1a 错误（无 error_code）行为不变：403 权限、404 资源、422 校验", () => {
    showFriendlyError({ response: { status: 404, data: {} } });
    expect(extractNotification()?.title).toBe("资源不存在");
    vi.clearAllMocks();
    showFriendlyError({ response: { status: 422, data: {} } });
    expect(extractNotification()?.title).toBe("数据验证失败");
  });

  it("detail 消息保留（兼容非 P1a 错误）", () => {
    showFriendlyError({
      response: { status: 400, data: { detail: "自定义校验消息" } },
    });
    const n = extractNotification();
    expect(n?.message).toContain("自定义校验消息");
  });

  it("showActions:false 时走 ElMessage 简单提示", () => {
    // 无 actions 路径由 showActions:false 触发（ElMessage 简单提示）；
    // 默认 showActions:true 且有 actions 配置的错误走 ElNotification（上方用例覆盖）
    showFriendlyError(
      { response: { status: 400, data: { detail: "test" } } },
      { showActions: false },
    );
    expect(ElMessage).toHaveBeenCalled();
    expect(ElNotification).not.toHaveBeenCalled();
  });
});

describe("P1a 错误契约 · 第 8 档 PLAN_IDENTITY_MISSING（401 重新登录）", () => {
  function identityMissingError() {
    return {
      response: {
        status: 401,
        data: {
          error_code: "PLAN_IDENTITY_MISSING",
          message: "当前请求缺少用户身份，无法进行额度校验；请重新登录后重试。",
          data: {
            quota_type: "",
            limit: 0,
            current: 0,
            reset_at: "",
            plan: "",
            plan_id: "",
            upgrade_url: "/pricing",
            contact_sales: null,
          },
        },
      },
    };
  }

  it("PLAN_IDENTITY_MISSING → 身份缺失型（重新登录引导）", () => {
    showFriendlyError(identityMissingError());
    const n = extractNotification();
    expect(n?.title).toBe("身份信息缺失");
    expect(n?.message).toContain("重新登录");
  });

  it("非升级引导：不生成 upgrade-link 按钮", () => {
    showFriendlyError(identityMissingError());
    const n = extractNotification();
    expect(n?.message).not.toContain('data-testid="upgrade-link"');
  });

  it("生成真实可点的重新登录按钮（href=/login）", () => {
    showFriendlyError(identityMissingError());
    const n = extractNotification();
    expect(n?.message).toContain('data-testid="relogin-link"');
    expect(n?.message).toContain('href="/login"');
    expect(n?.message).toContain("重新登录");
  });
});

describe("P1b 回归确认 · AC-22 两形态 data 读取 + plan_id 映射", () => {
  it("403 RFC7807 形态：顶层 data 读取正确（含 plan_id 中文映射）", () => {
    // RFC7807: { detail, details, data: {...} } —— 前端读顶层 data
    showFriendlyError({
      response: {
        status: 403,
        data: {
          error_code: "PLAN_LIMIT_EXCEEDED",
          detail: "您的免费版最多支持 5 个关键词，当前已有 5 个",
          data: {
            plan_id: "free",
            limit: 5,
            current: 5,
            upgrade_url: "/pricing?upgrade=pro",
          },
        },
      },
    });
    const n = extractNotification();
    // 无 detail.data 分支：套餐名经 plan_id 映射为中文「免费版」
    expect(n?.message).toContain("当前套餐：免费版");
    expect(n?.message).not.toContain("当前套餐：free");
    // 升级按钮
    expect(n?.message).toContain('data-testid="upgrade-link"');
  });

  it("429 扁平形态：同样从顶层 data 读取（无 detail 也无妨）", () => {
    // 扁平: { error_code, message, data: {...} }（无 detail 字段）
    showFriendlyError({
      response: {
        status: 429,
        data: {
          error_code: "PLAN_QUOTA_EXCEEDED",
          message: "您专业版本月 30 次 AI 生成额度已用完",
          data: {
            plan_id: "pro",
            limit: 30,
            current: 30,
            upgrade_url: "/pricing?upgrade=pro",
          },
        },
      },
    });
    const n = extractNotification();
    expect(n?.title).toBe("本月额度已用完");
    expect(n?.message).toContain("已用 30/30");
    expect(n?.message).toContain("当前套餐：专业版");
  });

  it("data.plan 缺省时 fallback 后端中文名（无 plan_id）", () => {
    showFriendlyError({
      response: {
        status: 429,
        data: {
          error_code: "PLAN_QUOTA_EXCEEDED",
          data: { plan: "代理版", limit: 5000, current: 5001 },
        },
      },
    });
    const n = extractNotification();
    expect(n?.message).toContain("当前套餐：代理版");
  });
});

describe("P2 · 任务 L 冻结态 UI 表达", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("PLAN_FREEZED 文案明确「可查看/编辑/删除，但无法新增」，与额度不足区分", () => {
    showFriendlyError({
      response: {
        status: 403,
        data: {
          error_code: "PLAN_FREEZED",
          detail: "您的套餐已冻结",
          data: { plan_id: "free", upgrade_url: "/pricing?upgrade=pro" },
        },
      },
    });
    const n = extractNotification();
    expect(n?.title).toBe("套餐已冻结");
    // 冻结语义：存量可操作、新增被拒（与 PLAN_LIMIT_EXCEEDED「已达上限」区分）
    expect(n?.message).toContain("存量数据仍可查看、编辑和删除");
    expect(n?.message).toContain("无法新增或发布");
    expect(n?.message).not.toContain("已达上限");
    // 冻结态仍有升级引导（解锁全部能力）
    expect(n?.message).toContain('data-testid="upgrade-link"');
  });

  it("PLAN_LIMIT_EXCEEDED 文案仍为资源语义（不因冻结改动而漂移）", () => {
    showFriendlyError({
      response: {
        status: 403,
        data: {
          error_code: "PLAN_LIMIT_EXCEEDED",
          detail: "您的免费版最多支持 5 个关键词",
          data: { plan_id: "free", upgrade_url: "/pricing?upgrade=pro" },
        },
      },
    });
    const n = extractNotification();
    expect(n?.title).toBe("资源总量超限");
    expect(n?.message).toContain("已达上限");
    expect(n?.message).not.toContain("存量数据仍可查看");
  });
});

describe("P2 · 任务 J 两形态响应兼容（运行时行为为主判据）", () => {
  // ⭐ 主判据 = 运行时行为断言（§86.2/§99.3 铁律）：
  // 喂 429 扁平响应（顶层只有 error_code + data，无 detail、无 details 容器）
  // → 通知的配额文案必须来自顶层 data 字段，不能是 undefined/空
  it("429 扁平响应：配额文案来自顶层 data（无 detail/details 也能读全）", () => {
    showFriendlyError({
      response: {
        status: 429,
        data: {
          error_code: "PLAN_QUOTA_EXCEEDED",
          // ⛔ 无 detail、无 details 容器 —— 严格扁平
          data: {
            quota_type: "generation",
            limit: 30,
            current: 30,
            plan_id: "pro",
            upgrade_url: "/pricing?upgrade=pro",
          },
        },
      },
    });
    const n = extractNotification();
    expect(n?.title).toBe("本月额度已用完");
    // 额度语境来自 data：已用 30/30（current/limit）
    expect(n?.message).toContain("已用 30/30");
    // 套餐名经 plan_id 映射（data.plan_id = "pro" → 专业版）
    expect(n?.message).toContain("当前套餐：专业版");
    // 升级引导来自 data.upgrade_url
    expect(n?.message).toContain('data-testid="upgrade-link"');
    expect(n?.message).toContain('href="/pricing?upgrade=pro"');
    // 绝不能出现 undefined / null 占位泄漏
    expect(n?.message).not.toContain("undefined");
    expect(n?.message).not.toContain("null");
  });

  it("403 RFC7807 响应：同样从顶层 data 读取（detail 只在顶层，不嵌套）", () => {
    showFriendlyError({
      response: {
        status: 403,
        data: {
          error_code: "PLAN_LIMIT_EXCEEDED",
          detail: "您的免费版最多支持 5 个关键词，当前已有 5 个",
          details: { plan: "free" }, // RFC7807 容器——但前端不依赖它
          data: {
            quota_type: "keyword",
            limit: 5,
            current: 5,
            plan_id: "free",
            upgrade_url: "/pricing?upgrade=pro",
          },
        },
      },
    });
    const n = extractNotification();
    expect(n?.title).toBe("资源总量超限");
    expect(n?.message).toContain("已用 5/5");
    expect(n?.message).toContain("当前套餐：免费版");
    expect(n?.message).toContain('data-testid="upgrade-link"');
    // 顶层 detail 只作消息来源，不作配额数据来源
    expect(n?.message).not.toContain("undefined");
  });

  // ⭐ 辅助判据（仅补充，不承担主判定）：源码不硬编码 details 读取路径。
  // 相对 process.cwd() 解析路径（CI 可移植），失败仅告警不由它定生死
  it("（辅助）源码中 quotaData 统一赋值自顶层 data", async () => {
    const src = await import("node:fs").then((fs) =>
      fs.readFileSync("src/utils/error-handler.ts", "utf-8"),
    );
    const codeWithoutComments = src
      .split("\n")
      .filter(
        (l: string) =>
          !l.trim().startsWith("//") &&
          !l.trim().startsWith("*") &&
          !l.trim().startsWith("/**") &&
          !l.trim().startsWith("*/"),
      )
      .join("\n");
    // 辅助：统一读顶层 data（主判据已由上面两个运行时用例承担）
    expect(codeWithoutComments).toMatch(/quotaData = data\?\.data/);
  });
});

describe("P2 · 401 回跳 resolveRedirectTarget（选项乙补测）", () => {
  it("站内绝对路径原样回跳", async () => {
    const { resolveRedirectTarget } = await import("@/utils/navigation");
    expect(resolveRedirectTarget("/dashboard")).toBe("/dashboard");
    expect(resolveRedirectTarget("/settings/api")).toBe("/settings/api");
  });

  it("双斜杠 / 非站内 / 非字符串 → 回落默认 '/'（防开放重定向）", async () => {
    const { resolveRedirectTarget } = await import("@/utils/navigation");
    expect(resolveRedirectTarget("//evil.com")).toBe("/");
    expect(resolveRedirectTarget("javascript:alert(1)")).toBe("/");
    expect(resolveRedirectTarget(undefined)).toBe("/");
    expect(resolveRedirectTarget(123 as unknown)).toBe("/");
  });
});

describe("P2 · 额度重置时间 reset_at 格式化（PM 甲方案，需吃 ISO 串）", () => {
  it("ISO 串 → 格式化为「M 月 D 日」（时区无关取本地月日）", () => {
    showFriendlyError({
      response: {
        status: 429,
        data: {
          error_code: "PLAN_QUOTA_EXCEEDED",
          data: {
            plan_id: "pro",
            limit: 30,
            current: 30,
            reset_at: "2026-11-01T00:00:00.000Z",
          },
        },
      },
    });
    const n = extractNotification();
    // 使用本地时区格式化，仅断言包含「额度将于」与「重置」骨架 + 数字
    expect(n?.message).toMatch(/额度将于 \d+ 月 \d+ 日 重置/);
  });

  it("空串（后端未配置）→ 不显示重置行", () => {
    showFriendlyError({
      response: {
        status: 429,
        data: {
          error_code: "PLAN_QUOTA_EXCEEDED",
          data: { plan_id: "pro", limit: 30, current: 30, reset_at: "" },
        },
      },
    });
    const n = extractNotification();
    expect(n?.message).not.toContain("额度将于");
  });
});
