<template>
  <div class="markdown-renderer" v-html="renderedContent" />
</template>

<script setup lang="ts">
import { computed } from 'vue'

interface MarkdownRendererProps {
  content: string
  escape?: boolean
}

const props = withDefaults(defineProps<MarkdownRendererProps>(), {
  escape: false
})

const renderedContent = computed(() => {
  if (!props.content) return ''

  let text = props.content

  // 如果启用了转义
  if (props.escape) {
    text = escapeHtml(text)
  }

  // 简单的 Markdown 渲染
  text = renderBold(text)
  text = renderItalic(text)
  text = renderCode(text)
  text = renderLinks(text)
  text = renderLineBreaks(text)
  text = renderLists(text)

  return text
})

function escapeHtml(text: string): string {
  const htmlEntities: Record<string, string> = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  }
  return text.replace(/[&<>"']/g, char => htmlEntities[char])
}

function renderBold(text: string): string {
  // **bold** 或 __bold__
  return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/__(.+?)__/g, '<strong>$1</strong>')
}

function renderItalic(text: string): string {
  // *italic* 或 _italic_
  return text.replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/_(.+?)_/g, '<em>$1</em>')
}

function renderCode(text: string): string {
  // `code`
  return text.replace(/`([^`]+)`/g, '<code>$1</code>')
}

function renderLinks(text: string): string {
  // [text](url)
  return text.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
}

function renderLineBreaks(text: string): string {
  return text.replace(/\n/g, '<br>')
}

function renderLists(text: string): string {
  // - item
  const lines = text.split('<br>')
  let inList = false
  let result: string[] = []

  for (const line of lines) {
    if (line.match(/^- /)) {
      if (!inList) {
        result.push('<ul>')
        inList = true
      }
      result.push(`<li>${line.replace(/^- /, '')}</li>`)
    } else {
      if (inList) {
        result.push('</ul>')
        inList = false
      }
      result.push(line)
    }
  }

  if (inList) {
    result.push('</ul>')
  }

  return result.join('<br>')
}
</script>

<style scoped>
.markdown-renderer {
  line-height: 1.6;
  color: #303133;
}

.markdown-renderer :deep(strong) {
  font-weight: 600;
}

.markdown-renderer :deep(em) {
  font-style: italic;
}

.markdown-renderer :deep(code) {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
  font-size: 0.9em;
}

.markdown-renderer :deep(a) {
  color: #6366f1;
  text-decoration: none;
}

.markdown-renderer :deep(a:hover) {
  text-decoration: underline;
}

.markdown-renderer :deep(ul) {
  margin: 8px 0;
  padding-left: 20px;
}

.markdown-renderer :deep(li) {
  margin: 4px 0;
}
</style>
