<template>
  <div class="api-config-container">
    <!-- 页面头部 -->
    <div class="enhanced-header">
      <div class="header-left">
        <div class="ai-header-icon">
          🔌
        </div>
        <div class="header-info">
          <h3 class="header-title">数据采集API配置</h3>
          <p class="header-subtitle">配置聚合数据、Jina Reader和Dify智能体的API密钥</p>
        </div>
      </div>
      <div class="header-actions">
        <el-button class="action-btn" type="success" @click="saveAllConfigs" :loading="saving">
          <el-icon><Check /></el-icon>
          保存所有配置
        </el-button>
      </div>
    </div>

    <!-- API服务列表 -->
    <div class="api-services-grid">
      <div 
        v-for="service in services" 
        :key="service.id"
        class="api-service-card"
        :class="{
          'configured': service.configured,
          'expanded': expandedServices[service.id]
        }"
      >
        <!-- 服务卡片头部 -->
        <div class="service-header" @click="toggleServiceExpand(service.id)">
          <div class="service-info">
            <div class="service-icon" :style="{ backgroundColor: service.color }">
              {{ service.icon }}
            </div>
            <div class="service-details">
              <h4 class="service-title">{{ service.name }}</h4>
              <p class="service-description">{{ service.description }}</p>
            </div>
          </div>
          <div class="service-header-right">
            <div class="service-status">
              <el-tag :type="service.configured ? 'success' : 'info'">
                {{ service.configured ? '已配置' : '未配置' }}
              </el-tag>
            </div>
            <el-icon class="expand-icon" :class="{ 'expanded': expandedServices[service.id] }">
              <ArrowDown />
            </el-icon>
          </div>
        </div>

        <!-- 服务配置表单 -->
        <div class="service-config" v-show="expandedServices[service.id]">
          <el-form label-position="top" size="default" @submit.prevent>
            <!-- 假的输入框用于欺骗密码管理器 -->
            <input type="password" style="display:none" autocomplete="new-password" />
            <input type="text" style="display:none" autocomplete="off" />
            
            <div class="form-fields">
              <!-- API密钥 -->
              <el-form-item 
                v-for="field in service.required_fields"
                :key="`${service.id}-${field}`"
                :label="getFieldLabel(service, field)"
                class="form-field-item"
              >
                <el-input
                  v-model="configs[service.id][field]"
                  :type="isPasswordField(field) ? 'password' : 'text'"
                  :placeholder="getFieldPlaceholder(service, field)"
                  :show-password="isPasswordField(field)"
                  clearable
                  autocomplete="new-password"
                  data-form-type="other"
                  data-lpignore="true"
                  @input="updateServiceStatus(service.id)"
                />
                <div class="field-hint" v-if="service.field_hints && service.field_hints[field]">
                  {{ service.field_hints[field] }}
                </div>
              </el-form-item>

              <!-- 可选字段 -->
              <el-form-item 
                v-for="field in service.optional_fields"
                :key="`${service.id}-${field}-optional`"
                :label="getFieldLabel(service, field)"
                class="form-field-item optional-field"
              >
                <el-input
                  v-model="configs[service.id][field]"
                  :type="isPasswordField(field) ? 'password' : 'text'"
                  :placeholder="getFieldPlaceholder(service, field)"
                  :show-password="isPasswordField(field)"
                  clearable
                  autocomplete="new-password"
                  data-form-type="other"
                  data-lpignore="true"
                />
                <div class="field-hint" v-if="service.field_hints && service.field_hints[field]">
                  {{ service.field_hints[field] }}
                </div>
              </el-form-item>
            </div>

            <!-- 操作按钮 -->
            <div class="service-actions">
              <el-button 
                type="primary"
                size="default"
                @click="testConnection(service.id)"
                :loading="testing[service.id]"
                :disabled="!isServiceConfigured(service.id)"
              >
                <el-icon v-if="!testing[service.id]"><Connection /></el-icon>
                测试连接
              </el-button>
              <el-button 
                type="success"
                size="default"
                @click="saveConfig(service.id)"
                :loading="saving"
                :disabled="!isServiceConfigured(service.id)"
              >
                <el-icon v-if="!saving"><Check /></el-icon>
                保存配置
              </el-button>
              <el-button 
                type="danger"
                size="default"
                @click="clearConfig(service.id)"
                :disabled="!configs[service.id].api_key"
              >
                <el-icon><Delete /></el-icon>
                清空配置
              </el-button>
            </div>
          </el-form>
        </div>
      </div>
    </div>

    <!-- 配置说明 -->
    <el-card class="config-guide" shadow="hover">
      <template #header>
        <div class="guide-header">
          <el-icon class="guide-icon"><InfoFilled /></el-icon>
          <span class="guide-title">配置说明</span>
        </div>
      </template>
      <div class="guide-content">
        <div class="guide-section">
          <h4>聚合数据 (JuheAPI)</h4>
          <p>提供微博、知乎、百度等平台的热搜数据API。</p>
          <ul>
            <li>访问 <a href="https://www.juhe.cn/" target="_blank">聚合数据官网</a> 注册账号</li>
            <li>申请相应的数据接口（微博热搜、知乎热榜等）</li>
            <li>获取API Key并填入上方配置</li>
          </ul>
        </div>
        <div class="guide-section">
          <h4>Jina Reader</h4>
          <p>AI驱动的网页内容提取服务，支持任意URL的智能采集。</p>
          <ul>
            <li>访问 <a href="https://jina.ai/" target="_blank">Jina AI官网</a> 注册账号</li>
            <li>获取API Key（可选，免费版有限制）</li>
            <li>填入API Key可提升采集速度和质量</li>
          </ul>
        </div>
        <div class="guide-section">
          <h4>Dify智能体</h4>
          <p>AI内容优化和分析服务，提供关键词提取、摘要生成等功能。</p>
          <ul>
            <li>访问 <a href="https://dify.ai/" target="_blank">Dify官网</a> 注册账号</li>
            <li>创建智能体应用并获取API Key</li>
            <li>可选配置智能体ID以使用特定的智能体</li>
          </ul>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Check, Connection, Delete, ArrowDown, InfoFilled } from '@element-plus/icons-vue'
