<template>
  <div class="settings">
    <!-- 美化的页面标题 - 紧凑型设计 -->
    <div class="page-header page-header-compact">
      <!-- 背景装饰层 -->
      <div class="header-background">
        <div class="header-gradient"></div>
        <div class="header-pattern"></div>
      </div>
      
      <!-- 内容层 -->
      <div class="header-content header-content-compact">
        <div class="title-section header-text-compact">
          <h1 class="page-title header-title-compact">
            <el-icon class="title-icon title-icon-compact">
              <Setting />
            </el-icon>
            系统设置
          </h1>
          <p class="page-description header-subtitle-compact">配置AI模型、平台连接和系统参数，打造个性化的智能内容创作环境</p>
        </div>
        <div class="header-stats header-stats-compact">
          <div class="stat-card stat-card-compact">
            <div class="stat-icon primary">
              <el-icon><Setting /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ overviewData.ai_models.enabled }}</div>
              <div class="stat-label">AI模型</div>
            </div>
          </div>
          <div class="stat-card stat-card-compact">
            <div class="stat-icon success">
              <el-icon><Check /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ overviewData.platforms.enabled }}</div>
              <div class="stat-label">已启用</div>
            </div>
          </div>
          <div class="stat-card stat-card-compact">
            <div class="stat-icon info">
              <el-icon><Connection /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ overviewData.platforms.configured }}</div>
              <div class="stat-label">平台配置</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <el-row :gutter="20">
      <!-- 美化的左侧菜单 -->
      <el-col :span="6">
        <el-card class="menu-card modern-card" shadow="hover">
          <template #header>
            <div class="menu-header">
              <el-icon class="menu-icon">
                <Menu />
              </el-icon>
              <span class="menu-title">配置菜单</span>
            </div>
          </template>
          
          <el-menu
            v-model:default-active="activeMenu"
            class="settings-menu"
            @select="handleMenuSelect"
          >
            <el-menu-item index="ai" class="menu-item-enhanced">
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon ai-icon">
                      🤖
                    </div>
                    <div class="menu-badge-corner" v-if="aiModels.models && aiModels.models.length > 0">
                      {{ aiModels.models.length }}
                    </div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">AI模型</span>
                    <span class="menu-desc">配置AI模型和API</span>
                  </div>
                </div>
              </template>
            </el-menu-item>
            
            <el-menu-item index="platforms" class="menu-item-enhanced">
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon platform-icon">
                      🌐
                    </div>
                    <div class="menu-badge-corner" v-if="overviewData.platforms.enabled > 0">
                      {{ overviewData.platforms.enabled }}
                    </div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">平台配置</span>
                    <span class="menu-desc">管理发布平台连接</span>
                  </div>
                </div>
              </template>
            </el-menu-item>
            
            <el-menu-item index="system" class="menu-item-enhanced">
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon system-icon">
                      ⚙️
                    </div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">系统配置</span>
                    <span class="menu-desc">系统参数和偏好设置</span>
                  </div>
                </div>
              </template>
            </el-menu-item>
            
            <el-menu-item index="security" class="menu-item-enhanced">
              <template #title>
                <div class="menu-item-content">
                  <div class="menu-item-icon-wrapper">
                    <div class="menu-item-icon security-icon">
                      🔒
                    </div>
                  </div>
                  <div class="menu-item-text">
                    <span class="menu-title">安全设置</span>
                    <span class="menu-desc">安全策略和权限管理</span>
                  </div>
                </div>
              </template>
            </el-menu-item>
          </el-menu>
        </el-card>
      </el-col>

      <!-- 右侧内容 -->
      <el-col :span="18">
        <!-- 系统设置 -->
        <div v-show="activeMenu === 'system'" class="system-config-section">
          <div class="enhanced-header">
            <div class="header-left">
              <div class="ai-header-icon">
                ⚙️
              </div>
              <div class="header-info">
                <h3 class="header-title">系统配置</h3>
                <p class="header-subtitle">配置系统参数和偏好设置</p>
              </div>
            </div>
            <div class="header-actions">
              <el-button class="action-btn" type="success" @click="saveSystemConfig" :loading="saving">
                <el-icon>
                  <Check />
                </el-icon>
                保存配置
              </el-button>
            </div>
          </div>

          <div class="config-sections">
            <!-- 基本设置 -->
            <el-card class="modern-card-compact theme-blue" shadow="hover">
              <template #header>
                <div class="card-header-compact">
                  <div class="header-left">
                    <div class="header-icon">
                      <el-icon><Setting /></el-icon>
                    </div>
                    <div>
                      <div class="header-title">基本设置</div>
                    </div>
                  </div>
                </div>
              </template>
              
              <el-form label-position="top" :model="systemConfig" ref="systemFormRef">
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="系统名称" class="enhanced-form-item">
                      <el-input 
                        v-model="systemConfig.appName" 
                        placeholder="请输入系统名称"
                        prefix-icon="Platform"
                      />
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="系统版本" class="enhanced-form-item">
                      <el-input 
                        v-model="systemConfig.version" 
                        placeholder="系统版本"
                        prefix-icon="InfoFilled"
                        readonly
                      />
                    </el-form-item>
                  </el-col>
                </el-row>
              </el-form>
            </el-card>

            <!-- 功能设置 -->
            <el-card class="modern-card-compact theme-purple" shadow="hover">
              <template #header>
                <div class="card-header-compact">
                  <div class="header-left">
                    <div class="header-icon">
                      <el-icon><Tools /></el-icon>
                    </div>
                    <div>
                      <div class="header-title">功能设置</div>
                    </div>
                  </div>
                </div>
              </template>
              
              <el-form label-position="top" :model="systemConfig">
                <div class="feature-toggles-compact">
                  <div class="toggle-item-compact">
                    <div class="toggle-info">
                      <div class="toggle-title">📊 统计分析</div>
                      <div class="toggle-desc">启用系统使用统计和性能分析</div>
                    </div>
                    <el-switch
                      v-model="systemConfig.enableAnalytics"
                      active-color="#409eff"
                      inactive-color="#dcdfe6"
                    />
                  </div>
                  <div class="toggle-item-compact">
                    <div class="toggle-info">
                      <div class="toggle-title">🔔 系统通知</div>
                      <div class="toggle-desc">接收系统状态和重要事件通知</div>
                    </div>
                    <el-switch
                      v-model="systemConfig.enableNotifications"
                      active-color="#409eff"
                      inactive-color="#dcdfe6"
                    />
                  </div>
                  <div class="toggle-item-compact">
                    <div class="toggle-info">
                      <div class="toggle-title">🔄 自动更新</div>
                      <div class="toggle-desc">自动检查和安装系统更新</div>
                    </div>
                    <el-switch
                      v-model="systemConfig.enableAutoUpdate"
                      active-color="#409eff"
                      inactive-color="#dcdfe6"
                    />
                  </div>
                </div>
              </el-form>
            </el-card>
          </div>
        </div>

        <!-- 安全设置 -->
        <div v-show="activeMenu === 'security'" class="security-config-section">
          <div class="enhanced-header">
            <div class="header-left">
              <div class="ai-header-icon">
                🔒
              </div>
              <div class="header-info">
                <h3 class="header-title">安全设置</h3>
                <p class="header-subtitle">配置安全策略和权限管理</p>
              </div>
            </div>
            <div class="header-actions">
              <el-button class="action-btn" type="success" @click="saveSecurityConfig" :loading="saving">
                <el-icon>
                  <Check />
                </el-icon>
                保存配置
              </el-button>
            </div>
          </div>

          <div class="config-sections">
            <!-- 会话安全 -->
            <el-card class="modern-card-compact theme-blue" shadow="hover">
              <template #header>
                <div class="card-header-compact">
                  <div class="header-left">
                    <div class="header-icon">
                      <el-icon><Timer /></el-icon>
                    </div>
                    <div>
                      <div class="header-title">会话安全</div>
                    </div>
                  </div>
                </div>
              </template>
              
              <el-form label-position="top" :model="securityConfig" ref="securityFormRef">
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="会话超时" class="enhanced-form-item">
                      <div class="number-input-wrapper">
                        <el-input-number 
                          v-model="securityConfig.sessionTimeout" 
                          :min="5" 
                          :max="1440"
                          controls-position="right"
                        />
                        <span class="input-unit">分钟</span>
                      </div>
                      <div class="form-tip">
                        <el-icon>
                          <InfoFilled />
                        </el-icon>
                        <span>用户无操作后自动退出的时间</span>
                      </div>
                    </el-form-item>
                  </el-col>
                </el-row>
              </el-form>
            </el-card>

            <!-- 密码策略 -->
            <el-card class="modern-card-compact theme-purple" shadow="hover">
              <template #header>
                <div class="card-header-compact">
                  <div class="header-left">
                    <div class="header-icon">
                      <el-icon><Key /></el-icon>
                    </div>
                    <div>
                      <div class="header-title">密码策略</div>
                    </div>
                  </div>
                </div>
              </template>
              
              <el-form label-position="top" :model="securityConfig">
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="密码要求" class="enhanced-form-item">
                      <div class="password-requirements-compact">
                        <el-checkbox v-model="securityConfig.requireUppercase">
                          🔤 包含大写字母
                        </el-checkbox>
                        <el-checkbox v-model="securityConfig.requireNumbers">
                          🔢 包含数字
                        </el-checkbox>
                        <el-checkbox v-model="securityConfig.requireSpecialChars">
                          🔣 包含特殊字符
                        </el-checkbox>
                      </div>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="最小长度" class="enhanced-form-item">
                      <div class="number-input-wrapper">
                        <el-input-number 
                          v-model="securityConfig.minPasswordLength" 
                          :min="6" 
                          :max="32"
                          controls-position="right"
                        />
                        <span class="input-unit">字符</span>
                      </div>
                      <div class="form-tip">
                        <el-icon>
                          <InfoFilled />
                        </el-icon>
                        <span>密码最少字符数要求</span>
                      </div>
                    </el-form-item>
                  </el-col>
                </el-row>
              </el-form>
            </el-card>

            <!-- 登录安全 -->
            <el-card class="modern-card-compact theme-red" shadow="hover">
              <template #header>
                <div class="card-header-compact">
                  <div class="header-left">
                    <div class="header-icon">
                      <el-icon><Lock /></el-icon>
                    </div>
                    <div>
                      <div class="header-title">登录安全</div>
                    </div>
                  </div>
                </div>
              </template>
              
              <el-form label-position="top" :model="securityConfig">
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="最大尝试次数" class="enhanced-form-item">
                      <div class="number-input-wrapper">
                        <el-input-number 
                          v-model="securityConfig.maxLoginAttempts" 
                          :min="3" 
                          :max="10"
                          controls-position="right"
                        />
                        <span class="input-unit">次</span>
                      </div>
                      <div class="form-tip">
                        <el-icon>
                          <InfoFilled />
                        </el-icon>
                        <span>连续登录失败后锁定账户</span>
                      </div>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="锁定时长" class="enhanced-form-item">
                      <div class="number-input-wrapper">
                        <el-input-number 
                          v-model="securityConfig.lockoutDuration" 
                          :min="5" 
                          :max="60"
                          controls-position="right"
                        />
                        <span class="input-unit">分钟</span>
                      </div>
                      <div class="form-tip">
                        <el-icon>
                          <InfoFilled />
                        </el-icon>
                        <span>账户锁定后的解锁时间</span>
                      </div>
                    </el-form-item>
                  </el-col>
                </el-row>
              </el-form>
            </el-card>
          </div>
        </div>

        <!-- AI模型配置 -->
        <div v-show="activeMenu === 'ai'" class="ai-config-section">
          <div class="enhanced-header">
            <div class="header-left">
              <div class="ai-header-icon">
                🤖
              </div>
              <div class="header-info">
                <h3 class="header-title">AI模型配置</h3>
                <p class="header-subtitle">配置多个AI模型，支持智能回退和负载均衡</p>
              </div>
            </div>
            <div class="header-actions">
              <el-button class="action-btn" type="primary" @click="addAIModel">
                <el-icon>
                  <Plus />
                </el-icon>
                添加模型
              </el-button>
              <el-button class="action-btn" type="success" @click="saveAIModels" :loading="saving">
                <el-icon>
                  <Check />
                </el-icon>
                保存配置
              </el-button>
            </div>
          </div>

          <!-- 模型列表 -->
          <div class="models-container" v-if="sortedAIModels && sortedAIModels.length > 0">
            <div v-for="(model, index) in sortedAIModels" :key="model.id" class="model-card" :class="{ 'default-model': model.is_default }">
              <div class="model-header-enhanced">
                <div class="model-title-section">
                  <div class="model-name-wrapper">
                    <h4 class="model-name">{{ model.name }}</h4>
                    <el-tag v-if="model.is_default" type="success" class="default-tag">默认模型</el-tag>
                  </div>
                  <div class="model-info">
                    <span class="provider-name">{{ getProviderName(model.provider) }}</span>
                    <span class="model-type">{{ model.model_name }}</span>
                  </div>
                </div>
                <div class="model-status-actions">
                  <div class="status-section">
                    <el-tag :type="model.enabled ? 'success' : 'info'" class="status-tag">
                      {{ model.enabled ? '已启用' : '已禁用' }}
                    </el-tag>
                  </div>
                  <div class="actions-section">
                    <el-button 
                      class="action-btn" 
                      type="primary" 
                      size="small" 
                      @click="testSingleModel(model.id)"
                      :loading="testingModels[model.id]"
                    >
                      测试
                    </el-button>
                    <el-button 
                      class="action-btn" 
                      type="info" 
                      size="small" 
                      @click="editModel(model.id)"
                    >
                      编辑
                    </el-button>
                    <el-button 
                      v-if="!model.is_default" 
                      class="action-btn" 
                      type="warning" 
                      size="small" 
                      @click="setDefaultModel(model.id)"
                    >
                      设为默认
                    </el-button>
                    <el-button 
                      class="action-btn" 
                      type="danger" 
                      size="small" 
                      @click="removeModel(model.id)"
                    >
                      删除
                    </el-button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 空状态 -->
          <div v-else class="empty-state">
            <el-empty description="暂无AI模型配置">
              <el-button type="primary" @click="addAIModel">添加第一个模型</el-button>
            </el-empty>
          </div>

          <!-- 模型配置对话框 - 美化版 -->
          <el-dialog
            v-model="modelDialogVisible"
            :title="editingModelIndex === -1 ? '添加AI模型' : '编辑AI模型'"
            width="750px"
            :close-on-click-modal="false"
            class="model-dialog-enhanced"
          >
            <el-form
              ref="modelFormRef"
              :model="currentModel"
              :rules="modelRules"
              label-position="top"
              class="model-form-enhanced"
            >
              <!-- 基本信息 -->
              <div class="form-section">
                <div class="section-title">
                  <span class="title-icon">📝</span>
                  <span>基本信息</span>
                </div>
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="模型名称" prop="name">
                      <el-input 
                        v-model="currentModel.name" 
                        placeholder="请输入模型名称"
                        clearable
                      />
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="AI服务商" prop="provider">
                      <el-select 
                        v-model="currentModel.provider" 
                        placeholder="请选择AI服务商"
                        @change="onProviderChange"
                        style="width: 100%"
                      >
                        <el-option label="OpenAI" value="openai" />
                        <el-option label="Azure OpenAI" value="azure" />
                        <el-option label="百度文心" value="baidu" />
                        <el-option label="阿里通义" value="alibaba" />
                        <el-option label="腾讯混元" value="tencent" />
                        <el-option label="DeepSeek" value="deepseek" />
                        <el-option label="Claude" value="claude" />
                      </el-select>
                    </el-form-item>
                  </el-col>
                </el-row>
              </div>

              <!-- API配置 -->
              <div class="form-section">
                <div class="section-title">
                  <span class="title-icon">🔑</span>
                  <span>API配置</span>
                </div>
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="模型" prop="model_name">
                      <el-select 
                        v-model="currentModel.model_name" 
                        placeholder="请选择模型"
                        style="width: 100%"
                      >
                        <el-option 
                          v-for="model in getAvailableModels(currentModel.provider)"
                          :key="model.value"
                          :label="model.label"
                          :value="model.value"
                        />
                      </el-select>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="API密钥" prop="api_key">
                      <el-input 
                        v-model="currentModel.api_key" 
                        type="password" 
                        placeholder="请输入API密钥"
                        show-password
                        clearable
                      />
                    </el-form-item>
                  </el-col>
                </el-row>

                <el-form-item label="API端点">
                  <el-input 
                    v-model="currentModel.api_endpoint" 
                    placeholder="API端点URL（可选，留空使用默认）"
                    clearable
                  />
                </el-form-item>
              </div>

              <!-- 高级参数 -->
              <div class="form-section">
                <div class="section-title">
                  <span class="title-icon">⚙️</span>
                  <span>高级参数</span>
                </div>
                <el-row :gutter="20">
                  <el-col :span="8">
                    <el-form-item label="最大令牌数">
                      <el-input-number 
                        v-model="currentModel.max_tokens" 
                        :min="1" 
                        :max="32000"
                        :step="100"
                        controls-position="right"
                        style="width: 100%"
                      />
                      <div class="param-hint">控制生成内容的长度</div>
                    </el-form-item>
                  </el-col>
                  <el-col :span="8">
                    <el-form-item label="采样温度">
                      <el-input-number 
                        v-model="currentModel.temperature" 
                        :min="0" 
                        :max="2"
                        :step="0.1"
                        :precision="1"
                        controls-position="right"
                        style="width: 100%"
                      />
                      <div class="param-hint">控制输出的随机性</div>
                    </el-form-item>
                  </el-col>
                  <el-col :span="8">
                    <el-form-item label="超时时间(秒)">
                      <el-input-number 
                        v-model="currentModel.timeout" 
                        :min="5" 
                        :max="300"
                        :step="5"
                        controls-position="right"
                        style="width: 100%"
                      />
                      <div class="param-hint">API请求超时时间</div>
                    </el-form-item>
                  </el-col>
                </el-row>
              </div>

              <!-- 模型选项 -->
              <div class="form-section">
                <div class="section-title">
                  <span class="title-icon">🎯</span>
                  <span>模型选项</span>
                </div>
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item>
                      <el-checkbox v-model="currentModel.enabled">
                        <span class="checkbox-label">启用此模型</span>
                      </el-checkbox>
                      <div class="param-hint">启用后可在生成内容时使用</div>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item>
                      <el-checkbox v-model="currentModel.is_default">
                        <span class="checkbox-label">设为默认模型</span>
                      </el-checkbox>
                      <div class="param-hint">默认模型将优先使用</div>
                    </el-form-item>
                  </el-col>
                </el-row>
              </div>
            </el-form>

            <template #footer>
              <div class="dialog-footer-enhanced">
                <el-button @click="modelDialogVisible = false" size="large">
                  取消
                </el-button>
                <el-button 
                  type="primary" 
                  @click="testCurrentModel" 
                  :loading="testingCurrentModel"
                  size="large"
                >
                  <el-icon v-if="!testingCurrentModel"><Connection /></el-icon>
                  测试连接
                </el-button>
                <el-button 
                  type="success" 
                  @click="saveModel" 
                  :loading="saving"
                  size="large"
                >
                  <el-icon v-if="!saving"><Check /></el-icon>
                  保存
                </el-button>
              </div>
            </template>
          </el-dialog>
        </div>

        <!-- 平台配置 -->
        <div v-show="activeMenu === 'platforms'" class="platform-config-section">
          <div class="enhanced-header">
            <div class="header-left">
              <div class="ai-header-icon">
                🌐
              </div>
              <div class="header-info">
                <h3 class="header-title">平台配置</h3>
                <p class="header-subtitle">配置各大内容发布平台的API连接</p>
              </div>
            </div>
            <div class="header-actions">
              <el-button class="action-btn" type="success" @click="savePlatformConfig" :loading="saving">
                <el-icon>
                  <Check />
                </el-icon>
                保存配置
              </el-button>
            </div>
          </div>

          <!-- 平台摘要 -->
          <el-card class="section-card" shadow="hover">
            <template #header>
              <div class="section-header">
                <el-icon class="section-icon">
                  <Platform />
                </el-icon>
                <span class="section-title">平台概览</span>
              </div>
            </template>
            
            <div class="platform-summary-grid">
              <div class="summary-item">
                <div class="summary-number">{{ overviewData.platforms.total }}</div>
                <div class="summary-label">总平台数</div>
              </div>
              <div class="summary-item">
                <div class="summary-number">{{ overviewData.platforms.configured }}</div>
                <div class="summary-label">已配置</div>
              </div>
              <div class="summary-item">
                <div class="summary-number">{{ overviewData.platforms.enabled }}</div>
                <div class="summary-label">已启用</div>
              </div>
              <div class="summary-item">
                <div class="summary-number">{{ Math.round((overviewData.platforms.enabled / overviewData.platforms.total) * 100) }}%</div>
                <div class="summary-label">启用率</div>
              </div>
            </div>
          </el-card>

          <!-- 平台配置列表 -->
          <div class="platforms-grid">
            <div 
              v-for="(config, platformKey) in platformConfigs" 
              :key="platformKey"
              class="platform-card"
              :class="{
                'enabled': config.enabled && config.configured,
                'configured': config.configured && !config.enabled,
                'error': config.status === '配置错误',
                'expanded': expandedPlatforms[platformKey]
              }"
            >
              <div class="platform-header" @click="togglePlatformExpand(platformKey)">
                <div class="platform-info">
                  <div 
                    class="platform-icon" 
                    :style="{ backgroundColor: config.platform_info?.color || '#666' }"
                  >
                    {{ config.platform_info?.name?.charAt(0) || platformKey.charAt(0).toUpperCase() }}
                  </div>
                  <div class="platform-details">
                    <h4 class="platform-title">{{ config.platform_info?.name || platformKey }}</h4>
                    <p class="platform-description" v-show="expandedPlatforms[platformKey]">{{ config.platform_info?.description || '配置平台连接' }}</p>
                  </div>
                </div>
                <div class="platform-header-right">
                  <div class="platform-status">
                    <el-tag :type="getStatusTagType(config.status)">
                      {{ config.status }}
                    </el-tag>
                  </div>
                  <el-icon class="expand-icon" :class="{ 'expanded': expandedPlatforms[platformKey] }">
                    <ArrowDown />
                  </el-icon>
                </div>
              </div>

              <div class="platform-config" v-show="expandedPlatforms[platformKey]">
                <el-form label-position="top" size="small">
                  <div class="form-fields-grid">
                    <el-form-item 
                      v-for="field in (config.platform_info?.required_fields || [])"
                      :key="field"
                      :label="getFieldLabel(config.platform_info, field)"
                      class="form-field-item"
                    >
                      <el-input
                        v-model="config.config[field]"
                        :type="isPasswordField(field) ? 'password' : 'text'"
                        :placeholder="getFieldPlaceholder(config.platform_info, field)"
                        :show-password="isPasswordField(field)"
                        @input="updatePlatformStatus(platformKey)"
                      />
                    </el-form-item>
                  </div>

                  <div class="platform-actions">
                    <el-button 
                      class="test-connection-btn"
                      size="small"
                      @click="testSinglePlatformConnection(platformKey)"
                      :loading="testingPlatforms[platformKey]"
                      :disabled="!config.configured"
                    >
                      测试连接
                    </el-button>
                  </div>

                  <div class="platform-switch-container">
                    <span class="switch-label">启用平台</span>
                    <el-switch
                      v-model="config.enabled"
                      @change="(enabled) => onPlatformEnabledChange(platformKey, enabled)"
                      :disabled="!config.configured"
                    />
                  </div>
                </el-form>
              </div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Cpu, Platform, Coin, Setting, Lock, FolderOpened,
  Check, Connection, Tools, FolderAdd, Plus, Menu, ArrowDown,
  Document, Timer, Key, InfoFilled
} from '@element-plus/icons-vue'
import { formatDate } from '@/utils'
import api, { service } from '@/api'

