<!--
  C-M3：首屏引导骨架。

  Why 需要它：路由表里 Layout 与每个页面都是 `defineLazyView(() => import(...))`，
  vue-router 会在守卫阶段 await 异步 loader，**chunk 没到位就不确认导航**，
  于是 `#app` 里一直是空的——用户看到的是纯空白（弱网/冷缓存可持续数秒），
  直到页面 chunk 落地才「砰」地跳出内容。

  这里在「导航待定且从未渲染过真实页面」时渲染骨架：
  骨架一出现，#app 就有子节点 ⇒ index.html 的 #loading 遮罩立刻淡出，
  视觉上是「骨架 → 内容」而不是「空白 → 内容」。
-->
<template>
  <div class="app-boot-skeleton" data-testid="boot-skeleton" role="status" aria-live="polite">
    <span class="app-boot-skeleton__sr">页面加载中</span>

    <!-- 侧栏骨架 -->
    <div class="app-boot-skeleton__sidebar" aria-hidden="true">
      <div class="app-boot-skeleton__logo"></div>
      <div
        v-for="i in 6"
        :key="`nav-${i}`"
        class="app-boot-skeleton__nav"
      ></div>
    </div>

    <!-- 主区骨架 -->
    <div class="app-boot-skeleton__main" aria-hidden="true">
      <div class="app-boot-skeleton__navbar"></div>
      <div class="app-boot-skeleton__content">
        <div class="app-boot-skeleton__title"></div>
        <div class="app-boot-skeleton__card"></div>
        <div class="app-boot-skeleton__card app-boot-skeleton__card--tall"></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* 只用设计令牌，亮/暗主题自动跟随；不写死颜色 */
.app-boot-skeleton {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--theme-bg-primary, var(--el-bg-color));
}

.app-boot-skeleton__sr {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.app-boot-skeleton__sidebar {
  width: 210px;
  flex: 0 0 210px;
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  border-right: 1px solid var(--el-border-color-lighter);
  background: var(--el-bg-color);
}

.app-boot-skeleton__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.app-boot-skeleton__navbar {
  height: 50px;
  flex: 0 0 50px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.app-boot-skeleton__content {
  flex: 1;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.app-boot-skeleton__logo,
.app-boot-skeleton__nav,
.app-boot-skeleton__title,
.app-boot-skeleton__card {
  border-radius: var(--radius-sm, 8px);
  background: var(--el-fill-color, rgba(144, 147, 153, 0.12));
  position: relative;
  overflow: hidden;
}

/* 统一的流光动画：单一 keyframes，避免多处重复定义 */
.app-boot-skeleton__logo::after,
.app-boot-skeleton__nav::after,
.app-boot-skeleton__title::after,
.app-boot-skeleton__card::after {
  content: "";
  position: absolute;
  inset: 0;
  transform: translateX(-100%);
  background: linear-gradient(
    90deg,
    transparent,
    var(--el-fill-color-blank, rgba(255, 255, 255, 0.55)),
    transparent
  );
  animation: boot-skeleton-shimmer 1.4s ease-in-out infinite;
}

@keyframes boot-skeleton-shimmer {
  100% {
    transform: translateX(100%);
  }
}

@media (prefers-reduced-motion: reduce) {
  .app-boot-skeleton__logo::after,
  .app-boot-skeleton__nav::after,
  .app-boot-skeleton__title::after,
  .app-boot-skeleton__card::after {
    animation: none;
  }
}

.app-boot-skeleton__logo {
  height: 32px;
  width: 132px;
  margin-bottom: 8px;
}

.app-boot-skeleton__nav {
  height: 36px;
}

.app-boot-skeleton__title {
  height: 28px;
  width: 220px;
}

.app-boot-skeleton__card {
  height: 120px;
}

.app-boot-skeleton__card--tall {
  flex: 1;
  min-height: 240px;
}

/* 窄屏隐藏侧栏骨架，与真实布局一致（移动端侧栏是抽屉） */
@media (max-width: 767px) {
  .app-boot-skeleton__sidebar {
    display: none;
  }
}
</style>
