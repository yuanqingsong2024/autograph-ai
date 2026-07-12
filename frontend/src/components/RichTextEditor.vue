<template>
  <div class="rich-text-editor">
    <div v-if="editor" class="editor-toolbar">
      <!-- 基础文字排版 -->
      <button 
        @click="editor.chain().focus().toggleBold().run()" 
        :disabled="!editor.can().chain().focus().toggleBold().run()" 
        :class="{ 'is-active': editor.isActive('bold') }">
        加粗
      </button>
      <button 
        @click="editor.chain().focus().toggleItalic().run()" 
        :disabled="!editor.can().chain().focus().toggleItalic().run()" 
        :class="{ 'is-active': editor.isActive('italic') }">
        斜体
      </button>
      <button 
        @click="editor.chain().focus().toggleStrike().run()" 
        :disabled="!editor.can().chain().focus().toggleStrike().run()" 
        :class="{ 'is-active': editor.isActive('strike') }">
        删除线
      </button>
      
      <span class="toolbar-divider"></span>
      
      <!-- 层级结构 -->
      <button 
        @click="editor.chain().focus().toggleHeading({ level: 2 }).run()" 
        :class="{ 'is-active': editor.isActive('heading', { level: 2 }) }">
        H2
      </button>
      <button 
        @click="editor.chain().focus().toggleHeading({ level: 3 }).run()" 
        :class="{ 'is-active': editor.isActive('heading', { level: 3 }) }">
        H3
      </button>
      <button 
        @click="editor.chain().focus().toggleBulletList().run()" 
        :class="{ 'is-active': editor.isActive('bulletList') }">
        无序列表
      </button>
      <button 
        @click="editor.chain().focus().toggleOrderedList().run()" 
        :class="{ 'is-active': editor.isActive('orderedList') }">
        有序列表
      </button>
      <button 
        @click="editor.chain().focus().toggleBlockquote().run()" 
        :class="{ 'is-active': editor.isActive('blockquote') }">
        引用
      </button>
      
      <span class="toolbar-divider"></span>
      
      <!-- 撤销/重做 -->
      <button 
        @click="editor.chain().focus().undo().run()" 
        :disabled="!editor.can().chain().focus().undo().run()">
        撤销
      </button>
      <button 
        @click="editor.chain().focus().redo().run()" 
        :disabled="!editor.can().chain().focus().redo().run()">
        重做
      </button>

      <span class="toolbar-divider"></span>

      <!-- 媒体库接入 -->
      <button 
        @click="mediaLibVisible = true"
        title="插入图片"
      >
        <el-icon><Picture /></el-icon> 插入图片
      </button>
    </div>

    <!-- 气泡菜单 (划词 AI 助手) -->
    <bubble-menu
      v-if="editor"
      :editor="editor"
      :tippy-options="{ duration: 100, placement: 'top' }"
      class="ai-bubble-menu"
    >
      <div v-if="!aiLoading" class="bubble-actions">
        <el-button size="small" type="primary" plain @click="handleAICommand('polish')">
          <el-icon><MagicStick /></el-icon> 润色
        </el-button>
        <el-button size="small" type="success" plain @click="handleAICommand('summarize')">
          <el-icon><Document /></el-icon> 总结
        </el-button>
        <el-button size="small" type="warning" plain @click="handleAICommand('translate')">
          <el-icon><ChatLineRound /></el-icon> 翻译
        </el-button>
        <el-button size="small" type="info" plain @click="editor.chain().focus().toggleBold().run()">
          B
        </el-button>
      </div>
      <div v-else class="bubble-loading">
        <el-icon class="is-loading"><Loading /></el-icon> AI 思考中...
      </div>
    </bubble-menu>

    <!-- 编辑器主体 -->
    <editor-content :editor="editor" class="editor-content-wrapper" />

    <!-- 媒体库抽屉层 -->
    <el-drawer
      v-model="mediaLibVisible"
      title="选择或上传图片"
      direction="rtl"
      size="40%"
      :destroy-on-close="true"
    >
      <MediaLibrary @insert="handleInsertImage" />
    </el-drawer>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, watch, ref } from 'vue'
import { useEditor, EditorContent } from '@tiptap/vue-3'
import { BubbleMenu } from '@tiptap/vue-3/menus'
import StarterKit from '@tiptap/starter-kit'
import Placeholder from '@tiptap/extension-placeholder'
import Image from '@tiptap/extension-image'
import Link from '@tiptap/extension-link'
import { Picture, MagicStick, Document, ChatLineRound, Loading } from '@element-plus/icons-vue'
import MediaLibrary from '@/components/MediaLibrary.vue'
import { ElMessage } from 'element-plus'
import { aiModels } from '@/api/modules/ai'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  },
  readOnly: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue'])

const mediaLibVisible = ref(false)
const aiLoading = ref(false)

const editor = useEditor({
  content: props.modelValue,
  extensions: [
    StarterKit,
    Image,
    Link.configure({
      openOnClick: false,
    }),
    Placeholder.configure({
      placeholder: '在这里输入或生成内容...',
    }),
  ],
  editable: !props.readOnly,
  onUpdate: ({ editor }) => {
    emit('update:modelValue', editor.getHTML())
  },
})

