<template>
  <LegalPage
    :html="html"
    :version="meta.version"
    :effective-date="meta.effectiveDate"
    alt-to="/terms"
    alt-label="查看《用户协议》"
  />
</template>

<script setup lang="ts">
/**
 * 隐私政策页（/privacy）。
 *
 * 正文原文来自 pm 交付的 Markdown（workspace/t_pm_legal_docs/privacy-policy.md），
 * 前端只做渲染，不改写、不截断 —— 11 个章节全量呈现。
 * 末尾「待人工确认项」同用户协议页，属内部清单，渲染层剔除。
 */
import source from "@/content/legal/privacy-policy.md?raw";
import LegalPage from "./LegalPage.vue";
import {
  parseLegalDocMeta,
  renderLegalMarkdown,
  stripInternalSections,
} from "./legal-content";

const meta = parseLegalDocMeta(source);
const html = renderLegalMarkdown(stripInternalSections(source));
</script>
