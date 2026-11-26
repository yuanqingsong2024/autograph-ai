/**
 * 线上自测（真实浏览器 + 真实后端）：A1 / A2 / A3 / A6 + 登录成功进 /dashboard。
 *
 * 注意：线上是跨境链路，单次请求可能 1.5-3s。所有断言改成**轮询等待**（最长 25s），
 * 并记录实际耗时，避免把「慢」误判成「不出现」。
 *
 * 用法：node scripts/verify-online.mjs [baseURL] [label]
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";

const BASE = process.argv[2] || "https://autograph.storyfactory.dpdns.org";
const LABEL = process.argv[3] || "online";
const OUT = "../workspace/t_042001a0";
const ts = Date.now();
const NEW_USER = `qa-reg-v-${ts}`;
const NEW_PASS = "Abc123456";
const T = 25000;

fs.mkdirSync(OUT, { recursive: true });

const results = [];
const check = (id, ok, detail, ms) => {
  results.push({ id, ok, detail, elapsedMs: ms });
  console.log(`${ok ? "PASS" : "FAIL"}  ${id}  ${detail}${ms ? `  (${ms}ms)` : ""}`);
};

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
let registerReqs = 0;
page.on("request", (r) => {
  if (r.url().includes("/auth/register")) registerReqs += 1;
});

const texts = async (sel) => {
  const loc = page.locator(sel);
  const n = await loc.count();
  const arr = [];
  for (let i = 0; i < n; i += 1) {
    if (await loc.nth(i).isVisible().catch(() => false))
      arr.push((await loc.nth(i).innerText()).trim());
  }
  return arr;
};

/** 轮询直到 sel 的可见文本包含 needle（或超时），返回 {ok, text, ms} */
const waitText = async (sel, needle, timeout = T) => {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const arr = await texts(sel);
    if (arr.join("|").includes(needle))
      return { ok: true, text: arr, ms: Date.now() - start };
    await page.waitForTimeout(200);
  }
  return { ok: false, text: await texts(sel), ms: Date.now() - start };
};

await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
await page.waitForTimeout(800);

// ── REGRESS：登录空提交仍分别提示用户名/密码（已通过项不得回退）──
await page.getByRole("button", { name: "立即登录" }).click();
await page.waitForTimeout(900);
const loginFieldErrs = await texts(".auth-form .el-form-item__error");
check(
  "REGRESS 登录空提交仍分别提示用户名/密码未填",
  loginFieldErrs.includes("请输入用户名") && loginFieldErrs.includes("请输入密码"),
  JSON.stringify(loginFieldErrs),
);

// ── A1 + A6-1：打开注册弹窗 ──
await page.locator("text=注册新账户").first().click();
await page.locator(".el-dialog").first().waitFor({ state: "visible" });
await page.waitForTimeout(400);

const ruleText = await texts(".el-dialog .pwd-rule");
check(
  "A6-1 注册弹窗常驻显示密码规则",
  ruleText.join("|").includes("至少 6 个字符") && ruleText.join("|").includes("一致"),
  JSON.stringify(ruleText),
);

registerReqs = 0;
const t0 = Date.now();
await page.locator(".el-dialog button", { hasText: "立即注册" }).first().click();
await waitText("[data-testid=register-terms-error]", "请先同意用户协议", 8000);
// Element Plus 的字段红字经由 refDebounced(validateState, 100) 才渲染，
// 因此必须等一次（见 loginFeedback.spec.ts 的 waitForFormErrorPaint 注释）。
await waitText(".el-dialog .el-form-item__error", "请输入用户名", 5000);
const fieldErrs = await texts(".el-dialog .el-form-item__error");
const termsErr = await texts("[data-testid=register-terms-error]");
const dialogOpen = await page.locator(".el-dialog").first().isVisible();
check(
  "A1 空表单：4 条字段级红字（带字段名）+ 协议提示同时出现",
  ["请输入用户名", "请输入邮箱", "请输入密码", "请输入确认密码"].every((t) =>
    fieldErrs.includes(t),
  ) && termsErr.includes("请先同意用户协议"),
  `fieldErrors=${JSON.stringify(fieldErrs)} terms=${JSON.stringify(termsErr)}`,
  Date.now() - t0,
);
check(
  "A1 空表单：弹窗未关且未发 /auth/register 请求",
  dialogOpen && registerReqs === 0,
  `dialogOpen=${dialogOpen} registerReqs=${registerReqs}`,
);
await page.screenshot({ path: `${OUT}/online-A1-empty-submit.png` });

