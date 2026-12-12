/**
 * N20 真实浏览器取证：动画开关的「无障碍树状态」与「视觉状态」是否同步
 *
 * 实测发现（两处踩坑，写下来避免下轮重犯）：
 * 1) Element Plus 的 el-switch 把 role="switch" / aria-checked 挂在内部
 *    <input class="el-switch__input"> 上，视觉状态则在外层 div 的 .is-checked。
 *    ⇒ 必须同时读两个源，只读外层 div 会得到 aria-checked=null 而误判。
 * 2) 该 input 是视觉隐藏的（opacity:0），Playwright 的 .click() 会判定
 *    "element is not visible" 并超时。⇒ 真实点击要打在外层 .el-switch 上。
 * 3) 用 backendNodeId 在 getFullAXTree 里找不到该节点（该 input 未被整棵树
 *    返回），必须改用 Accessibility.queryAXTree(backendNodeId) 精确查询。
 *
 * 判据：
 *   A. 无障碍树 checked == 视觉 is-checked（辅助技术与肉眼一致）
 *   B. DOM aria-checked == 视觉 is-checked
 *   C. 生效状态（documentElement.reduce-motion）随开关立即变化，无需点保存
 * MUTATE=1 时外部先去掉 @change，用于证明用例有鉴别力。
 */
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { launch, installAuth, mockApi, BASE } from "./lib.mjs";

const OUTDIR = process.env.FE_R3C_OUT || "./.evidence";
const SEL = '[data-probe-id="n20-anim"]';

async function axFor(page, selector) {
  const cdp = await page.context().newCDPSession(page);
  try {
    const { root } = await cdp.send("DOM.getDocument", { depth: -1 });
    const { nodeId } = await cdp.send("DOM.querySelector", {
      nodeId: root.nodeId,
      selector,
    });
    if (!nodeId) return { error: "DOM.querySelector 未命中 " + selector };
    const { node } = await cdp.send("DOM.describeNode", { nodeId });

    // queryAXTree：把 DOM 节点映射到它在无障碍树里的节点（含 checked 状态）
    const { nodes } = await cdp.send("Accessibility.queryAXTree", {
      backendNodeId: node.backendNodeId,
      accessibleName: "",
      role: "switch",
    });
    const ax = (nodes || []).find((n) => !n.ignored);
    if (!ax) {
      // 兜底：queryAXTree 对该视觉隐藏 input 不返回 role=switch，
      // 改用整棵树按 role=switch 列出，再用「表单标签名」定位到目标开关。
      // （EP 会把 el-form-item 的 label 变成 switch 的 accessible name）
      const { nodes: all } = await cdp.send("Accessibility.getFullAXTree");
      const switches = all
        .filter((n) => n.role?.value === "switch")
        .map((n) => ({
          name: n.name?.value,
          checked: (n.properties || []).find((p) => p.name === "checked")?.value
            ?.value,
        }));
      const hit = switches.find((s) => s.name === "动画效果");
      if (!hit) return { error: "无障碍树中找不到名为「动画效果」的开关", allSwitches: switches };
      return {
        role: "switch",
        name: hit.name,
        checked: hit.checked,
        source: "getFullAXTree/name=动画效果",
        allSwitches: switches,
      };
    }
    const props = {};
    for (const p of ax.properties || []) props[p.name] = p.value?.value;
    return {
      role: ax.role?.value,
      name: ax.name?.value || "",
      checked: props.checked,
      disabled: props.disabled,
      ignored: !!ax.ignored,
    };
  } finally {
    await cdp.detach();
  }
}

async function visualState(page) {
  return page.evaluate((sel) => {
    const wrap = document.querySelector(sel)?.closest(".el-switch");
    if (!wrap) return null;
    const input = wrap.querySelector(".el-switch__input");
    const core = wrap.querySelector(".el-switch__core");
    const action = core?.querySelector(".el-switch__action");
    const cs = core ? getComputedStyle(core) : null;
    const coreRect = core?.getBoundingClientRect();
    const actRect = action?.getBoundingClientRect();
    return {
      inputAriaChecked: input?.getAttribute("aria-checked"),
      isCheckedClass: wrap.classList.contains("is-checked"),
      coreBg: cs?.backgroundColor,
      knobOffsetPx:
        coreRect && actRect ? Math.round(actRect.left - coreRect.left) : null,
      coreWidthPx: coreRect ? Math.round(coreRect.width) : null,
    };
  }, SEL);
}

async function effectiveState(page) {
  return page.evaluate(() => ({
    docClass: document.documentElement.className,
    reducedMotionClass:
      document.documentElement.classList.contains("reduce-motion"),
    storedPreference: localStorage.getItem("reduce-motion-preference"),
  }));
}

const result = { base: BASE, mutate: process.env.MUTATE === "1", steps: [] };
const browser = await launch({ headless: true });