import { service } from '@/api'

// 服务定义
const services = ref([
  {
    id: 'juhe',
    name: '聚合数据',
    description: '提供微博、知乎、百度等平台的热搜数据',
    icon: '📊',
    color: '#409EFF',
    required_fields: ['api_key'],
    optional_fields: [],
    field_hints: {
      api_key: '从聚合数据官网获取的API Key'
    },
    configured: false
  },
  {
    id: 'jina',
    name: 'Jina Reader',
    description: 'AI智能网页内容提取服务',
    icon: '🤖',
    color: '#67C23A',
    required_fields: [],
    optional_fields: ['api_key'],
    field_hints: {
      api_key: 'Jina AI的API Key（可选，免费版有限制）'
    },
    configured: false
  },
  {
    id: 'dify',
    name: 'Dify智能体',
    description: 'AI内容优化和分析服务',
    icon: '✨',
    color: '#E6A23C',
    required_fields: ['api_key'],
    optional_fields: ['agent_id'],
    field_hints: {
      api_key: 'Dify平台的API Key',
      agent_id: '智能体ID（可选，用于指定特定智能体）'
    },
    configured: false
  }
])

// 配置数据
const configs = reactive({
  juhe: {
    api_key: ''
  },
  jina: {
    api_key: ''
  },
  dify: {
    api_key: '',
    agent_id: ''
  }
})

// 展开状态
const expandedServices = reactive({
  juhe: true,
  jina: false,
  dify: false
})

// 测试状态
const testing = reactive({
  juhe: false,
  jina: false,
  dify: false
})

// 保存状态
const saving = ref(false)

// 切换服务展开状态
const toggleServiceExpand = (serviceId) => {
  expandedServices[serviceId] = !expandedServices[serviceId]
}

// 判断是否为密码字段
const isPasswordField = (field) => {
  return field.toLowerCase().includes('key') || 
         field.toLowerCase().includes('secret') || 
         field.toLowerCase().includes('password')
}

// 获取字段标签
const getFieldLabel = (service, field) => {
  const labels = {
    api_key: 'API密钥',
    api_secret: 'API密钥',
    agent_id: '智能体ID',
    base_url: 'API基础URL'
  }
  return labels[field] || field
}

// 获取字段占位符
const getFieldPlaceholder = (service, field) => {
  const placeholders = {
    api_key: `请输入${service.name}的API密钥`,
    api_secret: `请输入${service.name}的API密钥`,
    agent_id: '请输入智能体ID（可选）',
    base_url: '请输入API基础URL（可选）'
  }
  return placeholders[field] || `请输入${field}`
}

