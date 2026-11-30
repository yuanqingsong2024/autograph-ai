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
 * 正文原文来自 pm 交付的 Markdown：权威源副本在
 * `src/content/legal/pm-source/privacy-policy.md`（已入库），
 * 渲染用副本是同目录的 `privacy-policy.md`，二者必须逐字一致
 * （由 `src/views/__tests__/legalDocs.spec.ts` 守护）。
 * 前端只做渲染，不改写、不截断 —— 11 个章节全量呈现。
 * 末尾「待人工确认项」属内部清单，渲染层剔除；
 * 首部版本行由页面元信息栏统一呈现（避免同一信息重复两遍）。
 */
import source from "@/content/legal/privacy-policy.md?raw";
import LegalPage from "./LegalPage.vue";
import {
  parseLegalDocMeta,
  renderLegalMarkdown,
  stripInternalSections,
  stripLeadingMetaLines,
} from "./legal-content";

const meta = parseLegalDocMeta(source);
const html = renderLegalMarkdown(
  stripInternalSections(stripLeadingMetaLines(source)),
);
</script>
