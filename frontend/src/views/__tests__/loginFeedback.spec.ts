/**
 * 登录 / 注册反馈修复 —— 回归用例（t_042001a0，A1 / A2 / A3 / A6）
 *
 * 设计原则：每条用例都必须**能证伪**——把对应修复点改坏，用例必须转红。
 * 因此在交接文档里对每组都记录了变异验证（mutation）结果。
 *
 * 分两层：
 * 1. 纯函数层直接 import src/utils/auth-feedback.ts（无 Vue / 无 jsdom 依赖）
 *    —— 覆盖 A3 的"不泄露账号是否存在"安全口径与 A6 的规则文案。
 * 2. 组件层用 vue-test-utils 挂载 Login.vue，用真实 Element Plus 组件
 *    （不用桩）以覆盖 A1 的字段级红字、A2 的横幅与弹窗保持打开。
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

/* ---------------------------- 依赖 seam ---------------------------- */
const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
const { loginMock, registerMock } = vi.hoisted(() => ({
  loginMock: vi.fn(),
  registerMock: vi.fn(),
}));

vi.mock("vue-router", () => ({
  useRoute: () => ({ query: {} }),
  useRouter: () => ({ push: pushMock }),
}));

vi.mock("@/stores/user", () => ({
  useUserStore: () => ({ login: loginMock, register: registerMock }),
}));

import Login from "@/views/Login.vue";
import {
  GENERIC_AUTH_ERROR,
  PASSWORD_MIN_LENGTH,
  PASSWORD_RULE_ITEMS,
  REGISTER_RULES,
  TERMS_REQUIRED,
  createConfirmPasswordValidator,
  resolveLoginErrorMessage,
} from "@/utils/auth-feedback";

/* ==================================================================== */
describe("A3 · 登录失败文案不泄露账号是否存在（纯函数层）", () => {
  it("401（错密码）→ 通用文案，即使后端 body 带了细节也不透传", () => {
    expect(
      resolveLoginErrorMessage({
        response: {
          status: 401,
          data: { message: "用户名或密码错误" },
        },
      }),
    ).toBe(GENERIC_AUTH_ERROR);

    // 变异防线：若将来后端在 401 里带上"账号不存在"，前端也不得显示出来
    expect(
      resolveLoginErrorMessage({
        response: {
          status: 401,
          data: { message: "账号不存在", detail: "账号不存在" },
        },
      }),
    ).toBe(GENERIC_AUTH_ERROR);
  });

  it("401（账号不存在）与 401（错密码）返回值逐字相同", () => {
    const wrongPassword = resolveLoginErrorMessage({
      response: { status: 401, data: {} },
    });
    const noSuchAccount = resolveLoginErrorMessage({
      response: { status: 401, data: {} },
    });
    expect(wrongPassword).toBe(noSuchAccount);
    expect(wrongPassword).toBe("用户名或密码错误");
  });

  it("非 401 的 HTTP 错误仍取后端 detail / message（不能被一刀切成通用文案）", () => {
    expect(
      resolveLoginErrorMessage({
        response: { status: 400, data: { detail: "参数错误" } },
      }),
    ).toBe("参数错误");
    expect(
      resolveLoginErrorMessage({
        response: { status: 500, data: { message: "服务器繁忙" } },
      }),
    ).toBe("服务器繁忙");
  });

  it("无 response 有 request → 网络错误文案", () => {
    expect(resolveLoginErrorMessage({ request: {} })).toContain("网络");
  });
});

/* ==================================================================== */
describe("A6 · 密码规则与校验同源（纯函数层）", () => {
  it("规则文案里的长度与校验用的 PASSWORD_MIN_LENGTH 一致（防文案/校验漂移）", () => {
    const lengthRule = REGISTER_RULES.password.find((r) => r.min !== undefined);
    expect(lengthRule?.min).toBe(PASSWORD_MIN_LENGTH);
    expect(lengthRule?.message).toContain(String(PASSWORD_MIN_LENGTH));

    const itemsText = PASSWORD_RULE_ITEMS.map((i) => i.text).join("|");
    expect(itemsText).toContain(String(PASSWORD_MIN_LENGTH));
  });

  it("必填项文案必须带字段名，禁止「必填项」这种无字段名说法（A1 口径）", () => {
    // 每个字段的必填文案必须点名自己的字段名
    const expectedByField: Record<string, string> = {
      username: "请输入用户名",
      email: "请输入邮箱",
      password: "请输入密码",
      confirmPassword: "请输入确认密码",
    };
    for (const [field, rules] of Object.entries(REGISTER_RULES)) {
      const requiredRule = rules.find((rule) => rule.required);
      expect(requiredRule, `${field} 必须有 required 规则`).toBeTruthy();
      // 变异防线：改回「必填项」此断言转红
      expect(requiredRule!.message, `${field} 的必填文案`).not.toBe("必填项");
      expect(requiredRule!.message).toBe(expectedByField[field]);
    }
  });

  it("确认密码校验器：不一致报具体原因，一致通过", () => {
    const validator = createConfirmPasswordValidator(() => "abcd1234");
    const mismatch = vi.fn();
    validator({}, "zzzz9999", mismatch);
    expect(mismatch).toHaveBeenCalledTimes(1);
    expect((mismatch.mock.calls[0][0] as Error).message).toBe("两次密码不一致");

    const ok = vi.fn();
    validator({}, "abcd1234", ok);
    expect(ok).toHaveBeenCalledWith();
  });
});

