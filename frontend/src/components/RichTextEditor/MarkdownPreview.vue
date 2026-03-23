<template>
  <div ref="previewRef" class="markdown-preview">
    <div class="preview-content" v-html="renderedHtml"></div>
  </div>
</template>

<script setup>
import { createLogger } from "@/utils/logger";
const log = createLogger("MarkdownPreview");
import { ref, computed, watch, onMounted } from "vue";
import MarkdownIt from "markdown-it";
import DOMPurify from "dompurify";
import hljs from "highlight";

// Props
const props = defineProps({
  content: {
    type: String,
    default: "",
  },
  syncScroll: {
    type: Boolean,
    default: true,
  },
});

// Emits
const emit = defineEmits(["scroll"]);

// Refs
const previewRef = ref(null);

// Configure markdown-it with highlight.js
const md = new MarkdownIt({
  html: true,
  linkify: true,
  typographer: true,
  breaks: true,
  highlight: function (str, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(str, { language: lang }).value;
      } catch (__) {}
    }
    return ""; // use external default escaping
  },
});

// Computed
const renderedHtml = computed(() => {
  if (!props.content) return "";

  try {
    const html = md.render(props.content);
    // Sanitize HTML to prevent XSS
    return DOMPurify.sanitize(html, {
      ALLOWED_TAGS: [
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "p",
        "br",
        "strong",
        "em",
        "u",
        "s",
        "a",
        "img",
        "ul",
        "ol",
        "li",
        "blockquote",
        "code",
        "pre",
        "table",
        "thead",
        "tbody",
        "tr",
        "th",
        "td",
        "hr",
        "div",
        "span",
      ],
      ALLOWED_ATTR: [
        "href",
        "src",
        "alt",
        "title",
        "class",
        "target",
        "rel",
        "width",
        "height",
      ],
    });
  } catch (error) {
    log.error("Markdown rendering error:", error);
    return "<p>渲染错误</p>";
  }
});

// Handle scroll
const handleScroll = (event) => {
  if (props.syncScroll) {
    const element = event.target;
    const scrollRatio =
      element.scrollTop / (element.scrollHeight - element.clientHeight);
    emit("scroll", scrollRatio);
  }
};

// Mount
onMounted(() => {
  if (previewRef.value && props.syncScroll) {
    previewRef.value.addEventListener("scroll", handleScroll);
  }
});
</script>

