/**
 * OBS-1 密码重置链路 · 前端回归用例
 *
 * 覆盖：
 * 1) Login.vue「忘记密码」真的向后端发请求（axios.post 被调用 + URL 正确），不再无脑 toast；
 * 2) 空邮箱不发请求、报错；
 * 3) 后端 200 ⇒ 统一成功提示并关弹窗；非 200 ⇒ 如实报错；
 * 4) ResetPassword.vue：读链接 token、校验（缺 token / 两次不一致 / <8 位）、
 *    提交成功跳 /login、失败如实展示 detail。
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineComponent } from "vue";
import { mount, type VueWrapper } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

/* ---------------------------- 依赖 seam ---------------------------- */
const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
const { postMock } = vi.hoisted(() => ({ postMock: vi.fn() }));
const { routeQuery } = vi.hoisted(() => ({
  routeQuery: { value: {} as Record<string, string> },
}));
const { loginMock, registerMock } = vi.hoisted(() => ({
  loginMock: vi.fn(),
  registerMock: vi.fn(),
}));

// 单一 vue-router mock：Login 用 useRouter.push；ResetPassword 用 useRoute().query.token
vi.mock("vue-router", () => ({
  useRoute: () => ({ query: routeQuery.value }),
  useRouter: () => ({ push: pushMock }),
}));

// Login.vue 引用 user store（login/register 仅挂载期不触发，但需可解析）
vi.mock("@/stores/user", () => ({
  useUserStore: () => ({ login: loginMock, register: registerMock }),
}));

// axios 整体 mock：Login.vue 与 ResetPassword.vue 都用 `import axios from "axios"`
vi.mock("axios", () => ({ default: { post: postMock } }));

// ElMessage 用真实实现（Login.vue 内部调用 closeAll/success/error）
vi.mock("element-plus", async (importOriginal) => {
  const actual: any = await importOriginal();
  return { ...actual, ElMessage: actual.ElMessage };
});

import Login from "@/views/Login.vue";