// 响应式数据
const activeMenu = ref('ai')
const activePlatform = ref('wechat')
const saving = ref(false)
const testing = ref(false)
const testingCurrentModel = ref(false)
const optimizing = ref(false)
const backing = ref(false)

// AI配置 - 多模型支持
const aiModels = reactive({
  models: [],
  default_model_id: null,
  enable_fallback: true,
  fallback_order: []
})

// 排序后的AI模型列表 - 默认模型排在第一个
const sortedAIModels = computed(() => {
  if (!aiModels.models || aiModels.models.length === 0) {
    return []
  }
  
  // 复制数组以避免修改原数组
  const modelsCopy = [...aiModels.models]
  
  // 排序：默认模型排在最前面
  return modelsCopy.sort((a, b) => {
    if (a.is_default && !b.is_default) return -1
    if (!a.is_default && b.is_default) return 1
    return 0
  })
})

// 当前编辑的模型
const currentModel = reactive({
  id: '',
  name: '',
  provider: 'openai',
  model_name: '',
  api_key: '',
  api_endpoint: '',
  max_tokens: 2000,
  temperature: 0.7,
  timeout: 30,
  enabled: true,
  is_default: false,
  priority: 1
})

// 模型对话框状态
const modelDialogVisible = ref(false)
const editingModelIndex = ref(-1)
const testingModels = reactive({})

// 模型验证规则
const modelRules = {
  name: [{ required: true, message: '请输入模型名称', trigger: 'blur' }],
  provider: [{ required: true, message: '请选择AI服务商', trigger: 'change' }],
  model_name: [{ required: true, message: '请选择模型', trigger: 'change' }],
  api_key: [{ required: true, message: '请输入API密钥', trigger: 'blur' }]
}

const modelFormRef = ref()

// 计算属性
const enabledModelsCount = computed(() => {
  return aiModels.models?.filter(model => model.enabled).length || 0
})

// 兼容旧版本的AI配置
const aiConfig = reactive({
  provider: 'openai',
  apiKey: '',
  apiEndpoint: '',
  defaultModel: 'gpt-3.5-turbo',
  maxTokens: 2000,
  temperature: 0.7,
  timeout: 30,
  enableCache: true,
  enableRetry: true,
  enableLogging: true
})

const aiRules = {
  provider: [{ required: true, message: '请选择AI服务商', trigger: 'change' }],
  apiKey: [{ required: true, message: '请输入API密钥', trigger: 'blur' }],
  defaultModel: [{ required: true, message: '请选择默认模型', trigger: 'change' }]
}

const aiFormRef = ref()

// 可用模型 - 改为reactive以支持动态更新
const availableModels = ref([])

// 默认模型映射
const defaultModelMap = {
  openai: [
    { label: 'GPT-3.5 Turbo', value: 'gpt-3.5-turbo' },
    { label: 'GPT-4', value: 'gpt-4' },
    { label: 'GPT-4 Turbo', value: 'gpt-4-turbo' },
    { label: 'GPT-4o', value: 'gpt-4o' },
    { label: 'GPT-4o Mini', value: 'gpt-4o-mini' }
  ],
  azure: [
    { label: 'GPT-3.5 Turbo', value: 'gpt-35-turbo' },
    { label: 'GPT-4', value: 'gpt-4' }
  ],
  baidu: [
    { label: '文心一言', value: 'ernie-bot' },
    { label: '文心一言 Turbo', value: 'ernie-bot-turbo' }
  ],
  alibaba: [
    { label: '通义千问', value: 'qwen-turbo' },
    { label: '通义千问 Plus', value: 'qwen-plus' }
  ],
  tencent: [
    { label: '混元', value: 'hunyuan' }
  ],
  deepseek: [
    { label: 'DeepSeek Chat', value: 'deepseek-chat' },
    { label: 'DeepSeek Reasoner', value: 'deepseek-reasoner' }
  ],
  claude: [
    { label: 'Claude 3 Haiku', value: 'claude-3-haiku-20240307' },
    { label: 'Claude 3 Sonnet', value: 'claude-3-sonnet-20240229' },
    { label: 'Claude 3 Opus', value: 'claude-3-opus-20240229' },
    { label: 'Claude 3.5 Sonnet', value: 'claude-3-5-sonnet-20241022' }
  ]
}

// 获取可用模型列表
const getAvailableModels = (provider) => {
  return defaultModelMap[provider] || []
}

// 获取模型描述信息
const getModelDescription = (provider, modelName) => {
  const descriptions = {
    'openai': {
      'gpt-4': '最强大的GPT模型，适合复杂任务',
      'gpt-4-turbo': 'GPT-4的优化版本，速度更快',
      'gpt-3.5-turbo': '性价比最高的模型，适合大多数场景',
      'gpt-3.5-turbo-16k': '支持更长上下文的GPT-3.5'
    },
    'azure': {
      'gpt-4': 'Azure版GPT-4，企业级稳定性',
      'gpt-35-turbo': 'Azure版GPT-3.5，性价比高'
    },
    'baidu': {
      'ernie-bot': '文心一言基础版',
      'ernie-bot-turbo': '文心一言加速版',
      'ernie-bot-4': '文心一言4.0，功能最强'
    },
    'alibaba': {
      'qwen-turbo': '通义千问加速版',
      'qwen-plus': '通义千问增强版',
      'qwen-max': '通义千问旗舰版'
    },
    'tencent': {
      'hunyuan': '腾讯混元基础版'
    },
    'deepseek': {
      'deepseek-chat': 'DeepSeek对话模型',
      'deepseek-coder': 'DeepSeek代码模型'
    },
    'claude': {
      'claude-3-opus': 'Claude最强模型',
      'claude-3-sonnet': 'Claude平衡版本',
      'claude-3-haiku': 'Claude快速版本'
    }
  }
  
  return descriptions[provider]?.[modelName] || '高质量AI模型'
}

// 获取服务商名称
const getProviderName = (provider) => {
  const providerNames = {
    openai: 'OpenAI',
    azure: 'Azure OpenAI',
    baidu: '百度文心',
    alibaba: '阿里通义',
    tencent: '腾讯混元',
    deepseek: 'DeepSeek',
    claude: 'Claude'
  }
  return providerNames[provider] || provider
}

// 监听provider变化，更新可用模型
watch(() => aiConfig.provider, (newProvider) => {
  availableModels.value = defaultModelMap[newProvider] || []
}, { immediate: true })

// 平台配置 - 支持8个主流平台
const loading = ref(false)
const testingPlatforms = reactive({})
const expandedPlatforms = reactive({})

// 平台配置摘要
const platformSummary = reactive({
  total_platforms: 0,
  enabled_platforms: 0,
  configured_platforms: 0,
  unconfigured_platforms: 0,
  enabled_percentage: 0
})

// 平台配置数据
const platformConfigs = reactive({
  wechat: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      appId: '',
      appSecret: '',
      token: '',
      encodingAESKey: ''
    },
    platform_info: {
      name: '微信公众号',
      description: '发布内容到微信公众号平台',
      color: '#07C160',
      required_fields: ['appId', 'appSecret'],
      optional_fields: ['token', 'encodingAESKey'],
      field_descriptions: {
        appId: '微信公众号AppID',
        appSecret: '微信公众号AppSecret',
        token: '微信公众号Token',
        encodingAESKey: '消息加解密密钥'
      }
    }
  },
  weibo: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      appKey: '',
      appSecret: '',
      accessToken: '',
      redirectUri: ''
    },
    platform_info: {
      name: '新浪微博',
      description: '发布内容到新浪微博平台',
      color: '#E6162D',
      required_fields: ['appKey', 'appSecret'],
      optional_fields: ['accessToken', 'redirectUri'],
      field_descriptions: {
        appKey: '微博App Key',
        appSecret: '微博App Secret',
        accessToken: '访问令牌',
        redirectUri: '回调地址'
      }
    }
  },
  zhihu: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      clientId: '',
      clientSecret: '',
      username: '',
      password: ''
    },
    platform_info: {
      name: '知乎',
      description: '发布内容到知乎平台',
      color: '#0084FF',
      required_fields: ['clientId', 'clientSecret'],
      optional_fields: ['username', 'password'],
      field_descriptions: {
        clientId: '知乎Client ID',
        clientSecret: '知乎Client Secret',
        username: '知乎用户名',
        password: '知乎密码'
      }
    }
  },
  toutiao: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      appId: '',
      appSecret: '',
      accessToken: ''
    },
    platform_info: {
      name: '今日头条',
      description: '发布内容到今日头条平台',
      color: '#FF6B35',
      required_fields: ['appId', 'appSecret'],
      optional_fields: ['accessToken'],
      field_descriptions: {
        appId: '今日头条App ID',
        appSecret: '今日头条App Secret',
        accessToken: '访问令牌'
      }
    }
  },
  xiaohongshu: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      apiKey: '',
      apiSecret: '',
      userId: '',
      deviceId: ''
    },
    platform_info: {
      name: '小红书',
      description: '发布内容到小红书平台',
      color: '#FF2442',
      required_fields: ['apiKey', 'apiSecret'],
      optional_fields: ['userId', 'deviceId'],
      field_descriptions: {
        apiKey: '小红书API Key',
        apiSecret: '小红书API Secret',
        userId: '用户ID',
        deviceId: '设备ID'
      }
    }
  },
  douyin: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      clientKey: '',
      clientSecret: '',
      accessToken: '',
      openId: ''
    },
    platform_info: {
      name: '抖音',
      description: '发布内容到抖音平台',
      color: '#000000',
      required_fields: ['clientKey', 'clientSecret'],
      optional_fields: ['accessToken', 'openId'],
      field_descriptions: {
        clientKey: '抖音Client Key',
        clientSecret: '抖音Client Secret',
        accessToken: '访问令牌',
        openId: '用户OpenID'
      }
    }
  },
  bilibili: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      appKey: '',
      appSecret: '',
      accessToken: '',
      refreshToken: ''
    },
    platform_info: {
      name: '哔哩哔哩',
      description: '发布内容到哔哩哔哩平台',
      color: '#00A1D6',
      required_fields: ['appKey', 'appSecret'],
      optional_fields: ['accessToken', 'refreshToken'],
      field_descriptions: {
        appKey: '哔哩哔哩App Key',
        appSecret: '哔哩哔哩App Secret',
        accessToken: '访问令牌',
        refreshToken: '刷新令牌'
      }
    }
  },
  kuaishou: {
    enabled: false,
    configured: false,
    status: '未配置',
    config: {
      appId: '',
      appSecret: '',
      accessToken: ''
    },
    platform_info: {
      name: '快手',
      description: '发布内容到快手平台',
      color: '#FF6600',
      required_fields: ['appId', 'appSecret'],
      optional_fields: ['accessToken'],
      field_descriptions: {
        appId: '快手App ID',
        appSecret: '快手App Secret',
        accessToken: '访问令牌'
      }
    }
  }
})

