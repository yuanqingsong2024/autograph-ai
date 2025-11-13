<template>
  <div class="rich-text-editor" :class="{ 'is-fullscreen': isFullscreen }">
    <!-- View Mode Toolbar -->
    <div class="view-toolbar">
      <div class="view-mode-buttons">
        <button
          :class="{ active: viewMode === 'edit' }"
          title="编辑模式"
          @click="viewMode = 'edit'"
        >
          编辑
        </button>
        <button
          :class="{ active: viewMode === 'preview' }"
          title="预览模式"
          @click="viewMode = 'preview'"
        >
          预览
        </button>
        <button
          :class="{ active: viewMode === 'split' }"
          title="分屏模式"
          @click="viewMode = 'split'"
        >
          分屏
        </button>
      </div>
    </div>

    <!-- Editor and Preview Container -->
    <div class="editor-preview-container" :class="`mode-${viewMode}`">
      <!-- Editor -->
      <div
        v-show="viewMode === 'edit' || viewMode === 'split'"
        class="editor-panel"
      >
        <editor-content :editor="editor" class="editor-content" />
      </div>

      <!-- Preview -->
      <div
        v-show="viewMode === 'preview' || viewMode === 'split'"
        class="preview-panel"
      >
        <MarkdownPreview
          :content="markdownContent"
          :sync-scroll="viewMode === 'split'"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from "vue";
import { useEditor, EditorContent } from "@tiptap/vue-3";
import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import CharacterCount from "@tiptap/extension-character-count";
import CodeBlockLowlight from "@tiptap/extension-code-block-lowlight";
import Image from "@tiptap/extension-image";
import Table from "@tiptap/extension-table";
import TableRow from "@tiptap/extension-table-row";
import TableHeader from "@tiptap/extension-table-header";
import TableCell from "@tiptap/extension-table-cell";
import { lowlight } from "lowlight";
import TurndownService from "turndown";
import MarkdownPreview from "./MarkdownPreview.vue";

// Import common languages for code highlighting
import javascript from "highlight.js/lib/languages/javascript";
import typescript from "highlight.js/lib/languages/typescript";
import python from "highlight.js/lib/languages/python";
import java from "highlight.js/lib/languages/java";
import cpp from "highlight.js/lib/languages/cpp";
import go from "highlight.js/lib/languages/go";
import rust from "highlight.js/lib/languages/rust";
import php from "highlight.js/lib/languages/php";
import ruby from "highlight.js/lib/languages/ruby";
import csharp from "highlight.js/lib/languages/csharp";
import sql from "highlight.js/lib/languages/sql";
import bash from "highlight.js/lib/languages/bash";
import json from "highlight.js/lib/languages/json";
import yaml from "highlight.js/lib/languages/yaml";
import xml from "highlight.js/lib/languages/xml";
import css from "highlight.js/lib/languages/css";
import scss from "highlight.js/lib/languages/scss";
import markdown from "highlight.js/lib/languages/markdown";

// Register languages
lowlight.registerLanguage("javascript", javascript);
lowlight.registerLanguage("js", javascript);
lowlight.registerLanguage("typescript", typescript);
lowlight.registerLanguage("ts", typescript);
lowlight.registerLanguage("python", python);
lowlight.registerLanguage("py", python);
lowlight.registerLanguage("java", java);
lowlight.registerLanguage("cpp", cpp);
lowlight.registerLanguage("c++", cpp);
lowlight.registerLanguage("go", go);
lowlight.registerLanguage("rust", rust);
lowlight.registerLanguage("php", php);
lowlight.registerLanguage("ruby", ruby);
lowlight.registerLanguage("rb", ruby);
lowlight.registerLanguage("csharp", csharp);
lowlight.registerLanguage("cs", csharp);
lowlight.registerLanguage("sql", sql);
lowlight.registerLanguage("bash", bash);
lowlight.registerLanguage("sh", bash);
lowlight.registerLanguage("json", json);
lowlight.registerLanguage("yaml", yaml);
lowlight.registerLanguage("yml", yaml);
lowlight.registerLanguage("xml", xml);
lowlight.registerLanguage("html", xml);
lowlight.registerLanguage("css", css);
lowlight.registerLanguage("scss", scss);
lowlight.registerLanguage("markdown", markdown);
lowlight.registerLanguage("md", markdown);

// Props
const props = defineProps({
  modelValue: {
    type: String,
    default: "",
  },
  placeholder: {
    type: String,
    default: "开始写作...",
  },
  readonly: {
    type: Boolean,
    default: false,
  },
  maxLength: {
    type: Number,
    default: 100000,
  },
});

// Emits
const emit = defineEmits(["update:modelValue", "change", "focus", "blur"]);

// State
const isFullscreen = ref(false);
const viewMode = ref("edit"); // 'edit', 'preview', 'split'

// Turndown service for HTML to Markdown conversion
const turndownService = new TurndownService({
  headingStyle: "atx",
  codeBlockStyle: "fenced",
  bulletListMarker: "-",
});

