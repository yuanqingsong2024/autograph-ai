<template>
  <!--
    法务文档通用外壳（用户协议 / 隐私政策共用）。
    为什么独立成一个页面而不是塞进 Layout：这类页面必须**未登录可直接访问**
    （用户注册前就要能读），套 Layout 会带上侧边栏并隐含「已登录」语义。

    ⛔ 与 frontend/index.html 的 SPA 兜底块（「应用加载失败」）无任何关系：
    那块只在 JS 加载失败时显示，本组件不引用其文案。
  -->
  <div class="legal-page">
    <header class="legal-topbar">
      <div class="legal-topbar-inner">
        <a
          class="legal-back"
          href="/login"
          data-testid="legal-back-login"
          aria-label="返回登录页"
        >
          <span class="legal-back-ico" aria-hidden="true">←</span>
          返回登录页
        </a>
        <span class="legal-brand" aria-hidden="true">Autograph.ai</span>
        <a class="legal-alt" :href="altTo" data-testid="legal-alt-link">
          {{ altLabel }}
        </a>
      </div>
    </header>

    <main class="legal-main">
      <article class="legal-article" data-testid="legal-article">
        <!-- A-4：版本号与生效日期（取自 pm 文档，不前端编造） -->
        <p class="legal-meta" data-testid="legal-meta">
          <span class="legal-meta-item">
            版本号：<strong data-testid="legal-version">{{ version }}</strong>
          </span>
          <span class="legal-meta-dot" aria-hidden="true">·</span>
          <span class="legal-meta-item">
            生效日期：<strong data-testid="legal-effective">{{ effectiveDate }}</strong>
          </span>
        </p>

        <!--
          正文由 pm 交付的 Markdown 渲染而来（markdown-it html:false + DOMPurify 白名单），
          11 个章节全量渲染，不做任何截断/摘要。
        -->
        <div class="legal-prose" data-testid="legal-prose" v-html="html"></div>

        <footer class="legal-foot">
          <a class="legal-foot-link" :href="altTo" data-testid="legal-alt-link-bottom">
            {{ altLabel }}
          </a>
          <a class="legal-foot-link" href="/login" data-testid="legal-back-login-bottom">
            返回登录页
          </a>
        </footer>
      </article>
    </main>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  /** 已消毒的正文 HTML */
  html: string;
  /** 版本号（来自文档正文） */
  version: string;
  /** 生效日期（来自文档正文） */
  effectiveDate: string;
  /** 另一份文档路径（/terms 或 /privacy） */
  altTo: string;
  /** 另一份文档的链接文案 */
  altLabel: string;
}>();
</script>

<style scoped>
.legal-page {
  min-height: 100vh;
  background: #f7f8fa;
  color: #1f2937;
  /* 兜底：任何超长串（URL/邮箱）都不得把移动端撑出横向滚动条 */
  overflow-x: hidden;
}

.legal-topbar {
  position: sticky;
  top: 0;
  z-index: 10;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid #e6ebf3;
}

.legal-topbar-inner {
  display: flex;
  align-items: center;
  gap: 16px;
  max-width: 1120px;
  margin: 0 auto;
  padding: 12px 24px;
}

.legal-back,
.legal-alt {
  font-size: 14px;
  color: #4c63d2;
  text-decoration: none;
  white-space: nowrap;
}

.legal-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.legal-back:hover,
.legal-alt:hover {
  text-decoration: underline;
}

.legal-back-ico {
  font-size: 15px;
  line-height: 1;
}

.legal-brand {
  margin-left: auto;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.04em;
  color: #6b7280;
}

.legal-main {
  max-width: 1120px;
  margin: 0 auto;
  padding: 32px 24px 56px;
}

/* A-5：正文最大宽度限制在 720–820px 之间（取 780px） */
.legal-article {
  max-width: 780px;
  margin: 0 auto;
  background: #ffffff;
  border: 1px solid #e6ebf3;
  border-radius: 14px;
  padding: 36px 40px 28px;
  box-shadow: 0 18px 40px -32px rgba(60, 54, 107, 0.32);
}

.legal-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin: 0 0 20px;
  padding: 10px 14px;
  font-size: 13px;
  color: #475569;
  background: #f2f4fe;
  border-radius: 10px;
}

.legal-meta-item strong {
  font-weight: 600;
  color: #1f2937;
}

.legal-meta-dot {
  color: #9aa4b2;
}

/* ── 正文排版（A-5）──────────────────────────────────────────────── */
.legal-prose {
  font-size: 15px;
  line-height: 1.8;
  color: #1f2937;
  /* 长英文/URL 断行，移动端不横向溢出 */
  overflow-wrap: anywhere;
  word-break: break-word;
}

.legal-prose :deep(h1) {
  margin: 0 0 18px;
  font-size: 26px;
  line-height: 1.35;
  font-weight: 700;
  color: #111827;
  letter-spacing: 0.01em;
}

.legal-prose :deep(h2) {
  margin: 34px 0 12px;
  padding-left: 10px;
  border-left: 3px solid #667eea;
  font-size: 19px;
  line-height: 1.4;
  font-weight: 700;
  color: #111827;
}

