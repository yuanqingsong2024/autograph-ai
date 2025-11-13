<template>
  <div class="editor-test-page">
    <div class="page-header">
      <h1>富文本编辑器测试</h1>
      <p>测试 TipTap 编辑器集成和 Markdown 预览</p>
    </div>

    <div class="editor-container">
      <RichTextEditor
        v-model="content"
        placeholder="开始输入内容...支持编辑、预览和分屏模式"
        @change="handleChange"
      />
    </div>

    <div class="info-panel">
      <div class="info-card">
        <h3>功能说明</h3>
        <ul>
          <li>✅ 编辑模式：纯编辑器视图</li>
          <li>✅ 预览模式：Markdown 渲染预览</li>
          <li>✅ 分屏模式：编辑和预览并排显示</li>
          <li>✅ 代码高亮：支持 20+ 编程语言</li>
          <li>✅ 表格编辑：支持表格插入和编辑</li>
          <li>✅ 图片支持：支持图片插入和显示</li>
          <li>✅ 支持标题、列表、代码、引用等格式</li>
          <li>✅ 明暗主题自动适配</li>
          <li>✅ 语法高亮：JavaScript、Python、CSS 等</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { RichTextEditor } from "@/components/RichTextEditor";

const content = ref(`<h1>欢迎使用富文本编辑器！</h1>
<p>这是一个功能强大的富文本编辑器，支持多种格式和实时预览。</p>
<h2>主要功能</h2>
<ul>
<li>富文本编辑</li>
<li>Markdown 实时预览</li>
<li>代码高亮显示</li>
<li>多种视图模式</li>
</ul>
<h3>JavaScript 代码示例</h3>
<pre><code class="language-javascript">// JavaScript 示例
const greeting = 'Hello, World!';
function sayHello(name) {
  console.log(\`\${greeting} \${name}\`);
  return true;
}
// 调用函数
sayHello('Developer');</code></pre>
<h3>Python 代码示例</h3>
<pre><code class="language-python"># Python 示例
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
# 计算斐波那契数列
for i in range(10):
    print(f"F({i}) = {fibonacci(i)}")</code></pre>
<h3>CSS 样式示例</h3>
<pre><code class="language-css">/* CSS 示例 */
.code-highlight {
  background: #f8f9fa;
  border: 1px solid #e9ecef;
  border-radius: 0.375rem;
  padding: 1rem;
  font-family: 'Courier New', monospace;
}
.syntax-keyword {
  color: #d73a49;
  font-weight: bold;
}</code></pre>
<h3>表格示例</h3>
<table class="editor-table">
<thead>
<tr>
<th>功能</th>
<th>状态</th>
<th>说明</th>
</tr>
</thead>
<tbody>
<tr>
<td>富文本编辑</td>
<td>✅ 已完成</td>
<td>支持标题、列表、引用等格式</td>
</tr>
<tr>
<td>代码高亮</td>
<td>✅ 已完成</td>
<td>支持 20+ 种编程语言</td>
</tr>
<tr>
<td>表格编辑</td>
<td>✅ 已完成</td>
<td>支持表格插入和编辑</td>
</tr>
<tr>
<td>图片上传</td>
<td>✅ 已完成</td>
<td>支持图片插入和显示</td>
</tr>
</tbody>
</table>
<h3>图片示例</h3>
<p>编辑器支持图片插入和显示：</p>
<img src="https://via.placeholder.com/600x300/3b82f6/ffffff?text=Rich+Text+Editor" alt="编辑器示例图片" class="editor-image" />
<p><em>提示：可以通过拖拽或粘贴方式插入图片（需要后端 API 支持）</em></p>
<blockquote>
<p>💡 提示：切换到预览模式或分屏模式可以看到代码高亮、表格和图片效果！</p>
</blockquote>`);

const handleChange = (html) => {
  console.log("Content changed:", html);
};
</script>

<style scoped>
.editor-test-page {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 28px;
  font-weight: 600;
  margin-bottom: 8px;
}

.page-header p {
  color: #6b7280;
}

.editor-container {
  margin-bottom: 24px;
  height: 400px;
}

.info-panel {
  margin-top: 24px;
}

.info-card {
  background: #f9fafb;
  padding: 20px;
  border-radius: 8px;
  border: 1px solid #e5e7eb;
}

.info-card h3 {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 16px;
  color: #1f2937;
}

.info-card ul {
  list-style: none;
  padding: 0;
  margin: 0;
}

.info-card li {
  padding: 8px 0;
  color: #4b5563;
  font-size: 14px;
  line-height: 1.6;
}
</style>
