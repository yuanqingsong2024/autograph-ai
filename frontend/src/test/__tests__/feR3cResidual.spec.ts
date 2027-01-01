/**
 * FE-R3c · 消息中心 / 刷新反馈 / 全屏 / 弹窗 残段修复用例
 *
 * 覆盖：N19（消息卡片浅底+彩边）、N20（动画开关状态同步）、
 *       N21（同类 Toast 合并）、D-G7（GSC 刷新反馈 + 文案位置）、
 *       D-S1（启动遮罩不拦截点击 / 全屏降级不崩溃）、D-M4（归档气泡不断字）。
 *
 * 每个用例都带「变异 → 打红 → 还原转绿」的鉴别力说明。
 */
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const read = (p: string) =>
  readFileSync(resolve(__dirname, "../..", p), "utf-8");

/**
 * 剥掉行注释与块注释后再匹配。
 *
 * 必要性：注释里常出现与被断言相同的字面量（如「grouping」），
 * 直接对原文 toMatch 会让用例被注释「喂饱」——真代码被删掉也仍然通过。
 * 变异测试已实测踩过这个坑。
 */
const stripComments = (s: string) =>
  s
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/<!--[\s\S]*?-->/g, "")
    .replace(/^\s*\/\/.*$/gm, "")
    .replace(/^\s*\*.*$/gm, "");

const readCode = (p: string) => stripComments(read(p));

const messagesVue = readCode("views/Messages.vue");
const useMessagesTs = readCode("views/Messages/useMessages.ts");
const gscConfigVue = readCode("views/Settings/components/GSCConfig.vue");
const brandProfileVue = readCode("views/BrandProfile/index.vue");
const prefsPanelVue = readCode(
  "views/UserProfile/components/PreferencesPanel.vue",
);
const indexHtml = stripComments(
  readFileSync(resolve(__dirname, "../../../index.html"), "utf-8"),
);
const mainJs = stripComments(
  readFileSync(resolve(__dirname, "../../../src/main.js"), "utf-8"),
);

// ==================== N19 消息卡片：浅底 + 彩色边框 ====================
describe("N19 消息卡片改浅底 + 彩色边框/图标", () => {
  it("四类消息卡片各有一个 type-* 类（浅底 + 同色系左边框）", () => {
    for (const t of ["system", "task", "error", "success"]) {
      expect(messagesVue).toContain(`'type-${t}'`);
    }
  });

  it("卡片底色使用 light-9 浅色令牌，而非饱和实色", () => {
    // --el-color-*-light-9 是 EP 的「极浅」档；饱和色是 --el-color-danger / success
    const lightTokens =
      messagesVue.match(/--el-color-(danger|success|warning|info)-light-9/g) ||
      [];
    expect(lightTokens.length).toBeGreaterThanOrEqual(4);
  });

  it("不再对整卡使用饱和 danger/success 背景", () => {
    // 变异：若把 background-color 改回 var(--el-color-danger) 整块铺底，本条打红
    const saturatedBg =
      /background(-color)?:\s*var\(--(el-)?color-(danger|success)\)\s*;/;
    expect(saturatedBg.test(messagesVue)).toBe(false);
  });

  it("图标容器同样走浅色令牌（不叠加饱和底色）", () => {
    for (const t of ["info", "warning", "danger", "success"]) {
      expect(messagesVue).toContain(`--el-color-${t}-light-9`);
    }
  });
});

// ==================== N20 动画开关状态同步 ====================
describe("N20 动画开关：视觉状态与生效状态同步", () => {
  it("动画开关绑定了 @change，切换即生效（不是只改本地 ref）", () => {
    // 变异：删掉 @change="handleAnimationChange" ⇒ 本条打红
    expect(prefsPanelVue).toMatch(
      /v-model="localPreferences\.animationsEnabled"[\s\S]{0,200}@change="handleAnimationChange"/,
    );
  });

  it("存在 handleAnimationChange，且调用 applyAnimationPreference 落地系统状态", () => {
    expect(prefsPanelVue).toMatch(/const handleAnimationChange\s*=/);
    expect(prefsPanelVue).toMatch(
      /const handleAnimationChange[\s\S]{0,200}applyAnimationPreference/,
    );
  });

  it("applyAnimationPreference 通过 setReducedMotion 切换 document 上的 reduce-motion", () => {
    // setReducedMotion(!enabled) 是全站唯一让 reduce-motion 生效的入口
    expect(prefsPanelVue).toMatch(
      /const applyAnimationPreference[\s\S]{0,120}setReducedMotion\(!enabled\)/,
    );
  });
});

