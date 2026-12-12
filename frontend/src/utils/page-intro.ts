/**
 * A-G1：全页淡入「只在首次加载时播放一次」的一次性开关。
 *
 * 走查复验点：每次进入/切换页面，整页文字都会淡入发白约 1 秒
 * （路由过渡 `fade-transform` 0.3s + 概览/分析页入场动画 + 页眉标题入场动画
 * 叠加后接近 1s，首帧文字是半透明的，读起来"发白"）。
 * 要求：去掉全页淡入，**或**只在首次加载时淡入。
 *
 * 这里采用后者，但**不是**加个全局开关把动画关掉了事：
 *   - 只有「本次页面加载（一次 SPA 生命周期）的第一个页面」才返回 true；
 *   - 首次淡入结束后在 `<html>` 上打 `page-intro-played`，CSS 用它把
 *     后续所有入场动画的 `animation` 声明整段关掉（见 page-header.css 与
 *     各页面 `html:not(.page-intro-played)` 前缀）；
 *   - 之后的路由切换不再有任何整页 opacity 过渡。
 *
 * 为什么用模块级变量而不是 sessionStorage：刷新页面 = 一次新的加载，
 * 刷新后应该重新算「首次加载」（这也正是 QA 复验的场景：刷新一次看是否还发白）。
 * sessionStorage 会跨刷新记住，导致刷新后仍然不淡入 —— 掩盖问题。
 */

let played = false;

/** 首次加载（本次页面生命周期内的第一次导航）是否还没播过入场动画。 */
export function isFirstPageLoad(): boolean {
  return !played;
}

/** 标记入场动画已播过；之后所有整页淡入都应跳过。 */
export function markPageIntroPlayed(): void {
  played = true;
}

/**
 * 取用一次「首次加载」机会：第一次调用返回 true 并立刻置为已播，
 * 之后一律返回 false。供路由守卫 / 布局组件使用。
 */
export function consumeFirstPageLoad(): boolean {
  if (played) return false;
  played = true;
  return true;
}

/** 仅供测试与热更新复位使用。 */
export function resetPageIntroState(): void {
  played = false;
}