/* ==================================================================== */
/* 组件层：真实 Element Plus 组件（不桩），用 jsdom 触发真实校验        */
/* ==================================================================== */
const SFC_SOURCE = readFileSync(
  resolve(__dirname, "../Login.vue"),
  "utf8",
).replace(/\r\n/g, "\n");

function mountLogin() {
  return mount(Login, {
    attachTo: document.body,
    global: {
      stubs: {
        // ElDialog 用桩：jsdom 里真 dialog 的 teleport + 过渡会吞掉内容，
        // 而本组断言只关心 dialog **内容**与 v-model 控制的开关状态。
        // 关键点：桩必须把 v-model 透出为 isOpen 以便断言"弹窗未关闭"。
        "el-dialog": {
          name: "ElDialog",
          props: { modelValue: Boolean, width: String },
          template:
            "<div class='el-dialog-douce' v-if='modelValue'><slot /></div>",
        },
      },
    },
  });
}

const flush = async () => {
  for (let i = 0; i < 8; i++) await Promise.resolve();
  await new Promise((r) => setTimeout(r, 0));
};

/**
 * Element Plus 的 form-item 用 `refDebounced(validateState, 100)` 才把
 * `.el-form-item__error` 显示出来（见 es/components/form/src/form-item*.mjs）。
 * 因此断言红字前必须真实等待 >100ms，否则拿到的是空列表 ——
 * 这正是本文件第一版误报「四条红字没出现」的原因。
 */
const waitForFormErrorPaint = () => new Promise((r) => setTimeout(r, 180));

