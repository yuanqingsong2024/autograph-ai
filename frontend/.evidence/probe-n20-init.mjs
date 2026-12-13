/**
 * N20 初始化一致性取证：开关「视觉/AX 状态」是否等于「真实生效状态」
 *
 * 场景：用户上次关掉了动画（localStorage reduce-motion-preference=true），
 * 但后端偏好接口返回的字段名与组件读取的字段名不一致（animations_enabled
 * vs animationsEnabled）。此时若开关初值只取 props.preferences，视觉会显示
 * 「开」，而真实生效状态是「关」——这正是 N20 报告的「开关状态与视觉状态脱节」。
 *
 * 判据：首帧（未点击）visual.isCheckedClass 必须等于 !reduce-motion。
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { launch, installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const result = { base: BASE, cases: [] };

/**
 * 三个场景缺一不可：
 *  - 本地关、服务端未给值 → 以本地为准（关）
 *  - 本地关、服务端说开   → 以服务端为准（开）并同步生效状态
 *  - 本地开、服务端说关   → 以服务端为准（关）并同步生效状态
 * 只测「开」会被「恒显示开」的实现蒙混过关，必须有关的方向。
 */
const variants = [
  { name: "stored-off_server-absent", stored: "true", server: undefined },
  { name: "stored-off_server-on", stored: "true", server: true },
  { name: "stored-on_server-off", stored: "false", server: false },
];

for (const v of variants) {
  const browser = await launch({ headless: true });
  const entry = { variant: v.name, storedPreference: v.stored };
  try {
    const ctx = await browser.newContext({
      viewport: { width: 1440, height: 900 },
    });
    const page = await ctx.newPage();
    await installAuth(page);
    // 先种下「上次关掉动画」的偏好，再加载页面
    await page.addInitScript((val) => {
      localStorage.setItem("reduce-motion-preference", val);
    }, v.stored);
    // 后端偏好接口：故意只返回 snake_case（与组件读取的 camelCase 不同）
    await mockApi(page, {
      "/user/preferences": (route) =>
        route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({
            success: true,
            data: {
              theme: "light",
              language: "zh-CN",
              ...(v.server === undefined
                ? {}
                : { animations_enabled: v.server }),
              notifications_email: true,
              notifications_in_app: true,
            },
          }),
        }),
    });
    await page.goto(`${BASE}/profile`, { waitUntil: "networkidle" });
    await page.waitForTimeout(1200);

    const tab = page.locator('.el-tabs__item:has-text("偏好设置")');
    if ((await tab.count()) > 0) {
      await tab.first().click();
      await page.waitForTimeout(600);
    }
    // 等到开关真的有宽度
    for (let i = 0; i < 24; i++) {
      const w = await page.evaluate(() =>
        Array.from(document.querySelectorAll(".el-form-item"))
          .filter((it) =>
            /动画效果/.test(
              it.querySelector(".el-form-item__label")?.textContent || "",
            ),
          )
          .map((it) =>
            Math.round(
              it.querySelector(".el-switch")?.getBoundingClientRect().width || 0,
            ),
          )
          .filter((x) => x > 0).length,
      );
      if (w > 0) break;
      if (i === 4) await tab.first().click().catch(() => {});
      await page.waitForTimeout(400);
    }

    entry.initial = await page.evaluate(() => {
      const item = Array.from(document.querySelectorAll(".el-form-item")).find(
        (it) =>
          /动画效果/.test(
            it.querySelector(".el-form-item__label")?.textContent || "",
          ),
      );
      const wrap = item?.querySelector(".el-switch");
      const input = wrap?.querySelector(".el-switch__input");
      return {
        visualOn: wrap?.classList.contains("is-checked"),
        inputAriaChecked: input?.getAttribute("aria-checked"),
        reducedMotionClass:
          document.documentElement.classList.contains("reduce-motion"),
        storedPreference: localStorage.getItem("reduce-motion-preference"),
      };
    });
    /**
     * 判据：开关视觉状态必须与「真实生效状态」一致。
     * 即 visualOn === !reducedMotionClass。
     * 注意不能简单断言 visualOn === (stored==="false")：当服务端偏好与本地
     * 存储矛盾时，以服务端为准并同步生效状态，此时二者仍然一致。
     */
    entry.visualMatchesEffective =
      entry.initial.visualOn === !entry.initial.reducedMotionClass;
    // 期望值：服务端明确给了值就按服务端，否则按本地存储
    entry.expectedOn =
      v.server !== undefined ? v.server : v.stored !== "true";
    entry.matchesExpected = entry.initial.visualOn === entry.expectedOn;
    entry.verdict =
      entry.visualMatchesEffective && entry.matchesExpected ? "PASS" : "FAIL";
  } catch (e) {
    entry.error = String(e).slice(0, 400);
  } finally {
    await browser.close();
  }
  result.cases.push(entry);
  console.log(JSON.stringify(entry));
}

result.summary = {
  allPass: result.cases.every((c) => c.verdict === "PASS"),
};
const outFile = resolve(
  OUTDIR,
  process.env.MUTATE === "1" ? "n20-init-mutated.json" : "n20-init.json",
);
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