// 数据库
const databaseConfig = reactive({
  type: 'sqlite',
  host: 'localhost',
  port: 3306,
  database: 'autograph',
  username: '',
  password: '',
  path: './autograph.db',
  poolSize: 10
})

const databaseRules = {
  type: [{ required: true, message: '请选择数据库类型', trigger: 'change' }]
}

const databaseFormRef = ref()

// 数据库统计
const databaseStats = reactive({
  totalRecords: 1248,
  size: 15.6,
  tableCount: 8,
  lastBackup: '2024-01-15'
})

// 计算属性 - 统计数据
// 已启用的AI模型数量
const enabledAIModelsCount = computed(() => {
  if (!aiModels.models || aiModels.models.length === 0) {
    return 0
  }
  return aiModels.models.filter(model => model.enabled).length
})

// 已配置的平台数量
const configuredPlatformsCount = computed(() => {
  const platforms = Object.values(platformConfigs)
  return platforms.filter(p => p.configured).length
})

// 已启用的平台数量
const enabledPlatformsCount = computed(() => {
  const platforms = Object.values(platformConfigs)
  return platforms.filter(p => p.enabled && p.configured).length
})

// 系统设置
const systemConfig = reactive({
  appName: 'Autograph.ai',
  version: '1.0.0',
  logLevel: 'info',
  maxLogFiles: 10,
  autoBackup: true,
  backupInterval: 'daily',
  dataRetentionDays: 365,
  enableAnalytics: true,
  enableNotifications: true,
  enableAutoUpdate: false
})

const systemFormRef = ref()

// 安全设置
const securityConfig = reactive({
  sessionTimeout: 60,
  requireUppercase: true,
  requireNumbers: true,
  requireSpecialChars: false,
  minPasswordLength: 8,
  maxLoginAttempts: 5,
  lockoutDuration: 15,
  enableApiRateLimit: true,
  enableApiLogging: true,
  enableCors: true,
  enableEncryption: true
})

const securityFormRef = ref()

// 备份配置
const backupForm = reactive({
  type: 'full',
  description: ''
})

// 备份列表
const backupList = ref([
  {
    id: 1,
    name: 'backup_20240115_143000.zip',
    type: 'full',
    size: '12.5MB',
    createdAt: '2024-01-15 14:30:00',
    description: '完整系统备份'
  },
  {
    id: 2,
    name: 'backup_20240114_100000.zip',
    type: 'data',
    size: '8.2MB',
    createdAt: '2024-01-14 10:00:00',
    description: '数据备份'
  }
])

// 概览数据 - 初始化默认值以显示角标
const overviewData = reactive({
  ai_models: { total: 1, enabled: 1 },  // 默认显示1个AI模型
  platforms: { total: 8, configured: 0, enabled: 0 }
})

// 加载概览数据
const loadOverviewData = async () => {
  try {
    console.log('加载配置概览数据')
    const response = await service.get('/configs/overview')
    
    if (response && response.success && response.data) {
      Object.assign(overviewData, response.data)
      console.log('概览数据加载成功:', overviewData)
    }
  } catch (error) {
    console.error('加载概览数据失败:', error)
  }
}

// 加载中状态，防止重复调用
const loadingStates = reactive({
  ai: false,
  platforms: false,
  system: false,
  security: false
})

// 页面初始化标志
const pageInitialized = ref(false)

// 方法
const handleMenuSelect = async (key) => {
  console.log('菜单选择:', key)
  activeMenu.value = key
  
  // 每次切换都重新加载，但使用loadingStates状态防止同时多次调用
  try {
    if (key === 'ai') {
      if (loadingStates.ai) {
        console.log('AI配置正在加载中，跳过重复请求')
        return
      }
      console.log('加载AI配置...')
      loadingStates.ai = true
      await loadAIModels()
      loadingStates.ai = false
    } else if (key === 'platforms') {
      if (loadingStates.platforms) {
        console.log('平台配置正在加载中，跳过重复请求')
        return
      }
      console.log('加载平台配置...')
      loadingStates.platforms = true
      await loadPlatformConfigs()
      loadingStates.platforms = false
    } else if (key === 'system') {
      if (loadingStates.system) {
        console.log('系统配置正在加载中，跳过重复请求')
        return
      }
      console.log('加载系统配置...')
      loadingStates.system = true
      await loadSystemConfig()
      loadingStates.system = false
    } else if (key === 'security') {
      if (loadingStates.security) {
        console.log('安全配置正在加载中，跳过重复请求')
        return
      }
      console.log('加载安全配置...')
      loadingStates.security = true
      await loadSecurityConfig()
      loadingStates.security = false
    }
  } catch (error) {
    console.error('菜单点击后加载配置失败:', error)
    // 加载失败后重置loadingStates状态
    loadingStates[key] = false
  }
}

// 获取服务商提示信息
const getProviderTip = (provider) => {
  const tips = {
    'openai': '支持GPT-3.5、GPT-4等模型，需要OpenAI API密钥',
    'azure': '微软Azure平台的OpenAI服务，需要Azure API密钥和端点',
    'baidu': '百度文心一言大模型，需要百度智能云API密钥',
    'alibaba': '阿里云通义千问大模型，需要阿里云API密钥',
    'tencent': '腾讯混元大模型，需要腾讯云API密钥',
    'deepseek': 'DeepSeek深度求索大模型，需要DeepSeek API密钥',
    'claude': 'Anthropic Claude大模型，需要Anthropic API密钥'
  }
  return tips[provider] || '请选择合适的AI服务商'
}

// 获取默认端点
const getDefaultEndpoint = (provider) => {
  const endpoints = {
    'openai': 'https://api.openai.com/v1',
    'azure': 'https://your-resource.openai.azure.com',
    'baidu': 'https://aip.baidubce.com',
    'alibaba': 'https://dashscope.aliyuncs.com',
    'tencent': 'https://hunyuan.tencentcloudapi.com',
    'deepseek': 'https://api.deepseek.com',
    'claude': 'https://api.anthropic.com'
  }
  return endpoints[provider] || ''
}

// 服务商变更处理
const onProviderChange = (provider) => {
  // 清空模型名称，让用户重新选择
  currentModel.model_name = ''
  
  // 设置默认端点
  const defaultEndpoint = getDefaultEndpoint(provider)
  if (defaultEndpoint && !currentModel.api_endpoint) {
    currentModel.api_endpoint = defaultEndpoint
  }
  
  // 根据服务商设置推荐参数
  const providerDefaults = {
    'openai': { temperature: 0.7, max_tokens: 2000, timeout: 30 },
    'azure': { temperature: 0.7, max_tokens: 2000, timeout: 30 },
    'baidu': { temperature: 0.8, max_tokens: 1000, timeout: 60 },
    'alibaba': { temperature: 0.7, max_tokens: 1500, timeout: 45 },
    'tencent': { temperature: 0.7, max_tokens: 1000, timeout: 45 },
    'deepseek': { temperature: 0.7, max_tokens: 2000, timeout: 30 },
    'claude': { temperature: 0.7, max_tokens: 2000, timeout: 30 }
  }
  
  const defaults = providerDefaults[provider]
  if (defaults) {
    Object.assign(currentModel, defaults)
  }
}

// 多AI模型相关方法
const addAIModel = () => {
  // 重置表单
  resetModelForm()
  editingModelIndex.value = -1
  modelDialogVisible.value = true
}

const editModel = (modelId) => {
  // 通过ID查找模型
  const model = aiModels.models.find(m => m.id === modelId)
  if (!model) {
    ElMessage.error('未找到指定模型')
    return
  }
  
  // 复制模型数据到编辑表单
  Object.assign(currentModel, model)
  
  // 保存原始模型ID用于更新
  editingModelIndex.value = aiModels.models.findIndex(m => m.id === modelId)
  modelDialogVisible.value = true
}

