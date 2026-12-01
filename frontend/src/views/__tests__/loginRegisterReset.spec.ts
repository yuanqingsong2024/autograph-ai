/**
 * A7 · 注册弹窗关闭后内容未清空 —— 回归用例
 *
 * 缺陷：点「放弃」（或点遮罩 / ESC）关闭注册弹窗后重开，用户名 / 邮箱 /
 * 密码 / 确认密码 / 协议勾选全部原样保留，密码规则绿勾与字段下方红字也不复位。
 *
 * 根因：「放弃」按钮只 `registerVisible = false`，`resetRegisterForm()` 仅在
 * 注册**成功**分支被调用，关闭路径根本接不到它。
 *
 * 修法：统一关闭入口 `closeRegisterDialog()`，挂在 el-dialog 的 `@close` 上
 * （EP 对所有关闭来源都会发出的唯一信号）+「放弃」按钮直接绑定它。
 *
 * ⚠️ 桩保真度：真实 el-dialog **不**销毁弹窗内容（destroy-on-close 默认 false），
 * 因此这里用 `v-show` 而不是 `v-if` —— 这样「字段值清空」与「校验红字清空」才是
 * 两条独立断言（v-if 桩会让红字断言平凡为真，失去鉴别力）。
 *
 * ⚠️ 选择器：页面上有**两个** el-dialog（忘记密码 + 注册），`.el-dialog-douce`
 * 会同时命中两个，所有查询都必须先定位到注册弹窗（含 register-cancel 的那个）。
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineComponent } from "vue";
import { mount } from "@vue/test-utils";
import type { DOMWrapper } from "@vue/test-utils";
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
import { PASSWORD_MIN_LENGTH, TERMS_REQUIRED } from "@/utils/auth-feedback";

/**
 * 保真 el-dialog 桩：v-show 保留内容（=真实 EP 的 destroy-on-close: false），
 * 并按 EP 的真实时序模拟两条「非按钮」关闭路径 —— 先把 v-model 置 false，
 * 再 emit `close`（EP 关闭动画结束后发出，且**不经过**任何业务代码）。
 */
const DialogStub = defineComponent({
  name: "ElDialog",
  props: { modelValue: { type: Boolean, default: false } },
  emits: ["update:modelValue", "close"],
  template: `
    <div class="el-dialog-douce" v-show="modelValue">
      <div
        class="fake-overlay"
        data-testid="dialog-overlay"
        @click="$emit('update:modelValue', false); $emit('close')"
      ></div>
      <button
        type="button"
        data-testid="dialog-esc"
        @click="$emit('update:modelValue', false); $emit('close')"
      >esc</button>
      <slot />
    </div>`,
});

function mountLogin() {
  return mount(Login, {
    attachTo: document.body,
    global: { stubs: { "el-dialog": DialogStub } },
  });
}

const flush = async () => {
  for (let i = 0; i < 8; i++) await Promise.resolve();
  await new Promise((r) => setTimeout(r, 0));
};

/** EP 的 form-item 用 refDebounced(100) 才绘制 / 撤掉 .el-form-item__error */
const waitForFormErrorPaint = () => new Promise((r) => setTimeout(r, 250));

/** 定位注册弹窗（页面上有两个 .el-dialog-douce，忘记密码那个不含 register-cancel） */
function findRegisterDialog(wrapper: ReturnType<typeof mountLogin>) {
  return wrapper
    .findAll(".el-dialog-douce")
    .find((d) => d.findAll('[data-testid="register-cancel"]').length > 0)!;
}

function registerInputs(wrapper: ReturnType<typeof mountLogin>) {
  const inputs = findRegisterDialog(wrapper).findAll("input");
  const byPlaceholder = (ph: string) =>
    inputs.find((i) => i.attributes("placeholder") === ph)!;
  return {
    username: byPlaceholder("设置用户名"),
    email: byPlaceholder("电子邮箱"),
    password: byPlaceholder("设置密码"),
    confirmPassword: byPlaceholder("确认密码"),
    agree: inputs.find(
      (i) => (i.element as HTMLInputElement).type === "checkbox",
    )!,
  };
}