// 判断服务是否已配置
const isServiceConfigured = (serviceId) => {
  const service = services.value.find(s => s.id === serviceId)
  if (!service) return false
  
  // 检查必填字段
  for (const field of service.required_fields) {
    if (!configs[serviceId][field]) {
      return false
    }
  }
  
  return true
}

// 更新服务状态
const updateServiceStatus = (serviceId) => {
  const service = services.value.find(s => s.id === serviceId)
  if (service) {
    service.configured = isServiceConfigured(serviceId)
  }
}

// 加载配置
const loadConfigs = async () => {
  try {
    const response = await service.get('/api/api-config')
    
    if (response && response.status === 'success' && response.data) {
      // 更新配置数据
      response.data.forEach(item => {
        if (configs[item.service]) {
          // 只显示掩码后的密钥，不覆盖用户输入
          if (item.api_key_masked && !configs[item.service].api_key) {
            configs[item.service].api_key = ''
          }
          if (item.agent_id) {
            configs[item.service].agent_id = item.agent_id
          }
          
          // 更新配置状态
          const serviceObj = services.value.find(s => s.id === item.service)
          if (serviceObj) {
            serviceObj.configured = item.configured
          }
        }
      })
    }
  } catch (error) {
    console.error('加载API配置失败:', error)
    ElMessage.error('加载API配置失败')
  }
}

// 测试连接
const testConnection = async (serviceId) => {
  if (!isServiceConfigured(serviceId)) {
    ElMessage.warning('请先完成必填配置项')
    return
  }
  
  testing[serviceId] = true
  
  try {
    const response = await service.post('/api/api-config/test', {
      service: serviceId,
      api_key: configs[serviceId].api_key
    })
    
    if (response && response.status === 'success') {
      ElMessage.success(response.message || '连接测试成功')
    } else {
      ElMessage.error(response.message || '连接测试失败')
    }
  } catch (error) {
    console.error('测试连接失败:', error)
    ElMessage.error('测试连接失败: ' + (error.message || '未知错误'))
  } finally {
    testing[serviceId] = false
  }
}

// 保存单个配置
const saveConfig = async (serviceId) => {
  if (!isServiceConfigured(serviceId)) {
    ElMessage.warning('请先完成必填配置项')
    return
  }
  
  saving.value = true
  
  try {
    const configData = {
      service: serviceId,
      ...configs[serviceId]
    }
    
    const response = await service.post('/api/api-config', configData)
    
    if (response && response.status === 'success') {
      ElMessage.success(response.message || '配置保存成功')
      
      // 更新服务状态
      const serviceObj = services.value.find(s => s.id === serviceId)
      if (serviceObj) {
        serviceObj.configured = true
      }
    } else {
      ElMessage.error(response.message || '配置保存失败')
    }
  } catch (error) {
    console.error('保存配置失败:', error)
    ElMessage.error('保存配置失败: ' + (error.message || '未知错误'))
  } finally {
    saving.value = false
  }
}

// 保存所有配置
const saveAllConfigs = async () => {
  const configuredServices = services.value.filter(s => isServiceConfigured(s.id))
  
  if (configuredServices.length === 0) {
    ElMessage.warning('没有可保存的配置')
    return
  }
  
  saving.value = true
  
  try {
    let successCount = 0
    let failCount = 0
    
    for (const service of configuredServices) {
      try {
        const configData = {
          service: service.id,
          ...configs[service.id]
        }
        
        const response = await service.post('/api/api-config', configData)
        
        if (response && response.status === 'success') {
          successCount++
          service.configured = true
        } else {
          failCount++
        }
      } catch (error) {
        console.error(`保存${service.name}配置失败:`, error)
        failCount++
      }
    }
    
    if (failCount === 0) {
      ElMessage.success(`成功保存${successCount}个配置`)
    } else {
      ElMessage.warning(`保存完成：成功${successCount}个，失败${failCount}个`)
    }
  } catch (error) {
    console.error('批量保存配置失败:', error)
    ElMessage.error('批量保存配置失败')
  } finally {
    saving.value = false
  }
}

