<template>
  <div class="settings">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1>系统设置</h1>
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
            <el-menu-item index="database">
              <el-icon><Coin /></el-icon>
              <span>数据库配置</span>
            </el-menu-item>
            <el-menu-item index="system">
              <el-icon><Setting /></el-icon>
              <span>系统配置</span>
            </el-menu-item>
            <el-menu-item index="security">
              <el-icon><Lock /></el-icon>
              <span>安全配置</span>
            </el-menu-item>
            <el-menu-item index="backup">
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
              <el-button type="primary" @click="saveAIConfig" :loading="saving">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
            </div>
          </template>

          <el-form :model="aiConfig" :rules="aiRules" ref="aiFormRef" label-width="120px">
            <el-form-item label="AI服务商" prop="provider">
              <el-select v-model="aiConfig.provider" placeholder="请选择AI服务商" style="width: 100%">
                <el-option label="OpenAI" value="openai" />
                <el-option label="Azure OpenAI" value="azure" />
                <el-option label="百度文心" value="baidu" />
                <el-option label="阿里通义" value="alibaba" />
                <el-option label="腾讯混元" value="tencent" />
              </el-select>
            </el-form-item>

            <el-form-item label="API密钥" prop="apiKey">
              <el-input
                v-model="aiConfig.apiKey"
                type="password"
                placeholder="请输入API密钥"
                show-password
              />
            </el-form-item>

            <el-form-item label="API端点" prop="apiEndpoint">
              <el-input
                v-model="aiConfig.apiEndpoint"
                placeholder="请输入API端点URL（可选）"
              />
            </el-form-item>

            <el-form-item label="默认模型" prop="defaultModel">
              <el-select v-model="aiConfig.defaultModel" placeholder="请选择默认模型" style="width: 100%">
                <el-option
                  v-for="model in availableModels"
                  :key="model.value"
                  :label="model.label"
                  :value="model.value"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="最大Token数" prop="maxTokens">
              <el-input-number
                v-model="aiConfig.maxTokens"
                :min="100"
                :max="32000"
                :step="100"
                style="width: 100%"
              />
            </el-form-item>

            <el-form-item label="温度参数" prop="temperature">
              <el-slider
                v-model="aiConfig.temperature"
                :min="0"
                :max="2"
                :step="0.1"
                show-input
                :input-size="'small'"
              />
            </el-form-item>

            <el-form-item label="请求超时" prop="timeout">
              <el-input-number
                v-model="aiConfig.timeout"
                :min="5"
                :max="300"
                :step="5"
                style="width: 100%"
              />
              <span class="form-tip">秒</span>
            </el-form-item>

            <el-form-item label="高级选项">
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-checkbox v-model="aiConfig.enableCache">启用缓存</el-checkbox>
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="aiConfig.enableRetry">自动重试</el-checkbox>
                </el-col>
                <el-col :span="8">
                  <el-checkbox v-model="aiConfig.enableLogging">记录日志</el-checkbox>
                </el-col>
              </el-row>
            </el-form-item>

            <el-form-item>
              <el-button @click="testAIConnection" :loading="testing">
                <el-icon><Connection /></el-icon>
                测试连接
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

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
                    <el-input v-model="platformConfigs.wechat.appId" placeholder="请输入微信公众号AppID" />
                  </el-form-item>
                  <el-form-item label="AppSecret">
                    <el-input
                      v-model="platformConfigs.wechat.appSecret"
                      type="password"
                      placeholder="请输入微信公众号AppSecret"
                      show-password
                    />
                  </el-form-item>
                </template>

                <template v-if="platform.key === 'weibo'">
                  <el-form-item label="App Key">
                    <el-input v-model="platformConfigs.weibo.appKey" placeholder="请输入微博App Key" />
                  </el-form-item>
                  <el-form-item label="App Secret">
                    <el-input
                      v-model="platformConfigs.weibo.appSecret"
                      type="password"
                      placeholder="请输入微博App Secret"
                      show-password
                    />
                  </el-form-item>
                  <el-form-item label="Access Token">
                    <el-input
                      v-model="platformConfigs.weibo.accessToken"
                      type="password"
                      placeholder="请输入微博Access Token"
                      show-password
                    />
                  </el-form-item>
                </template>

                <template v-if="platform.key === 'zhihu'">
                  <el-form-item label="用户名">
                    <el-input v-model="platformConfigs.zhihu.username" placeholder="请输入知乎用户名" />
                  </el-form-item>
                  <el-form-item label="密码">
                    <el-input
                      v-model="platformConfigs.zhihu.password"
                      type="password"
                      placeholder="请输入知乎密码"
                      show-password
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

        <!-- 数据库配置 -->
        <el-card v-show="activeMenu === 'database'" class="config-card" shadow="hover">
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
        </el-card>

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
              <el-input-number v-model="systemConfig.maxLogFiles" :min="1" :max="100" style="width: 100%" />
              <span class="form-tip">个</span>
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
              <el-input-number v-model="systemConfig.dataRetentionDays" :min="1" :max="3650" style="width: 100%" />
              <span class="form-tip">天</span>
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
              <el-input-number v-model="securityConfig.sessionTimeout" :min="5" :max="1440" style="width: 100%" />
              <span class="form-tip">分钟</span>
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
                  <el-input-number v-model="securityConfig.minPasswordLength" :min="6" :max="32" style="width: 100%" />
                  <span class="form-tip">最小长度</span>
                </el-col>
              </el-row>
            </el-form-item>

            <el-form-item label="登录限制">
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-input-number v-model="securityConfig.maxLoginAttempts" :min="3" :max="10" style="width: 100%" />
                  <span class="form-tip">最大尝试次数</span>
                </el-col>
                <el-col :span="12">
                  <el-input-number v-model="securityConfig.lockoutDuration" :min="5" :max="60" style="width: 100%" />
                  <span class="form-tip">锁定时长（分钟）</span>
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

        <!-- 备份恢复 -->
        <el-card v-show="activeMenu === 'backup'" class="config-card" shadow="hover">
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
            <el-table :data="backupList" stripe>
              <el-table-column prop="name" label="备份名称" min-width="200" />
              <el-table-column prop="type" label="类型" width="100">
                <template #default="{ row }">
                  <el-tag size="small">{{ getBackupTypeLabel(row.type) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="size" label="大小" width="100" />
              <el-table-column prop="createdAt" label="创建时间" width="180">
                <template #default="{ row }">
                  {{ formatDate(row.createdAt) }}
                </template>
              </el-table-column>
              <el-table-column prop="description" label="描述" show-overflow-tooltip />
              <el-table-column label="操作" width="200" fixed="right">
                <template #default="{ row }">
                  <el-button size="small" @click="downloadBackup(row)">下载</el-button>
                  <el-button size="small" type="warning" @click="restoreBackup(row)">恢复</el-button>
                  <el-button size="small" type="danger" @click="deleteBackup(row)">删除</el-button>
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
import api from '@/api'

// 响应式数据
const activeMenu = ref('ai')
const activePlatform = ref('wechat')
const saving = ref(false)
const testing = ref(false)
const optimizing = ref(false)
const backing = ref(false)

// AI配置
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

// 可用模型
const availableModels = computed(() => {
  const modelMap = {
    openai: [
      { label: 'GPT-3.5 Turbo', value: 'gpt-3.5-turbo' },
      { label: 'GPT-4', value: 'gpt-4' },
      { label: 'GPT-4 Turbo', value: 'gpt-4-turbo' }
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
    ]
  }
  return modelMap[aiConfig.provider] || []
})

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
const handleMenuSelect = (key) => {
  activeMenu.value = key
}

const saveAIConfig = async () => {
  try {
    await aiFormRef.value.validate()
    saving.value = true
    
    // 模拟保存
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    ElMessage.success('AI配置保存成功')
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
    await new Promise(resolve => setTimeout(resolve, 2000))
    ElMessage.success('AI连接测试成功')
  } catch (error) {
    ElMessage.error('AI连接测试失败')
  } finally {
    testing.value = false
  }
}

const savePlatformConfig = async () => {
  saving.value = true
  try {
    await new Promise(resolve => setTimeout(resolve, 1000))
    ElMessage.success('平台配置保存成功')
  } catch (error) {
    ElMessage.error('保存失败，请重试')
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
    await new Promise(resolve => setTimeout(resolve, 2000))
    ElMessage.success(`${platforms.find(p => p.key === platform)?.name}连接测试成功`)
  } catch (error) {
    ElMessage.error('平台连接测试失败')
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
    ElMessage.error('保存失败，请检查配置')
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
    ElMessage.error('数据库连接测试失败')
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
    await new Promise(resolve => setTimeout(resolve, 1000))
    ElMessage.success('系统配置保存成功')
  } catch (error) {
    ElMessage.error('保存失败，请重试')
  } finally {
    saving.value = false
  }
}

const saveSecurityConfig = async () => {
  saving.value = true
  try {
    await new Promise(resolve => setTimeout(resolve, 1000))
    ElMessage.success('安全配置保存成功')
  } catch (error) {
    ElMessage.error('保存失败，请重试')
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

// 生命周期
onMounted(() => {
  // 加载配置数据
})
</script>

<style scoped>
.settings {
  padding: 20px;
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
  }
  
  .settings-menu .el-menu-item {
    flex-shrink: 0;
  }
}
</style>