const readVm = (wrapper: ReturnType<typeof mountLogin>) =>
  wrapper.vm as unknown as {
    registerForm: {
      username: string;
      email: string;
      password: string;
      confirmPassword: string;
      agreeTerms: boolean;
    };
  };

/** 逐个填四个字段（协议按 needAgree 决定是否勾上） */
const fillFields = async (
  wrapper: ReturnType<typeof mountLogin>,
  needAgree: boolean,
) => {
  const r = registerInputs(wrapper);
  await r.username.setValue("qa-close-1");
  await r.email.setValue("qa-close-1@example.com");
  await r.password.setValue("abcd1234");
  await r.confirmPassword.setValue("abcd1234");
  if (needAgree) {
    readVm(wrapper).registerForm.agreeTerms = true;
  }
  await flush();
};

const openRegister = async (wrapper: ReturnType<typeof mountLogin>) => {
  await wrapper.find(".auth-foot .link").trigger("click");
  await flush();
  expect(isRegisterOpen(wrapper)).toBe(true);
};

/** 弹窗是否处于打开状态（用 style.display 而非 isVisible：后者在 v-show 桩上不可靠） */
function isRegisterOpen(wrapper: ReturnType<typeof mountLogin>) {
  return (findRegisterDialog(wrapper).element as HTMLElement).style.display !==
    "none";
}

const findCancel = (wrapper: ReturnType<typeof mountLogin>) =>
  findRegisterDialog(wrapper)
    .findAll("button")
    .find((b) => b.text().includes("放弃"))!;

const findRegisterButton = (wrapper: ReturnType<typeof mountLogin>) =>
  findRegisterDialog(wrapper)
    .findAll("button")
    .find((b) => b.text().includes("立即注册"))!;

/**
 * 遮罩 / ESC 关闭路径（EP 真实时序：先把 v-model 置 false，再 emit close）。
 * DialogStub 把这两步挂在对应元素上，这里只触发它。
 */
async function closeByOverlay(wrapper: ReturnType<typeof mountLogin>) {
  await findRegisterDialog(wrapper)
    .find('[data-testid="dialog-overlay"]')
    .trigger("click");
  await flush();
  await waitForFormErrorPaint();
}

async function closeByEsc(wrapper: ReturnType<typeof mountLogin>) {
  await findRegisterDialog(wrapper)
    .find('[data-testid="dialog-esc"]')
    .trigger("click");
  await flush();
  await waitForFormErrorPaint();
}

/**
 * 「全清空」断言：字段值 + 密码规则绿勾 + 字段级红字 + 协议红字。
 * 在弹窗**关闭后**或**重开后**均可调用（v-show 桩保证内容仍在 DOM 里）。
 */
function assertAllCleared(wrapper: ReturnType<typeof mountLogin>) {
  const vm = readVm(wrapper);
  expect(vm.registerForm.username).toBe("");
  expect(vm.registerForm.email).toBe("");
  expect(vm.registerForm.password).toBe("");
  expect(vm.registerForm.confirmPassword).toBe("");
  expect(vm.registerForm.agreeTerms).toBe(false);

  const r = registerInputs(wrapper);
  expect((r.username.element as HTMLInputElement).value).toBe("");
  expect((r.email.element as HTMLInputElement).value).toBe("");
  expect((r.password.element as HTMLInputElement).value).toBe("");
  expect((r.confirmPassword.element as HTMLInputElement).value).toBe("");
  expect((r.agree.element as HTMLInputElement).checked).toBe(false);

  // 密码规则绿勾复位（长度规则回到未达成）
  expect(findRegisterDialog(wrapper).findAll(".pwd-rule.is-met").length).toBe(0);
  expect(findRegisterDialog(wrapper).findAll(".pwd-rule").length).toBeGreaterThan(
    0,
  );

  // 字段下方无残留红字
  expect(
    findRegisterDialog(wrapper).findAll(".el-form-item__error").length,
  ).toBe(0);
  // 协议红字无
  expect(
    findRegisterDialog(wrapper).find('[data-testid="register-terms-error"]')
      .exists(),
  ).toBe(false);
}