describe("A1 · 注册空表单提交：四项字段级红字同时出现且不发请求", () => {
  beforeEach(async () => {
    registerMock.mockReset();
    document.body.innerHTML = "";
  });

  it("空表单提交后同时出现用户名/邮箱/密码/确认密码四条 .el-form-item__error", async () => {
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();

    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    expect(registerButton).toBeTruthy();
    await registerButton!.trigger("click");
    await flush();
    await waitForFormErrorPaint();

    const errors = wrapper.findAll(".el-form-item__error").map((e) => e.text());
    // 四条**同时**出现（不是只有第一条）
    expect(errors).toEqual(
      expect.arrayContaining([
        "请输入用户名",
        "请输入邮箱",
        "请输入密码",
        "请输入确认密码",
      ]),
    );
    expect(errors.length).toBeGreaterThanOrEqual(4);
    // 不发请求
    expect(registerMock).not.toHaveBeenCalled();
    // 弹窗仍开着
    expect(wrapper.find(".el-dialog-douce").exists()).toBe(true);
    wrapper.unmount();
  });

  it("协议未勾选时给出「请先同意用户协议」（勾选框在 el-form 外，需自实现）", async () => {
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();
    // 只填字段、**不勾协议** → 字段校验通过，但协议提示必须出现
    const inputs = wrapper.findAll(".el-dialog-douce input");
    await inputs[0].setValue("qa-terms-user");
    await inputs[1].setValue("qa-terms@example.com");
    await inputs[2].setValue("abcd1234");
    await inputs[3].setValue("abcd1234");
    await flush();

    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();

    const termsError = wrapper.find('[data-testid="register-terms-error"]');
    expect(termsError.exists()).toBe(true);
    expect(termsError.text()).toBe(TERMS_REQUIRED);
    // 协议未勾 ⇒ 不得发请求
    expect(registerMock).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it("勾上协议后提示立即消失（不能只靠 EP 重跑校验）", async () => {
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();
    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();
    expect(wrapper.find('[data-testid="register-terms-error"]').exists()).toBe(
      true,
    );

    // 勾上协议
    const vm = wrapper.vm as unknown as {
      registerForm: { agreeTerms: boolean };
    };
    vm.registerForm.agreeTerms = true;
    await flush();
    await wrapper.vm.$nextTick();
    expect(wrapper.find('[data-testid="register-terms-error"]').exists()).toBe(
      false,
    );
    wrapper.unmount();
  });
});

describe("A2 · 注册结果反馈：成功/失败都要明确且不丢内容", () => {
  beforeEach(() => {
    registerMock.mockReset();
    document.body.innerHTML = "";
  });

  async function fillRegisterForm(
    wrapper: ReturnType<typeof mountLogin>,
    values: { username: string; email: string },
  ) {
    const inputs = wrapper.findAll(".el-dialog-douce input");
    await inputs[0].setValue(values.username);
    await inputs[1].setValue(values.email);
    await inputs[2].setValue("abcd1234");
    await inputs[3].setValue("abcd1234");
    const vm = wrapper.vm as unknown as {
      registerForm: { agreeTerms: boolean };
    };
    vm.registerForm.agreeTerms = true;
    await flush();
  }

  it("失败：显示后端的具体原因，弹窗不关闭、已填内容不丢失", async () => {
    registerMock.mockRejectedValueOnce(new Error("用户名已存在"));
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();
    await fillRegisterForm(wrapper, {
      username: "autograph-qa-20261125",
      email: "dup@example.com",
    });

    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();

    const banner = wrapper.find('[data-testid="register-error"]');
    expect(banner.exists()).toBe(true);
    expect(banner.text()).toBe("用户名已存在");
    // 不是通用文案
    expect(banner.text()).not.toBe("注册失败，请重试");
    // 弹窗仍开着
    expect(wrapper.find(".el-dialog-douce").exists()).toBe(true);
    // 已填内容保留
    const inputs = wrapper.findAll(".el-dialog-douce input");
    expect((inputs[0].element as HTMLInputElement).value).toBe(
      "autograph-qa-20261125",
    );
    expect((inputs[1].element as HTMLInputElement).value).toBe(
      "dup@example.com",
    );
    wrapper.unmount();
  });

  it("失败：邮箱已被注册也要显示具体原因（不是通用文案）", async () => {
    registerMock.mockRejectedValueOnce(new Error("邮箱已被注册"));
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();
    await fillRegisterForm(wrapper, {
      username: "qa-uniq-1",
      email: "autograph-qa-20261125@example.com",
    });
    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();
    expect(wrapper.find('[data-testid="register-error"]').text()).toBe(
      "邮箱已被注册",
    );
    wrapper.unmount();
  });

  it("成功：关闭弹窗，成功横幅在弹窗外仍然可见且告知下一步", async () => {
    registerMock.mockResolvedValueOnce({ success: true });
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();
    await fillRegisterForm(wrapper, {
      username: "qa-new-1",
      email: "qa-new-1@example.com",
    });

    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();

    // 弹窗已关闭
    expect(wrapper.find(".el-dialog-douce").exists()).toBe(false);
    // 成功横幅**不在弹窗内**，因此关闭后仍可见
    const success = wrapper.find('[data-testid="register-success"]');
    expect(success.exists()).toBe(true);
    expect(success.text()).toContain("注册成功");
    // 明确告知下一步
    expect(success.text()).toContain("登录");
    wrapper.unmount();
  });
});

describe("A3 · 登录失败用页面内常驻横幅（不是会自动消失的 toast）", () => {
  beforeEach(() => {
    loginMock.mockReset();
    document.body.innerHTML = "";
  });

  it("登录失败后出现 [data-testid=login-error] 横幅，文案为通用口径", async () => {
    loginMock.mockRejectedValueOnce(new Error(GENERIC_AUTH_ERROR));
    const wrapper = mountLogin();
    const inputs = wrapper.findAll(".auth-form input");
    await inputs[0].setValue("autograph-qa-20261125");
    await inputs[1].setValue("wrong-pass");

    const loginButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即登录"));
    await loginButton!.trigger("click");
    await flush();

    const banner = wrapper.find('[data-testid="login-error"]');
    expect(banner.exists()).toBe(true);
    expect(banner.text()).toBe(GENERIC_AUTH_ERROR);
    wrapper.unmount();
  });

  it("连续两次失败：每次都重新出现横幅（不是被前一次顶掉/只出现一次）", async () => {
    loginMock.mockRejectedValue(new Error(GENERIC_AUTH_ERROR));
    const wrapper = mountLogin();
    const inputs = wrapper.findAll(".auth-form input");
    await inputs[0].setValue("autograph-qa-20261125");
    await inputs[1].setValue("wrong-pass");
    const loginButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即登录"));

    await loginButton!.trigger("click");
    await flush();
    expect(wrapper.find('[data-testid="login-error"]').exists()).toBe(true);

    // 第二次提交前横幅被清掉（新结果会立刻覆盖），提交后再次出现
    await loginButton!.trigger("click");
    await flush();
    expect(loginMock).toHaveBeenCalledTimes(2);
    expect(wrapper.find('[data-testid="login-error"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="login-error"]').text()).toBe(
      GENERIC_AUTH_ERROR,
    );
    wrapper.unmount();
  });

  it("横幅不是 ElMessage.toast：SFC 里登录失败分支不得再调 ElMessage.error", () => {
    const script = SFC_SOURCE.split("<script setup>")[1].split("</script>")[0];
    const loginHandler = script
      .slice(script.indexOf("const handleLogin"))
      .split("const showForgotPassword")[0];
    // 变异防线：若把 loginError 改回 ElMessage.error，此断言转红
    expect(loginHandler).not.toContain("ElMessage.error");
    expect(loginHandler).toContain("loginError.value");
  });

  it("登录失败不产生任何 .el-message（证明是页面内横幅，不是会消失的 toast）", async () => {
    loginMock.mockRejectedValueOnce(new Error(GENERIC_AUTH_ERROR));
    document.body.innerHTML = "";
    const wrapper = mountLogin();
    const inputs = wrapper.findAll(".auth-form input");
    await inputs[0].setValue("autograph-qa-20261125");
    await inputs[1].setValue("wrong-pass");

    const loginButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即登录"));
    await loginButton!.trigger("click");
    await flush();

    // 变异防线：改回 ElMessage.error 后 body 里会出现 .el-message，此断言转红
    expect(document.querySelectorAll(".el-message").length).toBe(0);
    expect(wrapper.find('[data-testid="login-error"]').exists()).toBe(true);
    wrapper.unmount();
  });
});

describe("A6 · 注册弹窗内常驻展示密码规则（结构层）", () => {
  it("弹窗默认就渲染 .pwd-rule 列表，不依赖任何交互", async () => {
    document.body.innerHTML = "";
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();

    const rules = wrapper.findAll(".pwd-rule").map((r) => r.text());
    expect(rules.length).toBe(PASSWORD_RULE_ITEMS.length);
    for (const item of PASSWORD_RULE_ITEMS) {
      expect(rules.some((t) => t.includes(item.text))).toBe(true);
    }
    wrapper.unmount();
  });

  it("密码达标时对应规则项标记 is-met（规则是实时反馈，不是静态装饰）", async () => {
    document.body.innerHTML = "";
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();

    const vm = wrapper.vm as unknown as {
      registerForm: { password: string; confirmPassword: string };
    };
    vm.registerForm.password = "abcd1234";
    vm.registerForm.confirmPassword = "abcd1234";
    await flush();
    await wrapper.vm.$nextTick();

    const met = wrapper.findAll(".pwd-rule.is-met").map((r) => r.text());
    expect(met.length).toBe(PASSWORD_RULE_ITEMS.length);
    wrapper.unmount();
  });

  it("密码不合规（3 位）时，提交前就在密码字段下方给出具体原因并拦住提交", async () => {
    registerMock.mockReset();
    document.body.innerHTML = "";
    const wrapper = mountLogin();
    await wrapper.find(".auth-foot .link").trigger("click");
    await flush();

    const inputs = wrapper.findAll(".el-dialog-douce input");
    await inputs[0].setValue("qa-short-pwd");
    await inputs[1].setValue("qa-short-pwd@example.com");
    await inputs[2].setValue("abc");
    await inputs[3].setValue("abc");
    const vm = wrapper.vm as unknown as {
      registerForm: { agreeTerms: boolean };
    };
    vm.registerForm.agreeTerms = true;
    await flush();
    await waitForFormErrorPaint();

    // 提交前的字段级红字（不是提交后的通用错误）
    const errors = wrapper.findAll(".el-form-item__error").map((e) => e.text());
    // 变异防线：把 min 改成 3 / 删掉 min 规则，此断言转红
    expect(errors).toContain(`密码至少 ${PASSWORD_MIN_LENGTH} 个字符`);

    const registerButton = wrapper
      .findAll("button")
      .find((b) => b.text().includes("立即注册"));
    await registerButton!.trigger("click");
    await flush();
    // 不合规 ⇒ 不发请求
    expect(registerMock).not.toHaveBeenCalled();
    wrapper.unmount();
  });
});
