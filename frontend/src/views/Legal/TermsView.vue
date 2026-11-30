<template>
  <LegalPage
    :html="html"
    :version="meta.version"
    :effective-date="meta.effectiveDate"
    alt-to="/privacy"
    alt-label="查看《隐私政策》"
  />
</template>

<script setup lang="ts">
/**
 * 用户协议页（/terms）。
 *
 * 正文**原文来自 pm 交付**的 Markdown，权威源副本在
 * `src/content/legal/pm-source/user-agreement.md`（已入库），
 * 渲染用副本是同目录的 `user-agreement.md`，二者必须逐字一致
 * （由 `src/views/__tests__/legalDocs.spec.ts` 守护）。
 * 前端只做渲染，不改写、不截断、不摘要 —— 11 个章节必须全量呈现。
 * 内容文件放在 src/content/legal/ 下，通过 `?raw` 原样引入，
 * 好处是「协议正文」与「渲染代码」分离：法务改文案不需要碰 .vue。
 * 目录内的权威源/渲染副本分工见 `src/content/legal/README.md`。
 *
 * 仅有的两处渲染层处理（内容文件本身保持 pm 原文）：
 * 1. stripLeadingMetaLines：正文首部的「版本号 / 生效日期」两行由页面顶部
 *    元信息栏统一呈现，避免同一信息在页面上出现两遍（浏览器实测重复）。
 * 2. stripInternalSections：末尾「待人工确认项（发布前需业务方补齐）」属内部
 *    checklist（写着后端尚未实现的能力），不对外披露。
 */
import source from "@/content/legal/user-agreement.md?raw";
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