await page.locator(".el-dialog .el-checkbox").first().click();
const termsGone = await (async () => {
  const start = Date.now();
  while (Date.now() - start < 8000) {
    if ((await texts("[data-testid=register-terms-error]")).length === 0)
      return { ok: true, ms: Date.now() - start };
    await page.waitForTimeout(200);
  }
  return { ok: false, ms: Date.now() - start };
})();
check("A1 勾选协议后协议提示消失", termsGone.ok, "terms error 已移除", termsGone.ms);

// ── A6-2：短密码 → 密码字段下方具体原因 ──
await page.locator(".el-dialog input[placeholder='设置用户名']").fill(NEW_USER);
await page
  .locator(".el-dialog input[placeholder='电子邮箱']")
  .fill(`${NEW_USER}@example.com`);
await page.locator(".el-dialog input[placeholder='设置密码']").fill("abc");
await page.locator(".el-dialog input[placeholder='确认密码']").fill("abc");
const pwdWait = await waitText(
  ".el-dialog .el-form-item__error",
  "密码至少 6 个字符",
  8000,
);
check(
  "A6-2 密码不合规：提交前密码字段下方给出「密码至少 6 个字符」",
  pwdWait.ok,
  JSON.stringify(pwdWait.text),
  pwdWait.ms,
);
await page.screenshot({ path: `${OUT}/online-A6-short-password.png` });

// ── A2-1：新账号注册成功 ──
await page.locator(".el-dialog input[placeholder='设置密码']").fill(NEW_PASS);
await page.locator(".el-dialog input[placeholder='确认密码']").fill(NEW_PASS);
await page.waitForTimeout(300);
registerReqs = 0;
const tReg = Date.now();
await page.locator(".el-dialog button", { hasText: "立即注册" }).first().click();
const successWait = await waitText("[data-testid=register-success]", "注册成功", T);
const dialogClosed = await (async () => {
  const start = Date.now();
  while (Date.now() - start < 10000) {
    if (!(await page.locator(".el-dialog").first().isVisible().catch(() => false)))
      return true;
    await page.waitForTimeout(200);
  }
  return false;
})();
check(
  "A2-1 注册成功：弹窗关闭 + 弹窗外成功横幅可见并告知下一步",
  registerReqs === 1 && successWait.ok && successWait.text.join("").includes("登录") && dialogClosed,
  `registerReqs=${registerReqs} banner=${JSON.stringify(successWait.text)} closed=${dialogClosed}`,
  Date.now() - tReg,
);
await page.screenshot({ path: `${OUT}/online-A2-success.png` });

// ── A2-2：重名注册 ──
await page.locator("text=注册新账户").first().click();
await page.locator(".el-dialog").first().waitFor({ state: "visible" });
await page.waitForTimeout(300);
await page
  .locator(".el-dialog input[placeholder='设置用户名']")
  .fill("autograph-qa-20261125");
await page
  .locator(".el-dialog input[placeholder='电子邮箱']")
  .fill(`${NEW_USER}-dup@example.com`);
await page.locator(".el-dialog input[placeholder='设置密码']").fill(NEW_PASS);
await page.locator(".el-dialog input[placeholder='确认密码']").fill(NEW_PASS);
await page.locator(".el-dialog .el-checkbox").first().click();
await page.waitForTimeout(300);
const tDup = Date.now();
await page.locator(".el-dialog button", { hasText: "立即注册" }).first().click();
const dupWait = await waitText("[data-testid=register-error]", "用户名已存在", T);
const keptName = await page
  .locator(".el-dialog input[placeholder='设置用户名']")
  .inputValue();