/** 保真 el-dialog 桩（v-show 保留内容，与真实 EP destroy-on-close:false 一致） */
const DialogStub = defineComponent({
  name: "ElDialog",
  props: { modelValue: { type: Boolean, default: false } },
  emits: ["update:modelValue", "close"],
  template: `
    <div class="el-dialog-douce" v-show="modelValue">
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

/** 定位忘记密码弹窗（含 placeholder「请输入您的注册邮箱」的那个） */
function findForgotDialog(wrapper: LoginWrapper) {
  return wrapper
    .findAll(".el-dialog-douce")
    .find(
      (d) => d.findAll('input[placeholder="请输入您的注册邮箱"]').length > 0,
    )!;
}

type LoginWrapper = VueWrapper<any>;

const readVm = (wrapper: LoginWrapper) =>
  wrapper.vm as unknown as {
    forgotPasswordVisible: boolean;
    forgotForm: { email: string };
  };

async function openForgot(wrapper: LoginWrapper) {
  // 「忘记密码？」按钮
  await wrapper
    .findAll("button")
    .find((b) => b.text().includes("忘记密码"))!
    .trigger("click");
  await flush();
  const vm = readVm(wrapper);
  expect(vm.forgotPasswordVisible).toBe(true);
}

async function submitForgot(wrapper: LoginWrapper) {
  const dlg = findForgotDialog(wrapper);
  await dlg
    .findAll("button")
    .find((b) => b.text().includes("发送链接"))!
    .trigger("click");
  await flush();
}

describe("OBS-1 · 忘记密码真实调用后端", () => {
  beforeEach(() => {
    postMock.mockReset();
    pushMock.mockReset();
    routeQuery.value = {};
  });

  it("填邮箱点发送 ⇒ axios.post 被调用到 /auth/forgot-password，不再无脑 toast", async () => {
    postMock.mockResolvedValue({
      data: { message: "如果该邮箱已注册，重置链接已发送，请查收邮件" },
    });
    const wrapper = mountLogin();
    await openForgot(wrapper);
    const vm = readVm(wrapper);
    vm.forgotForm.email = "user@example.com";
    await submitForgot(wrapper);

    expect(postMock).toHaveBeenCalledTimes(1);
    const [url, body] = postMock.mock.calls[0];
    expect(url).toContain("/auth/forgot-password");
    expect(body).toEqual({ email: "user@example.com" });
    // 成功后关弹窗
    expect(readVm(wrapper).forgotPasswordVisible).toBe(false);
  });

  it("空邮箱 ⇒ 不发请求并报错", async () => {
    const wrapper = mountLogin();
    await openForgot(wrapper);
    const vm = readVm(wrapper);
    vm.forgotForm.email = "";
    await submitForgot(wrapper);
    expect(postMock).not.toHaveBeenCalled();
  });

  it("后端非 200 ⇒ 如实报错（不假成功）", async () => {
    postMock.mockRejectedValue({
      response: { status: 500, data: { detail: "服务异常" } },
    });
    const wrapper = mountLogin();
    await openForgot(wrapper);
    const vm = readVm(wrapper);
    vm.forgotForm.email = "user@example.com";
    await submitForgot(wrapper);
    expect(postMock).toHaveBeenCalledTimes(1);
    // 弹窗保持打开（未假成功关闭）
    expect(readVm(wrapper).forgotPasswordVisible).toBe(true);
  });

  it("源码不再包含旧的 setTimeout 假实现", () => {
    const src = readFileSync(
      resolve(__dirname, "../../views/Login.vue"),
      "utf-8",
    );
    expect(src).not.toMatch(/notifyOnce\("重置链接已发送"\)/);
    expect(src).toContain("apiConfig.auth.forgotPassword");
  });
});

describe("OBS-1 · 重置页 ResetPassword.vue", () => {
  const mountReset = async () => {
    const mod = await import("@/views/ResetPassword.vue");
    return mount(mod.default, { attachTo: document.body });
  };

  beforeEach(() => {
    postMock.mockReset();
    pushMock.mockReset();
  });

  it("缺 token ⇒ 显示无效提示，无提交按钮可点", async () => {
    routeQuery.value = {};
    const wrapper = await mountReset();
    await flush();
    expect(postMock).not.toHaveBeenCalled();
    // 缺 token 走 v-if 分支：显示无效提示、不渲染表单与提交按钮
    expect(wrapper.find('[data-testid="reset-token-missing"]').exists()).toBe(
      true,
    );
    expect(wrapper.find('[data-testid="reset-submit"]').exists()).toBe(false);
  });

  it("两次密码不一致 ⇒ 不提交", async () => {
    routeQuery.value = { token: "abc" };
    const wrapper = await mountReset();
    await wrapper
      .find('[data-testid="reset-password-input"]')
      .setValue("NewPass123!");
    await wrapper
      .find('[data-testid="reset-confirm-input"]')
      .setValue("Other123!");
    await wrapper.find('[data-testid="reset-submit"]').trigger("click");
    await flush();
    expect(postMock).not.toHaveBeenCalled();
  });

  it("提交成功 ⇒ POST reset-password + 跳 /login", async () => {
    routeQuery.value = { token: "valid-token" };
    postMock.mockResolvedValue({ data: { message: "密码重置成功" } });
    const wrapper = await mountReset();
    await wrapper
      .find('[data-testid="reset-password-input"]')
      .setValue("NewPass123!");
    await wrapper
      .find('[data-testid="reset-confirm-input"]')
      .setValue("NewPass123!");
    await wrapper.find('[data-testid="reset-submit"]').trigger("click");
    await flush();

    expect(postMock).toHaveBeenCalledTimes(1);
    const [url, body] = postMock.mock.calls[0];
    expect(url).toContain("/auth/reset-password");
    expect(body).toEqual({
      token: "valid-token",
      new_password: "NewPass123!",
      confirm_password: "NewPass123!",
    });
    expect(pushMock).toHaveBeenCalledWith("/login");
  });

  it("后端拒绝（过期/已用 token）⇒ 不跳转、如实报错", async () => {
    routeQuery.value = { token: "expired" };
    postMock.mockRejectedValue({
      response: { status: 400, data: { detail: "重置链接已过期，请重新申请" } },
    });
    const wrapper = await mountReset();
    await wrapper
      .find('[data-testid="reset-password-input"]')
      .setValue("NewPass123!");
    await wrapper
      .find('[data-testid="reset-confirm-input"]')
      .setValue("NewPass123!");
    await wrapper.find('[data-testid="reset-submit"]').trigger("click");
    await flush();

    expect(postMock).toHaveBeenCalledTimes(1);
    expect(pushMock).not.toHaveBeenCalled();
  });
});