// 处理图片插入
const handleInsertImage = (mediaItem) => {
  if (mediaItem && mediaItem.url) {
    editor.value.chain().focus().setImage({ src: mediaItem.url, alt: mediaItem.filename }).run()
    mediaLibVisible.value = false
  }
}

// 划词 AI 助手核心处理
const handleAICommand = async (commandType) => {
  if (!editor.value) return;
  
  // 获取当前选中的文本
  const { from, to } = editor.value.state.selection;
  const selectedText = editor.value.state.doc.textBetween(from, to, ' ');
  if (!selectedText.trim()) return;

  aiLoading.value = true;
  try {
    let prompt = "";
    if (commandType === 'polish') {
      prompt = `请润色下面这段话，使其更通顺、更有表现力：\n\n${selectedText}`;
    } else if (commandType === 'summarize') {
      prompt = `请总结下面这段话的核心内容：\n\n${selectedText}`;
    } else if (commandType === 'translate') {
      prompt = `请将下面这段话翻译成英文，如果是英文则翻译成中文：\n\n${selectedText}`;
    }

    // 调用通用文本大模型API (需要从配置获取默认模型或给一个通用默认处理)
    const res = await aiModels.generateText({
      prompt: prompt,
      provider: 'openai', // 尽量后备一个
      model: 'gpt-3.5-turbo'
    });

    if (res && res.success && res.data?.content) {
      // 插入或替换到编辑器
      const responseText = res.data.content;
      
      // 有几种插入策略：替换原文本、在下方插入引用
      editor.value.chain().focus()
        .insertContentAt(to, `\n\n> AI: ${responseText}\n\n`) // 追加在后面显示对比
        .run();
        
      ElMessage.success("AI处理完成");
    } else {
      throw new Error(res?.message || "后端无有效返回");
    }
  } catch(e) {
    ElMessage.error(e.message || "AI 指令执行出错，请检查模型配置");
  } finally {
    aiLoading.value = false;
  }
}

// 当外部 v-model 变化，同步到编辑器
watch(() => props.modelValue, (val) => {
  const isSame = editor.value && editor.value.getHTML() === val
  if (!isSame && editor.value) {
    // 记住当前光标位置并更新，防止焦点丢失
    const { from, to } = editor.value.state.selection
    editor.value.commands.setContent(val, false)
  }
})

// 当外部禁用状态变化
watch(() => props.readOnly, (isReadonly) => {
  if (editor.value) {
    editor.value.setOptions({ editable: !isReadonly })
  }
})

onBeforeUnmount(() => {
  if (editor.value) {
    editor.value.destroy()
  }
})
</script>

<style scoped>
.rich-text-editor {
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--el-border-radius-base);
  background-color: var(--el-bg-color);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.editor-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 8px;
  background-color: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-light);
  align-items: center;
}

.editor-toolbar button {
  background: transparent;
  border: 1px solid transparent;
  padding: 4px 8px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  color: var(--el-text-color-regular);
  transition: all 0.2s;
}

.editor-toolbar button:hover:not(:disabled) {
  background-color: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.editor-toolbar button.is-active {
  background-color: var(--el-color-primary-light-8);
  color: var(--el-color-primary);
  font-weight: 500;
}

.editor-toolbar button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.toolbar-divider {
  width: 1px;
  height: 16px;
  background-color: var(--el-border-color-dark);
  margin: 0 4px;
}

.editor-content-wrapper {
  padding: 16px;
  min-height: 300px;
  cursor: text;
}

.editor-content-wrapper :deep(.tiptap) {
  outline: none;
  min-height: 100%;
}

.editor-content-wrapper :deep(.tiptap p.is-editor-empty:first-child::before) {
  content: attr(data-placeholder);
  float: left;
  color: var(--el-text-color-placeholder);
  pointer-events: none;
  height: 0;
}

.editor-content-wrapper :deep(h2) {
  font-size: 1.5em;
  font-weight: 600;
  margin-top: 1.5em;
  margin-bottom: 0.5em;
}

.editor-content-wrapper :deep(h3) {
  font-size: 1.25em;
  font-weight: 600;
  margin-top: 1.2em;
  margin-bottom: 0.5em;
}

.editor-content-wrapper :deep(p) {
  margin-bottom: 1em;
  line-height: 1.6;
}

.editor-content-wrapper :deep(ul),
.editor-content-wrapper :deep(ol) {
  margin-bottom: 1em;
  padding-left: 1.5em;
}

.editor-content-wrapper :deep(blockquote) {
  border-left: 3px solid var(--el-border-color-dark);
  padding-left: 1rem;
  margin-left: 0;
  color: var(--el-text-color-secondary);
}

.editor-content-wrapper :deep(img) {
  max-width: 100%;
  height: auto;
  border-radius: 8px;
  display: block;
  margin: 16px 0;
}

.editor-content-wrapper :deep(img.ProseMirror-selectednode) {
  outline: 3px solid var(--el-color-primary);
  outline-offset: 2px;
}

/* 划词气泡菜单样式 */
.ai-bubble-menu {
  display: flex;
  background-color: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 6px 8px;
  box-shadow: var(--el-box-shadow-light);
  gap: 8px;
  z-index: 100;
}

.bubble-actions {
  display: flex;
  gap: 6px;
}

.bubble-loading {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--el-color-primary);
  font-size: 13px;
  padding: 4px 12px;
}
</style>