<style scoped>
.markdown-preview {
  height: 100%;
  overflow-y: auto;
  padding: 16px;
  background: var(--preview-bg, #ffffff);
  border: 1px solid var(--preview-border, #e5e7eb);
  border-radius: 8px;
}

.preview-content {
  color: var(--preview-text, #1f2937);
  font-size: 16px;
  line-height: 1.6;
  word-wrap: break-word;
}

/* Headings */
.preview-content :deep(h1) {
  font-size: 2em;
  font-weight: 700;
  margin: 1em 0 0.5em;
  line-height: 1.2;
  border-bottom: 2px solid var(--preview-border, #e5e7eb);
  padding-bottom: 0.3em;
}

.preview-content :deep(h2) {
  font-size: 1.5em;
  font-weight: 700;
  margin: 0.83em 0 0.5em;
  line-height: 1.3;
  border-bottom: 1px solid var(--preview-border, #e5e7eb);
  padding-bottom: 0.3em;
}

.preview-content :deep(h3) {
  font-size: 1.17em;
  font-weight: 700;
  margin: 1em 0 0.5em;
  line-height: 1.4;
}

.preview-content :deep(h4),
.preview-content :deep(h5),
.preview-content :deep(h6) {
  font-weight: 600;
  margin: 1em 0 0.5em;
}

/* Paragraphs */
.preview-content :deep(p) {
  margin: 1em 0;
}

/* Lists */
.preview-content :deep(ul),
.preview-content :deep(ol) {
  padding-left: 2em;
  margin: 1em 0;
}

.preview-content :deep(li) {
  margin: 0.25em 0;
}

/* Code */
.preview-content :deep(code) {
  background-color: var(--code-bg, #f3f4f6);
  padding: 0.2em 0.4em;
  border-radius: 3px;
  font-family: "Courier New", Consolas, Monaco, monospace;
  font-size: 0.9em;
  color: #e83e8c;
}

.preview-content :deep(pre) {
  background-color: var(--code-bg, #f8f9fa);
  padding: 1em;
  border-radius: 6px;
  overflow-x: auto;
  margin: 1em 0;
  border: 1px solid var(--code-border, #e5e7eb);
}

.preview-content :deep(pre code) {
  background: none;
  padding: 0;
  color: inherit;
  font-size: 0.875em;
  font-family: "Courier New", Consolas, Monaco, monospace;
}

/* Highlight.js syntax highlighting in preview */
.preview-content :deep(.hljs) {
  color: #24292e;
  background: transparent;
}

.preview-content :deep(.hljs-comment),
.preview-content :deep(.hljs-quote) {
  color: #6a737d;
  font-style: italic;
}

.preview-content :deep(.hljs-keyword),
.preview-content :deep(.hljs-selector-tag),
.preview-content :deep(.hljs-type) {
  color: #d73a49;
}

.preview-content :deep(.hljs-string),
.preview-content :deep(.hljs-attr) {
  color: #032f62;
}

.preview-content :deep(.hljs-number),
.preview-content :deep(.hljs-literal) {
  color: #005cc5;
}

.preview-content :deep(.hljs-function),
.preview-content :deep(.hljs-title) {
  color: #6f42c1;
}

.preview-content :deep(.hljs-variable),
.preview-content :deep(.hljs-name) {
  color: #e36209;
}

.preview-content :deep(.hljs-tag) {
  color: #22863a;
}

.preview-content :deep(.hljs-built_in),
.preview-content :deep(.hljs-builtin-name) {
  color: #005cc5;
}

/* Blockquote */
.preview-content :deep(blockquote) {
  border-left: 4px solid var(--preview-border, #e5e7eb);
  padding-left: 1em;
  margin: 1em 0;
  color: #6b7280;
  font-style: italic;
}

/* Links */
.preview-content :deep(a) {
  color: #3b82f6;
  text-decoration: underline;
}

.preview-content :deep(a:hover) {
  color: #2563eb;
}

/* Images */
.preview-content :deep(img) {
  max-width: 100%;
  height: auto;
  border-radius: 4px;
  margin: 1em 0;
}

/* Tables */
.preview-content :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 1em 0;
  overflow-x: auto;
  display: block;
}

.preview-content :deep(th),
.preview-content :deep(td) {
  border: 1px solid var(--preview-border, #e5e7eb);
  padding: 8px 12px;
  text-align: left;
}

.preview-content :deep(th) {
  background-color: var(--table-header-bg, #f9fafb);
  font-weight: 600;
}

.preview-content :deep(tr:nth-child(even)) {
  background-color: var(--table-row-bg, #f9fafb);
}

/* Horizontal Rule */
.preview-content :deep(hr) {
  border: none;
  border-top: 2px solid var(--preview-border, #e5e7eb);
  margin: 2em 0;
}

/* Dark theme */
[data-theme="dark"] .markdown-preview {
  --preview-bg: #1f2937;
  --preview-text: #f9fafb;
  --preview-border: #374151;
  --code-bg: #1f2937;
  --code-border: #374151;
  --table-header-bg: #374151;
  --table-row-bg: #1f2937;
}

/* Dark theme syntax highlighting in preview */
[data-theme="dark"] .preview-content :deep(.hljs) {
  color: #e1e4e8;
}

[data-theme="dark"] .preview-content :deep(.hljs-comment),
[data-theme="dark"] .preview-content :deep(.hljs-quote) {
  color: #6a737d;
}

[data-theme="dark"] .preview-content :deep(.hljs-keyword),
[data-theme="dark"] .preview-content :deep(.hljs-selector-tag),
[data-theme="dark"] .preview-content :deep(.hljs-type) {
  color: #f97583;
}

[data-theme="dark"] .preview-content :deep(.hljs-string),
[data-theme="dark"] .preview-content :deep(.hljs-attr) {
  color: #9ecbff;
}

[data-theme="dark"] .preview-content :deep(.hljs-number),
[data-theme="dark"] .preview-content :deep(.hljs-literal) {
  color: #79b8ff;
}

[data-theme="dark"] .preview-content :deep(.hljs-function),
[data-theme="dark"] .preview-content :deep(.hljs-title) {
  color: #b392f0;
}

[data-theme="dark"] .preview-content :deep(.hljs-variable),
[data-theme="dark"] .preview-content :deep(.hljs-name) {
  color: #ffab70;
}

[data-theme="dark"] .preview-content :deep(.hljs-tag) {
  color: #85e89d;
}

[data-theme="dark"] .preview-content :deep(.hljs-built_in),
[data-theme="dark"] .preview-content :deep(.hljs-builtin-name) {
  color: #79b8ff;
}

/* Scrollbar */
.markdown-preview::-webkit-scrollbar {
  width: 8px;
}

.markdown-preview::-webkit-scrollbar-track {
  background: var(--preview-bg, #ffffff);
}

.markdown-preview::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 4px;
}

.markdown-preview::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}
</style>