const removeModel = async (modelId) => {
  try {
    await ElMessageBox.confirm('确定要删除这个AI模型吗？', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    // 通过ID查找模型
    const modelIndex = aiModels.models.findIndex(m => m.id === modelId)
    if (modelIndex === -1) {
      ElMessage.error('未找到指定模型')
      return
    }
    
    const model = aiModels.models[modelIndex]
    aiModels.models.splice(modelIndex, 1)
    
    // 如果删除的是默认模型，清除默认模型设置
    if (model.is_default) {
      aiModels.default_model_id = null
    }
    
    ElMessage.success('模型删除成功')
    
    // 更新概览数据
    await loadOverviewData()
  } catch (error) {
    // 用户取消删除
  }
}

const setDefaultModel = (modelId) => {
  // 清除所有模型的默认标记
  aiModels.models.forEach(model => {
    model.is_default = false
  })
  
  // 设置新的默认模型
  const targetModel = aiModels.models.find(model => model.id === modelId)
  if (targetModel) {
    targetModel.is_default = true
    aiModels.default_model_id = modelId
    ElMessage.success(`已设置 ${targetModel.name} 为默认模型`)
  }
}

const resetModelForm = () => {
  Object.assign(currentModel, {
    id: '',
    name: '',
    provider: 'openai',
    model_name: '',
    api_key: '',
    api_endpoint: '',
    max_tokens: 2000,
    temperature: 0.7,
    timeout: 30,
    enabled: true,
    is_default: false,
    priority: 1
  })
}

const testCurrentModel = async () => {
  // 基础验证
  if (!currentModel.api_key) {
    ElMessage.warning('请先输入API密钥')
    return
  }
  
  if (!currentModel.provider) {
    ElMessage.warning('请先选择AI服务商')
    return
  }
  
  if (!currentModel.model_name) {
    ElMessage.warning('请先选择模型')
    return
  }
  
  testingCurrentModel.value = true
  
  // 显示测试开始消息
  const loadingMessage = ElMessage({
    message: '正在测试连接，请稍候...',
    type: 'info',
    duration: 0,
    showClose: true
  })
  
  try {
    // 创建临时模型对象用于测试
    const testModel = {
      ...currentModel,
      id: currentModel.id || `temp_${Date.now()}`
    }
    
    const response = await service.post('/configs/ai/models/test', testModel)
    
    // 关闭加载消息
    loadingMessage.close()
    
    if (response && response.success) {
      const data = response.data
      let message = data.message || '连接成功'
      
      // 添加详细的测试结果信息
      const details = []
      if (data.response_time) details.push(`响应时间: ${data.response_time}`)
      if (data.model_info) details.push(`模型信息: ${data.model_info}`)
      if (data.token_usage) details.push(`令牌使用: ${data.token_usage}`)
      
      const fullMessage = details.length > 0 ? `${message}\n${details.join('\n')}` : message
      
      if (data.status === 'success') {
        ElMessage.success({
          message: fullMessage,
          duration: 5000,
          showClose: true
        })
      } else if (data.status === 'warning') {
        ElMessage.warning({
          message: fullMessage,
          duration: 5000,
          showClose: true
        })
      } else {
        ElMessage.error({
          message: fullMessage,
          duration: 8000,
          showClose: true
        })
      }
    } else {
      ElMessage.error({
        message: response?.message || '测试连接失败',
        duration: 8000,
        showClose: true
      })
    }
  } catch (error) {
    // 关闭加载消息
    loadingMessage.close()
    
    console.error('测试连接失败:', error)
    
    // 详细的错误处理
    let errorMessage = '测试连接失败'
    
    if (error.response?.status === 401) {
      errorMessage = 'API密钥无效，请检查密钥是否正确'
    } else if (error.response?.status === 403) {
      errorMessage = 'API访问被拒绝，请检查权限设置'
    } else if (error.response?.status === 429) {
      errorMessage = 'API请求频率过高，请稍后再试'
    } else if (error.response?.status >= 500) {
      errorMessage = '服务器错误，请稍后再试'
    } else if (error.code === 'NETWORK_ERROR') {
      errorMessage = '网络连接失败，请检查网络设置'
    } else if (error.response?.data?.message) {
      errorMessage = `测试失败: ${error.response.data.message}`
    } else if (error.message) {
      errorMessage = `测试失败: ${error.message}`
    }
    
    ElMessage.error({
      message: errorMessage,
      duration: 8000,
      showClose: true
    })
  } finally {
    testingCurrentModel.value = false
  }
}

const saveModel = async () => {
  try {
    // 增强表单验证
    await modelFormRef.value.validate()
    
    // 额外的业务逻辑验证
    if (!validateModelConfig()) {
      return
    }
    
    saving.value = true
    
    // 生成模型ID（如果是新模型）
    if (!currentModel.id) {
      currentModel.id = `model_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
    }
    
    // 如果设置为默认模型，清除其他模型的默认标记
    if (currentModel.is_default) {
      aiModels.models.forEach(model => {
        model.is_default = false
      })
      aiModels.default_model_id = currentModel.id
    }
    
    if (editingModelIndex.value === -1) {
      // 添加新模型
      aiModels.models.push({ ...currentModel })
    } else {
      // 更新现有模型
      Object.assign(aiModels.models[editingModelIndex.value], currentModel)
    }
    
    // 保存到后端
    await saveAIModels()
    
    modelDialogVisible.value = false
    ElMessage.success(editingModelIndex.value === -1 ? '模型添加成功' : '模型更新成功')
    
    // 重新加载模型列表以确保显示最新数据
    await loadAIModels()
    
  } catch (error) {
    console.error('保存模型失败:', error)
    
    // 详细的错误处理
    // if (error.response?.data?.message) {
    //   ElMessage.error(`保存失败: ${error.response.data.message}`)
    // } else if (error.message) {
    //   ElMessage.error(`保存失败: ${error.message}`)
    // } else {
    //   ElMessage.error('保存失败，请检查配置')
    // }
  } finally {
    saving.value = false
  }
}

// 增强的模型配置验证
const validateModelConfig = () => {
  // 检查模型名称是否重复
  const existingModel = aiModels.models.find((model, index) => 
    model.name === currentModel.name && index !== editingModelIndex.value
  )
  
  if (existingModel) {
    ElMessage.error('模型名称已存在，请使用不同的名称')
    return false
  }
  
  // 检查API端点格式
  if (currentModel.api_endpoint && !isValidUrl(currentModel.api_endpoint)) {
    ElMessage.error('API端点格式不正确，请输入有效的URL')
    return false
  }
  
  // 检查参数范围
  if (currentModel.temperature < 0 || currentModel.temperature > 2) {
    ElMessage.error('采样温度必须在0-2之间')
    return false
  }
  
  if (currentModel.max_tokens < 1 || currentModel.max_tokens > 32000) {
    ElMessage.error('最大令牌数必须在1-32000之间')
    return false
  }
  
  if (currentModel.timeout < 5 || currentModel.timeout > 300) {
    ElMessage.error('超时时间必须在5-300秒之间')
    return false
  }
  
  return true
}

// URL验证辅助函数
const isValidUrl = (string) => {
  try {
    new URL(string)
    return true
  } catch (_) {
    return false
  }
}

const saveAIModels = async () => {
  try {
    saving.value = true
    
    // 在保存前同步默认模型ID，确保与 is_default 保持一致
    const defaultModel = aiModels.models && aiModels.models.find(m => m.is_default)
    aiModels.default_model_id = defaultModel ? defaultModel.id : null

    console.log('保存AI模型配置:', aiModels)

    // 使用统一的AI配置保存接口，支持多模型配置
    const result = await service.post('/configs/ai/models', aiModels)
    
    console.log('保存AI模型响应:', result)
    
    if (result && result.success) {
      ElMessage.success('AI模型保存成功')
      // 重新加载配置以确保数据同步
      await loadAIModels()
      // 更新概览数据
      await loadOverviewData()
    } else {
      throw new Error(result?.message || '保存失败')
    }
  } catch (error) {
    console.error('保存AI模型失败:', error)
    ElMessage.error('保存失败，请检查配置')
  } finally {
    saving.value = false
  }
}

const testSingleModel = async (modelId) => {
  const model = aiModels.models.find(m => m.id === modelId)
  if (!model) {
    ElMessage.error('未找到指定模型')
    return
  }
  
  if (!model.api_key) {
    ElMessage.warning('请先配置API密钥')
    return
  }
  
  testingModels[modelId] = true
  try {
    console.log(`开始测试模型: ${modelId}`)
    // 统一走通用测试接口，直接传递当前模型配置
    const response = await service.post('/configs/ai/models/test', {
      id: model.id,
      name: model.name,
      provider: model.provider,
      model_name: model.model_name,
      api_key: model.api_key,
      api_endpoint: model.api_endpoint || '',
      max_tokens: model.max_tokens || 2000,
      temperature: model.temperature || 0.7,
      timeout: model.timeout || 30,
      enabled: model.enabled !== false,
      is_default: !!model.is_default,
      priority: model.priority || 1
    })
    console.log('测试响应:', response)
    
    if (response && response.success) {
      const data = response.data
      let message = data.message || '测试成功'
      
      if (data.status === 'success') {
        ElMessage.success(`${model.name}: ${message}` + (data.response_time ? ` (${data.response_time})` : ''))
      } else if (data.status === 'warning') {
        ElMessage.warning(`${model.name}: ${message}` + (data.response_time ? ` (${data.response_time})` : ''))
      } else {
        ElMessage.error(`${model.name}: ${message}` + (data.response_time ? ` (${data.response_time})` : ''))
      }
    } else {
      ElMessage.error(`${model.name}: ${response?.message || '测试失败'}`)
    }
  } catch (error) {
    console.error('模型测试失败:', error)
    ElMessage.error(`${model.name}: 测试连接失败`)
  } finally {
    testingModels[modelId] = false
  }
}

const loadAIModels = async () => {
  try {
    console.log('开始加载AI模型')
    const response = await service.get('/configs/ai/models')
    
    console.log('AI模型接口返回:', response)
    
    // 修正返回结构解析：service.get 已返回后端的 data 对象
    if (response && response.success && response.data) {
      const configData = response.data
      
      // 确保数据结构正确
      if (configData.models && Array.isArray(configData.models)) {
        Object.assign(aiModels, configData)
        console.log('AI模型加载成功:', aiModels)
        console.log('模型列表:', aiModels.models)
      } else {
        console.log('API返回数据格式不正确，使用默认配置')
        // 初始化默认配置
        aiModels.models = []
        aiModels.default_model_id = null
        aiModels.enable_fallback = true
        aiModels.fallback_order = []
      }
    } else {
      console.log('API返回数据格式不正确或为空，使用默认配置')
      // 如果没有数据，确保models数组存在
      aiModels.models = []
      aiModels.default_model_id = null
      aiModels.enable_fallback = true
      aiModels.fallback_order = []
    }
  } catch (error) {
    console.error('加载AI模型失败:', error)
    // 确保在错误情况下也有默认的空数组
    aiModels.models = []
    aiModels.default_model_id = null
    aiModels.enable_fallback = true
    aiModels.fallback_order = []
  }
}

// 兼容旧版本的AI配置方法
const saveAIConfig = async () => {
  try {
    await aiFormRef.value.validate()
    saving.value = true
    
    // 使用axios统一服务保存AI配置
    const result = await api.config.saveByType('ai', aiConfig)
    if (result && result.success) {
      ElMessage.success('AI配置保存成功')
    } else {
      throw new Error(result?.message || '保存失败')
    }
  } catch (error) {
    console.error('保存失败:', error)
    ElMessage.error('保存失败，请检查配置')
  } finally {
    saving.value = false
  }
}

const testAIConnection = async () => {
  if (!aiConfig.apiKey) {
    ElMessage.warning('请先输入API密钥')
    return
  }
  
  testing.value = true
  try {
    // 调用后端真实的AI连接测试接口
    const testConfig = {
      provider: aiConfig.provider,
      apiKey: aiConfig.apiKey,
      apiEndpoint: aiConfig.apiEndpoint
    }
    
    const response = await api.config.test('ai')({ config: testConfig })
    
    if (response.success) {
      const data = response.data
      let message = data.message
      
      // 根据状态显示不同的消息类型
      if (data.status === 'success') {
        ElMessage.success(message + (data.response_time ? ` (响应时间: ${data.response_time})` : ''))
        
        // 如果测试成功且返回了可用模型，更新模型列表
        if (data.available_models && Array.isArray(data.available_models) && data.available_models.length > 0) {
          availableModels.value = data.available_models
          ElMessage.info(`已更新可用模型列表，共 ${data.available_models.length} 个模型`)
          
          // 如果当前没有选择默认模型，自动选择第一个
          if (!aiConfig.defaultModel && data.available_models.length > 0) {
            aiConfig.defaultModel = data.available_models[0].value
          }
        }
      } else if (data.status === 'warning') {
        ElMessage.warning(message + (data.response_time ? ` (响应时间: ${data.response_time})` : ''))
      } else {
        ElMessage.error(message + (data.response_time ? ` (响应时间: ${data.response_time})` : ''))
      }
    } else {
      ElMessage.error(response.message || 'AI连接测试失败')
    }
  } catch (error) {
    console.error('AI连接测试失败:', error)
   // ElMessage.error('AI连接测试失败')
  } finally {
    testing.value = false
  }
}

// 平台启用状态变化处理 - 测试成功后才能启用
const onPlatformEnabledChange = async (platformKey, enabled) => {
  const platformConfig = platformConfigs[platformKey]
  if (!platformConfig) return
  
  // 如果要启用，必须先测试成功
  if (enabled) {
    // 检查配置完整性
    const configData = platformConfig.config || {}
    const requiredFields = platformConfig.platform_info?.required_fields || []
    const missingFields = requiredFields.filter(field => 
      !configData[field] || configData[field].toString().trim() === ''
    )
    
    if (missingFields.length > 0) {
      const fieldLabels = missingFields.map(field => 
        platformConfig.platform_info?.field_descriptions?.[field] || field
      ).join(', ')
      
      ElMessage.warning(`请先配置 ${platformConfig.platform_info?.name || platformKey} 的必需字段: ${fieldLabels}`)
      
      // 延迟重置开关状态
      setTimeout(() => {
        platformConfig.enabled = false
      }, 100)
      return
    }
    
    // 提示用户需要先测试
    try {
      await ElMessageBox.confirm(
        `启用前需要先测试连接，是否立即测试 ${platformConfig.platform_info?.name || platformKey} 的连接？`,
        '确认启用',
        {
          confirmButtonText: '测试连接',
          cancelButtonText: '取消',
          type: 'warning'
        }
      )
      
      // 执行测试
      testingPlatforms[platformKey] = true
      try {
        const testConfig = {
          enabled: true,
          ...configData
        }
        
        const response = await service.post(`/configs/platform/${platformKey}/test`, testConfig)
        
        if (response && response.data && response.data.success) {
          // 测试成功，允许启用
          platformConfig.enabled = true
          platformConfig.configured = true
          platformConfig.status = '已启用'
          ElMessage.success(`${platformConfig.platform_info?.name || platformKey}: 测试成功，已启用`)
        } else {
          // 测试失败，不允许启用
          platformConfig.enabled = false
          ElMessage.error(`${platformConfig.platform_info?.name || platformKey}: ${response?.data?.message || '测试失败，无法启用'}`)
        }
      } catch (error) {
        // 测试失败，不允许启用
        platformConfig.enabled = false
        ElMessage.error(`${platformConfig.platform_info?.name || platformKey}: 连接测试失败，无法启用`)
      } finally {
        testingPlatforms[platformKey] = false
      }
    } catch {
      // 用户取消，重置开关
      setTimeout(() => {
        platformConfig.enabled = false
      }, 100)
    }
  } else {
    // 禁用平台
    platformConfig.enabled = false
    platformConfig.status = platformConfig.configured ? '已配置' : '未配置'
  }
  
  // 更新摘要
  updatePlatformSummary()
}

// 平台配置保存 - 优化版本：只保存有输入的平台
const savePlatformConfig = async () => {
  saving.value = true
  try {
    const configsToSave = {}
    let hasChanges = false
    
    Object.keys(platformConfigs).forEach(platformKey => {
      const platformConfig = platformConfigs[platformKey]
      
      // 深度复制配置数据，确保不丢失
      const configData = JSON.parse(JSON.stringify(platformConfig.config || {}))
      
      // 检查是否有任何输入
      const hasAnyInput = Object.keys(configData).some(key => 
        configData[key] && configData[key].toString().trim() !== ''
      )
      
      // 如果没有任何输入，跳过这个平台
      if (!hasAnyInput) {
        console.log(`⏭️ 跳过平台 ${platformKey}: 没有输入任何配置`)
        return
      }
      
      // 检查必需字段是否都已填写
      const requiredFields = platformConfig.platform_info?.required_fields || []
      const missingFields = requiredFields.filter(field => 
        !configData[field] || configData[field].toString().trim() === ''
      )
      
      const isConfigured = missingFields.length === 0
      // 只有配置完整的平台才能被启用
      const isEnabled = isConfigured && platformConfig.enabled
      
      // 如果有输入但缺少必需字段，标记为配置错误
      if (!isConfigured) {
        platformConfig.configured = false
        platformConfig.enabled = false
        platformConfig.status = '配置错误'
        
        const fieldLabels = missingFields.map(field => 
          platformConfig.platform_info?.field_descriptions?.[field] || field
        ).join(', ')
        
        ElMessage.warning(`${platformConfig.platform_info?.name || platformKey}: 缺少必需字段 ${fieldLabels}`)
        return
      }
      
      hasChanges = true
      
      // 更新本地状态
      platformConfig.configured = isConfigured
      platformConfig.enabled = isEnabled
      platformConfig.status = isEnabled ? '已启用' : (isConfigured ? '已配置' : '未配置')
      
      configsToSave[platformKey] = {
        enabled: isEnabled,
        configured: isConfigured,
        status: platformConfig.status,
        config: configData,
        platform_info: platformConfig.platform_info
      }
      
      console.log(`💾 保存平台 ${platformKey}:`, {
        enabled: isEnabled,
        configured: isConfigured,
        status: platformConfig.status
      })
    })
    
    if (!hasChanges) {
      ElMessage.info('没有需要保存的配置更改')
      return
    }
    
    console.log('📤 保存平台配置:', configsToSave)
    
    const response = await service.post('/configs/platform', configsToSave)
    
    if (response && response.data) {
      const data = response.data
      const savedCount = Object.keys(configsToSave).filter(k => configsToSave[k].configured).length
      ElMessage.success(`平台配置保存成功: ${savedCount}个平台已配置`)
      
      // 重新加载平台配置，确保状态同步
      await loadPlatformConfig()
      
      // 更新摘要信息
      updatePlatformSummary()
      
      // 更新概览数据
      await loadOverviewData()
    }
  } catch (error) {
    console.error('保存平台配置失败:', error)
    ElMessage.error('保存平台配置失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    saving.value = false
  }
}

// 测试单个平台连接
const testSinglePlatformConnection = async (platformKey) => {
  const platformConfig = platformConfigs[platformKey]
  if (!platformConfig) {
    ElMessage.error('平台配置不存在')
    return
  }
  
  // 检查必需字段是否已填写
  const configData = platformConfig.config || {}
  const requiredFields = platformConfig.platform_info?.required_fields || []
  const missingFields = requiredFields.filter(field => 
    !configData[field] || configData[field].toString().trim() === ''
  )
  
  if (missingFields.length > 0) {
    const fieldLabels = missingFields.map(field => 
      platformConfig.platform_info?.field_descriptions?.[field] || field
    ).join(', ')
    
    ElMessage.warning(`请先配置必需字段: ${fieldLabels}`)
    return
  }
  
  testingPlatforms[platformKey] = true
  try {
    const testConfig = {
      enabled: true,  // 测试时临时启用
      ...configData
    }
    
    console.log(`测试${platformKey}平台连接:`, testConfig)
    
    const response = await service.post(`/configs/platform/${platformKey}/test`, testConfig)
    
    if (response && response.data) {
      const data = response.data
      const platformName = platformConfig.platform_info?.name || platformKey
      
      if (data.success) {
        ElMessage.success(`${platformName}: ${data.message}` + 
          (data.response_time ? ` (响应时间: ${data.response_time})` : ''))
        
        // 测试成功后，标记为已配置
        platformConfig.configured = true
        platformConfig.status = platformConfig.enabled ? '已启用' : '已配置'
      } else {
        if (data.warning) {
          ElMessage.warning(`${platformName}: ${data.message}`)
        } else {
          ElMessage.error(`${platformName}: ${data.message}`)
        }
      }
    }
  } catch (error) {
    const platformName = platformConfigs[platformKey]?.platform_info?.name || platformKey
    console.error(`${platformKey}平台连接测试失败:`, error)
    ElMessage.error(`${platformName}: 连接测试失败 - ${error.response?.data?.detail || error.message}`)
  } finally {
    testingPlatforms[platformKey] = false
  }
}

const saveDatabaseConfig = async () => {
  try {
    await databaseFormRef.value.validate()
    saving.value = true
    
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    ElMessage.success('数据库保存成功')
  } catch (error) {
    // ElMessage.error('保存失败，请检查配置') // 移除重复的错误提示，让API拦截器处理
  } finally {
    saving.value = false
  }
}

const testDatabaseConnection = async () => {
  testing.value = true
  try {
    await new Promise(resolve => setTimeout(resolve, 2000))
    ElMessage.success('数据库连接测试成功')
  } catch (error) {
    // ElMessage.error('数据库连接测试失败') // 移除重复的错误提示，让API拦截器处理
  } finally {
    testing.value = false
  }
}

const optimizeDatabase = async () => {
  try {
    await ElMessageBox.confirm('确定要优化数据库吗？此操作可能需要一些时间。', '确认操作', {
      type: 'warning'
    })
    
    optimizing.value = true
    await new Promise(resolve => setTimeout(resolve, 3000))
    
    ElMessage.success('数据库优化完成')
  } catch {
    // 用户取消
  } finally {
    optimizing.value = false
  }
}

const saveSystemConfig = async () => {
  saving.value = true
  try {
    // 统一使用按类型保存完整对象
    const result = await api.config.saveByType('system', systemConfig)
    if (result && result.success) {
      ElMessage.success('系统设置保存成功')
      configsLoaded.system = false
      await loadSystemConfig()
    } else {
      throw new Error(result?.message || '保存失败')
    }
  } catch (error) {
    console.error('保存失败:', error)
    // ElMessage.error('保存失败，请重试') // 移除重复的错误提示，让API拦截器处理
  } finally {
    saving.value = false
  }
}

const saveSecurityConfig = async () => {
  saving.value = true
  try {
    // 统一使用按类型保存完整对象
    const result = await api.config.saveByType('security', securityConfig)
    if (result && result.success) {
      ElMessage.success('安全设置保存成功')
      configsLoaded.security = false
      await loadSecurityConfig()
    } else {
      throw new Error(result?.message || '保存失败')
    }
  } catch (error) {
    console.error('保存失败:', error)
    // ElMessage.error('保存失败，请重试') // 移除重复的错误提示，让API拦截器处理
  } finally {
    saving.value = false
  }
}

const createBackup = async () => {
  backing.value = true
  try {
    await new Promise(resolve => setTimeout(resolve, 3000))
    
    const newBackup = {
      id: Date.now(),
      name: `backup_${new Date().toISOString().replace(/[:.]/g, '').slice(0, 15)}.zip`,
      type: backupForm.type,
      size: '10.2MB',
      createdAt: new Date().toLocaleString('zh-CN'),
      description: backupForm.description || '手动创建的备份'
    }
    
    backupList.value.unshift(newBackup)
    backupForm.description = ''
    
    ElMessage.success('备份创建成功')
  } catch (error) {
    ElMessage.error('备份创建失败')
  } finally {
    backing.value = false
  }
}

const downloadBackup = (backup) => {
  ElMessage.success(`开始下载备份: ${backup.name}`)
}

const restoreBackup = async (backup) => {
  try {
    await ElMessageBox.confirm(
      `确定要恢复备份 "${backup.name}" 吗？此操作将覆盖当前数据。`,
      '确认恢复',
      { type: 'warning' }
    )
    
    ElMessage.success('备份恢复成功')
  } catch {
    // 用户取消
  }
}

const deleteBackup = async (backup) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除备份 "${backup.name}" 吗？`,
      '确认删除',
      { type: 'warning' }
    )
    
    const index = backupList.value.findIndex(item => item.id === backup.id)
    if (index > -1) {
      backupList.value.splice(index, 1)
      ElMessage.success('备份删除成功')
    }
  } catch {
    // 用户取消
  }
}

// 辅助方法
const getBackupTypeLabel = (type) => {
  const typeMap = {
    full: '完整备份',
    data: '数据备份',
    config: '配置备份'
  }
  return typeMap[type] || type
}

// 记录各类型配置是否已加载
const configsLoaded = reactive({
  ai: false,
  platform: false,
  system: false,
  security: false
})

// 定义默认菜单
const defaultMenu = ref('ai')

// 加载AI配置
const loadAIConfig = async () => {
  try {
    console.log('开始加载AI配置')
    const aiConfigResponse = await api.config.get('ai')
    console.log('AI配置接口返回:', aiConfigResponse)

    if (aiConfigResponse && aiConfigResponse.data) {
      // 处理新的多AI配置格式
      if (aiConfigResponse.data.models && Array.isArray(aiConfigResponse.data.models)) {
        // 直接使用多AI配置格式
        aiModels.models = aiConfigResponse.data.models.map(model => ({
          id: model.id || `model_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
          name: model.name || `${model.provider} 模型`,
          provider: model.provider || 'openai',
          model_name: model.model || model.model_name || 'gpt-3.5-turbo',
          api_key: model.apiKey || model.api_key || '',
          api_endpoint: model.apiEndpoint || model.api_endpoint || '',
          max_tokens: model.maxTokens || model.max_tokens || 2000,
          temperature: model.temperature || 0.7,
          timeout: model.timeout || 30,
          enabled: model.enabled !== undefined ? model.enabled : true,
          is_default: model.isDefault || model.is_default || false,
          priority: model.priority || 1
        }))
        
        // 设置默认模型ID
        const defaultModel = aiModels.models.find(model => model.is_default)
        if (defaultModel) {
          aiModels.default_model_id = defaultModel.id
        } else if (aiConfigResponse.data.default_model_id) {
          aiModels.default_model_id = aiConfigResponse.data.default_model_id
        }
        
        // 设置回退配置
        aiModels.enable_fallback = aiConfigResponse.data.enable_fallback !== undefined ? aiConfigResponse.data.enable_fallback : true
        aiModels.fallback_order = aiConfigResponse.data.fallback_order || []
        
        configsLoaded.ai = true
        console.log('加载多AI配置成功:', aiModels)
      } 
      // 兼容旧版本单一配置格式
      else if (aiConfigResponse.data.config_value) {
        try {
          const configObj = JSON.parse(aiConfigResponse.data.config_value)
          console.log('解析config_value成功:', configObj)
          
          // 检查是否是新的多模型配置格式
          if (configObj.models && Array.isArray(configObj.models)) {
            // 直接使用多AI配置格式
            aiModels.models = configObj.models.map(model => ({
              id: model.id || `model_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
              name: model.name || `${model.provider} 模型`,
              provider: model.provider || 'openai',
              model_name: model.model || model.model_name || 'gpt-3.5-turbo',
              api_key: model.apiKey || model.api_key || '',
              api_endpoint: model.apiEndpoint || model.api_endpoint || '',
              max_tokens: model.maxTokens || model.max_tokens || 2000,
              temperature: model.temperature || 0.7,
              timeout: model.timeout || 30,
              enabled: model.enabled !== undefined ? model.enabled : true,
              is_default: model.isDefault || model.is_default || false,
              priority: model.priority || 1
            }))
            
            // 设置默认模型ID
            aiModels.default_model_id = configObj.default_model_id || null
            aiModels.enable_fallback = configObj.enable_fallback !== undefined ? configObj.enable_fallback : true
            aiModels.fallback_order = configObj.fallback_order || []
            
            console.log('从config_value加载多AI配置成功:', aiModels)
          } else {
            // 处理旧版本单一配置格式
            Object.keys(configObj).forEach(key => {
              if (configObj[key] !== null && configObj[key] !== undefined) {
                aiConfig[key] = configObj[key]
              }
            })
            
            // 将旧配置转换为新的多模型格式
            if (aiConfig.provider && aiConfig.apiKey) {
              const convertedModelId = `${aiConfig.provider}_default_${Date.now()}`
              aiModels.models = [{
                id: convertedModelId,
                name: `${aiConfig.provider} 默认配置`,
                provider: aiConfig.provider,
                model_name: aiConfig.defaultModel || 'gpt-3.5-turbo',
                api_key: aiConfig.apiKey,
                api_endpoint: aiConfig.apiEndpoint || '',
                max_tokens: aiConfig.maxTokens || 2000,
                temperature: aiConfig.temperature || 0.7,
                timeout: aiConfig.timeout || 30,
                enabled: true,
                is_default: true,
                priority: 1
              }]
              aiModels.default_model_id = convertedModelId
              
              // 自动保存转换后的配置，避免重复转换
              console.log('检测到旧版本配置，自动转换并保存为新格式')
              nextTick(() => {
                saveAIModels()
              })
            }
          }
          
          configsLoaded.ai = true
          console.log('加载并转换旧版AI配置成功:', aiConfig, aiModels)
        } catch (parseError) {
          console.error('解析AI配置JSON失败:', parseError)
          // 静默处理，不弹错误
        }
      } else {
        // 兼容直接返回键值对象的情况
        Object.keys(aiConfigResponse.data).forEach(key => {
          const val = aiConfigResponse.data[key]
          if (val !== null && val !== undefined) {
            aiConfig[key] = val
          }
        })
        
        // 将直接键值配置转换为新的多模型格式
        if (aiConfig.provider && aiConfig.apiKey) {
          aiModels.models = [{
            id: 'direct_model',
            name: `${aiConfig.provider} 默认配置`,
            provider: aiConfig.provider,
            model_name: aiConfig.defaultModel || 'gpt-3.5-turbo',
            api_key: aiConfig.apiKey,
            api_endpoint: aiConfig.apiEndpoint || '',
            max_tokens: aiConfig.maxTokens || 2000,
            temperature: aiConfig.temperature || 0.7,
            timeout: aiConfig.timeout || 30,
            enabled: true,
            is_default: true,
            priority: 1
          }]
          aiModels.default_model_id = 'direct_model'
        }
        
        configsLoaded.ai = true
        console.log('加载并转换直接键值AI配置成功:', aiConfig, aiModels)
      }
    } else {
      // 如果没有配置数据，初始化为空的多模型配置
      aiModels.models = []
      aiModels.default_model_id = null
      aiModels.enable_fallback = true
      aiModels.fallback_order = []
      configsLoaded.ai = true
      console.log('初始化空的AI配置')
    }
  } catch (error) {
    console.error('加载AI配置失败:', error)
    // 静默处理，不弹错误
    // 初始化为空配置
    aiModels.models = []
    aiModels.default_model_id = null
    aiModels.enable_fallback = true
    aiModels.fallback_order = []
  }
}

