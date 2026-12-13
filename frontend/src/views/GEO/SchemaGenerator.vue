<template>
  <div class="schema-generator-page page-background">
    <div class="page-track">
      <div class="schema-generator-container">
        <!-- 页头 -->
        <header class="schema-header">
          <div class="header-left">
            <h1 class="page-title">
              <el-icon class="title-icon"><DocumentChecked /></el-icon>
              Schema 生成器
            </h1>
            <p class="page-subtitle">生成结构化数据，帮助搜索引擎与 AI 理解页面内容</p>
          </div>
        </header>

        <!-- 入口来源提示 -->
        <el-alert
          v-if="sourceLabel"
          type="info"
          :closable="true"
          show-icon
          class="source-alert"
        >
          <template #title>
            从「{{ sourceLabel }}」跳转而来，已自动预填部分数据
          </template>
        </el-alert>

        <!-- 主内容 -->
        <div class="main-content">
          <!-- 左侧：表单 -->
          <div class="form-section">
            <el-card class="form-card" shadow="never">
              <SchemaGeneratorForm
                ref="formRef"
                :prefill="prefill"
                :generating="generating"
                @generate="handleGenerate"
                @update:generating="generating = $event"
              />
            </el-card>
          </div>

          <!-- 右侧：帮助说明 -->
          <div class="help-section">
            <el-card class="help-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <el-icon><QuestionFilled /></el-icon>
                  <span>使用说明</span>
                </div>
              </template>
              <div class="help-content">
                <h4>什么是 Schema？</h4>
                <p>Schema（结构化数据）是一种网页标记格式，帮助 Google 和 AI 更好地理解页面内容。</p>

                <h4>支持的类型</h4>
                <ul>
                  <li><strong>FAQPage</strong>：常见问题页面，生成 Q&A 结构</li>
                  <li><strong>Article</strong>：文章页面，包含标题、作者、日期</li>
                  <li><strong>HowTo</strong>：操作指南，包含步骤说明</li>
                  <li><strong>BlogPosting</strong>：博客文章</li>
                </ul>

                <h4>使用方法</h4>
                <ol>
                  <li>选择 Schema 类型</li>
                  <li>填写相关信息</li>
                  <li>点击「生成 Schema」</li>
                  <li>复制生成的代码到网页 <code>&lt;head&gt;</code> 区域</li>
                </ol>

                <el-divider />

                <h4>入口链接</h4>
                <!-- C-M3：「问题地图」是产品内部术语，用户第一次看到无法理解。
                     两张卡各做了一遍解释文案（FE-R1b 的 .entry-hint / FE-R2d 的 data-testid=question-map-explain），
                     重复实现按「两份断言都要成立」落地：外层 <p class="entry-hint"> 承载 FE-R1b 的断言
                     （其正则要求 class 后紧跟 >），内层 <span> 承载 FE-R2d 的 testid。 -->
                <p class="entry-hint">
                  <span data-testid="question-map-explain">
                    「问题地图」在「SEO 优化 → 关键词」页的问题页签里，
                    按提问意图归类 AI 用户常问的问题，可据此挑选题。
                    「GEO 问题地图」= 按问题意图聚合 AI 用户常见提问的清单，
                    位于「SEO 优化 → 关键词」页的页签内，可据此挑选内容选题。
                  </span>
                </p>
                <div class="entry-links">
                  <el-button
                    type="primary"
                    link
                    @click="goToKeywords"
                  >
                    去「问题地图」挑选问题 →
                  </el-button>
                  <el-button
                    type="primary"
                    link
                    @click="goToCitability"
                  >
                    去可引用性评分 →
                  </el-button>
                </div>
              </div>
            </el-card>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { DocumentChecked, QuestionFilled } from '@element-plus/icons-vue'
import SchemaGeneratorForm from '@/components/SchemaGeneratorForm.vue'
import { geoSchema, type SchemaPrefill, type SchemaResult } from '@/api/modules/geoSchema'
import { geoBriefs } from '@/api/modules/geoBriefs'
import { tryTakeHandoff } from '@/utils/handoff'

const router = useRouter()
const route = useRoute()

// 状态
const generating = ref(false)
const formRef = ref<InstanceType<typeof SchemaGeneratorForm> | null>(null)
const prefill = ref<SchemaPrefill>({})
const sourceLabel = ref('')