.legal-prose :deep(h3) {
  margin: 22px 0 8px;
  font-size: 16px;
  font-weight: 600;
  color: #1f2937;
}

.legal-prose :deep(h4),
.legal-prose :deep(h5),
.legal-prose :deep(h6) {
  margin: 18px 0 8px;
  font-size: 15px;
  font-weight: 600;
  color: #374151;
}

.legal-prose :deep(p) {
  margin: 0 0 14px;
}

.legal-prose :deep(ul),
.legal-prose :deep(ol) {
  margin: 0 0 14px;
  padding-left: 1.6em;
}

.legal-prose :deep(li) {
  margin: 6px 0;
}

.legal-prose :deep(li > ul),
.legal-prose :deep(li > ol) {
  margin: 6px 0 2px;
}

.legal-prose :deep(strong) {
  font-weight: 600;
  color: #111827;
}

.legal-prose :deep(a) {
  color: #4c63d2;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.legal-prose :deep(blockquote) {
  margin: 0 0 14px;
  padding: 10px 14px;
  border-left: 3px solid #cbd2fb;
  background: #f8f9ff;
  border-radius: 0 8px 8px 0;
  color: #475569;
}

.legal-prose :deep(code) {
  padding: 1px 5px;
  border-radius: 4px;
  background: #f2f4fe;
  font-family: "SFMono-Regular", Consolas, Monaco, monospace;
  font-size: 0.92em;
}

.legal-prose :deep(pre) {
  margin: 0 0 14px;
  padding: 14px 16px;
  border-radius: 10px;
  background: #f8f9ff;
  overflow-x: auto;
}

.legal-prose :deep(pre code) {
  padding: 0;
  background: none;
}

.legal-prose :deep(hr) {
  margin: 28px 0;
  border: none;
  border-top: 1px solid #e6ebf3;
}

/* 表格：宽表格在自己的容器里滚动，不把页面撑宽 */
.legal-prose :deep(table) {
  display: block;
  width: 100%;
  margin: 0 0 16px;
  border-collapse: collapse;
  overflow-x: auto;
  font-size: 14px;
}

.legal-prose :deep(th),
.legal-prose :deep(td) {
  padding: 8px 12px;
  border: 1px solid #e6ebf3;
  text-align: left;
  vertical-align: top;
}

.legal-prose :deep(th) {
  background: #f2f4fe;
  font-weight: 600;
}

.legal-prose :deep(img) {
  max-width: 100%;
  height: auto;
}

.legal-foot {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  margin-top: 32px;
  padding-top: 20px;
  border-top: 1px solid #e6ebf3;
}

.legal-foot-link {
  font-size: 14px;
  color: #4c63d2;
  text-decoration: none;
}

.legal-foot-link:hover {
  text-decoration: underline;
}

/* ── 移动端：不横向溢出、留白收紧 ─────────────────────────────────── */
@media (max-width: 640px) {
  .legal-topbar-inner {
    padding: 10px 14px;
    gap: 10px;
  }

  .legal-brand {
    display: none;
  }

  .legal-alt {
    margin-left: auto;
  }

  .legal-main {
    padding: 16px 12px 40px;
  }

  .legal-article {
    padding: 22px 16px 20px;
    border-radius: 12px;
  }

  .legal-prose {
    font-size: 15px;
  }

  .legal-prose :deep(h1) {
    font-size: 22px;
  }

  .legal-prose :deep(h2) {
    font-size: 17px;
  }
}

/* ── 暗色主题 ────────────────────────────────────────────────────── */
:global([data-theme="dark"]) .legal-page,
:global(.dark) .legal-page {
  background: #14161c;
  color: #e5e7eb;
}

:global([data-theme="dark"]) .legal-topbar,
:global(.dark) .legal-topbar {
  background: rgba(20, 22, 28, 0.92);
  border-bottom-color: #2a2f3a;
}

:global([data-theme="dark"]) .legal-article,
:global(.dark) .legal-article {
  background: #1b1f27;
  border-color: #2a2f3a;
}

:global([data-theme="dark"]) .legal-meta,
:global([data-theme="dark"]) .legal-prose code,
:global([data-theme="dark"]) .legal-prose pre,
:global([data-theme="dark"]) .legal-prose th,
:global(.dark) .legal-meta,
:global(.dark) .legal-prose code,
:global(.dark) .legal-prose pre,
:global(.dark) .legal-prose th {
  background: #232833;
}

:global([data-theme="dark"]) .legal-prose,
:global([data-theme="dark"]) .legal-prose h1,
:global([data-theme="dark"]) .legal-prose h2,
:global([data-theme="dark"]) .legal-prose strong,
:global(.dark) .legal-prose,
:global(.dark) .legal-prose h1,
:global(.dark) .legal-prose h2,
:global(.dark) .legal-prose strong {
  color: #e5e7eb;
}

:global([data-theme="dark"]) .legal-prose blockquote,
:global(.dark) .legal-prose blockquote {
  background: #232833;
  color: #cbd5e1;
}
</style>