// 清空配置
const clearConfig = async (serviceId) => {
  try {
    await ElMessageBox.confirm(
      '确定要清空此服务的配置吗？此操作不可恢复。',
      '确认清空',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 清空配置数据
    Object.keys(configs[serviceId]).forEach(key => {
      configs[serviceId][key] = ''
    })
    
    // 更新服务状态
    const serviceObj = services.value.find(s => s.id === serviceId)
    if (serviceObj) {
      serviceObj.configured = false
    }
    
    // 调用后端删除接口
    try {
      await service.delete(`/api/api-config/${serviceId}`)
      ElMessage.success('配置已清空')
    } catch (error) {
      console.error('删除配置失败:', error)
      ElMessage.warning('本地配置已清空，但服务器删除失败')
    }
  } catch {
    // 用户取消操作
  }
}

// 组件挂载时加载配置
onMounted(() => {
  loadConfigs()
})
</script>

<style scoped lang="scss">
.api-config-container {
  padding: 20px;
}

.enhanced-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: white;

  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;

    .ai-header-icon {
      font-size: 48px;
      line-height: 1;
    }

    .header-info {
      .header-title {
        margin: 0 0 8px 0;
        font-size: 24px;
        font-weight: 600;
      }

      .header-subtitle {
        margin: 0;
        font-size: 14px;
        opacity: 0.9;
      }
    }
  }

  .header-actions {
    .action-btn {
      background: rgba(255, 255, 255, 0.2);
      border: 1px solid rgba(255, 255, 255, 0.3);
      color: white;

      &:hover {
        background: rgba(255, 255, 255, 0.3);
      }
    }
  }
}

.api-services-grid {
  display: grid;
  gap: 20px;
  margin-bottom: 24px;
}

.api-service-card {
  background: white;
  border-radius: 12px;
  border: 2px solid #e4e7ed;
  overflow: hidden;
  transition: all 0.3s ease;

  &.configured {
    border-color: #67c23a;
  }

  &:hover {
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  .service-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px;
    cursor: pointer;
    user-select: none;

    &:hover {
      background: #f5f7fa;
    }

    .service-info {
      display: flex;
      align-items: center;
      gap: 16px;
      flex: 1;

      .service-icon {
        width: 56px;
        height: 56px;
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 28px;
        color: white;
      }

      .service-details {
        .service-title {
          margin: 0 0 4px 0;
          font-size: 18px;
          font-weight: 600;
          color: #303133;
        }

        .service-description {
          margin: 0;
          font-size: 14px;
          color: #909399;
        }
      }
    }

    .service-header-right {
      display: flex;
      align-items: center;
      gap: 12px;

      .expand-icon {
        font-size: 20px;
        color: #909399;
        transition: transform 0.3s ease;

        &.expanded {
          transform: rotate(180deg);
        }
      }
    }
  }

  .service-config {
    padding: 0 20px 20px 20px;
    border-top: 1px solid #e4e7ed;

    .form-fields {
      margin-top: 20px;

      .form-field-item {
        margin-bottom: 20px;

        &.optional-field {
          :deep(.el-form-item__label) {
            &::after {
              content: '（可选）';
              color: #909399;
              font-size: 12px;
              margin-left: 4px;
            }
          }
        }

        .field-hint {
          margin-top: 4px;
          font-size: 12px;
          color: #909399;
          line-height: 1.5;
        }
      }
    }

    .service-actions {
      display: flex;
      gap: 12px;
      margin-top: 20px;
      padding-top: 20px;
      border-top: 1px solid #e4e7ed;
    }
  }
}

.config-guide {
  margin-top: 24px;

  .guide-header {
    display: flex;
    align-items: center;
    gap: 8px;

    .guide-icon {
      font-size: 20px;
      color: #409eff;
    }

    .guide-title {
      font-size: 16px;
      font-weight: 600;
    }
  }

  .guide-content {
    .guide-section {
      margin-bottom: 24px;

      &:last-child {
        margin-bottom: 0;
      }

      h4 {
        margin: 0 0 8px 0;
        font-size: 16px;
        font-weight: 600;
        color: #303133;
      }

      p {
        margin: 0 0 12px 0;
        font-size: 14px;
        color: #606266;
        line-height: 1.6;
      }

      ul {
        margin: 0;
        padding-left: 20px;

        li {
          margin-bottom: 8px;
          font-size: 14px;
          color: #606266;
          line-height: 1.6;

          a {
            color: #409eff;
            text-decoration: none;

            &:hover {
              text-decoration: underline;
            }
          }
        }
      }
    }
  }
}
</style>