// Computed
const markdownContent = computed(() => {
  if (!editor.value) return "";
  const html = editor.value.getHTML();
  try {
    return turndownService.turndown(html);
  } catch (error) {
    console.error("HTML to Markdown conversion error:", error);
    return html;
  }
});

// Editor instance
const editor = useEditor({
  content: props.modelValue,
  editable: !props.readonly,
  extensions: [
    StarterKit.configure({
      codeBlock: false, // Disable default code block to use CodeBlockLowlight
    }),
    CodeBlockLowlight.configure({
      lowlight,
      defaultLanguage: "javascript",
    }),
    Image.configure({
      inline: true,
      allowBase64: true,
      HTMLAttributes: {
        class: "editor-image",
      },
    }),
    Table.configure({
      resizable: true,
      HTMLAttributes: {
        class: "editor-table",
      },
    }),
    TableRow,
    TableHeader,
    TableCell,
    Placeholder.configure({
      placeholder: props.placeholder,
    }),
    CharacterCount.configure({
      limit: props.maxLength,
    }),
  ],
  onUpdate: ({ editor }) => {
    const html = editor.getHTML();
    emit("update:modelValue", html);
    emit("change", html);
  },
  onFocus: () => {
    emit("focus");
  },
  onBlur: () => {
    emit("blur");
  },
});

// Watch for external changes
watch(
  () => props.modelValue,
  (value) => {
    if (editor.value && value !== editor.value.getHTML()) {
      editor.value.commands.setContent(value, false);
    }
  },
);

// Watch readonly prop
watch(
  () => props.readonly,
  (value) => {
    if (editor.value) {
      editor.value.setEditable(!value);
    }
  },
);

// Cleanup
onBeforeUnmount(() => {
  if (editor.value) {
    editor.value.destroy();
  }
});
</script>

