/**
 * A1/A2/A3/A6 缺陷复现与复验脚本（真实浏览器 + 真实后端）。
 *
 * 用法：node scripts/repro-feedback.mjs <baseURL> <label> <outDir>
 *   例：node scripts/repro-feedback.mjs http://127.0.0.1:8456 before ../workspace/t_042001a0
 *
 * 设计要点：
 * - 不 mock 任何接口：baseURL 指向 vite dev server（/api 已代理到 127.0.0.1:8488 真实后端），
 *   因此"是否真的发了请求""后端真实错误文案"都是真的。
 * - 只采集 DOM 事实（文案 / 元素是否存在 / 弹窗是否关闭 / 已填内容是否还在），
 *   不做主观判断，判断留给交接文档。
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const BASE = process.argv[2] || "http://127.0.0.1:8455";
const LABEL = process.argv[3] || "run";
const OUT_DIR = process.argv[4] || ".";
const stamp = new Date().toISOString().replace(/[:.]/g, "-");
const suffix = `qa-reg-${Date.now()}`;

const ev = { label: LABEL, base: BASE, startedAt: new Date().toISOString() };

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();

let registerRequests = 0;
let loginRequests = 0;
page.on("request", (r) => {
  if (r.url().includes("/auth/register")) registerRequests += 1;
  if (r.url().includes("/auth/login")) loginRequests += 1;
});

const txt = async (sel) => {
  const loc = page.locator(sel);
  const n = await loc.count();
  const out = [];
  for (let i = 0; i < n; i += 1) {
    if (await loc.nth(i).isVisible().catch(() => false)) {
      out.push((await loc.nth(i).innerText()).trim());
    }
  }
  return out;
};
const has = async (sel) => (await page.locator(sel).count()) > 0;

// ── 0. 进入登录页 ──
await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
await page.waitForTimeout(800);
ev.loginPageRendered = await has(".auth-panel, .auth-form");

// ── A6-1 / A1：注册弹窗 + 空表单提交 ──
await page.locator("text=注册新账户").first().click();
await page.locator(".el-dialog").first().waitFor({ state: "visible" });
await page.waitForTimeout(400);

ev.A6_rule_text_visible = await txt(".el-dialog .pwd-rules, .el-dialog .pwd-rule");
ev.A6_dialog_has_any_rule_hint = await page
  .locator(".el-dialog")
  .first()
  .innerText()
  .then((t) => /至少|个字符|密码规则|需一致/.test(t));

registerRequests = 0;
await page.locator(".el-dialog button", { hasText: "立即注册" }).first().click();
await page.waitForTimeout(1000);

ev.A1 = {
  fieldErrors: await txt(".el-dialog .el-form-item__error"),
  termsError: await txt("[data-testid=register-terms-error]"),
  elMessageToasts: await txt(".el-message"),
  dialogVisible: await page.locator(".el-dialog").first().isVisible(),
  registerRequestCount: registerRequests,
};

// ── A1-收尾：勾选协议后提示是否消失 ──
ev.A1_afterAgree = { beforeAgreeTermsError: ev.A1.termsError };
await page
  .locator(".el-dialog .el-checkbox")
  .first()
  .click()
  .catch(() => {});
await page.waitForTimeout(400);
ev.A1_afterAgree.termsErrorAfterAgree = await txt(
  "[data-testid=register-terms-error]",
);

// ── A6-2：密码不合规时的字段级提示（提交前）──
await page.locator(".el-dialog input[placeholder='设置用户名']").fill(suffix);
await page.locator(".el-dialog input[placeholder='电子邮箱']").fill(`${suffix}@example.com`);
await page.locator(".el-dialog input[placeholder='设置密码']").fill("abc");
await page.locator(".el-dialog input[placeholder='确认密码']").fill("abc");
await page.waitForTimeout(500);
ev.A6_beforeSubmit = {
  passwordFieldErrors: await (async () => {
    const item = page.locator(".el-dialog .el-form-item").filter({
      has: page.locator("input[placeholder='设置密码']"),
    });
    const errs = item.locator(".el-form-item__error");
    const n = await errs.count();
    const arr = [];
    for (let i = 0; i < n; i += 1) arr.push((await errs.nth(i).innerText()).trim());
    return arr;
  })(),
};

// 用合规密码再提交（否则会被 min-length 规则拦住，测不到"成功反馈"）
await page.locator(".el-dialog input[placeholder='设置密码']").fill("abc123");
await page.locator(".el-dialog input[placeholder='确认密码']").fill("abc123");
await page.waitForTimeout(300);

// ── A2-1：新账号注册成功反馈 ──
registerRequests = 0;
await page.locator(".el-dialog button", { hasText: "立即注册" }).first().click();
await page.waitForTimeout(2500);
ev.A2_success = {
  registerRequestCount: registerRequests,
  dialogVisible: await page.locator(".el-dialog").first().isVisible().catch(() => false),
  successBanner: await txt("[data-testid=register-success]"),
  toasts: await txt(".el-message"),
  url: page.url(),
};
await page.screenshot({
  path: path.join(OUT_DIR, `evidence-${LABEL}-A2-success.png`),
  fullPage: false,
});

// ── A2-2：重名注册（用户名已存在）──
await page.waitForTimeout(800);
if (!(await page.locator(".el-dialog").first().isVisible().catch(() => false))) {
  await page.locator("text=注册新账户").first().click();
  await page.locator(".el-dialog").first().waitFor({ state: "visible" });
}
await page.locator(".el-dialog input[placeholder='设置用户名']").fill("autograph-qa-20261125");
await page.locator(".el-dialog input[placeholder='电子邮箱']").fill(`${suffix}-dup@example.com`);
await page.locator(".el-dialog input[placeholder='设置密码']").fill("abc123");
await page.locator(".el-dialog input[placeholder='确认密码']").fill("abc123");
const termsInDup = page.locator(".el-dialog .el-checkbox").first();
if (!(await termsInDup.getAttribute("class"))?.includes("is-checked")) {
  await termsInDup.click().catch(() => {});
}
await page.waitForTimeout(300);
registerRequests = 0;
await page.locator(".el-dialog button", { hasText: "立即注册" }).first().click();
await page.waitForTimeout(2500);
ev.A2_duplicate = {
  registerRequestCount: registerRequests,
  dialogVisible: await page.locator(".el-dialog").first().isVisible().catch(() => false),
  fieldErrors: await txt(".el-dialog .el-form-item__error"),
  registerErrorBanner: await txt("[data-testid=register-error]"),
  toasts: await txt(".el-message"),
  usernameValueKept: await page
    .locator(".el-dialog input[placeholder='设置用户名']")
    .inputValue()
    .catch(() => null),
  emailValueKept: await page
    .locator(".el-dialog input[placeholder='电子邮箱']")
    .inputValue()
    .catch(() => null),
};
await page.screenshot({
  path: path.join(OUT_DIR, `evidence-${LABEL}-A2-duplicate.png`),
});

// ── 关闭注册弹窗，回到登录 ──
await page.keyboard.press("Escape");
await page.waitForTimeout(600);

// ── A3：连续两次错密码登录 ──
const loginOnce = async () => {
  await page.getByPlaceholder("请输入用户名或邮箱").fill("autograph-qa-20261125");
  await page.getByPlaceholder("请输入密码").fill("wrong-pass-xyz");
  loginRequests = 0;
  await page.getByRole("button", { name: "立即登录" }).click();
  await page.waitForTimeout(1300);
  const snap = {
    loginRequestCount: loginRequests,
    banner: await txt("[data-testid=login-error]"),
    toasts: await txt(".el-message"),
    url: page.url(),
    atMs: 1300,
  };
  await page.waitForTimeout(8000);
  snap.after8_7s = {
    banner: await txt("[data-testid=login-error]"),
    toasts: await txt(".el-message"),
    atMs: 9300,
  };
  return snap;
};
ev.A3_first = await loginOnce();
await page.screenshot({ path: path.join(OUT_DIR, `evidence-${LABEL}-A3-first.png`) });
ev.A3_second = await loginOnce();

// ── A3-identical：不存在的账号（文案必须与错密码逐字一致）──
await page.getByPlaceholder("请输入用户名或邮箱").fill(`nobody-${Date.now()}`);
await page.getByPlaceholder("请输入密码").fill("wrong-pass-xyz");
await page.getByRole("button", { name: "立即登录" }).click();
await page.waitForTimeout(1300);
ev.A3_nonexistent = {
  banner: await txt("[data-testid=login-error]"),
  toasts: await txt(".el-message"),
};

ev.finishedAt = new Date().toISOString();
fs.mkdirSync(OUT_DIR, { recursive: true });
const outFile = path.join(OUT_DIR, `repro-${LABEL}-${stamp}.json`);
fs.writeFileSync(outFile, JSON.stringify(ev, null, 2), "utf8");
console.log(JSON.stringify(ev, null, 2));
console.log(`\n[saved] ${outFile}`);

await browser.close();