describe("A7 · 关闭注册弹窗后重开必须全清空（放弃 / 遮罩 / ESC 三条路径）", () => {
  beforeEach(() => {
    registerMock.mockReset();
    loginMock.mockReset();
    document.body.innerHTML = "";
  });

  it("关闭路径 A · 先制造红字再点「放弃」→ 重开：字段全空、绿勾复位、红字清掉", async () => {
    registerMock.mockRejectedValueOnce(new Error("unused")); // 避免误触成功关闭
    const wrapper = mountLogin();
    await openRegister(wrapper);

    // 真正**空**表单提交 → EP 校验四条字段 + 协议红字
    await findRegisterButton(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    // 前置：确认红字真的出现了（否则后面的「清掉」是平凡为真）
    const errorsBefore = findRegisterDialog(wrapper)
      .findAll(".el-form-item__error")
      .map((e) => e.text());
    expect(errorsBefore).toContain("请输入用户名");
    expect(errorsBefore).toContain("请输入确认密码");
    expect(
      findRegisterDialog(wrapper).find('[data-testid="register-terms-error"]')
        .text(),
    ).toBe(TERMS_REQUIRED);

    // 关闭
    await findCancel(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    expect(isRegisterOpen(wrapper)).toBe(false);
    assertAllCleared(wrapper);
    wrapper.unmount();
  });

  it("关闭路径 A · 填入内容后点「放弃」→ 重开字段全空", async () => {
    registerMock.mockRejectedValueOnce(new Error("unused"));
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);
    // 此时密码规则应已达成
    expect(
      findRegisterDialog(wrapper).findAll(".pwd-rule.is-met").length,
    ).toBeGreaterThan(0);

    await findCancel(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    expect(isRegisterOpen(wrapper)).toBe(false);
    assertAllCleared(wrapper);
    wrapper.unmount();
  });

  it("关闭路径 B · 点遮罩层关闭（EP 置 false + emit close）→ 重开全清空", async () => {
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);
    expect(
      findRegisterDialog(wrapper).findAll(".pwd-rule.is-met").length,
    ).toBeGreaterThan(0);

    await closeByOverlay(wrapper);
    expect(isRegisterOpen(wrapper)).toBe(false);
    assertAllCleared(wrapper);
    wrapper.unmount();
  });

  it("关闭路径 C · ESC 关闭 → 重开全清空", async () => {
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);

    await closeByEsc(wrapper);
    expect(isRegisterOpen(wrapper)).toBe(false);
    assertAllCleared(wrapper);
    wrapper.unmount();
  });

  it("三条关闭路径共用同一个函数（结构层证明，防止将来只改一条）", () => {
    const sfc = readFileSync(resolve(__dirname, "../Login.vue"), "utf8");
    expect(sfc).toContain('@close="closeRegisterDialog"');
    expect(sfc).toContain('@click="closeRegisterDialog"');
    expect(sfc).not.toContain("@click=\"registerVisible = false\"");
  });
});