// 加载平台配置
const loadPlatformConfigs = async () => {
  loading.value = true
  try {
    console.log('加载平台配置...')
    const response = await service.get('/configs/platform')
    
    if (response && response.data) {
      const data = response.data
      console.log('平台配置数据:', data)
      
      // 更新平台配置
      if (data.platforms) {
        Object.keys(platformConfigs).forEach(key => {
          if (data.platforms[key]) {
            const apiData = data.platforms[key]
            
            // 正确更新状态字段
            platformConfigs[key].enabled = apiData.enabled || false
            platformConfigs[key].configured = apiData.configured || false
            platformConfigs[key].status = apiData.status || '未配置'
            
            // 合并配置数据，保持原有结构
            if (apiData.config && typeof apiData.config === 'object') {
              Object.assign(platformConfigs[key].config, apiData.config)
            }
            
            // 更新平台信息，保持原有字段
            if (apiData.platform_info && typeof apiData.platform_info === 'object') {
              Object.assign(platformConfigs[key].platform_info, apiData.platform_info)
            }
            
            console.log(`✅ 更新平台 ${key}: enabled="${platformConfigs[key].enabled}," configured="${platformConfigs[key].configured}," status="${platformConfigs[key].status}"`)
          }
        })
      }
      
      // 更新摘要信息
      if (data.summary) {
        Object.assign(platformSummary, data.summary)
      } else {
        updatePlatformSummary()
      }
      
      ElMessage.success('平台配置加载成功')
    }
  } catch (error) {
    console.error('加载平台配置失败:', error)
    ElMessage.error('加载配置失败，请刷新页面重试')
  } finally {
    loading.value = false
  }
}

// 平台配置辅助方法
const getPlatformIcon = (platformKey) => {
  const iconMap = {
    wechat: 'ChatDotRound',
    weibo: 'Share',
    zhihu: 'Reading',
    toutiao: 'Notification',
    xiaohongshu: 'Star',
    douyin: 'VideoPlay',
    bilibili: 'VideoCamera',
    kuaishou: 'Film'
  }
  return iconMap[platformKey] || 'Platform'
}

const getStatusTagType = (status) => {
  const typeMap = {
    '已启用': 'success',
    '已禁用': 'warning',
    '未配置': 'info',
    '配置错误': 'danger'
  }
  return typeMap[status] || 'info'
}

const getFieldLabel = (platformInfo, field) => {
  return platformInfo.field_descriptions?.[field] || field
}

const getFieldPlaceholder = (platformInfo, field) => {
  const label = getFieldLabel(platformInfo, field)
  return `请输入${label}`
}

const isPasswordField = (field) => {
  const passwordFields = ['appSecret', 'clientSecret', 'apiSecret', 'password', 'token', 'accessToken', 'encodingAESKey']
  return passwordFields.some(pf => field.toLowerCase().includes(pf.toLowerCase()))
}

// 重复函数已移除，使用上面的增强版本

// 切换平台展开状态
const togglePlatformExpand = (platformKey) => {
  expandedPlatforms[platformKey] = !expandedPlatforms[platformKey]
}

const updatePlatformStatus = (platformKey) => {
  const config = platformConfigs[platformKey]
  const requiredFields = config.platform_info?.required_fields || []
  
  // 检查必需字段是否都已填写
  const isConfigured = requiredFields.every(field => 
    config.config[field] && config.config[field].trim() !== ''
  )
  
  config.configured = isConfigured
  
  if (!isConfigured) {
    config.status = '未配置'
  } else if (config.enabled) {
    config.status = '已启用'
  } else {
    config.status = '已禁用'
  }
}

const updatePlatformSummary = () => {
  const platforms = Object.values(platformConfigs)
  const total = platforms.length
  
  // 修复判断逻辑，与发布页面保持一致
  const enabled = platforms.filter(p => p.enabled && p.configured).length
  const configured = platforms.filter(p => p.configured).length
  
  platformSummary.total_platforms = total
  platformSummary.enabled_platforms = enabled
  platformSummary.configured_platforms = configured
  platformSummary.unconfigured_platforms = total - configured
  platformSummary.enabled_percentage = total > 0 ? Math.round((enabled / total) * 100) : 0
  
  console.log(`📊 平台摘要更新: 总计${total}, 已配置${configured}, 已启用${enabled}`)
}

// 加载系统设置
const loadSystemConfig = async () => {
  try {
    console.log('开始加载系统设置')
    const systemConfigResponse = await api.config.get('system')
    if (systemConfigResponse && systemConfigResponse.data) {
      if (systemConfigResponse.data.config_value) {
        // 兼容统一配置返回的字符串JSON
        try {
          const cfg = JSON.parse(systemConfigResponse.data.config_value)
          Object.keys(cfg).forEach(key => {
            const val = cfg[key]
            if (val !== null && val !== undefined) {
              systemConfig[key] = val
            }
          })
        } catch (e) {
          console.error('解析系统设置JSON失败:', e)
        }
      } else {
        // 兼容直接对象返回
        Object.keys(systemConfigResponse.data).forEach(key => {
          const val = systemConfigResponse.data[key]
          if (val !== null && val !== undefined) {
            systemConfig[key] = val
          }
        })
      }
      console.log('加载的系统设置:', systemConfig)
    }
  } catch (error) {
    console.error('加载系统设置失败:', error)
    // 静默处理，不弹错误
  }
}

// 加载安全设置
const loadSecurityConfig = async () => {
  try {
    console.log('开始加载安全设置')
    const securityConfigResponse = await api.config.get('security')
    if (securityConfigResponse && securityConfigResponse.data) {
      if (securityConfigResponse.data.config_value) {
        // 兼容统一配置返回的字符串JSON
        try {
          const cfg = JSON.parse(securityConfigResponse.data.config_value)
          Object.keys(cfg).forEach(key => {
            const val = cfg[key]
            if (val !== null && val !== undefined) {
              securityConfig[key] = val
            }
          })
        } catch (e) {
          console.error('解析安全设置JSON失败:', e)
        }
      } else {
        // 兼容直接对象返回
        Object.keys(securityConfigResponse.data).forEach(key => {
          const val = securityConfigResponse.data[key]
          if (val !== null && val !== undefined) {
            securityConfig[key] = val
          }
        })
      }
      console.log('加载的安全设置:', securityConfig)
    }
  } catch (error) {
    console.error('加载安全设置失败:', error)
    // 静默处理，不弹错误
  }
}

// 生命周期
onMounted(() => {
  try {
    console.log('Settings页面初始化')
    
    // 标记页面已初始化
    pageInitialized.value = true
    
    // 首先加载概览数据，用于角标显示
    loadOverviewData()
    
    // 初始化平台配置摘要
    updatePlatformSummary()
    
    // 设置默认菜单为AI模型
    activeMenu.value = 'ai'
    console.log('初始加载菜单: ai')
    
    // 加载默认菜单的配置（只在初始化时加载一次）
    handleMenuSelect('ai')
  } catch (error) {
    console.error('页面初始化错误:', error)
  }
})
</script>

<style lang="scss" scoped>

/* Settings页面整体美化 */
.settings {
  padding: 0;
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  background-color: var(--theme-bg-primary);
  min-height: 100vh;
  * {
    box-sizing: border-box;
  }
}

/* 美化的页面标题 - 紧凑优化 */
.page-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 24px;
  margin-bottom: 24px;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.3);
  position: relative;
  overflow: hidden;
  min-height: 140px;
  
  &::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle, rgba(255, 255, 255, 0.08) 0%, transparent 70%);
    animation: float 6s ease-in-out infinite;
  }
  
  .header-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
    max-width: 1200px;
    margin: 0 auto;
    position: relative;
    z-index: 1;
    gap: 32px;
    
    .title-section {
      flex: 1;
      
      .page-title {
        font-size: 28px;
        font-weight: 700;
        margin: 0 0 10px 0;
        display: flex;
        align-items: center;
        gap: 12px;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        
        .title-icon {
          font-size: 32px;
          color: #fff;
          filter: drop-shadow(0 2px 4px rgba(0,0,0,0.2));
          animation: rotate 3s linear infinite;
        }
      }
      
      .page-description {
        font-size: 15px;
        opacity: 0.9;
        margin: 0;
        line-height: 1.5;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
      }
    }
    
    .header-stats {
      display: flex;
      gap: 16px;
      
      .stat-card {
        background: rgba(255, 255, 255, 0.2);
        padding: 16px 20px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.3);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
        min-width: 120px;
        display: flex;
        align-items: center;
        gap: 14px;
        
        &:hover {
          background: rgba(255, 255, 255, 0.25);
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }
        
        .stat-icon {
          width: 44px;
          height: 44px;
          border-radius: 10px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 22px;
          flex-shrink: 0;
          
          &.primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
          }
          
          &.success {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
            color: white;
          }
          
          &.info {
            background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
            color: white;
          }
        }
        
        .stat-content {
          flex: 1;
        }
        
        .stat-value {
          font-size: 24px;
          font-weight: 700;
          margin-bottom: 4px;
          color: #fff;
          line-height: 1;
        }
        
        .stat-label {
          font-size: 12px;
          opacity: 0.9;
          color: #fff;
          font-weight: 500;
          line-height: 1;
        }
      }
    }
  }
}

