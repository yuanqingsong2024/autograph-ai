<template>
  <div class="settings">
    <!-- 页面标题 -->
    <div class="page-header">
      <p>配置系统参数和平台连接</p>
    </div>

    <el-row :gutter="20">
      <!-- 左侧菜单 -->
      <el-col :span="6">
        <el-card class="menu-card" shadow="hover">
          <el-menu
            v-model:default-active="activeMenu"
            class="settings-menu"
            @select="handleMenuSelect"
          >
            <el-menu-item index="ai">
              <el-icon><Cpu /></el-icon>
              <span>AI配置</span>
            </el-menu-item>
            <el-menu-item index="platforms">
              <el-icon><Platform /></el-icon>
              <span>平台配置</span>
            </el-menu-item>
            <!-- 暂时隐藏数据库配置 -->
            <!-- <el-menu-item index="database">
              <el-icon><Coin /></el-icon>
              <span>数据库配置</span>
            </el-menu-item> -->
            <el-menu-item index="system">
              <el-icon><Setting /></el-icon>
              <span>系统配置</span>
            </el-menu-item>
            <el-menu-item index="security">
              <el-icon><Lock /></el-icon>
              <span>安全配置</span>
            </el-menu-item>
            <!-- 备份恢复菜单项 - 暂时隐藏，功能开发中 -->
            <el-menu-item v-show="false" index="backup">
              <el-icon><FolderOpened /></el-icon>
              <span>备份恢复</span>
            </el-menu-item>
          </el-menu>
        </el-card>
      </el-col>

      <!-- 右侧内容 -->
      <el-col :span="18">
        <!-- AI配置 -->
        <el-card v-show="activeMenu === 'ai'" class="config-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>AI模型配置</span>
              <div class="header-actions">
                <el-button type="success" @click="addAIModel" :icon="Plus">
                  添加模型
                </el-button>
                <el-button type="primary" @click="saveAIModels" :loading="saving">
                  <el-icon><Check /></el-icon>
                  保存配置
                </el-button>
              </div>
            </div>
          </template>

          <!-- 模型列表 -->
          <div v-if="aiModels.models.length === 0" class="empty-state">
            <el-empty description="暂无AI模型配置">
              <el-button type="primary" @click="addAIModel">添加第一个模型</el-button>
            </el-empty>
          </div>

          <div v-else class="models-container">
            <el-card 
              v-for="(model, index) in aiModels.models" 
              :key="model.id" 
              class="model-card"
              :class="{ 'default-model': model.is_default }"
              shadow="hover"
            >
              <template #header>
                <div class="model-header">
                  <div class="model-title">
                    <el-tag v-if="model.is_default" type="success" size="small">默认</el-tag>
                    <span class="model-name">{{ model.name }}</span>
                    <el-tag :type="model.enabled ? 'success' : 'danger'" size="small">
                      {{ model.enabled ? '启用' : '禁用' }}
                    </el-tag>
                  </div>
                  <div class="model-actions">
                    <el-button 
                      v-if="!model.is_default" 
                      type="primary" 
                      size="small" 
                      @click="setDefaultModel(model.id)"
                    >
                      设为默认
                    </el-button>
                    <el-button 
                      type="info" 
                      size="small" 
                      @click="testSingleModel(model.id)" 
                      :loading="testingModels[model.id]"
                    >
                      测试
                    </el-button>
                    <el-button 
                      type="warning" 
                      size="small" 
                      @click="editModel(index)"
                    >
                      编辑
                    </el-button>
                    <el-button 
                      type="danger" 
                      size="small" 
                      @click="removeModel(index)"
                    >
                      删除
                    </el-button>
                  </div>
                </div>
              </template>

              <div class="model-info">
                <el-row :gutter="16">
                  <el-col :span="6">
                    <div class="info-item">
                      <span class="label">服务商:</span>
                      <span class="value">{{ getProviderName(model.provider) }}</span>
                    </div>
                  </el-col>
                  <el-col :span="6">
                    <div class="info-item">
                      <span class="label">模型:</span>
                      <span class="value">{{ model.model_name }}</span>
                    </div>
                  </el-col>
                  <el-col :span="6">
                    <div class="info-item">
                      <span class="label">温度:</span>
                      <span class="value">{{ model.temperature }}</span>
                    </div>
                  </el-col>
                  <el-col :span="6">
                    <div class="info-item">
                      <span class="label">最大Token:</span>
                      <span class="value">{{ model.max_tokens }}</span>
                    </div>
                  </el-col>
                </el-row>
              </div>
            </el-card>
          </div>

          <!-- 全局设置 -->
          <el-card class="global-settings" shadow="never">
            <template #header>
              <span>全局设置</span>
            </template>
            <el-form label-width="120px">
              <el-form-item label="启用故障转移">
                <el-switch v-model="aiModels.enable_fallback" />
                <div class="setting-description">当默认模型不可用时，自动切换到其他可用模型</div>
              </el-form-item>
            </el-form>
          </el-card>
        </el-card>

        <!-- 添加/编辑模型对话框 -->
        <el-dialog 
          v-model="modelDialogVisible" 
          :title="editingModelIndex === -1 ? '添加AI模型' : '编辑AI模型'"
          width="800px"
          @close="resetModelForm"
          class="model-dialog"
          :close-on-click-modal="false"
          :close-on-press-escape="false"
          destroy-on-close
        >
          <div class="dialog-content">
            <el-form :model="currentModel" :rules="modelRules" ref="modelFormRef" label-width="120px">
              <!-- 基本信息 -->
              <div class="form-section">
                <div class="section-header">
                  <el-icon class="section-icon"><Setting /></el-icon>
                  <h4 class="section-title">基本信息</h4>
                </div>
                <el-row :gutter="20">
                  <el-col :span="12">
                    <el-form-item label="模型名称" prop="name">
                      <el-input 
                        v-model="currentModel.name" 
                        placeholder="请输入模型显示名称"
                        clearable
                      />
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="AI服务商" prop="provider">
                      <el-select 
                        v-model="currentModel.provider" 
                        placeholder="请选择AI服务商" 
                        style="width: 100%"
                        @change="onProviderChange"
                      >
                        <el-option label="OpenAI" value="openai">
                          <div class="provider-option">
                            <span>OpenAI</span>
                            <span class="provider-desc">GPT系列模型</span>
                          </div>
                        </el-option>
                        <el-option label="Azure OpenAI" value="azure">
                          <div class="provider-option">
                            <span>Azure OpenAI</span>
                            <span class="provider-desc">微软Azure平台</span>
                          </div>
                        </el-option>
                        <el-option label="百度文心" value="baidu">
                          <div class="provider-option">
                            <span>百度文心</span>
                            <span class="provider-desc">文心一言系列</span>
                          </div>
                        </el-option>
                        <el-option label="阿里通义" value="alibaba">
                          <div class="provider-option">
                            <span>阿里通义</span>
                            <span class="provider-desc">通义千问系列</span>
                          </div>
                        </el-option>
                        <el-option label="腾讯混元" value="tencent">
                          <div class="provider-option">
                            <span>腾讯混元</span>
                            <span class="provider-desc">混元大模型</span>
                          </div>
                        </el-option>
                        <el-option label="DeepSeek" value="deepseek">
                          <div class="provider-option">
                            <span>DeepSeek</span>
                            <span class="provider-desc">深度求索</span>
                          </div>
                        </el-option>
                        <el-option label="Claude" value="claude">
                          <div class="provider-option">
                            <span>Claude</span>
                            <span class="provider-desc">Anthropic Claude</span>
                          </div>
                        </el-option>
                      </el-select>
                    </el-form-item>
                  </el-col>
                </el-row>

                <el-form-item label="模型名称" prop="model_name">
                  <el-select 
                    v-model="currentModel.model_name" 
                    placeholder="请选择模型" 
                    style="width: 100%" 
                    filterable 
                    allow-create
                    clearable
                  >
                    <el-option
                      v-for="model in getAvailableModels(currentModel.provider)"
                      :key="model.value"
                      :label="model.label"
                      :value="model.value"
                    >
                      <div class="model-option">
                        <span class="model-name">{{ model.label }}</span>
                        <span class="model-desc">{{ getModelDescription(currentModel.provider, model.value) }}</span>
                      </div>
                    </el-option>
                  </el-select>
                  <div class="form-tip" v-if="currentModel.provider">
                    <el-icon><InfoFilled /></el-icon>
                    <span>{{ getProviderTip(currentModel.provider) }}</span>
                  </div>
                </el-form-item>
              </div>

              <!-- 连接配置 -->
              <div class="form-section">
                <div class="section-header">
                  <el-icon class="section-icon"><Connection /></el-icon>
                  <h4 class="section-title">连接配置</h4>
                </div>
                <el-form-item label="API密钥" prop="api_key">
                  <el-input
                    v-model="currentModel.api_key"
                    type="password"
                    placeholder="请输入API密钥"
                    show-password
                    clearable
                    aria-label="API密钥"
                    autocomplete="off"
                  />
                  <div class="form-tip">
                    <el-icon><Lock /></el-icon>
                    <span>API密钥将被安全加密存储</span>
                  </div>
                </el-form-item>

                <el-form-item label="API端点" prop="api_endpoint">
                  <el-input
                    v-model="currentModel.api_endpoint"
                    placeholder="请输入API端点URL（可选）"
                    clearable
                    aria-label="API端点URL"
                    autocomplete="url"
                  />
                  <div class="form-tip" v-if="getDefaultEndpoint(currentModel.provider)">
                    <el-icon><InfoFilled /></el-icon>
                    <span>默认端点：{{ getDefaultEndpoint(currentModel.provider) }}</span>
                  </div>
                </el-form-item>

                <el-form-item>
                  <div class="test-connection-section">
                    <el-button 
                      @click="testCurrentModel" 
                      :loading="testingCurrentModel"
                      type="success"
                      :disabled="!currentModel.api_key || !currentModel.model_name"
                      size="default"
                    >
                      <el-icon><Connection /></el-icon>
                      测试连接
                    </el-button>
                    <div class="test-status">
                      <span v-if="!currentModel.api_key" class="test-tip error">
                        <el-icon><WarningFilled /></el-icon>
                        请先输入API密钥
                      </span>
                      <span v-else-if="!currentModel.model_name" class="test-tip error">
                        <el-icon><WarningFilled /></el-icon>
                        请先选择模型
                      </span>
                      <span v-else class="test-tip success">
                        <el-icon><CircleCheckFilled /></el-icon>
                        可以进行连接测试
                      </span>
                    </div>
                  </div>
                </el-form-item>
              </div>

              <!-- 高级设置 -->
              <div class="form-section top-labels">
                <div class="section-header">
                  <el-icon class="section-icon"><Tools /></el-icon>
                  <h4 class="section-title">高级设置</h4>
                </div>
                <el-row :gutter="24">
                  <el-col :span="12">
                    <el-form-item label="采样温度" prop="temperature">
                      <div class="parameter-control">
                        <el-input-number
                          v-model="currentModel.temperature"
                          :min="0"
                          :max="2"
                          :step="0.1"
                          :precision="1"
                          controls-position="right"
                          style="width: 100%"
                        />
                        <div class="parameter-slider">
                          <el-slider
                            v-model="currentModel.temperature"
                            :min="0"
                            :max="2"
                            :step="0.1"
                            :show-tooltip="false"
                          />
                        </div>
                      </div>
                      <div class="setting-tip">
                        <el-icon><InfoFilled /></el-icon>
                        <span>推荐 0.7，数值越高创造性越强</span>
                      </div>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="最大Token数" prop="max_tokens">
                      <el-input-number
                        v-model="currentModel.max_tokens"
                        :min="100"
                        :max="32000"
                        :step="100"
                        style="width: 100%"
                        controls-position="right"
                      />
                      <div class="setting-tip">
                        <el-icon><InfoFilled /></el-icon>
                        <span>控制单次回复的最大长度</span>
                      </div>
                    </el-form-item>
                  </el-col>
                </el-row>
                <el-row :gutter="24">
                  <el-col :span="12">
                    <el-form-item label="请求超时" prop="timeout">
                      <div class="number-input-controls">
                        <el-input-number
                          v-model="currentModel.timeout"
                          :min="5"
                          :max="300"
                          :step="5"
                          style="width: 100%"
                          controls-position="right"
                        />
                        <span class="input-unit">秒</span>
                      </div>
                      <div class="setting-tip">
                        <el-icon><InfoFilled /></el-icon>
                        <span>API请求的超时时间</span>
                      </div>
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="优先级" prop="priority">
                      <div class="priority-control">
                        <el-input-number
                          v-model="currentModel.priority"
                          :min="1"
                          :max="10"
                          :step="1"
                          style="width: 100%"
                          controls-position="right"
                        />
                        <div class="priority-labels">
                          <span class="priority-label low">低</span>
                          <span class="priority-label medium">中</span>
                          <span class="priority-label high">高</span>
                        </div>
                      </div>
                      <div class="setting-tip">
                        <el-icon><InfoFilled /></el-icon>
                        <span>数字越大优先级越高，影响模型选择顺序</span>
                      </div>
                    </el-form-item>
                  </el-col>
                </el-row>

                <el-row :gutter="24">
                  <el-col :span="24">
                    <el-form-item label="选项">
                      <div class="checkbox-group">
                        <el-checkbox v-model="currentModel.enabled" size="large">
                          <span class="checkbox-label">
                            <el-icon><CircleCheckFilled /></el-icon>
                            启用模型
                          </span>
                        </el-checkbox>
                        <el-checkbox v-model="currentModel.is_default" size="large">
                          <span class="checkbox-label">
                            <el-icon><StarFilled /></el-icon>
                            设为默认
                          </span>
                        </el-checkbox>
                      </div>
                      <div class="setting-tip">
                        <el-icon><InfoFilled /></el-icon>
                        <span>默认模型将优先被使用</span>
                      </div>
                    </el-form-item>
                  </el-col>
                </el-row>
              </div>
            </el-form>
          </div>

          <template #footer>
            <div class="dialog-footer">
              <el-button @click="modelDialogVisible = false" size="large">
                <el-icon><Close /></el-icon>
                取消
              </el-button>
              <el-button type="primary" @click="saveModel" :loading="saving" size="large">
                <el-icon><Check /></el-icon>
                {{ editingModelIndex === -1 ? '添加模型' : '保存修改' }}
              </el-button>
            </div>
          </template>
        </el-dialog>

        <!-- 平台配置 -->
        <el-card v-show="activeMenu === 'platforms'" class="config-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>发布平台配置</span>
              <el-button type="primary" @click="savePlatformConfig" :loading="saving">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
            </div>
          </template>

          <el-tabs v-model="activePlatform" type="card">
            <el-tab-pane
              v-for="platform in platforms"
              :key="platform.key"
              :label="platform.name"
              :name="platform.key"
            >
              <el-form
                :model="platformConfigs[platform.key]"
                :ref="`${platform.key}FormRef`"
                label-width="120px"
                autocomplete="off"
              >
                <el-form-item label="启用状态">
                  <el-switch
                    v-model="platformConfigs[platform.key].enabled"
                    active-text="启用"
                    inactive-text="禁用"
                  />
                </el-form-item>

                <template v-if="platform.key === 'wechat'">
                  <el-form-item label="AppID">
                    <el-input
                      v-model="platformConfigs.wechat.appId"
                      placeholder="请输入微信公众号AppID"
                      autocomplete="off"
                      name="wechat_app_id"
                    />
                  </el-form-item>
                  <el-form-item label="AppSecret">
                    <el-input
                      v-model="platformConfigs.wechat.appSecret"
                      type="password"
                      placeholder="请输入微信公众号AppSecret"
                      show-password
                      autocomplete="new-password"
                      name="wechat_app_secret"
                    />
                  </el-form-item>
                </template>

                <template v-if="platform.key === 'weibo'">
                  <el-form-item label="App Key">
                    <el-input
                      v-model="platformConfigs.weibo.appKey"
                      placeholder="请输入微博App Key"
                      autocomplete="off"
                      name="weibo_app_key"
                    />
                  </el-form-item>
                  <el-form-item label="App Secret">
                    <el-input
                      v-model="platformConfigs.weibo.appSecret"
                      type="password"
                      placeholder="请输入微博App Secret"
                      show-password
                      autocomplete="new-password"
                      name="weibo_app_secret"
                    />
                  </el-form-item>
                  <el-form-item label="Access Token">
                    <el-input
                      v-model="platformConfigs.weibo.accessToken"
                      type="password"
                      placeholder="请输入微博Access Token"
                      show-password
                      autocomplete="new-password"
                      name="weibo_access_token"
                    />
                  </el-form-item>
                </template>

                <template v-if="platform.key === 'zhihu'">
                  <el-form-item label="用户名">
                    <el-input
                      v-model="platformConfigs.zhihu.username"
                      placeholder="请输入知乎用户名"
                      autocomplete="off"
                      name="zhihu_account"
                    />
                  </el-form-item>
                  <el-form-item label="密码">
                    <el-input
                      v-model="platformConfigs.zhihu.password"
                      type="password"
                      placeholder="请输入知乎密码"
                      show-password
                      autocomplete="new-password"
                      name="zhihu_account_password"
                    />
                  </el-form-item>
                </template>

                <el-form-item>
                  <el-button @click="testPlatformConnection(platform.key)" :loading="testing">
                    <el-icon><Connection /></el-icon>
                    测试连接
                  </el-button>
                </el-form-item>
              </el-form>
            </el-tab-pane>
          </el-tabs>
        </el-card>

        <!-- 数据库配置 - 暂时隐藏 -->
        <!-- <el-card v-show="activeMenu === 'database'" class="config-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>数据库配置</span>
              <el-button type="primary" @click="saveDatabaseConfig" :loading="saving">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
            </div>
          </template>

          <el-form :model="databaseConfig" :rules="databaseRules" ref="databaseFormRef" label-width="120px">
            <el-form-item label="数据库类型" prop="type">
              <el-select v-model="databaseConfig.type" placeholder="请选择数据库类型" style="width: 100%">
                <el-option label="SQLite" value="sqlite" />
                <el-option label="MySQL" value="mysql" />
                <el-option label="PostgreSQL" value="postgresql" />
              </el-select>
            </el-form-item>

            <template v-if="databaseConfig.type !== 'sqlite'">
              <el-form-item label="主机地址" prop="host">
                <el-input v-model="databaseConfig.host" placeholder="请输入数据库主机地址" />
              </el-form-item>

              <el-form-item label="端口" prop="port">
                <el-input-number v-model="databaseConfig.port" :min="1" :max="65535" style="width: 100%" />
              </el-form-item>

              <el-form-item label="数据库名" prop="database">
                <el-input v-model="databaseConfig.database" placeholder="请输入数据库名" />
              </el-form-item>

              <el-form-item label="用户名" prop="username">
                <el-input v-model="databaseConfig.username" placeholder="请输入数据库用户名" />
              </el-form-item>

              <el-form-item label="密码" prop="password">
                <el-input
                  v-model="databaseConfig.password"
                  type="password"
                  placeholder="请输入数据库密码"
                  show-password
                />
              </el-form-item>
            </template>

            <template v-else>
              <el-form-item label="数据库文件" prop="path">
                <el-input v-model="databaseConfig.path" placeholder="请输入SQLite数据库文件路径" />
              </el-form-item>
            </template>

            <el-form-item label="连接池大小" prop="poolSize">
              <el-input-number v-model="databaseConfig.poolSize" :min="1" :max="100" style="width: 100%" />
            </el-form-item>

            <el-form-item>
              <el-button @click="testDatabaseConnection" :loading="testing">
                <el-icon><Connection /></el-icon>
                测试连接
              </el-button>
              <el-button @click="optimizeDatabase" :loading="optimizing">
                <el-icon><Tools /></el-icon>
                优化数据库
              </el-button>
            </el-form-item>
          </el-form>

          <el-divider />

          <div class="database-stats">
            <h4>数据库统计</h4>
            <el-row :gutter="20">
              <el-col :span="6">
                <el-statistic title="总记录数" :value="databaseStats.totalRecords" />
              </el-col>
              <el-col :span="6">
                <el-statistic title="数据库大小" :value="databaseStats.size" suffix="MB" />
              </el-col>
              <el-col :span="6">
                <el-statistic title="表数量" :value="databaseStats.tableCount" />
              </el-col>
              <el-col :span="6">
                <el-statistic title="最后备份" :value="databaseStats.lastBackup" />
              </el-col>
            </el-row>
          </div>
        </el-card> -->

        <!-- 系统配置 -->
        <el-card v-show="activeMenu === 'system'" class="config-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>系统配置</span>
              <el-button type="primary" @click="saveSystemConfig" :loading="saving">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
            </div>
          </template>

          <el-form :model="systemConfig" ref="systemFormRef" label-width="120px">
            <el-form-item label="系统名称">
              <el-input v-model="systemConfig.appName" placeholder="请输入系统名称" />
            </el-form-item>

            <el-form-item label="系统版本">
              <el-input v-model="systemConfig.version" placeholder="请输入系统版本" readonly />
            </el-form-item>

            <el-form-item label="日志级别">
              <el-select v-model="systemConfig.logLevel" placeholder="请选择日志级别" style="width: 100%">
                <el-option label="DEBUG" value="debug" />
                <el-option label="INFO" value="info" />
                <el-option label="WARNING" value="warning" />
                <el-option label="ERROR" value="error" />
              </el-select>
            </el-form-item>

            <el-form-item label="最大日志文件">
              <div class="number-input-controls">
                <el-input-number v-model="systemConfig.maxLogFiles" :min="1" :max="100" />
                <span class="input-unit">个</span>
              </div>
            </el-form-item>

            <el-form-item label="自动备份">
              <el-switch
                v-model="systemConfig.autoBackup"
                active-text="启用"
                inactive-text="禁用"
              />
            </el-form-item>

            <el-form-item v-if="systemConfig.autoBackup" label="备份间隔">
              <el-select v-model="systemConfig.backupInterval" placeholder="请选择备份间隔" style="width: 100%">
                <el-option label="每天" value="daily" />
                <el-option label="每周" value="weekly" />
                <el-option label="每月" value="monthly" />
              </el-select>
            </el-form-item>

            <el-form-item label="数据保留期">
              <div class="number-input-controls">
                <el-input-number v-model="systemConfig.dataRetentionDays" :min="1" :max="3650" />
                <span class="input-unit">天</span>
              </div>
            </el-form-item>

            <el-form-item label="系统功能">
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-checkbox v-model="systemConfig.enableAnalytics">启用统计分析</el-checkbox>
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="systemConfig.enableNotifications">启用通知</el-checkbox>
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="systemConfig.enableAutoUpdate">自动更新</el-checkbox>
                </el-col>
              </el-row>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 安全配置 -->
        <el-card v-show="activeMenu === 'security'" class="config-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>安全配置</span>
              <el-button type="primary" @click="saveSecurityConfig" :loading="saving">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
            </div>
          </template>

          <el-form :model="securityConfig" ref="securityFormRef" label-width="120px">
            <el-form-item label="会话超时">
              <div class="number-input-controls">
                <el-input-number v-model="securityConfig.sessionTimeout" :min="5" :max="1440" />
                <span class="input-unit">分钟</span>
              </div>
            </el-form-item>

            <el-form-item label="密码策略">
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-checkbox v-model="securityConfig.requireUppercase">包含大写字母</el-checkbox>
                </el-col>
                <el-col :span="12">
                  <el-checkbox v-model="securityConfig.requireNumbers">包含数字</el-checkbox>
                </el-col>
                <el-col :span="12">
                  <el-checkbox v-model="securityConfig.requireSpecialChars">包含特殊字符</el-checkbox>
                </el-col>
                <el-col :span="12">
                  <div class="number-input-controls">
                    <el-input-number v-model="securityConfig.minPasswordLength" :min="6" :max="32" />
                    <span class="input-unit">最小长度</span>
                  </div>
                </el-col>
              </el-row>
            </el-form-item>

            <el-form-item label="登录限制">
              <el-row :gutter="20">
                <el-col :span="12">
                  <div class="number-input-controls">
                    <el-input-number v-model="securityConfig.maxLoginAttempts" :min="3" :max="10" />
                    <span class="input-unit">最大尝试次数</span>
                  </div>
                </el-col>
                <el-col :span="12">
                  <div class="number-input-controls">
                    <el-input-number v-model="securityConfig.lockoutDuration" :min="5" :max="60" />
                    <span class="input-unit">锁定时长（分钟）</span>
                  </div>
                </el-col>
              </el-row>
            </el-form-item>

            <el-form-item label="API安全">
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-checkbox v-model="securityConfig.enableApiRateLimit">启用API限流</el-checkbox>
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="securityConfig.enableApiLogging">记录API日志</el-checkbox>
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="securityConfig.enableCors">启用CORS</el-checkbox>
                </el-col>
              </el-row>
            </el-form-item>

            <el-form-item label="数据加密">
              <el-switch
                v-model="securityConfig.enableEncryption"
                active-text="启用"
                inactive-text="禁用"
              />
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 备份恢复 - 暂时隐藏，功能开发中 -->
        <el-card v-show="false && activeMenu === 'backup'" class="config-card" shadow="hover">
          <template #header>
            <span>备份与恢复</span>
          </template>

          <div class="backup-section">
            <h4>创建备份</h4>
            <el-form :model="backupForm" label-width="120px">
              <el-form-item label="备份类型">
                <el-radio-group v-model="backupForm.type">
                  <el-radio label="full">完整备份</el-radio>
                  <el-radio label="data">仅数据</el-radio>
                  <el-radio label="config">仅配置</el-radio>
                </el-radio-group>
              </el-form-item>

              <el-form-item label="备份描述">
                <el-input v-model="backupForm.description" placeholder="请输入备份描述（可选）" />
              </el-form-item>

              <el-form-item>
                <el-button type="primary" @click="createBackup" :loading="backing">
                  <el-icon><FolderAdd /></el-icon>
                  创建备份
                </el-button>
              </el-form-item>
            </el-form>
          </div>

          <el-divider />

          <div class="backup-list">
            <h4>备份列表</h4>
            <el-table :data="backupList" stripe :table-layout="'auto'">
              <el-table-column prop="name" label="备份名称" min-width="120" show-overflow-tooltip />
              <el-table-column prop="type" label="类型" width="90">
                <template #default="{ row }">
                  <el-tag size="small">{{ getBackupTypeLabel(row.type) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="size" label="大小" width="90" align="center" />
              <el-table-column prop="createdAt" label="创建时间" width="160">
                <template #default="{ row }">
                  {{ formatDate(row.createdAt) }}
                </template>
              </el-table-column>
              <el-table-column prop="description" label="描述" min-width="150" show-overflow-tooltip />
              <el-table-column label="操作" width="160" fixed="right">
                  <template #default="{ row }">
                    <div class="action-buttons">
                      <div class="button-row">
                        <el-button type="primary" size="small" @click="downloadBackup(row)" class="action-btn">
                          <el-icon><Download /></el-icon>
                          下载
                        </el-button>
                        <el-button type="success" size="small" @click="restoreBackup(row)" class="action-btn">
                          <el-icon><Upload /></el-icon>
                          恢复
                        </el-button>
                      </div>
                      <div class="button-row">
                        <el-button type="danger" size="small" @click="deleteBackup(row)" class="action-btn">
                          <el-icon><Delete /></el-icon>
                          删除
                        </el-button>
                      </div>
                    </div>
                  </template>
                </el-table-column>
            </el-table>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Cpu, Platform, Coin, Setting, Lock, FolderOpened,
  Check, Connection, Tools, FolderAdd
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

// 平台配置
const platforms = [
  { key: 'wechat', name: '微信公众号' },
  { key: 'weibo', name: '微博' },
  { key: 'zhihu', name: '知乎' },
  { key: 'toutiao', name: '今日头条' },
  { key: 'xiaohongshu', name: '小红书' },
  { key: 'douyin', name: '抖音' }
]

const platformConfigs = reactive({
  wechat: {
    enabled: false,
    appId: '',
    appSecret: ''
  },
  weibo: {
    enabled: false,
    appKey: '',
    appSecret: '',
    accessToken: ''
  },
  zhihu: {
    enabled: false,
    username: '',
    password: ''
  },
  toutiao: {
    enabled: false,
    appId: '',
    appSecret: ''
  },
  xiaohongshu: {
    enabled: false,
    username: '',
    password: ''
  },
  douyin: {
    enabled: false,
    appId: '',
    appSecret: ''
  }
})

// 数据库配置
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

// 系统配置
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

// 安全配置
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

// 方法
const handleMenuSelect = async (key) => {
  console.log('菜单选择:', key)
  // 每次点击都触发对应配置的拉取
  activeMenu.value = key
  try {
    if (key === 'ai') {
      await loadAIConfig()
    } else if (key === 'platforms') {
      await loadPlatformConfig()
    } else if (key === 'system') {
      await loadSystemConfig()
    } else if (key === 'security') {
      await loadSecurityConfig()
    }
  } catch (error) {
    console.error('菜单点击后加载配置失败:', error)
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

const editModel = (index) => {
  const model = aiModels.models[index]
  // 复制模型数据到编辑表单
  Object.assign(currentModel, model)
  editingModelIndex.value = index
  modelDialogVisible.value = true
}

const removeModel = async (index) => {
  try {
    await ElMessageBox.confirm('确定要删除这个AI模型吗？', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    const model = aiModels.models[index]
    aiModels.models.splice(index, 1)
    
    // 如果删除的是默认模型，清除默认模型设置
    if (model.is_default) {
      aiModels.default_model_id = null
    }
    
    ElMessage.success('模型删除成功')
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

    // 使用统一的AI配置保存接口，支持多模型配置
    const result = await service.post('/configs/ai/models', aiModels)
    
    if (result && result.success) {
      ElMessage.success('AI模型配置保存成功')
    } else {
      throw new Error(result?.message || '保存失败')
    }
  } catch (error) {
    console.error('保存AI模型配置失败:', error)
    // ElMessage.error('保存失败，请检查配置') // 移除重复的错误提示，让API拦截器处理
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
    // 统一走通用测试接口，直接传递当前模型配置，避免 legacy_model 路径测试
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
    
    if (response.success) {
      const data = response.data
      let message = data.message
      
      if (data.status === 'success') {
        ElMessage.success(`${model.name}: ${message}` + (data.response_time ? ` (${data.response_time})` : ''))
      } else if (data.status === 'warning') {
        ElMessage.warning(`${model.name}: ${message}` + (data.response_time ? ` (${data.response_time})` : ''))
      } else {
        ElMessage.error(`${model.name}: ${message}` + (data.response_time ? ` (${data.response_time})` : ''))
      }
    } else {
      ElMessage.error(`${model.name}: ${response.message || '测试失败'}`)
    }
  } catch (error) {
    console.error('模型测试失败:', error)
    // if (error.response && error.response.data) {
    //   ElMessage.error(`${model.name}: ${error.response.data.detail || '测试失败'}`)
    // } else {
    //   ElMessage.error(`${model.name}: 测试失败`)
    // }
  } finally {
    testingModels[modelId] = false
  }
}

const loadAIModels = async () => {
  try {
    console.log('开始加载AI模型配置')
    const response = await service.get('/configs/ai/models')
    
    console.log('AI模型配置接口返回:', response)
    
    // 修正返回结构解析：service.get 已返回后端的 data 对象
    if (response && response.success && response.data) {
      const configData = response.data
      Object.assign(aiModels, configData)
      console.log('AI模型配置加载成功:', aiModels)
      console.log('模型列表:', aiModels.models)
    } else {
      console.log('API返回数据格式不正确或为空，使用默认配置')
      // 如果没有数据，确保models数组存在
      if (!aiModels.models) {
        aiModels.models = []
      }
    }
  } catch (error) {
    console.error('加载AI模型配置失败:', error)
    // 确保在错误情况下也有默认的空数组
    if (!aiModels.models) {
      aiModels.models = []
    }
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

const savePlatformConfig = async () => {
  saving.value = true
  try {
    // 统一使用按类型保存完整对象，兼容后端user_settings统一表
    const result = await api.config.saveByType('platform', platformConfigs)
    if (result && result.success) {
      ElMessage.success('平台配置保存成功')
      // 保存后重载，确保读取到最新值
      configsLoaded.platform = false
      await loadPlatformConfig()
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

const testPlatformConnection = async (platform) => {
  const config = platformConfigs[platform]
  if (!config.enabled) {
    ElMessage.warning('请先启用该平台')
    return
  }
  
  testing.value = true
  try {
    // 调用后端真实的平台连接测试接口
    const testConfig = {
      type: platform,
      ...config
    }
    
    const response = await api.config.test('platforms')({ config: testConfig })
    
    if (response.success) {
      const data = response.data
      let message = data.message
      const platformName = platforms.find(p => p.key === platform)?.name || platform
      
      // 根据状态显示不同的消息类型
      if (data.status === 'success') {
        ElMessage.success(`${platformName}: ${message}` + (data.response_time ? ` (响应时间: ${data.response_time})` : ''))
      } else if (data.status === 'warning') {
        ElMessage.warning(`${platformName}: ${message}` + (data.response_time ? ` (响应时间: ${data.response_time})` : ''))
      } else {
        ElMessage.error(`${platformName}: ${message}` + (data.response_time ? ` (响应时间: ${data.response_time})` : ''))
      }
    } else {
      const platformName = platforms.find(p => p.key === platform)?.name || platform
      ElMessage.error(`${platformName}: ${response.message || '连接测试失败'}`)
    }
  } catch (error) {
    console.error('平台连接测试失败:', error)
    const platformName = platforms.find(p => p.key === platform)?.name || platform
    //ElMessage.error(`${platformName}: 连接测试失败`)
  } finally {
    testing.value = false
  }
}

const saveDatabaseConfig = async () => {
  try {
    await databaseFormRef.value.validate()
    saving.value = true
    
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    ElMessage.success('数据库配置保存成功')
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
      ElMessage.success('系统配置保存成功')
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
      ElMessage.success('安全配置保存成功')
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

// 生命周期
// 移除重复的 mounted 加载逻辑，统一在下方的 mounted 中处理

// 监听菜单变化，根据需要加载对应配置
watch(activeMenu, (newMenu, oldMenu) => {
  // 监听仅用于记录切换，不再拦截加载行为
  console.log('菜单切换到:', newMenu, '从:', oldMenu)
})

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
const loadPlatformConfig = async () => {
  try {
    console.log('开始加载平台配置')
    const platformConfigResponse = await api.config.get('platform')
    console.log('平台配置接口返回:', platformConfigResponse)

    if (platformConfigResponse && platformConfigResponse.data) {
      if (platformConfigResponse.data.config_value) {
        // 兼容静态路由返回的字符串JSON
        try {
          const cfg = JSON.parse(platformConfigResponse.data.config_value)
          Object.keys(cfg).forEach(key => {
            const val = cfg[key]
            if (val !== null && val !== undefined) {
              platformConfigs[key] = val
            }
          })
        } catch (e) {
          console.error('解析平台配置JSON失败:', e)
        }
      } else {
        // 兼容通用类型路由返回的直接对象
        Object.keys(platformConfigResponse.data).forEach(key => {
          const val = platformConfigResponse.data[key]
          if (val !== null && val !== undefined) {
            platformConfigs[key] = val
          }
        })
      }
      console.log('加载的平台配置:', platformConfigs)
      configsLoaded.platform = true
    }
  } catch (error) {
    console.error('加载平台配置失败:', error)
    // 静默处理，不弹错误
  }
}

// 加载系统配置
const loadSystemConfig = async () => {
  try {
    console.log('开始加载系统配置')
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
          console.error('解析系统配置JSON失败:', e)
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
      console.log('加载的系统配置:', systemConfig)
      configsLoaded.system = true
    }
  } catch (error) {
    console.error('加载系统配置失败:', error)
    // 静默处理，不弹错误
  }
}

// 加载安全配置
const loadSecurityConfig = async () => {
  try {
    console.log('开始加载安全配置')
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
          console.error('解析安全配置JSON失败:', e)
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
      console.log('加载的安全配置:', securityConfig)
      configsLoaded.security = true
    }
  } catch (error) {
    console.error('加载安全配置失败:', error)
    // 静默处理，不弹错误
  }
}

// 生命周期
onMounted(() => {
  try {
    // 设置默认菜单
    activeMenu.value = defaultMenu.value
    console.log('初始加载菜单:', activeMenu.value)
    
    // 只加载当前菜单对应的配置，不加载其他配置
    // 使用延迟加载，避免可能的重复调用
    setTimeout(() => {
      if (activeMenu.value === 'ai' && !configsLoaded.ai) {
        // 优先加载多模型配置
        loadAIModels().then(() => {
          // 如果尚未加载到模型（例如首次迁移旧配置），再尝试加载旧版AI配置
          if (!aiModels.models || aiModels.models.length === 0) {
            loadAIConfig()
          }
        })
      } else if (activeMenu.value === 'platforms' && !configsLoaded.platform) {
        loadPlatformConfig()
      } else if (activeMenu.value === 'system' && !configsLoaded.system) {
        loadSystemConfig()
      } else if (activeMenu.value === 'security' && !configsLoaded.security) {
        loadSecurityConfig()
      }
    }, 100)
  } catch (error) {
    console.error('mounted hook错误:', error)
  }
})
</script>

<style scoped>
  .settings {
    padding: 20px;
    box-sizing: border-box;
    max-width: 100%;
    overflow-x: hidden;
  }

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

.page-header p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

.menu-card {
  height: fit-content;
}

.settings-menu {
  border: none;
}

.config-card {
  min-height: auto;
  height: auto;
  width: 100%;
}

.el-card {
  overflow: hidden;
}

.settings .el-row {
  margin-left: 0 !important;
  margin-right: 0 !important;
}

.settings .el-col {
  box-sizing: border-box;
  padding-left: 10px;
  padding-right: 10px;
}

.el-form {
  width: 100%;
  max-width: 100%;
}

.el-form-item__content {
  width: 100%;
  max-width: 100%;
  overflow: hidden;
}

.el-input,
.el-select,
.el-input-number {
  width: 100%;
  max-width: 100%;
  box-sizing: border-box;
}

  .el-slider {
    width: 100%;
    max-width: 100%;
  }

.inline-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: nowrap;
}
.inline-controls .el-slider {
  flex: 1;
  min-width: 0;
}
.inline-controls .el-input-number {
  width: 120px;
  flex: none;
}

/* 统一的数字输入框布局 */
.number-input-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}
.number-input-controls .el-input-number {
  flex: 1;
}
.input-unit {
  color: #909399;
  font-size: 14px;
  white-space: nowrap;
}

/* 采样温度描述文本 */
.temp-description {
  margin-top: 6px;
  color: #909399;
  font-size: 12px;
  line-height: 1.5;
}

/* 设置提示文本 */
.setting-tip {
  margin-top: 4px;
  color: #909399;
  font-size: 12px;
  line-height: 1.4;
}

/* 测试连接提示 */
.test-tip {
  margin-left: 10px;
  color: #f56c6c;
  font-size: 12px;
}

/* 模型弹窗样式 */
.model-dialog {
  --el-dialog-border-radius: 12px;
}

.model-dialog .dialog-content {
  max-height: 70vh;
  overflow-y: auto;
  padding: 0 4px;
}

.model-dialog .form-section {
  margin-bottom: 32px;
  padding: 20px;
  background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
  border-radius: 12px;
  border: 1px solid #e4e7ed;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  transition: all 0.3s ease;
}

.model-dialog .form-section:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  transform: translateY(-1px);
}

.model-dialog .section-header {
  display: flex;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 2px solid #e4e7ed;
}

.model-dialog .section-icon {
  margin-right: 8px;
  color: #409eff;
  font-size: 18px;
}

.model-dialog .section-title {
  margin: 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
  flex: 1;
}

.model-dialog .el-form-item {
  margin-bottom: 20px;
}

.model-dialog .form-tip {
  display: flex;
  align-items: center;
  margin-top: 8px;
  padding: 8px 12px;
  background: #f0f9ff;
  border: 1px solid #bfdbfe;
  border-radius: 6px;
  color: #1e40af;
  font-size: 12px;
  line-height: 1.4;
}

.model-dialog .form-tip .el-icon {
  margin-right: 6px;
  font-size: 14px;
}

/* 服务商选项样式 */
.provider-option {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.provider-desc {
  color: #909399;
  font-size: 12px;
}

/* 模型选项样式 */
.model-option {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.model-name {
  font-weight: 500;
}

.model-desc {
  color: #909399;
  font-size: 12px;
}

/* 连接测试区域 */
.test-connection-section {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
}

.test-status {
  flex: 1;
}

.test-tip {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 500;
}

.test-tip.error {
  color: #f56c6c;
}

.test-tip.success {
  color: #67c23a;
}

/* 参数控制样式 */
.parameter-control {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 高级设置布局优化：顶置标签与更宽松的间距 */
.model-dialog .form-section.top-labels .el-form-item__label {
  float: none;
  display: block;
  width: 100% !important;
  padding: 0 0 6px;
  line-height: 20px;
}

.model-dialog .form-section.top-labels .el-form-item {
  margin-bottom: 16px;
}

.model-dialog .form-section .checkbox-group {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.model-dialog .form-section .parameter-control {
  gap: 8px;
}

.parameter-slider {
  padding: 0 8px;
}

/* 优先级控制样式 */
.priority-control {
  position: relative;
}

.priority-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  padding: 0 8px;
}

.priority-label {
  font-size: 12px;
  color: #909399;
  font-weight: 500;
}

.priority-label.low {
  color: #f56c6c;
}

.priority-label.medium {
  color: #e6a23c;
}

.priority-label.high {
  color: #67c23a;
}

/* 复选框组样式 */
.checkbox-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}

/* 对话框底部样式 */
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 0 0 0;
  border-top: 1px solid #e4e7ed;
}

.dialog-footer .el-button {
  min-width: 100px;
}

/* 数字输入框控制样式 */
.number-input-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}
.number-input-controls .el-input-number {
  flex: 1;
}
.input-unit {
  color: #909399;
  font-size: 14px;
  white-space: nowrap;
  font-weight: 500;
}

/* 设置提示文本 */
.setting-tip {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  color: #909399;
  font-size: 12px;
  line-height: 1.4;
}

.setting-tip .el-icon {
  font-size: 14px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .model-dialog {
    width: 95% !important;
    margin: 0 auto;
  }
  
  .model-dialog .dialog-content {
    max-height: 60vh;
  }
  
  .model-dialog .form-section {
    padding: 16px;
    margin-bottom: 20px;
  }
  
  .test-connection-section {
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
  }
  
  .checkbox-group {
    gap: 8px;
  }
  
  .dialog-footer {
    flex-direction: column;
    gap: 8px;
  }
  
  .dialog-footer .el-button {
    width: 100%;
  }
}

/* 保留原有样式以兼容 */
.timeout-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}
.timeout-controls .el-input-number {
  flex: 1;
}
.timeout-unit {
  color: #909399;
  font-size: 14px;
  white-space: nowrap;
}

.inline-tip {
  white-space: nowrap;
  color: #909399;
  font-size: 12px;
}

.temp-tip {
  margin-top: 6px;
  color: #909399;
  font-size: 12px;
  line-height: 1.5;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.form-tip {
  margin-left: 10px;
  color: #909399;
  font-size: 14px;
}

.database-stats {
  margin-top: 20px;
}

.database-stats h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.backup-section,
.backup-list {
  margin-bottom: 30px;
}

.backup-section h4,
.backup-list h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

@media (max-width: 768px) {
  .settings {
    padding: 10px;
  }
  
  .el-row {
    flex-direction: column;
  }
  
  .menu-card {
    margin-bottom: 20px;
  }
  
  .settings-menu {
    display: flex;
    overflow-x: auto;
    max-width: 100%;
  }
  
  .settings-menu .el-menu-item {
    flex-shrink: 0;
  }
  
  /* 模型对话框移动端优化 */
  .model-dialog {
    --el-dialog-width: 95vw;
    --el-dialog-margin-top: 5vh;
  }
  
  .model-dialog .dialog-content {
    max-height: 80vh;
    padding: 0 2px;
  }
  
  .model-dialog .form-section {
    margin-bottom: 20px;
    padding: 16px;
  }
  
  .model-dialog .section-header {
    margin-bottom: 16px;
    padding-bottom: 8px;
  }
  
  .model-dialog .section-title {
    font-size: 14px;
  }
  
  .model-dialog .el-form-item {
    margin-bottom: 16px;
  }
  
  .model-dialog .el-form-item__label {
    font-size: 14px;
    line-height: 1.4;
  }
  
  .model-dialog .form-tip {
    padding: 6px 10px;
    font-size: 11px;
  }
  
  /* 表单控件移动端优化 */
  .parameter-controls {
    flex-direction: column;
    gap: 8px;
  }
  
  .parameter-controls .el-col {
    width: 100% !important;
  }
  
  .number-input-controls {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .number-input-controls .el-input-number {
    width: 100%;
  }
  
  .input-unit {
    font-size: 12px;
  }
  
  /* 滑块控件优化 */
  .slider-controls {
    flex-direction: column;
    gap: 8px;
  }
  
  .slider-controls .el-slider {
    margin: 8px 0;
  }
  
  /* 优先级标签优化 */
  .priority-labels {
    flex-wrap: wrap;
    gap: 4px;
  }
  
  .priority-labels .priority-label {
    font-size: 11px;
    padding: 2px 6px;
  }
  
  /* 复选框组优化 */
  .checkbox-group {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  
  .checkbox-item {
    width: 100%;
  }
  
  .checkbox-item .el-checkbox__label {
    font-size: 14px;
  }
  
  /* 对话框底部按钮优化 */
  .dialog-footer {
    padding: 16px 20px;
    flex-direction: column;
    gap: 12px;
  }
  
  .dialog-footer .el-button {
    width: 100%;
    height: 44px;
    font-size: 16px;
  }
  
  /* 连接测试区域优化 */
  .connection-test {
    text-align: center;
  }
  
  .connection-test .el-button {
    width: 100%;
    height: 44px;
  }
  
  /* 模型列表移动端优化 */
  .model-list .el-table {
    font-size: 12px;
  }
  
  .model-list .el-table th,
  .model-list .el-table td {
    padding: 8px 4px;
  }
  
  .action-buttons {
    flex-direction: column;
    gap: 4px;
  }
  
  .action-buttons .el-button {
    width: 100%;
    font-size: 12px;
    padding: 4px 8px;
  }
}

/* 超小屏幕优化 (手机竖屏) */
@media (max-width: 480px) {
  .settings {
    padding: 8px;
  }
  
  .model-dialog {
    --el-dialog-width: 98vw;
    --el-dialog-margin-top: 2vh;
  }
  
  .model-dialog .dialog-content {
    max-height: 85vh;
  }
  
  .model-dialog .form-section {
    padding: 12px;
    margin-bottom: 16px;
  }
  
  .model-dialog .section-title {
    font-size: 13px;
  }
  
  .model-dialog .el-form-item__label {
    font-size: 13px;
  }
  
  .dialog-footer .el-button {
    height: 48px;
    font-size: 15px;
  }
}
</style>