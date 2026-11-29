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
 * 正文**原文来自 pm 交付**的 Markdown（workspace/t_pm_legal_docs/user-agreement.md），
 * 前端只做渲染，不改写、不截断、不摘要 —— 11 个章节必须全量呈现。
 * 内容文件放在 src/content/legal/ 下，通过 `?raw` 原样引入，
 * 好处是「协议正文」与「渲染代码」分离：法务改文案不需要碰 .vue。
 *
 * 唯一的剔除动作：文档末尾的「待人工确认项（发布前需业务方补齐）」
 * 属内部 checklist（写着后端尚未实现的能力清单），不对外披露，
 * 由 stripInternalSections 在渲染层去掉，内容文件本身保持原样。
 */
import source from "@/content/legal/user-agreement.md?raw";
import LegalPage from "./LegalPage.vue";
import {
  parseLegalDocMeta,
  renderLegalMarkdown,
  stripInternalSections,
} from "./legal-content";

const meta = parseLegalDocMeta(source);
const html = renderLegalMarkdown(stripInternalSections(source));
</script>