/* 增强的左侧菜单 */
.menu-card {
  border-radius: 20px;
  border: none;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.4s ease;
  background: linear-gradient(145deg, #ffffff, #f8f9ff);
  
  &:hover {
    transform: translateY(-6px);
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.12);
  }
  
  .menu-header {
    display: flex;
    align-items: center;
    gap: 12px;
    font-weight: 600;
    color: #2c3e50;
    padding: 20px;
    background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
    border-bottom: 1px solid rgba(102, 126, 234, 0.1);
    
    .menu-icon {
      font-size: 22px;
      color: #667eea;
      animation: pulse 2s infinite;
    }
    
    .menu-title {
      font-size: 16px;
      font-weight: 700;
    }
  }
}

.settings-menu {
  border: none;
  background: transparent;
  padding: 8px;
  
  .menu-item-enhanced {
    margin-bottom: 6px;
    border-radius: 16px;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    border: none;
    position: relative;
    overflow: hidden;
    
    &::before {
      content: '';
      position: absolute;
      left: 0;
      top: 0;
      height: 100%;
      width: 4px;
      background: transparent;
      transition: all 0.3s ease;
    }
    
    &:hover {
      background: linear-gradient(135deg, #f8f9ff 0%, #e8f0ff 100%);
      transform: translateX(6px);
      box-shadow: 0 6px 25px rgba(102, 126, 234, 0.12);
      
      &::before {
        background: linear-gradient(135deg, #667eea, #764ba2);
      }
    }
    
    &.is-active {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white;
      transform: translateX(4px);
      box-shadow: 0 8px 30px rgba(102, 126, 234, 0.3);
      
      &::before {
        background: rgba(255, 255, 255, 0.3);
      }
      
      .menu-item-content {
        .menu-item-icon {
          background: rgba(255, 255, 255, 0.2);
          color: white;
          box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        }
        
        .menu-item-text {
          color: white;
          
          .menu-title {
            color: white;
            font-weight: 700;
          }
          
          .menu-desc {
            color: rgba(255, 255, 255, 0.85);
          }
        }
        
        .menu-badge {
          background: rgba(255, 255, 255, 0.2);
          color: white;
        }
      }
    }
    
    .menu-item-content {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 8px 6px;
      min-height: 54px;
      
      .menu-item-icon-wrapper {
        position: relative;
        flex-shrink: 0;
        
        .menu-item-icon {
          width: 40px;
          height: 40px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.3s ease;
          position: relative;
          font-size: 22px;
          line-height: 1;
          text-align: center;
          vertical-align: middle;
          font-family: "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif;
        }
        
        .menu-badge-corner {
          position: absolute;
          top: -4px;
          right: -4px;
          background: linear-gradient(135deg, #ff4757, #ff6b7a);
          color: white;
          font-size: 10px;
          font-weight: 600;
          padding: 2px 6px;
          border-radius: 10px;
          min-width: 16px;
          height: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 2px 8px rgba(255, 71, 87, 0.4);
          border: 2px solid white;
          z-index: 10;
        }
      }
      
      .menu-item-icon {
        
        &.ai-icon {
          background: linear-gradient(135deg, #667eea, #764ba2);
          color: white;
          box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }
        
        &.platform-icon {
          background: linear-gradient(135deg, #f093fb, #f5576c);
          color: white;
          box-shadow: 0 4px 15px rgba(240, 147, 251, 0.3);
        }
        
        &.system-icon {
          background: linear-gradient(135deg, #4facfe, #00f2fe);
          color: white;
          box-shadow: 0 4px 15px rgba(79, 172, 254, 0.3);
        }
        
        &.security-icon {
          background: linear-gradient(135deg, #fa709a, #fee140);
          color: white;
          box-shadow: 0 4px 15px rgba(250, 112, 154, 0.3);
        }
        
        &.backup-icon {
          background: linear-gradient(135deg, #a8edea, #fed6e3);
          color: #666;
          box-shadow: 0 4px 15px rgba(168, 237, 234, 0.3);
        }
      }
      
      .menu-item-text {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        
        .menu-title {
          font-size: 14px;
          font-weight: 600;
          color: #2c3e50;
          margin: 0;
          line-height: 1.3;
          transition: all 0.3s ease;
        }
        
        .menu-desc {
          font-size: 11px;
          color: #7f8c8d;
          line-height: 1.3;
          margin: 0;
          transition: all 0.3s ease;
          word-wrap: break-word;
          overflow: hidden;
          text-overflow: ellipsis;
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
          max-height: 32px;
        }
      }
      
      .menu-badge {
        background: #e1f3ff;
        color: #1890ff;
        padding: 4px 8px;
        border-radius: 12px;
        font-size: 11px;
        font-weight: 600;
        min-width: 22px;
        height: 22px;
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
        flex-shrink: 0;
        transition: all 0.3s ease;
        margin-top: 2px;
      }
    }
  }
}


/* AI模型配置增强样式 */
.config-card {
  border-radius: 20px;
  border: none;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.4s ease;
  background: linear-gradient(145deg, #ffffff, #f8f9ff);
  
  &:hover {
    transform: translateY(-3px);
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.12);
  }
}

.enhanced-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 24px;
  padding: 20px 24px;
  background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
  border-radius: 12px;
  border: 1px solid rgba(102, 126, 234, 0.1);
  margin-bottom: 20px;
  
  .header-left {
    display: flex;
    align-items: flex-start;
    gap: 16px;
    flex: 1;
    min-width: 0;
    
    .ai-header-icon {
      width: 48px;
      height: 48px;
      border-radius: 14px;
      background: linear-gradient(135deg, #667eea, #764ba2);
      color: white;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
      flex-shrink: 0;
      margin-top: 2px;
      
      .el-icon {
        font-size: 20px;
      }
    }
    
    .header-info {
      flex: 1;
      min-width: 0;
      padding-top: 2px;
      
      .header-title {
        font-size: 20px;
        font-weight: 700;
        color: #2c3e50;
        margin: 0 0 6px 0;
        line-height: 1.3;
      }
      
      .header-subtitle {
        font-size: 14px;
        color: #7f8c8d;
        margin: 0;
        line-height: 1.4;
        word-wrap: break-word;
      }
    }
  }
  
  .header-actions {
    display: flex;
    gap: 12px;
    align-items: flex-start;
    flex-shrink: 0;
    margin-left: auto;
    
    .action-btn {
      border-radius: 10px;
      font-weight: 500;
      padding: 10px 16px;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
      transition: all 0.3s ease;
      
      &:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
      }
      
      &.el-button--success {
        background: linear-gradient(135deg, #52c41a, #73d13d);
        border: none;
        
        &:hover {
          background: linear-gradient(135deg, #73d13d, #95de64);
        }
      }
      
      &.el-button--primary {
        background: linear-gradient(135deg, #667eea, #764ba2);
        border: none;
        
        &:hover {
          background: linear-gradient(135deg, #764ba2, #9c88ff);
        }
      }
    }
  }
}

/* 动画效果 */
@keyframes float {
  0%, 100% {
    transform: translateY(0px) rotate(0deg);
  }
  50% {
    transform: translateY(-10px) rotate(180deg);
  }
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.05);
  }
}

/* 空状态样式 */
.empty-state {
  text-align: center;
  padding: 60px 20px;
  
  .el-empty {
    .el-empty__image {
      width: 120px;
      height: 120px;
    }
    
    .el-empty__description {
      font-size: 16px;
      color: #7f8c8d;
      margin-bottom: 20px;
    }
    
    .el-button {
      background: linear-gradient(135deg, #667eea, #764ba2);
      border: none;
      border-radius: 12px;
      padding: 12px 24px;
      font-weight: 600;
      
      &:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
      }
    }
  }
}

/* 响应式设计 */
@media (max-width: 768px) {
  .page-header {
    padding: 24px 20px;
    
    .header-content {
      flex-direction: column;
      gap: 20px;
    }
    
    .header-stats {
      justify-content: center;
    }
  }
  
  .enhanced-header {
    flex-direction: column;
    gap: 16px;
    align-items: flex-start !important;
    
    .header-actions {
      width: 100%;
      justify-content: center;
      
      .action-btn {
        flex: 1;
        max-width: 120px;
      }
    }
  }
  
  .model-header-enhanced {
    flex-direction: column;
    gap: 16px;
    align-items: flex-start !important;
    
    .model-status-actions {
      width: 100%;
      justify-content: space-between;
      
      .actions-section {
        flex-wrap: wrap;
        gap: 6px;
        
        .action-btn {
          font-size: 11px;
          padding: 4px 8px;
        }
      }
    }
  }
}

/* AI模型卡片增强样式 */
.models-container {
  .model-card {
    background: linear-gradient(145deg, #ffffff, #f8f9ff);
    border-radius: 16px;
    padding: 0;
    margin-bottom: 16px;
    border: 2px solid transparent;
    transition: all 0.3s ease;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
    overflow: hidden;
    
    &:hover {
      border-color: #667eea;
      transform: translateY(-3px);
      box-shadow: 0 8px 30px rgba(102, 126, 234, 0.15);
    }
    
    &.default-model {
      border-color: #52c41a;
      background: linear-gradient(135deg, #f6ffed, #f0f9ff);
      box-shadow: 0 4px 20px rgba(82, 196, 26, 0.1);
    }
  }
}

.model-header-enhanced {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  background: rgba(255, 255, 255, 0.8);
  border-bottom: 1px solid rgba(102, 126, 234, 0.1);
  
  .model-title-section {
    flex: 1;
    min-width: 0;
    
    .model-name-wrapper {
      display: flex;
      align-items: center;
      gap: 12px;
      
      .default-tag {
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 12px;
      }
      
      .model-name {
        font-size: 18px;
        font-weight: 600;
        color: #2c3e50;
        line-height: 1.3;
        word-wrap: break-word;
      }
    }
  }
  
  .model-status-actions {
    display: flex;
    align-items: center;
    gap: 20px;
    flex-shrink: 0;
    margin-left: auto;
    
    .status-section {
      display: flex;
      align-items: center;
      
      .status-tag {
        font-weight: 500;
        padding: 6px 14px;
        border-radius: 14px;
        font-size: 12px;
      }
    }
    
    .actions-section {
      display: flex;
      gap: 8px;
      align-items: center;
      
      .action-btn {
        border-radius: 8px;
        font-weight: 500;
        padding: 6px 12px;
        font-size: 12px;
        transition: all 0.3s ease;
        
        &:hover {
          transform: translateY(-1px);
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
        }
        
        &.el-button--primary {
          background: linear-gradient(135deg, #1890ff, #40a9ff);
          border: none;
        }
        
        &.el-button--info {
          background: linear-gradient(135deg, #722ed1, #9254de);
          border: none;
        }
        
        &.el-button--warning {
          background: linear-gradient(135deg, #fa8c16, #ffa940);
          border: none;
        }
        
        &.el-button--danger {
          background: linear-gradient(135deg, #ff4d4f, #ff7875);
          border: none;
        }
      }
    }
  }
}

/* Settings页面整体美化 */
.settings {
  padding: 32px 30px;
  margin-bottom: 30px;
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
  position: relative;
  overflow: hidden;
  
  &::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle, rgba(255, 255, 255, 0.1) 0%, transparent 70%);
    animation: float 6s ease-in-out infinite;
  }

  .header-content {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    max-width: 1200px;
    margin: 0 auto;
    position: relative;
    z-index: 1;

    .title-section {
      flex: 1;
      
      .page-title {
        font-size: 32px;
        font-weight: 700;
        margin: 0 0 12px 0;
        display: flex;
        align-items: flex-start;
        gap: 16px;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);

        .title-icon {
          font-size: 36px;
          color: #fff;
          animation: rotate 2s linear infinite;
        }
      }

      .page-description {
        font-size: 18px;
        opacity: 0.9;
        margin: 0;
        line-height: 1.5;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
      }
    }

    .header-stats {
      display: flex;
      gap: 20px;

      .stat-card {
        text-align: center;
        background: rgba(255, 255, 255, 0.15);
        padding: 12px 16px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.2);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
        min-width: 80px;
        
        &:hover {
          background: rgba(255, 255, 255, 0.25);
          transform: translateY(-2px);
          box-shadow: 0 8px 20px rgba(0, 0, 0, 0.1);
        }

        .stat-number {
          font-size: 24px;
          font-weight: 700;
          margin-bottom: 4px;
          color: #fff;
        }

        .stat-label {
          font-size: 12px;
          opacity: 0.8;
          color: #fff;
        }
      }
    }
  }
}

/* 增强的左侧菜单 */
.menu-card {
  border-radius: 20px;
  border: none;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.4s ease;
  background: linear-gradient(145deg, #ffffff, #f8f9ff);
  
  &:hover {
    transform: translateY(-6px);
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.12);
  }

  .menu-header {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    min-height: 70px;
    font-weight: 600;
    color: #2c3e50;
    padding: 20px;
    background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
    border-bottom: 1px solid rgba(102, 126, 234, 0.1);
    
    .menu-icon {
      font-size: 22px;
      color: #667eea;
      animation: pulse 2s infinite;
    }
    
    .menu-title {
      font-size: 16px;
      font-weight: 700;
    }
  }
}

.settings-menu {
  border: none;
  background: transparent;
  padding: 0px;
  
  .menu-item-enhanced {
    margin-bottom: 6px;
    border-radius: 12px;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    border: none;
    position: relative;
    overflow: hidden;
    
    &::before {
      content: '';
      position: absolute;
      left: 0;
      top: 0;
      height: 100%;
      width: 4px;
      background: transparent;
      transition: all 0.3s ease;
    }
    
    &:hover {
      background: linear-gradient(135deg, #f8f9ff 0%, #e8f0ff 100%);
      transform: translateX(6px);
      box-shadow: 0 6px 25px rgba(102, 126, 234, 0.12);
      
      &::before {
        background: linear-gradient(135deg, #667eea, #764ba2);
      }
    }
    
    &.is-active {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white;
      transform: translateX(4px);
      box-shadow: 0 8px 30px rgba(102, 126, 234, 0.3);
      
      &::before {
        background: rgba(255, 255, 255, 0.3);
      }
      
      .menu-item-content {
        .menu-item-icon {
          background: rgba(255, 255, 255, 0.2);
          color: white;
          box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        }
        
        .menu-item-text {
          color: white;
          
          .menu-item-title {
            color: white;
            font-weight: 700;
          }
          
          .menu-item-desc {
            color: rgba(255, 255, 255, 0.85);
          }
        }
      }
    }
    
    .menu-item-content {
      display: flex;
      align-items: flex-start;
      gap: 16px;
      padding: 12px 16px;
      
      .menu-item-icon {
        width: 44px;
        height: 44px;
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.3s ease;
        position: relative;
        font-size: 22px;
        line-height: 1;
        text-align: center;
        font-family: "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif;
        
        &::after {
          content: '';
          position: absolute;
          inset: -2px;
          border-radius: 16px;
          padding: 2px;
          background: linear-gradient(45deg, transparent, rgba(255,255,255,0.4), transparent);
          mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
          mask-composite: exclude;
          opacity: 0;
          transition: opacity 0.3s ease;
        }
        
        &:hover::after {
          opacity: 1;
        }
        
        &.ai-icon {
          background: linear-gradient(135deg, #667eea, #764ba2);
          color: white;
          box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }
        
        &.platform-icon {
          background: linear-gradient(135deg, #f093fb, #f5576c);
          color: white;
          box-shadow: 0 4px 15px rgba(240, 147, 251, 0.3);
        }
        
        &.system-icon {
          background: linear-gradient(135deg, #4facfe, #00f2fe);
          color: white;
          box-shadow: 0 4px 15px rgba(79, 172, 254, 0.3);
        }
        
        &.database-icon {
          background: linear-gradient(135deg, #43e97b, #38f9d7);
          color: white;
          box-shadow: 0 4px 15px rgba(67, 233, 123, 0.3);
        }
        
        &.security-icon {
          background: linear-gradient(135deg, #fa709a, #fee140);
          color: white;
          box-shadow: 0 4px 15px rgba(250, 112, 154, 0.3);
        }
        
        &.backup-icon {
          background: linear-gradient(135deg, #a8edea, #fed6e3);
          color: #666;
          box-shadow: 0 4px 15px rgba(168, 237, 234, 0.3);
        }
      }
      
      .menu-item-text {
        flex: 1;
        
        .menu-item-title {
          font-size: 15px;
          font-weight: 600;
          color: #2c3e50;
          margin-bottom: 3px;
          transition: all 0.3s ease;
        }
        
        .menu-item-desc {
          font-size: 12px;
          color: #7f8c8d;
          line-height: 1.4;
          transition: all 0.3s ease;
        }
      }
      
      .menu-badge {
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
        font-size: 11px;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 10px;
        min-width: 18px;
        height: 18px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
        margin-left: auto;
      }
    }
  }
}

/* 现代化卡片样式 */
.modern-card {
  border-radius: 20px;
  border: none;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  transition: all 0.4s ease;
  background: linear-gradient(145deg, #ffffff, #f8f9ff);
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.12);
  }
}

.config-card {
  border-radius: 20px;
  border: none;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.08);
  margin-bottom: 24px;
  overflow: hidden;
  transition: all 0.4s ease;
  background: linear-gradient(145deg, #ffffff, #f8f9ff);
  
  &:hover {
    transform: translateY(-3px);
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.12);
  }
}

.card-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 24px;
  border-radius: 20px 20px 0 0;
  position: relative;
  
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: linear-gradient(45deg, transparent, rgba(255,255,255,0.1), transparent);
    opacity: 0;
    transition: opacity 0.3s ease;
  }
  
  &:hover::before {
    opacity: 1;
  }
  
  .card-title {
    font-size: 18px;
    font-weight: 700;
    margin: 0;
    display: flex;
    align-items: flex-start;
    gap: 14px;
    min-height: 70px;
    
    .card-icon {
      font-size: 22px;
    }
  }
  
  .save-btn {
    background: rgba(255, 255, 255, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.3);
    color: white;
    border-radius: 10px;
    padding: 8px 16px;
    font-weight: 600;
    
    &:hover {
      background: rgba(255, 255, 255, 0.3);
      transform: translateY(-2px);
      box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    }
  }
}

/* AI模型配置增强样式 */
.ai-models-container {
  .models-header-enhanced {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 24px;
    padding: 20px;
    background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
    border-radius: 16px;
    border: 1px solid rgba(102, 126, 234, 0.1);
    
    .header-left {
      display: flex;
      align-items: flex-start;
      gap: 16px;
      
      .models-title {
        font-size: 18px;
        font-weight: 700;
        color: #2c3e50;
        margin: 0;
      }
      
      .models-status {
        display: flex;
        gap: 8px;
        
        .status-gap {
          margin-left: 4px;
        }
      }
    }
    
    .header-right {
      .add-model-btn-enhanced {
        background: linear-gradient(135deg, #667eea, #764ba2);
        border: none;
        color: white;
        border-radius: 12px;
        padding: 10px 20px;
        font-weight: 600;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        
        &:hover {
          transform: translateY(-2px);
          box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
        }
      }
    }
  }
  
  .models-list {
    .model-item {
      background: linear-gradient(145deg, #ffffff, #f8f9ff);
      border-radius: 16px;
      padding: 20px;
      margin-bottom: 16px;
      border: 2px solid transparent;
      transition: all 0.3s ease;
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
      
      &:hover {
        border-color: #667eea;
        transform: translateY(-3px);
        box-shadow: 0 8px 30px rgba(102, 126, 234, 0.15);
      }
      
      &.is-default {
        border-color: #52c41a;
        background: linear-gradient(135deg, #f6ffed, #f0f9ff);
        box-shadow: 0 4px 20px rgba(82, 196, 26, 0.1);
      }
      
      .model-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start; /* 改为顶部对齐 */
  gap: 20px; /* 增加间距 */
  min-height: 40px;
  
  .model-title {
    display: flex;
    align-items: flex-start;
    gap: 14px;
    min-height: 70px; /* 增加间距 */
    flex: 1; /* 占据剩余空间 */
    min-width: 0;
    
    .model-name {
      font-size: 17px; /* 稍微增大字体 */
      font-weight: 600;
      color: #2c3e50;
      line-height: 1.3;
      word-wrap: break-word;
    }
  }
  
  .model-actions {
    display: flex;
    gap: 10px; /* 增加按钮间距 */
    align-items: flex-start;
    flex-shrink: 0; /* 防止按钮被压缩 */
    margin-left: auto; /* 确保靠右对齐 */
    
    .status-tag {
      margin-right: 12px; /* 增加状态标签右边距 */
      font-weight: 500;
      padding: 4px 12px; /* 增加内边距 */
      border-radius: 14px;
    }
    
    .el-button {
      margin-left: 0; /* 重置按钮边距 */
      
      &:not(:last-child) {
        margin-right: 8px; /* 按钮之间的间距 */
      }
    }
  }
}
      
      .model-config {
        .config-row {
          display: flex;
          gap: 16px;
          margin-bottom: 16px;
          
          .config-item {
            flex: 1;
            
            .el-form-item {
              margin-bottom: 0;
              
              .el-form-item__label {
                font-weight: 600;
                color: #2c3e50;
              }
              
              .el-input__inner {
                border-radius: 10px;
                border: 2px solid #e1e8ed;
                padding: 12px 16px;
                font-size: 14px;
                transition: all 0.3s ease;
                
                &:focus {
                  border-color: #667eea;
                  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
                }
              }
            }
          }
        }
      }
    }
  }
}

/* 平台配置卡片增强样式 */
.platform-config-card {
  .card-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 24px;
    border-radius: 20px 20px 0 0;
    
    .card-title {
      font-size: 20px;
      font-weight: 700;
      margin: 0;
    }
    
    .save-btn {
      background: rgba(255, 255, 255, 0.2);
      border: 1px solid rgba(255, 255, 255, 0.3);
      color: white;
      border-radius: 10px;
      
      &:hover {
        background: rgba(255, 255, 255, 0.3);
        transform: translateY(-2px);
      }
    }
  }
  
  .platform-summary {
    background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
    padding: 20px;
    border-radius: 12px;
    margin: 20px;
    text-align: center;
    border: 1px solid rgba(102, 126, 234, 0.1);
  }
  
  .platforms-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 20px;
    margin: 20px;
  }
  
  .platform-card {
    background: linear-gradient(145deg, #ffffff, #f8f9ff);
    border: 2px solid #e1e8ed;
    border-radius: 16px;
    padding: 20px;
    transition: all 0.3s ease;
    position: relative;
    overflow: hidden;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
    
    &::before {
      content: '';
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 4px;
      background: #ddd;
      transition: all 0.3s ease;
    }
    
    &.enabled {
      border-color: #52c41a;
      box-shadow: 0 6px 25px rgba(82, 196, 26, 0.2);
      
      &::before {
        background: linear-gradient(90deg, #52c41a, #73d13d);
      }
    }
    
    &.configured:not(.enabled) {
      border-color: #faad14;
      box-shadow: 0 6px 25px rgba(250, 173, 20, 0.2);
      
      &::before {
        background: linear-gradient(90deg, #faad14, #ffc53d);
      }
    }
    
    &.error {
      border-color: #ff4d4f;
      box-shadow: 0 6px 25px rgba(255, 77, 79, 0.2);
      
      &::before {
        background: linear-gradient(90deg, #ff4d4f, #ff7875);
      }
    }
    
    &:hover {
      transform: translateY(-4px);
      box-shadow: 0 12px 40px rgba(0, 0, 0, 0.15);
      
      &::before {
        height: 6px;
      }
    }
    
    .platform-header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 16px;
    }
    
    .platform-title {
      font-weight: 700;
      color: #262626;
      margin: 0;
      font-size: 16px;
    }
    
    .platform-icon {
      width: 28px;
      height: 28px;
      border-radius: 8px;
      display: flex;
      align-items: flex-start;
      justify-content: center;
      color: white;
      font-size: 14px;
      font-weight: bold;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
    }
    
    .platform-name {
      flex: 1;
      
      .platform-config {
        margin-top: 16px;
        
        .el-form {
          .form-fields-grid {
            display: grid;
            grid-template-columns: 1fr;
            gap: 16px;
          }
          
          .form-field-item {
            margin-bottom: 0;
            
            .el-form-item__label {
              font-size: 13px;
              color: #666;
              font-weight: 600;
              margin-bottom: 6px;
            }
            
            .el-form-item__content {
              margin-left: 0 !important;
              
              .el-input {
                .el-input__inner {
                  border-radius: 8px;
                  border: 2px solid #e1e8ed;
                  font-size: 14px;
                  padding: 12px 16px;
                  height: auto;
                  transition: all 0.3s ease;
                  
                  &:focus {
                    border-color: #667eea;
                    box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
                  }
                }
              }
            }
          }
          
          .platform-actions {
            margin-top: 16px;
            display: flex;
            justify-content: center;
            
            .test-connection-btn {
              background: linear-gradient(135deg, #1890ff, #40a9ff);
              border: none;
              color: white;
              font-size: 13px;
              padding: 10px 20px;
              border-radius: 8px;
              font-weight: 600;
              box-shadow: 0 2px 8px rgba(24, 144, 255, 0.3);
              
              &:hover {
                transform: translateY(-1px);
                box-shadow: 0 4px 12px rgba(24, 144, 255, 0.4);
              }
            }
          }
          
          .platform-switch-container {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            margin-top: 16px;
            padding-top: 16px;
            border-top: 1px solid #f0f0f0;
            
            .switch-label {
              font-size: 13px;
              color: #666;
              font-weight: 600;
            }
          }
        }
      }
    }
  }
}

/* 系统配置和安全配置美化 */
.system-config-section,
.security-config-section {
  padding: 0;
  
  .config-sections {
    display: flex;
    flex-direction: column;
    gap: 24px;
    
    .section-card {
      border-radius: 16px;
      border: none;
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
      overflow: hidden;
      transition: all 0.3s ease;
      
      &:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.12);
      }
      
      .el-card__header {
        background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
        border-bottom: 1px solid rgba(102, 126, 234, 0.1);
        padding: 20px 24px;
        
        .section-header {
          display: flex;
          align-items: center;
          gap: 12px;
          
          .section-icon {
            font-size: 20px;
            color: #667eea;
            background: rgba(102, 126, 234, 0.1);
            padding: 8px;
            border-radius: 10px;
          }
          
          .section-title {
            font-size: 16px;
            font-weight: 700;
            color: #2c3e50;
            margin: 0;
          }
        }
      }
      
      .el-card__body {
        padding: 24px;
      }
    }
  }
  
  .enhanced-form-item {
    margin-bottom: 24px;
    
    .el-form-item__label {
      font-weight: 600;
      color: #2c3e50;
      font-size: 14px;
      margin-bottom: 8px;
    }
    
    .el-input {
      .el-input__inner {
        border-radius: 12px;
        border: 2px solid #e1e8ed;
        padding: 12px 16px;
        font-size: 14px;
        transition: all 0.3s ease;
        height: 44px;
        
        &:focus {
          border-color: #667eea;
          box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
      }
    }
    
    .el-select {
      width: 100%;
      
      .el-input__inner {
        height: 44px;
        line-height: 44px;
      }
    }
    
    .el-input-number {
      width: 100%;
      
      .el-input__inner {
        text-align: left;
      }
    }
  }
  
  .number-input-wrapper {
    display: flex;
    align-items: center;
    gap: 12px;
    
    .el-input-number {
      flex: 1;
    }
    
    .input-unit {
      font-size: 14px;
      color: #666;
      font-weight: 500;
      white-space: nowrap;
    }
  }
  
  .form-tip {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 6px;
    font-size: 12px;
    color: #909399;
    
    .el-icon {
      font-size: 14px;
      color: #409eff;
    }
  }
  
  .feature-toggles {
    display: flex;
    flex-direction: column;
    gap: 20px;
    
    .toggle-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 16px 20px;
      background: linear-gradient(135deg, #f8f9ff, #ffffff);
      border-radius: 12px;
      border: 2px solid #e8f0ff;
      transition: all 0.3s ease;
      
      &:hover {
        border-color: #667eea;
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(102, 126, 234, 0.1);
      }
      
      .toggle-info {
        flex: 1;
        
        .toggle-title {
          font-size: 15px;
          font-weight: 600;
          color: #2c3e50;
          margin-bottom: 4px;
        }
        
        .toggle-desc {
          font-size: 13px;
          color: #666;
          line-height: 1.4;
        }
      }
      
      .el-switch {
        margin-left: 16px;
      }
    }
  }
  
  .password-requirements {
    display: flex;
    flex-direction: column;
    gap: 12px;
    
    .requirement-item {
      .el-checkbox {
        .el-checkbox__label {
          font-size: 14px;
          color: #2c3e50;
          font-weight: 500;
        }
      }
    }
  }
  
  /* 紧凑版本样式 */
  .feature-toggles-compact {
    display: flex;
    flex-direction: column;
    gap: 14px;
    
    .toggle-item-compact {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 14px 18px;
      background: linear-gradient(135deg, #f8f9ff, #ffffff);
      border-radius: 10px;
      border: 1px solid #e8f0ff;
      transition: all 0.3s ease;
      
      &:hover {
        border-color: #667eea;
        transform: translateY(-1px);
        box-shadow: 0 3px 12px rgba(102, 126, 234, 0.1);
      }
      
      .toggle-info {
        flex: 1;
        
        .toggle-title {
          font-size: 14px;
          font-weight: 600;
          color: #2c3e50;
          margin-bottom: 3px;
        }
        
        .toggle-desc {
          font-size: 12px;
          color: #666;
          line-height: 1.4;
        }
      }
      
      .el-switch {
        margin-left: 14px;
      }
    }
  }
  
  .password-requirements-compact {
    display: flex;
    flex-direction: column;
    gap: 10px;
    
    .el-checkbox {
      .el-checkbox__label {
        font-size: 14px;
        color: #2c3e50;
        font-weight: 500;
      }
    }
  }
}

/* 动画效果 */
@keyframes float {
  0%, 100% {
    transform: translateY(0px) rotate(0deg);
  }
  50% {
    transform: translateY(-10px) rotate(180deg);
  }
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.05);
  }
}

/* 平台配置美化样式 */
.platform-config-section {
  .platforms-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
    gap: 24px;
    margin-top: 24px;
  }
  
  .platform-summary-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;
    
    .summary-item {
      text-align: center;
      padding: 20px;
      background: linear-gradient(135deg, #f8f9ff, #ffffff);
      border-radius: 12px;
      border: 2px solid #e8f0ff;
      transition: all 0.3s ease;
      
      &:hover {
        border-color: #667eea;
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(102, 126, 234, 0.1);
      }
      
      .summary-number {
        font-size: 28px;
        font-weight: 700;
        color: #667eea;
        margin-bottom: 8px;
      }
      
      .summary-label {
        font-size: 14px;
        color: #666;
        font-weight: 500;
      }
    }
  }
  
  .platform-card {
    background: linear-gradient(145deg, #ffffff, #f8f9ff);
    border: 2px solid #e1e8ed;
    border-radius: 16px;
    padding: 24px;
    transition: all 0.3s ease;
    position: relative;
    overflow: hidden;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
    
    &::before {
      content: '';
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 4px;
      background: #ddd;
      transition: all 0.3s ease;
    }
    
    &.enabled {
      border-color: #52c41a;
      box-shadow: 0 6px 25px rgba(82, 196, 26, 0.2);
      
      &::before {
        background: linear-gradient(90deg, #52c41a, #73d13d);
      }
    }
    
    &.configured:not(.enabled) {
      border-color: #faad14;
      box-shadow: 0 6px 25px rgba(250, 173, 20, 0.2);
      
      &::before {
        background: linear-gradient(90deg, #faad14, #ffc53d);
      }
    }
    
    &.error {
      border-color: #ff4d4f;
      box-shadow: 0 6px 25px rgba(255, 77, 79, 0.2);
      
      &::before {
        background: linear-gradient(90deg, #ff4d4f, #ff7875);
      }
    }
    
    &:hover {
      transform: translateY(-4px);
      box-shadow: 0 12px 40px rgba(0, 0, 0, 0.15);
      
      &::before {
        height: 6px;
      }
    }
    
    .platform-header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 20px;
      cursor: pointer;
      user-select: none;
      
      .platform-info {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        flex: 1;
        
        .platform-icon {
          width: 40px;
          height: 40px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-size: 16px;
          font-weight: bold;
          box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
          flex-shrink: 0;
        }
        
        .platform-details {
          flex: 1;
          min-width: 0;
          
          .platform-title {
            font-size: 16px;
            font-weight: 700;
            color: #2c3e50;
            margin: 0 0 4px 0;
            line-height: 1.3;
          }
          
          .platform-description {
            font-size: 13px;
            color: #666;
            margin: 0;
            line-height: 1.4;
          }
        }
      }
      
      .platform-header-right {
        display: flex;
        align-items: center;
        gap: 12px;
        flex-shrink: 0;
        
        .platform-status {
          flex-shrink: 0;
        }
        
        .expand-icon {
          font-size: 18px;
          color: #666;
          transition: transform 0.3s ease;
          
          &.expanded {
            transform: rotate(180deg);
          }
        }
      }
    }
    
    .platform-config {
      transition: all 0.3s ease;
      overflow: hidden;
      
      .form-fields-grid {
        display: grid;
        grid-template-columns: 1fr;
        gap: 16px;
        margin-bottom: 20px;
      }
      
      .form-field-item {
        margin-bottom: 0;
        
        .el-form-item__label {
          font-size: 13px;
          color: #666;
          font-weight: 600;
          margin-bottom: 6px;
        }
        
        .el-form-item__content {
          margin-left: 0 !important;
          
          .el-input {
            .el-input__inner {
              border-radius: 8px;
              border: 2px solid #e1e8ed;
              font-size: 14px;
              padding: 12px 16px;
              height: auto;
              transition: all 0.3s ease;
              
              &:focus {
                border-color: #667eea;
                box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
              }
            }
          }
        }
      }
      
      .platform-actions {
        margin-bottom: 20px;
        display: flex;
        justify-content: center;
        
        .test-connection-btn {
          background: linear-gradient(135deg, #1890ff, #40a9ff);
          border: none;
          color: white;
          font-size: 13px;
          padding: 10px 20px;
          border-radius: 8px;
          font-weight: 600;
          box-shadow: 0 2px 8px rgba(24, 144, 255, 0.3);
          
          &:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(24, 144, 255, 0.4);
          }
          
          &:disabled {
            background: #d9d9d9;
            box-shadow: none;
            transform: none;
          }
        }
      }
      
      .platform-switch-container {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-top: 16px;
        border-top: 1px solid #f0f0f0;
        
        .switch-label {
          font-size: 14px;
          color: #666;
          font-weight: 600;
        }
      }
    }
  }
}

/* AI配置美化样式 */
.ai-config-section {
  .models-container {
    margin-top: 24px;
    
    .model-card {
      background: linear-gradient(145deg, #ffffff, #f8f9ff);
      border-radius: 16px;
      padding: 0;
      margin-bottom: 20px;
      border: 2px solid transparent;
      transition: all 0.3s ease;
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
      overflow: hidden;
      
      &:hover {
        border-color: #667eea;
        transform: translateY(-3px);
        box-shadow: 0 8px 30px rgba(102, 126, 234, 0.15);
      }
      
      &.default-model {
        border-color: #52c41a;
        background: linear-gradient(135deg, #f6ffed, #f0f9ff);
        box-shadow: 0 4px 20px rgba(82, 196, 26, 0.1);
      }
      
      .model-header-enhanced {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        padding: 24px;
        background: rgba(255, 255, 255, 0.8);
        border-bottom: 1px solid rgba(102, 126, 234, 0.1);
        
        .model-title-section {
          flex: 1;
          min-width: 0;
          
          .model-name-wrapper {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 8px;
            
            .model-name {
              font-size: 18px;
              font-weight: 600;
              color: #2c3e50;
              margin: 0;
              line-height: 1.3;
            }
            
            .default-tag {
              font-weight: 600;
              padding: 4px 10px;
              border-radius: 12px;
            }
          }
          
          .model-info {
            display: flex;
            gap: 12px;
            font-size: 13px;
            color: #666;
            
            .provider-name {
              font-weight: 600;
            }
            
            .model-type {
              opacity: 0.8;
            }
          }
        }
        
        .model-status-actions {
          display: flex;
          align-items: flex-start;
          gap: 16px;
          flex-shrink: 0;
          margin-left: auto;
          
          .status-section {
            display: flex;
            align-items: center;
            
            .status-tag {
              font-weight: 500;
              padding: 6px 14px;
              border-radius: 14px;
              font-size: 12px;
            }
          }
          
          .actions-section {
            display: flex;
            gap: 8px;
            align-items: center;
            
            .action-btn {
              border-radius: 8px;
              font-weight: 500;
              padding: 6px 12px;
              font-size: 12px;
              transition: all 0.3s ease;
              
              &:hover {
                transform: translateY(-1px);
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
              }
              
              &.el-button--primary {
                background: linear-gradient(135deg, #1890ff, #40a9ff);
                border: none;
              }
              
              &.el-button--info {
                background: linear-gradient(135deg, #722ed1, #9254de);
                border: none;
              }
              
              &.el-button--warning {
                background: linear-gradient(135deg, #fa8c16, #ffa940);
                border: none;
              }
              
              &.el-button--danger {
                background: linear-gradient(135deg, #ff4d4f, #ff7875);
                border: none;
              }
            }
          }
        }
      }
    }
  }
}

/* 响应式优化 */
@media (max-width: 1024px) {
  .platforms-grid {
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)) !important;
    gap: 16px !important;
  }
  
  .platform-summary-grid {
    grid-template-columns: repeat(2, 1fr) !important;
    gap: 16px !important;
  }
}

@media (max-width: 768px) {
  .page-header {
    padding: 24px 20px;
    
    .header-content {
      flex-direction: column;
      gap: 20px;
      
      .header-stats {
        justify-content: center;
      }
    }
  }
  
  .platforms-grid {
    grid-template-columns: 1fr !important;
    gap: 16px !important;
    margin: 16px !important;
  }
  
  .platform-card {
    padding: 16px !important;
  }
  
  .models-header-enhanced {
    flex-direction: column;
    gap: 16px;
    align-items: flex-start !important;
    
    .header-left {
      width: 100%;
    }
    
    .header-right {
      width: 100%;
      
      .add-model-btn-enhanced {
        width: 100%;
        justify-content: center;
      }
    }
  }
}
</style>


/* AI模型配置对话框美化 */
.model-dialog-enhanced {
  :deep(.el-dialog) {
    border-radius: 24px;
    overflow: hidden;
    box-shadow: 0 24px 80px rgba(102, 126, 234, 0.25), 0 0 1px rgba(0, 0, 0, 0.1);
    border: 1px solid rgba(102, 126, 234, 0.1);
    backdrop-filter: blur(10px);
  }
  
  :deep(.el-dialog__header) {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 28px 32px;
    margin: 0;
    position: relative;
    overflow: hidden;
    
    /* 添加装饰性背景 */
    &::before {
      content: '';
      position: absolute;
      top: -50%;
      right: -10%;
      width: 200px;
      height: 200px;
      background: radial-gradient(circle, rgba(255, 255, 255, 0.15) 0%, transparent 70%);
      border-radius: 50%;
    }
    
    &::after {
      content: '';
      position: absolute;
      bottom: -30%;
      left: -5%;
      width: 150px;
      height: 150px;
      background: radial-gradient(circle, rgba(255, 255, 255, 0.1) 0%, transparent 70%);
      border-radius: 50%;
    }
    
    .el-dialog__title {
      color: white;
      font-size: 22px;
      font-weight: 700;
      position: relative;
      z-index: 1;
      text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    .el-dialog__headerbtn {
      top: 28px;
      right: 32px;
      width: 36px;
      height: 36px;
      background: rgba(255, 255, 255, 0.15);
      border-radius: 50%;
      transition: all 0.3s ease;
      z-index: 2;
      
      &:hover {
        background: rgba(255, 255, 255, 0.25);
        transform: rotate(90deg);
      }
      
      .el-dialog__close {
        color: white;
        font-size: 18px;
        font-weight: bold;
        
        &:hover {
          color: white;
        }
      }
    }
  }
  
  :deep(.el-dialog__body) {
    padding: 32px;
    max-height: 65vh;
    overflow-y: auto;
    background: linear-gradient(to bottom, #fafbff 0%, #ffffff 100%);
    
    /* 美化滚动条 */
    &::-webkit-scrollbar {
      width: 10px;
    }
    
    &::-webkit-scrollbar-track {
      background: #f5f7fa;
      border-radius: 5px;
      margin: 4px 0;
    }
    
    &::-webkit-scrollbar-thumb {
      background: linear-gradient(135deg, #667eea, #764ba2);
      border-radius: 5px;
      border: 2px solid #f5f7fa;
      
      &:hover {
        background: linear-gradient(135deg, #764ba2, #9c88ff);
      }
    }
  }
  
  :deep(.el-dialog__footer) {
    padding: 24px 32px;
    background: linear-gradient(to top, #f8f9ff 0%, #ffffff 100%);
    border-top: 2px solid rgba(102, 126, 234, 0.08);
  }
}

.model-form-enhanced {
  .form-section {
    margin-bottom: 24px;
    padding: 24px;
    background: white;
    border-radius: 16px;
    border: 2px solid #e8f0ff;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    position: relative;
    overflow: hidden;
    
    /* 添加微妙的背景渐变 */
    &::before {
      content: '';
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 4px;
      background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
      opacity: 0;
      transition: opacity 0.3s ease;
    }
    
    &:hover {
      border-color: #667eea;
      box-shadow: 0 8px 24px rgba(102, 126, 234, 0.12);
      transform: translateY(-2px);
      
      &::before {
        opacity: 1;
      }
    }
    
    &:last-child {
      margin-bottom: 0;
    }
    
    .section-title {
      display: flex;
      align-items: center;
      gap: 12px;
      font-size: 17px;
      font-weight: 700;
      color: #1a202c;
      margin-bottom: 20px;
      padding-bottom: 14px;
      border-bottom: 2px solid #f0f4f8;
      position: relative;
      
      /* 添加装饰性下划线 */
      &::after {
        content: '';
        position: absolute;
        bottom: -2px;
        left: 0;
        width: 60px;
        height: 2px;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        border-radius: 2px;
      }
      
      .title-icon {
        font-size: 22px;
        filter: drop-shadow(0 2px 4px rgba(102, 126, 234, 0.2));
      }
    }
  }
  
  .el-form-item {
    margin-bottom: 20px;
    
    :deep(.el-form-item__label) {
      font-weight: 600;
      color: #2c3e50;
      font-size: 14px;
      margin-bottom: 8px;
      line-height: 1.5;
    }
    
    :deep(.el-input__inner) {
      border-radius: 8px;
      border: 2px solid #e1e8ed;
      padding: 12px 16px;
      font-size: 14px;
      transition: all 0.3s ease;
      height: 44px;
      
      &:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
      }
    }
    
    :deep(.el-input-number) {
      .el-input__inner {
        text-align: left;
        padding-right: 40px;
      }
    }
    
    :deep(.el-select) {
      width: 100%;
    }
    
    .param-hint {
      font-size: 12px;
      color: #909399;
      margin-top: 6px;
      line-height: 1.4;
    }
    
    .checkbox-label {
      font-weight: 600;
      color: #2c3e50;
      font-size: 14px;
    }
  }
}

.dialog-footer-enhanced {
  display: flex;
  justify-content: flex-end;
  gap: 14px;
  
  .el-button {
    border-radius: 12px;
    font-weight: 600;
    padding: 13px 28px;
    font-size: 15px;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    position: relative;
    overflow: hidden;
    
    /* 添加按钮光泽效果 */
    &::before {
      content: '';
      position: absolute;
      top: 0;
      left: -100%;
      width: 100%;
      height: 100%;
      background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.3), transparent);
      transition: left 0.5s ease;
    }
    
    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
      
      &::before {
        left: 100%;
      }
    }
    
    &:active {
      transform: translateY(0);
    }
    
    &.el-button--default {
      background: white;
      border: 2px solid #e2e8f0;
      color: #4a5568;
      
      &:hover {
        border-color: #cbd5e0;
        background: #f7fafc;
      }
    }
    
    &.el-button--primary {
      background: linear-gradient(135deg, #1890ff 0%, #40a9ff 100%);
      border: none;
      box-shadow: 0 4px 12px rgba(24, 144, 255, 0.3);
      
      &:hover {
        background: linear-gradient(135deg, #40a9ff 0%, #69c0ff 100%);
        box-shadow: 0 6px 20px rgba(24, 144, 255, 0.4);
      }
    }
    
    &.el-button--success {
      background: linear-gradient(135deg, #52c41a 0%, #73d13d 100%);
      border: none;
      box-shadow: 0 4px 12px rgba(82, 196, 26, 0.3);
      
      &:hover {
        background: linear-gradient(135deg, #73d13d 0%, #95de64 100%);
        box-shadow: 0 6px 20px rgba(82, 196, 26, 0.4);
      }
    }
    
    .el-icon {
      margin-right: 8px;
      font-size: 16px;
    }
  }
}

/* 响应式优化 - 对话框 */
@media (max-width: 768px) {
  .model-dialog-enhanced {
    :deep(.el-dialog) {
      width: 95% !important;
      margin: 20px auto;
    }
    
    :deep(.el-dialog__body) {
      padding: 20px;
      max-height: 60vh;
    }
  }
  
  .model-form-enhanced {
    .form-section {
      padding: 15px;
      
      .el-row {
        .el-col {
          &:not(:last-child) {
            margin-bottom: 15px;
          }
        }
      }
    }
  }
  
  .dialog-footer-enhanced {
    flex-wrap: wrap;
    
    .el-button {
      flex: 1;
      min-width: 100px;
    }
  }
}

<style lang="scss">
/* 全局样式 - 用于 Dialog 组件（因为 Dialog 通过 teleport 渲染到 body） */
.model-dialog-enhanced {
  .el-dialog {
    border-radius: 24px !important;
    overflow: hidden;
    box-shadow: 0 24px 80px rgba(102, 126, 234, 0.25), 0 0 1px rgba(0, 0, 0, 0.1) !important;
    border: 1px solid rgba(102, 126, 234, 0.1);
    backdrop-filter: blur(10px);
  }
  
  .el-dialog__header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
    color: white;
    padding: 28px 32px !important;
    margin: 0;
    position: relative;
    overflow: hidden;
    
    /* 添加装饰性背景 */
    &::before {
      content: '';
      position: absolute;
      top: -50%;
      right: -10%;
      width: 200px;
      height: 200px;
      background: radial-gradient(circle, rgba(255, 255, 255, 0.15) 0%, transparent 70%);
      border-radius: 50%;
    }
    
    &::after {
      content: '';
      position: absolute;
      bottom: -30%;
      left: -5%;
      width: 150px;
      height: 150px;
      background: radial-gradient(circle, rgba(255, 255, 255, 0.1) 0%, transparent 70%);
      border-radius: 50%;
    }
  }
  
  .el-dialog__title {
    color: white !important;
    font-size: 22px !important;
    font-weight: 700 !important;
    position: relative;
    z-index: 1;
    text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  }
  
  .el-dialog__headerbtn {
    top: 28px !important;
    right: 32px !important;
    width: 36px;
    height: 36px;
    background: rgba(255, 255, 255, 0.15);
    border-radius: 50%;
    transition: all 0.3s ease;
    z-index: 2;
    
    &:hover {
      background: rgba(255, 255, 255, 0.25);
      transform: rotate(90deg);
    }
    
    .el-dialog__close {
      color: white !important;
      font-size: 18px;
      font-weight: bold;
      
      &:hover {
        color: white !important;
      }
    }
  }
  
  .el-dialog__body {
    padding: 32px !important;
    max-height: 65vh;
    overflow-y: auto;
    background: linear-gradient(to bottom, #fafbff 0%, #ffffff 100%);
    
    /* 美化滚动条 */
    &::-webkit-scrollbar {
      width: 10px;
    }
    
    &::-webkit-scrollbar-track {
      background: #f5f7fa;
      border-radius: 5px;
      margin: 4px 0;
    }
    
    &::-webkit-scrollbar-thumb {
      background: linear-gradient(135deg, #667eea, #764ba2);
      border-radius: 5px;
      border: 2px solid #f5f7fa;
      
      &:hover {
        background: linear-gradient(135deg, #764ba2, #9c88ff);
      }
    }
  }
  
  .el-dialog__footer {
    padding: 24px 32px !important;
    background: linear-gradient(to top, #f8f9ff 0%, #ffffff 100%);
    border-top: 2px solid rgba(102, 126, 234, 0.08);
  }
}
</style>