try {
  const ctx = await browser.newContext({
    viewport: { width: 1440, height: 900 },
  });
  const page = await ctx.newPage();
  await installAuth(page);
  await mockApi(page);
  await page.goto(`${BASE}/profile`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1200);

  // 切到「偏好设置」页签（否则面板 display:none，开关宽 0）
  const tab = page.locator('.el-tabs__item:has-text("偏好设置")');
  if ((await tab.count()) > 0) {
    await tab.first().click();
    await page.waitForTimeout(800);
  }

  // 面板渲染是异步的（tab-pane 懒渲染 + 异步组件）：轮询等待，最多 15s
  const waitAnimSwitch = async () => {
    for (let i = 0; i < 30; i++) {
      const ok = await page.evaluate(() =>
        Array.from(document.querySelectorAll(".el-form-item")).some((it) =>
          /动画效果/.test(
            it.querySelector(".el-form-item__label")?.textContent || "",
          ),
        ),
      );
      if (ok) return true;
      // 期间再点一次页签，避免首次点击丢失
      if (i === 5 || i === 12) {
        await page
          .locator('.el-tabs__item:has-text("偏好设置")')
          .first()
          .click()
          .catch(() => {});
      }
      await page.waitForTimeout(500);
    }
    return false;
  };
  result.switchAppeared = await waitAnimSwitch();

  // 关键：form-item 可能已在 DOM 但所在 tab-pane 仍 display:none（宽 0），
  // 必须先等到开关真的有宽度，否则真实点击会超时。
  for (let i = 0; i < 30; i++) {
    const w = await page.evaluate(() =>
      Array.from(document.querySelectorAll(".el-form-item"))
        .filter((it) =>
          /动画效果/.test(
            it.querySelector(".el-form-item__label")?.textContent || "",
          ),
        )
        .map((it) =>
          Math.round(it.querySelector(".el-switch")?.getBoundingClientRect().width || 0),
        )
        .filter((x) => x > 0)
        .length,
    );
    if (w > 0) break;
    if (i === 4 || i === 10) {
      await page
        .locator('.el-tabs__item:has-text("偏好设置")')
        .first()
        .click()
        .catch(() => {});
    }
    await page.waitForTimeout(500);
  }

  const located = await page.evaluate(() => {
    const items = Array.from(document.querySelectorAll(".el-form-item"));
    const hit = items.find((it) =>
      /动画效果/.test(
        it.querySelector(".el-form-item__label")?.textContent || "",
      ),
    );
    if (!hit) return { found: false };
    const wrap = hit.querySelector(".el-switch");
    if (!wrap) return { found: false, reason: "form-item 内没有 el-switch" };
    // 标记外层容器（用于真实点击）与内部 input（用于无障碍查询）
    wrap.setAttribute("data-probe-id", "n20-anim");
    wrap.querySelector(".el-switch__input")?.setAttribute(
      "data-probe-input",
      "n20-anim",
    );
    return { found: true };
  });
  result.located = located;
  if (!located.found)
    throw new Error("未定位到动画开关: " + JSON.stringify(located));

  const snap = async (phase) => {
    const s = {
      phase,
      visual: await visualState(page),
      ax: await axFor(page, '[data-probe-input="n20-anim"]'),
      effective: await effectiveState(page),
    };
    result.steps.push(s);
    return s;
  };

  await snap("initial");
  await page.screenshot({ path: `${OUTDIR}/n20-initial.png` });

  // 真实鼠标点击打在外层 .el-switch（内部 input 是 opacity:0，不可点）
  await page.locator(SEL).click();
  await snap("after-click-immediate");
  await page.waitForTimeout(600);
  await snap("after-click-600ms");
  await page.screenshot({ path: `${OUTDIR}/n20-after-click.png` });

  await page.locator(SEL).click();
  await page.waitForTimeout(600);
  await snap("after-click-again");

  const asBool = (v) => v === true || v === "true";

  const judge = (s) => {
    const visualOn = s.visual.isCheckedClass;
    const axOn = asBool(s.ax.checked);
    return {
      phase: s.phase,
      visualOn,
      axChecked: axOn,
      inputAriaChecked: s.visual.inputAriaChecked,
      axMatchesVisual: axOn === visualOn,
      inputMatchesVisual: (s.visual.inputAriaChecked === "true") === visualOn,
      reducedMotionClass: s.effective.reducedMotionClass,
      effectiveMatchesVisual: visualOn
        ? s.effective.reducedMotionClass === false
        : s.effective.reducedMotionClass === true,
    };
  };
  result.verdict = result.steps.map(judge);
  result.summary = {
    allAxMatchVisual: result.verdict.every((v) => v.axMatchesVisual),
    allInputMatchVisual: result.verdict.every((v) => v.inputMatchesVisual),
    allEffectiveMatchVisual: result.verdict.every(
      (v) => v.effectiveMatchesVisual,
    ),
    offImmediatelyEffective: result.verdict
      .filter((v) => v.visualOn === false)
      .every((v) => v.effectiveMatchesVisual),
  };
} catch (e) {
  result.error = String(e).slice(0, 800);
} finally {
  await browser.close();
}

console.log(JSON.stringify(result, null, 2));
const outFile = resolve(
  OUTDIR,
  process.env.MUTATE === "1" ? "n20-ax-mutated.json" : "n20-ax.json",
);
writeFileSync(outFile, JSON.stringify(result, null, 2) + "\n", "utf-8");
console.log("SAVED:", outFile);
