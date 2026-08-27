<template>
  <el-dialog
    v-model="visible"
    :show-close="false"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    width="500px"
    class="onboarding-dialog"
  >
    <template #header>
      <div class="onboarding-header">
        <span class="step-indicator">步骤 {{ currentStep + 1 }} / {{ totalSteps }}</span>
      </div>
    </template>

    <div class="onboarding-content">
      <!-- 步骤1: 欢迎 -->
      <div v-show="currentStep === 0" class="step-content">
        <div class="step-icon">
          <span class="ti ti-rocket"></span>
        </div>
        <h2>欢迎使用 Autograph.ai</h2>
        <p>一站式 AI 内容创作与 SEO/GEO 优化平台</p>
        
        <div class="feature-list">
          <div class="feature-item">
            <span class="ti ti-pencil"></span>
            <span>AI 智能创作</span>
          </div>
          <div class="feature-item">
            <span class="ti ti-search"></span>
            <span>SEO 分析优化</span>
          </div>
          <div class="feature-item">
            <span class="ti ti-chart-line"></span>
            <span>GEO 追踪</span>
          </div>
        </div>
      </div>

      <!-- 步骤2: 功能介绍 -->
      <div v-show="currentStep === 1" class="step-content">
        <div class="step-icon">
          <span class="ti ti-sparkles"></span>
        </div>
        <h2>快速上手</h2>
        <p>3步完成内容创作</p>
        
        <div class="steps-visual">
          <div class="visual-step">
            <div class="step-num">1</div>
            <span>输入主题</span>
          </div>
          <div class="step-arrow">
            <span class="ti ti-arrow-right"></span>
          </div>
          <div class="visual-step">
            <div class="step-num">2</div>
            <span>AI 生成</span>
          </div>
          <div class="step-arrow">
            <span class="ti ti-arrow-right"></span>
          </div>
          <div class="visual-step">
            <div class="step-num">3</div>
            <span>一键发布</span>
          </div>
        </div>
      </div>

      <!-- 步骤3: 配置 -->
      <div v-show="currentStep === 2" class="step-content">
        <div class="step-icon">
          <span class="ti ti-settings"></span>
        </div>
        <h2>配置 API 密钥</h2>
        <p>开始前请先配置 AI 提供商</p>
        
        <div class="api-tips">
          <div class="api-tip">
            <span class="ti ti-brand-openai"></span>
            <span>OpenAI</span>
            <el-tag size="small" type="success">已配置</el-tag>
          </div>
          <div class="api-tip">
            <span class="ti ti-brand-ai"></span>
            <span>Anthropic</span>
            <el-tag size="small">未配置</el-tag>
          </div>
        </div>
        
        <el-button type="primary" plain size="small" class="config-btn">
          <span class="ti ti-settings"></span>
          去设置
        </el-button>
      </div>
    </div>

    <template #footer>
      <div class="onboarding-footer">
        <el-button v-if="currentStep > 0" @click="prevStep">
          上一步
        </el-button>
        <div class="footer-right">
          <el-button text @click="skip">跳过</el-button>
          <el-button v-if="currentStep < totalSteps - 1" type="primary" @click="nextStep">
            下一步
          </el-button>
          <el-button v-else type="primary" @click="complete">
            完成引导
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const visible = ref(true)
const currentStep = ref(0)
const totalSteps = 3

function nextStep() {
  if (currentStep.value < totalSteps - 1) {
    currentStep.value++
  }
}

function prevStep() {
  if (currentStep.value > 0) {
    currentStep.value--
  }
}

function skip() {
  visible.value = false
  localStorage.setItem('onboarding_completed', 'true')
}

function complete() {
  visible.value = false
  localStorage.setItem('onboarding_completed', 'true')
}
</script>

<style scoped lang="scss">
.onboarding-dialog {
  :deep(.el-dialog__header) {
    padding: 16px 20px;
    border-bottom: 1px solid #e2e6ea;
  }
  
  :deep(.el-dialog__body) {
    padding: 30px 20px;
  }
  
  :deep(.el-dialog__footer) {
    padding: 16px 20px;
    border-top: 1px solid #e2e6ea;
  }
}

.onboarding-header {
  text-align: center;
}

.step-indicator {
  font-size: 12px;
  color: #8a97a8;
}

.step-content {
  text-align: center;
  
  h2 {
    font-size: 20px;
    color: #2d3748;
    margin: 16px 0 8px;
  }
  
  p {
    font-size: 14px;
    color: #5a6778;
    margin-bottom: 24px;
  }
}

.step-icon {
  width: 80px;
  height: 80px;
  margin: 0 auto 16px;
  background: linear-gradient(135deg, #4a90d9, #3a7bc8);
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  
  .ti {
    font-size: 36px;
    color: white;
  }
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 240px;
  margin: 0 auto;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: #f5f6f8;
  border-radius: 10px;
  font-size: 14px;
  color: #2d3748;
  
  .ti {
    font-size: 18px;
    color: #4a90d9;
  }
}

.steps-visual {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin: 20px 0;
}

.visual-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  
  .step-num {
    width: 40px;
    height: 40px;
    background: #4a90d9;
    color: white;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 600;
  }
  
  span {
    font-size: 12px;
    color: #5a6778;
  }
}

.step-arrow .ti {
  color: #8a97a8;
  font-size: 16px;
}

.api-tips {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 280px;
  margin: 0 auto 16px;
}

.api-tip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  background: #f5f6f8;
  border-radius: 8px;
  font-size: 13px;
  
  .ti {
    font-size: 18px;
  }
  
  span:nth-child(2) {
    flex: 1;
    text-align: left;
  }
}

.config-btn {
  margin-top: 8px;
}

.onboarding-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.footer-right {
  display: flex;
  gap: 8px;
}
</style>