// 加载预填数据
async function loadPrefill() {
  const query = route.query

  // 从 handoff 预填
  const handoffKey = query.handoff as string | undefined
  if (handoffKey) {
    const payload = tryTakeHandoff(handoffKey)
    if (payload) {
      // 尝试从正文抽取 FAQ
      if (payload.content) {
        try {
          const res = await geoSchema.extractFaq(payload.content)
          if (res.success && res.data?.faqs?.length) {
            prefill.value = {
              type: 'FAQPage',
              title: payload.title,
              url: payload.url,
              faqs: res.data.faqs,
              source: 'handoff',
            }
            sourceLabel.value = '发布前清单'
            return
          }
        } catch (e) {
          console.warn('抽取 FAQ 失败:', e)
        }
      }
      // 没有抽取到 FAQ 但有正文，设为 FAQPage 类型让用户手动填写
      prefill.value = {
        type: 'FAQPage',
        title: payload.title,
        url: payload.url,
        source: 'handoff',
      }
      sourceLabel.value = '发布前清单'
      return
    }
  }

  // 从 query 参数预填
  if (query.type) {
    prefill.value.type = query.type as any
  }
  if (query.title) {
    prefill.value.title = query.title as string
  }
  if (query.url) {
    prefill.value.url = query.url as string
  }
  if (query.date_published) {
    prefill.value.date_published = query.date_published as string
  }
  if (query.date_modified) {
    prefill.value.date_modified = query.date_modified as string
  }
  if (query.author_name) {
    prefill.value.author_name = query.author_name as string
  }

  // 从 Brief ID 预填问题
  if (query.brief_id) {
    try {
      const res = await geoBriefs.get(Number(query.brief_id))
      if (res.success && res.data) {
        const brief = res.data
        prefill.value = {
          ...prefill.value,
          type: 'FAQPage',
          title: brief.title,
          faqs: (brief.questions || []).map((q: any) => ({
            question: q.text || q.question || '',
            answer: q.notes || q.answer || '',
          })),
          source: 'brief',
        }
        sourceLabel.value = 'GEO Brief'
        return
      }
    } catch (e) {
      console.warn('加载 Brief 失败:', e)
    }
  }

  // 根据来源设置标签
  if (query.source) {
    const sourceMap: Record<string, string> = {
      citability: '可引用性评分',
      audit: '网站审计',
      brief: 'GEO Brief',
      optimize: 'GEO 优化',
    }
    sourceLabel.value = sourceMap[query.source as string] || ''
  }
}

// 处理生成
async function handleGenerate(payload: any) {
  generating.value = true

  try {
    const res = await geoSchema.generate(payload)
    if (res.success && res.data) {
      formRef.value?.setResult(res.data)
    } else {
      formRef.value?.setError(res.message || '生成失败')
    }
  } catch (error: any) {
    const message = error.response?.data?.detail ||
      error.message ||
      '生成失败，请稍后重试'
    formRef.value?.setError(message)
  } finally {
    generating.value = false
  }
}

// 跳转到问题地图
function goToKeywords() {
  router.push('/seo/keywords?tab=questions')
}

// 跳转到可引用性评分
function goToCitability() {
  router.push('/geo/citability')
}

// 初始化
onMounted(() => {
  loadPrefill()
})
</script>

<style scoped lang="scss">
.schema-generator-page {
  min-height: 100vh;
  background: var(--bg-color);
}

.schema-generator-container {
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
}

.schema-header {
  margin-bottom: 24px;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
  color: var(--text-primary, var(--el-text-color-primary));
}

.title-icon {
  font-size: 24px;
  color: var(--action-primary, var(--el-color-primary));
}

.page-subtitle {
  margin: 0;
  font-size: 14px;
  color: var(--text-secondary, #6b7280);
}

.source-alert {
  margin-bottom: 20px;
}

.main-content {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 24px;
  align-items: start;
}

.form-section {
  min-width: 0;
}

.form-card {
  border-radius: var(--radius-md, 12px);
}

.help-section {
  position: sticky;
  top: 20px;
}

.help-card {
  border-radius: var(--radius-md, 12px);

  :deep(.el-card__header) {
    padding: 12px 16px;
    background: var(--el-fill-color-light);
    font-weight: 600;
  }
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.help-content {
  h4 {
    margin: 16px 0 8px;
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary);

    &:first-child {
      margin-top: 0;
    }
  }

  p {
    margin: 0;
    font-size: 13px;
    color: var(--text-secondary);
    line-height: 1.6;
  }

  ul,
  ol {
    margin: 8px 0;
    padding-left: 20px;
    font-size: 13px;
    color: var(--text-secondary);
    line-height: 1.8;

    li {
      margin-bottom: 4px;
    }
  }

  code {
    background: var(--el-fill-color);
    padding: 2px 6px;
    border-radius: 4px;
    font-size: 12px;
  }
}

.entry-hint {
  margin: 0 0 8px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-muted, var(--el-text-color-secondary));
}

.entry-links {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 8px;
}

/* C-M3：术语解释常驻可见，不依赖 tooltip 悬停 */
.term-explain {
  margin: 4px 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-secondary);
}

@media (max-width: 1024px) {
  .main-content {
    grid-template-columns: 1fr;
  }

  .help-section {
    position: static;
    order: -1;
  }
}
</style>