describe("A7 · 防回归：A1/A2/A8 在清空逻辑引入后不得回退", () => {
  beforeEach(() => {
    registerMock.mockReset();
    loginMock.mockReset();
    document.body.innerHTML = "";
  });

  it("A8 防丢：点协议链接 → 弹窗保持打开、内容保留、提示可见", async () => {
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, false);

    const dialog = findRegisterDialog(wrapper);
    await dialog.find('[data-testid="terms-link"]').trigger("click");
    await flush();

    expect(dialog.isVisible()).toBe(true);
    expect(readVm(wrapper).registerForm.username).toBe("qa-close-1");
    expect(
      (registerInputs(wrapper).password.element as HTMLInputElement).value,
    ).toBe("abcd1234");
    expect(
      dialog.find('[data-testid="legal-opened-hint"]').exists(),
    ).toBe(true);
    // 防丢 = 不清空
    expect(dialog.findAll(".pwd-rule.is-met").length).toBeGreaterThan(0);
    wrapper.unmount();
  });

  it("A2 失败：注册失败 → 弹窗保持打开、已填内容保留", async () => {
    registerMock.mockRejectedValueOnce(new Error("用户名已存在"));
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);

    await findRegisterButton(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    const dialog = findRegisterDialog(wrapper);
    expect(dialog.find('[data-testid="register-error"]').text()).toBe(
      "用户名已存在",
    );
    expect(dialog.isVisible()).toBe(true);
    const r = registerInputs(wrapper);
    expect((r.username.element as HTMLInputElement).value).toBe("qa-close-1");
    expect((r.password.element as HTMLInputElement).value).toBe("abcd1234");
    wrapper.unmount();
  });

  it("A2 成功：注册成功 → 弹窗关闭且表单清空（成功路径仍走统一关闭入口）", async () => {
    registerMock.mockResolvedValueOnce({ success: true });
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);

    await findRegisterButton(wrapper).trigger("click");
    await flush();

    expect(isRegisterOpen(wrapper)).toBe(false);
    assertAllCleared(wrapper);
    expect(
      wrapper.find('[data-testid="register-success"]').exists(),
    ).toBe(true);
    wrapper.unmount();
  });

  it("A1 不回退：清空后重开直接提交 → 四条字段级红字 + 协议红字", async () => {
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);

    await findCancel(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    // 重开
    await openRegister(wrapper);
    assertAllCleared(wrapper);

    // 直接提交
    await findRegisterButton(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    const dialog = findRegisterDialog(wrapper);
    const errors = dialog
      .findAll(".el-form-item__error")
      .map((e) => e.text());
    expect(errors).toEqual(
      expect.arrayContaining([
        "请输入用户名",
        "请输入邮箱",
        "请输入密码",
        "请输入确认密码",
      ]),
    );
    expect(
      dialog.find('[data-testid="register-terms-error"]').text(),
    ).toBe(TERMS_REQUIRED);
    expect(registerMock).not.toHaveBeenCalled();
    wrapper.unmount();
  });
});

describe("A7 · 单元层：密码规则绿勾与字段值一起复位", () => {
  beforeEach(() => {
    registerMock.mockReset();
    loginMock.mockReset();
    document.body.innerHTML = "";
  });

  it("填入合规密码后关掉再打开：长度规则不再是绿勾（不是绿勾残留）", async () => {
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);
    expect(
      findRegisterDialog(wrapper).findAll(".pwd-rule.is-met").length,
    ).toBeGreaterThan(0);

    await findCancel(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    const dialog = findRegisterDialog(wrapper);
    expect(dialog.findAll(".pwd-rule.is-met").length).toBe(0);
    // 规则列表还在，只是不再标绿
    expect(dialog.findAll(".pwd-rule").length).toBeGreaterThan(0);
    // 字段确实空了（不是仅样式清掉而值残留）
    expect((registerInputs(wrapper).password.element as HTMLInputElement).value).toBe("");
    wrapper.unmount();
  });

  it("清空后重新输入合规密码 → 绿勾重新出现（证明规则不是被永久关掉）", async () => {
    const wrapper = mountLogin();
    await openRegister(wrapper);
    await fillFields(wrapper, true);
    await findCancel(wrapper).trigger("click");
    await flush();
    await waitForFormErrorPaint();

    await openRegister(wrapper);
    const r = registerInputs(wrapper);
    await r.password.setValue("x".repeat(PASSWORD_MIN_LENGTH));
    await r.confirmPassword.setValue("x".repeat(PASSWORD_MIN_LENGTH));
    await flush();

    expect(
      findRegisterDialog(wrapper).findAll(".pwd-rule.is-met").length,
    ).toBeGreaterThan(0);
    wrapper.unmount();
  });
});