check(
  "A2-2 重名注册：具体原因「用户名已存在」+ 弹窗未关 + 内容保留",
  dupWait.ok &&
    (await page.locator(".el-dialog").first().isVisible()) &&
    keptName === "autograph-qa-20261125",
  `banner=${JSON.stringify(dupWait.text)} kept=${keptName}`,
  Date.now() - tDup,
);
await page.screenshot({ path: `${OUT}/online-A2-duplicate.png` });

await page.keyboard.press("Escape");
await page.waitForTimeout(800);

// ── A3：连续两次错密码 + 不存在账号 ──
const attempt = async (user) => {
  await page.getByPlaceholder("请输入用户名或邮箱").fill(user);
  await page.getByPlaceholder("请输入密码").fill("wrong-pass-online");
  const t = Date.now();
  await page.getByRole("button", { name: "立即登录" }).click();
  const immediate = await waitText("[data-testid=login-error]", "用户名或密码错误", T);
  const firstMs = Date.now() - t;
  const start = Date.now();
  await page.waitForTimeout(9000);
  const later = await texts("[data-testid=login-error]");
  return { immediate, firstMs, later, laterMs: Date.now() - start };
};
const a1 = await attempt("autograph-qa-20261125");
const a2 = await attempt("autograph-qa-20261125");
const a3 = await attempt(`nobody-${ts}`);
check(
  "A3-1 第 1 次错密码：提交后立即出现常驻横幅",
  a1.immediate.ok,
  JSON.stringify(a1.immediate.text),
  a1.firstMs,
);
check(
  "A3-2 9 秒后仍可见（不自动消失）",
  a1.later.join("") === "用户名或密码错误",
  JSON.stringify(a1.later),
);
check(
  "A3-3 第 2 次错密码：同样立即出现",
  a2.immediate.ok && a2.later.join("") === "用户名或密码错误",
  JSON.stringify(a2.immediate.text),
  a2.firstMs,
);
check(
  "A3-4 不存在账号与错密码文案逐字一致（不泄露账号是否存在）",
  a3.immediate.ok &&
    a3.immediate.text.join("") === "用户名或密码错误" &&
    a3.immediate.text.join("") === a1.immediate.text.join(""),
  JSON.stringify(a3.immediate.text),
);
await page.screenshot({ path: `${OUT}/online-A3-banner.png` });

// ── 登录成功 → /dashboard（用本轮线上新注册账号）──
await page.getByPlaceholder("请输入用户名或邮箱").fill(NEW_USER);
await page.getByPlaceholder("请输入密码").fill(NEW_PASS);
const tLogin = Date.now();
await page.getByRole("button", { name: "立即登录" }).click();
let landed = false;
while (Date.now() - tLogin < T) {
  if (page.url().includes("/dashboard")) {
    landed = true;
    break;
  }
  await page.waitForTimeout(300);
}
const dashReady = landed
  ? await page
      .locator(".el-container, #app")
      .first()
      .isVisible()
      .catch(() => false)
  : false;
check(
  "LOGIN-OK 新账号登录成功并跳转 /dashboard",
  landed && dashReady,
  `url=${page.url()} domReady=${dashReady} tokenCookie=${await page.evaluate(() => document.cookie.includes("token="))}`,
  Date.now() - tLogin,
);
await page.screenshot({ path: `${OUT}/online-login-dashboard.png` });

const outFile = `${OUT}/online-verify-${LABEL}-${ts}.json`;
fs.writeFileSync(
  outFile,
  JSON.stringify({ base: BASE, NEW_USER, NEW_PASS, results }, null, 2),
  "utf8",
);
const failed = results.filter((r) => !r.ok);
console.log(
  `\n合计 ${results.length - failed.length}/${results.length} 通过`,
  failed.length ? `FAILED: ${failed.map((f) => f.id).join(", ")}` : "",
);
console.log(`[saved] ${outFile}`);
await browser.close();