<style scoped>
.rich-text-editor {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--editor-bg, #ffffff);
  border: 1px solid var(--editor-border, #e5e7eb);
  border-radius: 8px;
  overflow: hidden;
}

/* View Toolbar */
.view-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-bottom: 1px solid var(--editor-border, #e5e7eb);
  background: var(--toolbar-bg, #f9fafb);
}

.view-mode-buttons {
  display: flex;
  gap: 4px;
}

.view-mode-buttons button {
  padding: 6px 12px;
  border: 1px solid var(--editor-border, #e5e7eb);
  background: var(--editor-bg, #ffffff);
  color: var(--editor-text, #1f2937);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.view-mode-buttons button:hover {
  background: var(--toolbar-hover, #f3f4f6);
}

.view-mode-buttons button.active {
  background: #3b82f6;
  color: #ffffff;
  border-color: #3b82f6;
}

/* Editor and Preview Container */
.editor-preview-container {
  display: flex;
  flex: 1;
  overflow: hidden;
}

.editor-preview-container.mode-edit .editor-panel {
  width: 100%;
}

.editor-preview-container.mode-preview .preview-panel {
  width: 100%;
}

.editor-preview-container.mode-split .editor-panel,
.editor-preview-container.mode-split .preview-panel {
  width: 50%;
}

.editor-panel,
.preview-panel {
  overflow: hidden;
}

.editor-panel {
  border-right: 1px solid var(--editor-border, #e5e7eb);
}

.rich-text-editor.is-fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 9999;
  border-radius: 0;
}

.editor-content {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

/* Editor styles */
:deep(.ProseMirror) {
  outline: none;
  min-height: 200px;
  color: var(--editor-text, #1f2937);
  font-size: 16px;
  line-height: 1.6;
}

:deep(.ProseMirror p.is-editor-empty:first-child::before) {
  content: attr(data-placeholder);
  float: left;
  color: #adb5bd;
  pointer-events: none;
  height: 0;
}

/* Heading styles */
:deep(.ProseMirror h1) {
  font-size: 2em;
  font-weight: 700;
  margin: 1em 0 0.5em;
  line-height: 1.2;
}

:deep(.ProseMirror h2) {
  font-size: 1.5em;
  font-weight: 700;
  margin: 0.83em 0 0.5em;
  line-height: 1.3;
}

:deep(.ProseMirror h3) {
  font-size: 1.17em;
  font-weight: 700;
  margin: 1em 0 0.5em;
  line-height: 1.4;
}

/* List styles */
:deep(.ProseMirror ul),
:deep(.ProseMirror ol) {
  padding-left: 1.5em;
  margin: 1em 0;
}

:deep(.ProseMirror li) {
  margin: 0.25em 0;
}

/* Code styles */
:deep(.ProseMirror code) {
  background-color: var(--code-bg, #f3f4f6);
  padding: 0.2em 0.4em;
  border-radius: 3px;
  font-family: "Courier New", Consolas, Monaco, monospace;
  font-size: 0.9em;
  color: #e83e8c;
}

:deep(.ProseMirror pre) {
  background-color: var(--code-bg, #f8f9fa);
  padding: 1em;
  border-radius: 6px;
  overflow-x: auto;
  margin: 1em 0;
  border: 1px solid var(--code-border, #e5e7eb);
  position: relative;
}

:deep(.ProseMirror pre code) {
  background: none;
  padding: 0;
  font-size: 0.875em;
  color: inherit;
  font-family: "Courier New", Consolas, Monaco, monospace;
}

/* Highlight.js syntax highlighting */
:deep(.hljs) {
  color: #24292e;
  background: transparent;
}

:deep(.hljs-comment),
:deep(.hljs-quote) {
  color: #6a737d;
  font-style: italic;
}

:deep(.hljs-keyword),
:deep(.hljs-selector-tag),
:deep(.hljs-type) {
  color: #d73a49;
}

:deep(.hljs-string),
:deep(.hljs-attr) {
  color: #032f62;
}

:deep(.hljs-number),
:deep(.hljs-literal) {
  color: #005cc5;
}

:deep(.hljs-function),
:deep(.hljs-title) {
  color: #6f42c1;
}

:deep(.hljs-variable),
:deep(.hljs-name) {
  color: #e36209;
}

:deep(.hljs-tag) {
  color: #22863a;
}

:deep(.hljs-built_in),
:deep(.hljs-builtin-name) {
  color: #005cc5;
}

/* Blockquote styles */
:deep(.ProseMirror blockquote) {
  border-left: 4px solid var(--editor-border, #e5e7eb);
  padding-left: 1em;
  margin: 1em 0;
  color: #6b7280;
  font-style: italic;
}

/* Link styles */
:deep(.ProseMirror a) {
  color: #3b82f6;
  text-decoration: underline;
  cursor: pointer;
}

:deep(.ProseMirror a:hover) {
  color: #2563eb;
}

/* Table styles */
:deep(.ProseMirror .editor-table) {
  border-collapse: collapse;
  table-layout: fixed;
  width: 100%;
  margin: 1em 0;
  overflow: hidden;
}

:deep(.ProseMirror .editor-table td),
:deep(.ProseMirror .editor-table th) {
  min-width: 1em;
  border: 1px solid var(--editor-border, #e5e7eb);
  padding: 8px 12px;
  vertical-align: top;
  box-sizing: border-box;
  position: relative;
}

:deep(.ProseMirror .editor-table th) {
  font-weight: 600;
  text-align: left;
  background-color: var(--table-header-bg, #f9fafb);
}

:deep(.ProseMirror .editor-table .selectedCell) {
  background-color: var(--table-selected-bg, #dbeafe);
}

:deep(.ProseMirror .editor-table .column-resize-handle) {
  position: absolute;
  right: -2px;
  top: 0;
  bottom: 0;
  width: 4px;
  background-color: #3b82f6;
  pointer-events: none;
}

:deep(.ProseMirror .editor-table p) {
  margin: 0;
}

/* Image styles */
:deep(.ProseMirror .editor-image) {
  max-width: 100%;
  height: auto;
  border-radius: 4px;
  margin: 1em 0;
  cursor: pointer;
  transition: all 0.2s;
}

:deep(.ProseMirror .editor-image:hover) {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

:deep(.ProseMirror .editor-image.ProseMirror-selectednode) {
  outline: 2px solid #3b82f6;
  outline-offset: 2px;
}

/* Selection styles */
:deep(.ProseMirror ::selection) {
  background-color: var(--editor-selection, #dbeafe);
}

/* Dark theme support */
[data-theme="dark"] .rich-text-editor {
  --editor-bg: #1f2937;
  --editor-text: #f9fafb;
  --editor-border: #374151;
  --editor-selection: #1e40af;
  --code-bg: #1f2937;
  --code-border: #374151;
  --table-header-bg: #374151;
  --table-selected-bg: #1e40af;
}

/* Dark theme syntax highlighting */
[data-theme="dark"] :deep(.hljs) {
  color: #e1e4e8;
}

[data-theme="dark"] :deep(.hljs-comment),
[data-theme="dark"] :deep(.hljs-quote) {
  color: #6a737d;
}

[data-theme="dark"] :deep(.hljs-keyword),
[data-theme="dark"] :deep(.hljs-selector-tag),
[data-theme="dark"] :deep(.hljs-type) {
  color: #f97583;
}

[data-theme="dark"] :deep(.hljs-string),
[data-theme="dark"] :deep(.hljs-attr) {
  color: #9ecbff;
}

[data-theme="dark"] :deep(.hljs-number),
[data-theme="dark"] :deep(.hljs-literal) {
  color: #79b8ff;
}

[data-theme="dark"] :deep(.hljs-function),
[data-theme="dark"] :deep(.hljs-title) {
  color: #b392f0;
}

[data-theme="dark"] :deep(.hljs-variable),
[data-theme="dark"] :deep(.hljs-name) {
  color: #ffab70;
}

[data-theme="dark"] :deep(.hljs-tag) {
  color: #85e89d;
}

[data-theme="dark"] :deep(.hljs-built_in),
[data-theme="dark"] :deep(.hljs-builtin-name) {
  color: #79b8ff;
}
</style>
