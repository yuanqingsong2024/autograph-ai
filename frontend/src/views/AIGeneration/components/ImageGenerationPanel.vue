<template>
  <div class="image-generation-panel">
    <el-card class="modern-card panel-card">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <el-icon class="header-icon primary"><Picture /></el-icon>
            <span class="header-title">AI 图片生成</span>
          </div>
        </div>
      </template>

      <div class="form-container">
        <el-form :model="form" label-position="top" class="generation-form">
          <el-form-item label="图片描述提示词 (Prompt)">
            <el-input
              v-model="form.prompt"
              type="textarea"
              :rows="4"
              placeholder="请简单描述您的想法，或直接输入详细描述..."
              resize="none"
              :disabled="generating || optimizing"
            />
            <div class="prompt-actions" style="margin-top: 8px; display: flex; justify-content: flex-end;">
              <el-button 
                type="primary" 
                plain 
                size="small"
                @click="handleOptimizePrompt"
                :loading="optimizing"
                :disabled="!form.prompt.trim() || generating"
              >
                <el-icon><MagicStick /></el-icon> 智能优化提示词
              </el-button>
            </div>
          </el-form-item>

          <div class="form-row">
            <el-form-item label="生成模型" class="flex-1">
              <el-select 
                v-model="form.model" 
                :disabled="generating || loadingModels"
                placeholder="请选择生成模型"
              >
                <el-option 
                  v-for="model in availableModels" 
                  :key="model.model_name"
                  :label="model.display_name" 
                  :value="model.model_name"
                >
                  <span style="float: left">{{ model.display_name }}</span>
                  <span style="float: right; color: var(--el-text-color-secondary); font-size: 13px">
                    {{ model.provider }}
                  </span>
                </el-option>
              </el-select>
            </el-form-item>
            
            <el-form-item label="生成尺寸" class="flex-1">
              <el-select v-model="form.size" :disabled="generating">
                <el-option label="正方形 (1024x1024)" value="1024x1024" />
                <el-option label="横版 (1792x1024)" value="1792x1024" />
                <el-option label="竖版 (1024x1792)" value="1024x1792" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="生成质量" class="flex-1">
              <el-select v-model="form.quality" :disabled="generating">
                <el-option label="标准 (Standard)" value="standard" />
                <el-option label="高清 (HD)" value="hd" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="生成数量" class="flex-1">
              <el-input-number 
                v-model="form.n" 
                :min="1" 
                :max="4" 
                :disabled="generating"
                controls-position="right"
              />
            </el-form-item>
          </div>

          <div class="form-actions">
            <el-button 
              type="primary" 
              class="generate-btn" 
              @click="handleGenerate" 
              :loading="generating"
              :disabled="!form.prompt.trim()"
            >
              <el-icon v-if="!generating"><MagicStick /></el-icon>
              {{ generating ? '正在生成图片...' : '开始生成图片' }}
            </el-button>
          </div>
        </el-form>
      </div>

      <!-- 生成结果展示 -->
      <div v-if="images.length > 0 || generating" class="results-container">
        <el-divider>生成结果</el-divider>
        
        <div v-if="generating" class="loading-state">
           <el-skeleton style="width: 100%" animated>
            <template #template>
              <div class="skeleton-images">
                <el-skeleton-item variant="image" style="width: 300px; height: 300px" />
                <el-skeleton-item v-if="form.n > 1" variant="image" style="width: 300px; height: 300px" />
              </div>
            </template>
          </el-skeleton>
        </div>
        
        <div v-else class="image-grid">
          <div v-for="(img, idx) in images" :key="idx" class="image-card">
            <el-image 
              :src="img.url || img.b64_json" 
              class="result-image"
              :preview-src-list="[img.url || img.b64_json]"
              fit="contain"
            />
            <div class="image-actions">
               <el-button type="success" size="small" @click="downloadImg(img)">
                 <el-icon><Download /></el-icon> 保存图片
               </el-button>
            </div>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue';
import { ElMessage } from 'element-plus';
import { Picture, MagicStick, Download } from '@element-plus/icons-vue';
import { aiGeneration } from '@/api/modules/ai';
import { downloadFile } from '@/utils';

const generating = ref(false);
const optimizing = ref(false);
const images = ref([]);
const availableModels = ref([]);
const loadingModels = ref(false);

const form = reactive({
  prompt: '',
  model: '',
  size: '1024x1024',
  quality: 'standard',
  n: 1
});

// 生图模型白名单或特征标识，目前写死判断
const imageModelNames = ['dall-e-3', 'dall-e-2', 'wanx-v1', 'cogview-3-plus', 'Stable-Diffusion-XL'];

import { onMounted } from 'vue';
import { aiModels } from '@/api/modules/ai';

