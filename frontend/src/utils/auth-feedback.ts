/**
 * 登录 / 注册反馈的**纯函数**层（无 Vue / 无 Pinia 依赖，可独立单测）。
 *
 * 抽出理由（为什么不是散落在 SFC 里）：
 * 1. A3 要求「错密码提示不得区分账号不存在与密码错误」——这是一条**安全口径**，
 *    必须有一个单点实现 + 可单测的断言，否则下次改 store 时极易回退成
 *    `detail → message → 401` 的「后端说什么就显示什么」顺序。
 * 2. 后端 `/auth/login` 对「错密码」与「账号不存在」返回**同一句**
 *    「用户名或密码错误」（实测 401/UNAUTHORIZED），前端不得再自行细分。
 */

/** 登录失败的通用文案：不得区分「账号不存在」与「密码错误」 */
export const GENERIC_AUTH_ERROR = "用户名或密码错误";

/** 登录失败时的兜底文案（网络层异常时使用） */
export const LOGIN_FAILED_FALLBACK = "登录失败，请重试";

/** 网络异常文案 */
export const NETWORK_ERROR = "网络连接失败，请检查网络设置";

/** 与 axios 响应形状对齐的最小结构（避免依赖 axios 类型） */
export interface HttpLikeError {
  response?: {
    status?: number;
    data?: {
      detail?: string;
      message?: string;
    } | null;
  } | null;
  request?: unknown;
  message?: string;
}

/**
 * 把登录请求的异常解析成**用户可见**的提示文案。
 *
 * 口径（按优先级）：
 * 1. HTTP 401 → 一律 `GENERIC_AUTH_ERROR`。
 *    刻意**忽略**后端 body 里的 `detail` / `message`：
 *    一旦将来后端为了排障在 401 里带上了「账号不存在」之类的细节，
 *    前端原样透传就会变成账号枚举漏洞。这里在源头掐断。
 * 2. 其它 HTTP 错误 → 优先后端 `detail`，其次后端 `message`。
 * 3. 有 `request` 但无 `response` → 网络错误。
 * 4. 其它 → 异常自身的 message。
 */
export function resolveLoginErrorMessage(
  err: HttpLikeError | null | undefined,
): string {
  if (err?.response) {
    const status = err.response.status;
    if (status === 401) return GENERIC_AUTH_ERROR;
    const data = err.response.data;
    if (data?.detail) return data.detail;
    if (data?.message) return data.message;
    return LOGIN_FAILED_FALLBACK;
  }
  if (err?.request) return NETWORK_ERROR;
  if (err?.message) return err.message;
  return LOGIN_FAILED_FALLBACK;
}

/* ------------------------------------------------------------------------- */
/* 注册表单校验规则                                                          */
/* ------------------------------------------------------------------------- */

/** 触发时机：失焦 + 输入变化（输入变化即时消错，避免"补填后提示不消失"） */
export const VALIDATE_TRIGGER = ["blur", "change"] as const;

/**
 * 注册表单校验规则。
 *
 * 文案口径与登录页一致：**必须带上字段名**（"请输入用户名"），禁止使用
 * "必填项" 这种无字段名文案（用户在 4 个字段的弹窗里分不清是哪一项）。
 *
 * 密码长度下限 6 是**前端更严**的口径：后端 `UserRegister`（backend/routers/auth.py）
 * 只校验两次密码一致，**没有**长度限制（实测 3 位密码 `ab1` 可注册成功）。
 * 选择保留前端下限（不放宽），理由：6 位下限是产品侧最低可用性要求，
 * 放宽只会让弱口令入库。此口径需与后端对齐时，走后端加校验而非前端放宽。
 */
export const PASSWORD_MIN_LENGTH = 6;

export interface RegisterRuleItem {
  required?: boolean;
  type?: string;
  min?: number;
  message: string;
  trigger: readonly string[];
}

export const REGISTER_RULES: Record<string, RegisterRuleItem[]> = {
  username: [
    { required: true, message: "请输入用户名", trigger: VALIDATE_TRIGGER },
  ],
  email: [
    { required: true, message: "请输入邮箱", trigger: VALIDATE_TRIGGER },
    { type: "email", message: "邮箱格式不正确", trigger: VALIDATE_TRIGGER },
  ],
  password: [
    { required: true, message: "请输入密码", trigger: VALIDATE_TRIGGER },
    {
      min: PASSWORD_MIN_LENGTH,
      message: `密码至少 ${PASSWORD_MIN_LENGTH} 个字符`,
      trigger: VALIDATE_TRIGGER,
    },
  ],
  confirmPassword: [
    { required: true, message: "请输入确认密码", trigger: VALIDATE_TRIGGER },
  ],
};

/** 两次密码不一致时的提示 */
export const PASSWORD_MISMATCH = "两次密码不一致";

/** 未勾选用户协议时的提示 */
export const TERMS_REQUIRED = "请先同意用户协议";

/** 协议未勾选提示的 data-testid（供 e2e / vitest 定位） */
export const TERMS_ERROR_TESTID = "register-terms-error";

/** 校验确认密码的规则工厂：与 registerForm.password 实时比对 */
export function createConfirmPasswordValidator(getPassword: () => string) {
  return (
    _rule: unknown,
    value: string,
    callback: (_error?: Error) => void,
  ): void => {
    if (value !== getPassword()) {
      callback(new Error(PASSWORD_MISMATCH));
      return;
    }
    callback();
  };
}

/** 密码规则条目（常驻展示在注册弹窗内） */
export const PASSWORD_RULE_ITEMS = [
  { key: "length", text: `密码至少 ${PASSWORD_MIN_LENGTH} 个字符` },
  { key: "match", text: "两次输入的密码需一致" },
] as const;