// ==================== N21 同类 Toast 合并 ====================
describe("N21 快速连续删除只保留一条「消息已删除」Toast", () => {
  it("删除提示走 grouping:true 的合并入口", () => {
    // 变异：去掉 grouping:true ⇒ 每次删除各建一个实例 ⇒ 打红
    expect(useMessagesTs).toMatch(/grouping:\s*true/);
  });

  it("存在统一的 notifyMessageDeleted 收敛函数，且 deleteMessage 调用它", () => {
    expect(useMessagesTs).toMatch(/const notifyMessageDeleted\s*=/);
    expect(useMessagesTs).toMatch(/notifyMessageDeleted\(\)/);
  });

  it('deleteMessage 内不再直接散弹 ElMessage.success("消息已删除")', () => {
    // 变异：把 notifyMessageDeleted() 换回 ElMessage.success("消息已删除") ⇒ 打红
    const directCalls =
      useMessagesTs.match(/ElMessage\.success\(\s*["'`]消息已删除/g) || [];
    expect(directCalls.length).toBe(0);
  });
});

// ==================== D-G7 刷新反馈 + 文案位置一致 ====================
describe("D-G7 未连接时刷新有加载态与结果反馈", () => {
  it("刷新按钮绑 refreshAll（有加载/结果反馈），不是裸 loadAll", () => {
    expect(gscConfigVue).toMatch(/@click="refreshAll"/);
    expect(gscConfigVue).toMatch(
      /(async\s+function\s+refreshAll|const refreshAll\s*=)/,
    );
  });

  it("刷新过程中有防抖，避免重复发起", () => {
    expect(gscConfigVue).toMatch(/if \(loading\.value\) return/);
  });

  it("刷新结束后按真实状态给出差异化文案（未连接/未就绪/已连接）", () => {
    expect(gscConfigVue).toMatch(/lastRefreshSummary/);
    expect(gscConfigVue).toMatch(/仍未连接/);
    expect(gscConfigVue).toMatch(/已连接/);
  });

  it("结果反馈在页面内可见（role=status + aria-live）", () => {
    expect(gscConfigVue).toMatch(/data-testid="gsc-refresh-summary"/);
    expect(gscConfigVue).toMatch(/aria-live="polite"/);
  });

  it("准备文案不再用「上方/下方」描述按钮位置（与实际位置必然一致）", () => {
    // 变异：把指引改回「点击上方…按钮」⇒ 打红
    expect(gscConfigVue).not.toMatch(/点击上方/);
    expect(gscConfigVue).not.toMatch(/点击下方/);
  });

  it("指引改为可直接定位到真实按钮的动作链接", () => {
    expect(gscConfigVue).toMatch(/data-testid="gsc-jump-to-connect"/);
    expect(gscConfigVue).toMatch(/focusConnectButton/);
    // 跳转目标就是真实连接按钮的 testid
    expect(gscConfigVue).toMatch(/gsc-connect-button/);
  });
});

// ==================== D-S1 全屏：遮罩不拦截 + 降级不崩溃 ====================
describe("D-S1 全屏：启动遮罩不再拦截点击，失败降级不崩溃", () => {
  it("hideLoading 立即解除 pointer-events，不等过渡结束", () => {
    // 变异：删掉 pointerEvents='none' ⇒ 遮罩在 500ms 内仍拦截点击 ⇒ 打红
    expect(indexHtml).toMatch(/pointerEvents\s*=\s*["']none["']/);
  });

  it("hideLoading 暴露到 window，供应用挂载后确定性调用", () => {
    expect(indexHtml).toMatch(/window\.hideLoading\s*=\s*hideLoading/);
  });

  it("main.js 在 app.mount 之后直接调用 hideLoading（不依赖 load 事件与 rAF）", () => {
    expect(mainJs).toMatch(
      /app\.mount\("#app"\)[\s\S]{0,400}window\.hideLoading\(\)/,
    );
  });

  it("全屏切换区分「不支持」与「被拒绝」，各自给可读提示", () => {
    const navbar = read("layout/components/Navbar.vue");
    expect(navbar).toMatch(/当前浏览器不支持全屏/);
    expect(navbar).toMatch(/浏览器拒绝了全屏请求/);
  });

  it("全屏状态以真实 fullscreenElement 为准（不做乐观赋值）", () => {
    const fs = read("composables/useFullscreen.ts");
    expect(fs).toMatch(/fullscreenElement/);
    // 兼容 Safari 的 webkit 前缀
    expect(fs).toMatch(/webkitRequestFullscreen|webkitFullscreenElement/);
  });
});

// ==================== D-M4 归档确认气泡不断字 ====================
describe("D-M4 归档确认气泡加宽且文案不断字", () => {
  it("归档确认气泡显式加宽（EP 默认 150px 装不下 20 字中文）", () => {
    // 变异：删掉 :width="320" ⇒ 回到 150px 默认宽度 ⇒ 断在「注/入」⇒ 打红
    expect(brandProfileVue).toMatch(/:width="320"/);
  });

  it("气泡挂 popper-class，便于对 teleport 出去的元素设样式", () => {
    expect(brandProfileVue).toMatch(/popper-class="archive-confirm-popper"/);
  });

  it("非 scoped 样式块按 popper-class 禁止 CJK 逐字断行", () => {
    // 变异：去掉 word-break: keep-all ⇒ 中文仍可在任意两字间断开 ⇒ 打红
    expect(brandProfileVue).toMatch(/word-break:\s*keep-all/);
    expect(brandProfileVue).toMatch(
      /\.archive-confirm-popper\s+\.el-popconfirm__main/,
    );
  });

  it("归档文案本身保持完整（「注入」「确定」不被拆开）", () => {
    expect(brandProfileVue).toContain("归档后将不再注入营销生成，确定归档？");
  });
});

// ==================== 交叉门禁：GSCConfig 是纯 JS，禁止混入 TS 语法 ====================
describe("GSCConfig.vue 保持纯 JS（模板语法门禁能过真实构建）", () => {
  it("script setup 不带 lang=ts，因此不得出现泛型/类型标注", () => {
    // 变异：写回 ref<string>("") 或 let summary: string ⇒ vite build 报 PARSE_ERROR
    expect(gscConfigVue).toMatch(/<script setup>/);
    expect(gscConfigVue).not.toMatch(/<script setup lang="ts">/);
    expect(gscConfigVue).not.toMatch(/ref<[A-Za-z]/);
    expect(gscConfigVue).not.toMatch(/querySelector<[A-Za-z]/);
    expect(gscConfigVue).not.toMatch(/let \w+: string/);
  });
});