const fetchModels = async () => {
  try {
    loadingModels.value = true;
    const res = await aiModels.getModels();
    if (res.success && res.data && res.data.models) {
      // 过滤出生图相关的模型
      availableModels.value = res.data.models.filter(m => 
        m.is_enabled && imageModelNames.includes(m.model_name)
      );
      
      // 取一个默认值
      if (availableModels.value.length > 0) {
        form.model = availableModels.value[0].model_name;
      }
    }
  } catch (err) {
    console.error("加载模型列表失败:", err);
  } finally {
    loadingModels.value = false;
  }
};

onMounted(() => {
  fetchModels();
});

const handleGenerate = async () => {
  if (!form.prompt.trim()) return;
  
  images.value = [];
  try {
    generating.value = true;
    // 1. 发起异步生成请求
    const response = await aiGeneration.generateImageAsync(form);
    
    if (response && response.success && response.data?.task_id) {
      const taskId = response.data.task_id;
      ElMessage.success('任务已提交，正在后台生成图片...');
      
      // 2. 开始轮询状态
      await pollTaskStatus(taskId);
    } else {
      throw new Error(response?.message || '提交生图任务失败');
    }
  } catch (error) {
    ElMessage.error(error.message || '生成图片时发生错误');
    generating.value = false;
  }
};

const handleOptimizePrompt = async () => {
  if (!form.prompt.trim()) return;
  
  try {
    optimizing.value = true;
    const res = await aiGeneration.optimizePrompt({
      original_prompt: form.prompt.trim()
    });
    
    if (res && res.success && res.data?.optimized_prompt) {
      form.prompt = res.data.optimized_prompt;
      ElMessage.success("提示词优化成功！");
    } else {
      throw new Error(res?.message || "优化失败");
    }
  } catch (err) {
    ElMessage.error(err.message || "提示词优化遇到了错误");
  } finally {
    optimizing.value = false;
  }
};

const pollTaskStatus = async (taskId) => {
  const maxRetries = 60; // 最多轮询 60 次 (约 2 分钟)
  let retries = 0;
  
  const poll = async () => {
    if (retries >= maxRetries) {
      generating.value = false;
      ElMessage.error('生图超时，请重试');
      return;
    }
    
    try {
      const res = await aiGeneration.getTaskStatus(taskId);
      if (res && res.success && res.data) {
        const status = res.data.status;
        
        if (status === 'completed') {
          images.value = res.data.result?.images || [];
          ElMessage.success('图片生成成功！');
          generating.value = false;
          return;
        } else if (status === 'failed') {
          throw new Error(res.data.error || '后台生成失败');
        }
        
        // processing, 继续轮询
        retries++;
        setTimeout(poll, 2000);
      } else {
        throw new Error('查询任务状态失败');
      }
    } catch (err) {
      generating.value = false;
      ElMessage.error(err.message || '查询生图结果遇到错误');
    }
  };
  
  // 启动轮询
  setTimeout(poll, 2000);
};

const downloadImg = async (img) => {
  try {
    const src = img.url || img.b64_json;
    if (!src) return;
    
    if (src.startsWith('http')) {
      // Create a temporary link to download
      const link = document.createElement('a');
      link.href = src;
      link.target = '_blank';
      link.download = `ai_image_${Date.now()}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } else {
      // Base64 logic if needed
      ElMessage.warning('不支持直接下载Base64图片');
    }
  } catch (err) {
    ElMessage.error('下载图片失败');
  }
};
</script>

<style scoped>
.image-generation-panel {
  margin-top: 16px;
}

.panel-card {
  border-radius: var(--el-border-radius-large);
}

.card-header {
  display: flex;
  align-items: center;
}

.header-icon {
  margin-right: 8px;
  font-size: 20px;
}

.header-title {
  font-weight: bold;
  font-size: 16px;
}

.form-row {
  display: flex;
  gap: 16px;
}

.flex-1 {
  flex: 1;
}

.form-actions {
  margin-top: 24px;
  display: flex;
  justify-content: center;
}

.generate-btn {
  width: 200px;
  height: 44px;
  font-size: 16px;
  border-radius: 22px;
}

.results-container {
  margin-top: 32px;
}

.skeleton-images {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  justify-content: center;
}

.image-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
  margin-top: 20px;
}

.image-card {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--el-border-radius-base);
  padding: 8px;
  background-color: var(--el-fill-color-blank);
  box-shadow: var(--el-box-shadow-light);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.result-image {
  width: 100%;
  aspect-ratio: 1 / 1;
  border-radius: var(--el-border-radius-base);
  background-color: var(--el-fill-color-light);
}

.image-actions {
  margin-top: 12px;
  width: 100%;
  display: flex;
  justify-content: center;
}
</style>
