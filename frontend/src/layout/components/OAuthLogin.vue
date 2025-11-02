<template>
  <div class="oauth-login">
    <div class="oauth-title">
      <el-icon><Platform /></el-icon>
      <span>第三方登录</span>
    </div>
    
    <div class="oauth-buttons">
      <el-button 
        class="oauth-btn github-btn"
        @click="handleOAuthLogin('github')"
        :loading="loading.github"
      >
        <el-icon><ChromeFilled /></el-icon>
        GitHub
      </el-button>
      
      <el-button 
        class="oauth-btn google-btn"
        @click="handleOAuthLogin('google')"
        :loading="loading.google"
      >
        <el-icon><ChromeFilled /></el-icon>
        Google
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Platform, ChromeFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const loading = ref({
  github: false,
  google: false
})

const handleOAuthLogin = async (provider) => {
  loading.value[provider] = true
  
  try {
    // 这里可以添加实际的OAuth登录逻辑
    ElMessage.info(`${provider} 登录功能开发中...`)
    
    // 模拟登录过程
    await new Promise(resolve => setTimeout(resolve, 1000))
    
  } catch (error) {
    ElMessage.error(`${provider} 登录失败`)
  } finally {
    loading.value[provider] = false
  }
}
</script>

<style lang="scss" scoped>
.oauth-login {
  margin-top: 24px;
  
  .oauth-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    color: #666;
    margin-bottom: 16px;
    justify-content: center;
    
    .el-icon {
      font-size: 16px;
    }
  }
  
  .oauth-buttons {
    display: flex;
    flex-direction: column;
    gap: 12px;
    
    .oauth-btn {
      width: 100%;
      height: 44px;
      border-radius: 8px;
      font-weight: 500;
      transition: all 0.3s ease;
      
      &.github-btn {
        background: #24292e;
        border-color: #24292e;
        color: white;
        
        &:hover {
          background: #1a1e22;
          border-color: #1a1e22;
        }
      }
      
      &.google-btn {
        background: #4285f4;
        border-color: #4285f4;
        color: white;
        
        &:hover {
          background: #3367d6;
          border-color: #3367d6;
        }
      }
      
      .el-icon {
        margin-right: 8px;
      }
    }
  }
}
</style>