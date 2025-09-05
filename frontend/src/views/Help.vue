<template>
  <div class="help-container">
    <div class="help-header">
      <h1>帮助与支持</h1>
      <p>欢迎使用 Autograph.ai，这里为您提供详细的使用指南和技术支持</p>
    </div>

    <div class="help-content">
      <!-- 搜索框 -->
      <div class="search-section">
        <el-input
          v-model="searchQuery"
          placeholder="搜索帮助内容..."
          prefix-icon="Search"
          size="large"
          clearable
          @input="handleSearch"
        />
      </div>

      <el-row :gutter="20">
        <!-- 左侧导航 -->
        <el-col :span="6">
          <div class="help-nav">
            <h3>帮助分类</h3>
            <el-menu
              :default-active="activeCategory"
              @select="handleCategorySelect"
              class="help-menu"
            >
              <el-menu-item index="getting-started">
                <el-icon><Guide /></el-icon>
                <span>快速开始</span>
              </el-menu-item>
              <el-menu-item index="data-collection">
                <el-icon><DataAnalysis /></el-icon>
                <span>数据采集</span>
              </el-menu-item>
              <el-menu-item index="ai-generation">
                <el-icon><MagicStick /></el-icon>
                <span>AI生成</span>
              </el-menu-item>
              <el-menu-item index="publishing">
                <el-icon><Share /></el-icon>
                <span>内容发布</span>
              </el-menu-item>
              <el-menu-item index="settings">
                <el-icon><Setting /></el-icon>
                <span>系统设置</span>
              </el-menu-item>
              <el-menu-item index="troubleshooting">
                <el-icon><Warning /></el-icon>
                <span>故障排除</span>
              </el-menu-item>
              <el-menu-item index="api">
                <el-icon><Document /></el-icon>
                <span>API文档</span>
              </el-menu-item>
              <el-menu-item index="faq">
                <el-icon><QuestionFilled /></el-icon>
                <span>常见问题</span>
              </el-menu-item>
            </el-menu>
          </div>
        </el-col>

        <!-- 右侧内容 -->
        <el-col :span="18">
          <div class="help-main">
            <!-- 快速开始 -->
            <div v-if="activeCategory === 'getting-started'" class="help-section">
              <h2>快速开始</h2>
              <el-card class="guide-card">
                <h3>欢迎使用 Autograph.ai</h3>
                <p>Autograph.ai 是一个智能内容创作与发布平台，帮助您自动化内容生产流程。</p>
                
                <el-steps :active="0" direction="vertical" class="guide-steps">
                  <el-step title="配置系统" description="首先配置AI模型、数据库和平台连接">
                    <template #icon>
                      <el-icon><Setting /></el-icon>
                    </template>
                  </el-step>
                  <el-step title="数据采集" description="设置数据源，开始采集相关内容">
                    <template #icon>
                      <el-icon><DataAnalysis /></el-icon>
                    </template>
                  </el-step>
                  <el-step title="AI生成" description="使用AI模型生成高质量内容">
                    <template #icon>
                      <el-icon><MagicStick /></el-icon>
                    </template>
                  </el-step>
                  <el-step title="内容发布" description="将生成的内容发布到各个平台">
                    <template #icon>
                      <el-icon><Share /></el-icon>
                    </template>
                  </el-step>
                </el-steps>
              </el-card>
            </div>

            <!-- 数据采集 -->
            <div v-if="activeCategory === 'data-collection'" class="help-section">
              <h2>数据采集指南</h2>
              <el-collapse v-model="activeCollapse">
                <el-collapse-item title="如何配置数据源" name="1">
                  <p>数据采集支持多种数据源：</p>
                  <ul>
                    <li><strong>网页抓取：</strong>输入目标URL，系统自动抓取网页内容</li>
                    <li><strong>API接口：</strong>配置API密钥，获取平台数据</li>
                    <li><strong>RSS订阅：</strong>添加RSS源，定期获取更新</li>
                    <li><strong>文件上传：</strong>支持CSV、JSON等格式文件导入</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="采集参数设置" name="2">
                  <p>合理设置采集参数可以提高效率：</p>
                  <ul>
                    <li><strong>采集频率：</strong>根据数据更新频率设置合适的采集间隔</li>
                    <li><strong>数据过滤：</strong>设置关键词过滤，只采集相关内容</li>
                    <li><strong>去重设置：</strong>避免重复采集相同内容</li>
                    <li><strong>存储格式：</strong>选择合适的数据存储格式</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="常见问题" name="3">
                  <p>数据采集过程中可能遇到的问题：</p>
                  <ul>
                    <li><strong>采集失败：</strong>检查网络连接和目标网站可访问性</li>
                    <li><strong>数据质量差：</strong>调整过滤条件和采集参数</li>
                    <li><strong>速度慢：</strong>优化采集频率和并发设置</li>
                  </ul>
                </el-collapse-item>
              </el-collapse>
            </div>

            <!-- AI生成 -->
            <div v-if="activeCategory === 'ai-generation'" class="help-section">
              <h2>AI内容生成</h2>
              <el-collapse v-model="activeCollapse">
                <el-collapse-item title="模型配置" name="1">
                  <p>支持多种AI模型：</p>
                  <ul>
                    <li><strong>GPT系列：</strong>OpenAI GPT-3.5/GPT-4</li>
                    <li><strong>Claude：</strong>Anthropic Claude系列</li>
                    <li><strong>本地模型：</strong>支持本地部署的开源模型</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="内容类型" name="2">
                  <p>可生成多种类型的内容：</p>
                  <ul>
                    <li><strong>文章：</strong>新闻、博客、技术文档等</li>
                    <li><strong>社交媒体：</strong>微博、朋友圈、推文等</li>
                    <li><strong>营销文案：</strong>广告文案、产品描述等</li>
                    <li><strong>创意内容：</strong>故事、诗歌、剧本等</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="优化技巧" name="3">
                  <p>提高生成质量的技巧：</p>
                  <ul>
                    <li><strong>明确提示词：</strong>提供清晰、具体的生成要求</li>
                    <li><strong>设置风格：</strong>选择合适的写作风格和语调</li>
                    <li><strong>多次生成：</strong>生成多个版本，选择最佳结果</li>
                    <li><strong>人工润色：</strong>对生成内容进行适当修改</li>
                  </ul>
                </el-collapse-item>
              </el-collapse>
            </div>

            <!-- 内容发布 -->
            <div v-if="activeCategory === 'publishing'" class="help-section">
              <h2>内容发布指南</h2>
              <el-collapse v-model="activeCollapse">
                <el-collapse-item title="平台配置" name="1">
                  <p>支持的发布平台：</p>
                  <ul>
                    <li><strong>微信公众号：</strong>配置AppID和AppSecret</li>
                    <li><strong>微博：</strong>配置API密钥和访问令牌</li>
                    <li><strong>知乎：</strong>配置账号信息</li>
                    <li><strong>今日头条：</strong>配置开放平台密钥</li>
                    <li><strong>WordPress：</strong>配置站点URL和认证信息</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="发布策略" name="2">
                  <p>制定有效的发布策略：</p>
                  <ul>
                    <li><strong>定时发布：</strong>设置最佳发布时间</li>
                    <li><strong>多平台同步：</strong>一键发布到多个平台</li>
                    <li><strong>内容适配：</strong>根据平台特点调整内容格式</li>
                    <li><strong>标签优化：</strong>添加合适的标签和话题</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="发布监控" name="3">
                  <p>监控发布效果：</p>
                  <ul>
                    <li><strong>发布状态：</strong>实时查看发布成功/失败状态</li>
                    <li><strong>数据统计：</strong>查看阅读量、点赞数等数据</li>
                    <li><strong>错误处理：</strong>自动重试失败的发布任务</li>
                  </ul>
                </el-collapse-item>
              </el-collapse>
            </div>

            <!-- 系统设置 -->
            <div v-if="activeCategory === 'settings'" class="help-section">
              <h2>系统设置</h2>
              <el-collapse v-model="activeCollapse">
                <el-collapse-item title="基础配置" name="1">
                  <p>系统基础设置：</p>
                  <ul>
                    <li><strong>数据库配置：</strong>设置数据库连接信息</li>
                    <li><strong>缓存配置：</strong>配置Redis等缓存服务</li>
                    <li><strong>日志配置：</strong>设置日志级别和存储位置</li>
                    <li><strong>安全配置：</strong>设置访问控制和加密选项</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="用户管理" name="2">
                  <p>用户和权限管理：</p>
                  <ul>
                    <li><strong>用户注册：</strong>管理用户注册和激活</li>
                    <li><strong>角色权限：</strong>设置不同角色的权限</li>
                    <li><strong>访问控制：</strong>配置IP白名单等安全策略</li>
                  </ul>
                </el-collapse-item>
                <el-collapse-item title="备份恢复" name="3">
                  <p>数据备份和恢复：</p>
                  <ul>
                    <li><strong>自动备份：</strong>设置定期备份策略</li>
                    <li><strong>手动备份：</strong>随时创建数据备份</li>
                    <li><strong>数据恢复：</strong>从备份文件恢复数据</li>
                  </ul>
                </el-collapse-item>
              </el-collapse>
            </div>

            <!-- 故障排除 -->
            <div v-if="activeCategory === 'troubleshooting'" class="help-section">
              <h2>故障排除</h2>
              <el-alert
                title="遇到问题？"
                type="info"
                description="以下是常见问题的解决方案，如果问题仍未解决，请联系技术支持。"
                show-icon
                :closable="false"
                class="trouble-alert"
              />
              
              <el-collapse v-model="activeCollapse">
                <el-collapse-item title="系统无法启动" name="1">
                  <p><strong>可能原因：</strong></p>
                  <ul>
                    <li>数据库连接失败</li>
                    <li>配置文件错误</li>
                    <li>端口被占用</li>
                  </ul>
                  <p><strong>解决方案：</strong></p>
                  <ol>
                    <li>检查数据库服务是否正常运行</li>
                    <li>验证配置文件格式和内容</li>
                    <li>检查端口占用情况</li>
                    <li>查看系统日志获取详细错误信息</li>
                  </ol>
                </el-collapse-item>
                
                <el-collapse-item title="数据采集失败" name="2">
                  <p><strong>可能原因：</strong></p>
                  <ul>
                    <li>网络连接问题</li>
                    <li>目标网站反爬虫机制</li>
                    <li>API密钥过期或无效</li>
                  </ul>
                  <p><strong>解决方案：</strong></p>
                  <ol>
                    <li>检查网络连接状态</li>
                    <li>调整采集频率和请求头</li>
                    <li>更新API密钥</li>
                    <li>使用代理服务器</li>
                  </ol>
                </el-collapse-item>
                
                <el-collapse-item title="AI生成质量差" name="3">
                  <p><strong>可能原因：</strong></p>
                  <ul>
                    <li>提示词不够明确</li>
                    <li>模型参数设置不当</li>
                    <li>训练数据质量问题</li>
                  </ul>
                  <p><strong>解决方案：</strong></p>
                  <ol>
                    <li>优化提示词，提供更多上下文</li>
                    <li>调整温度、top-p等参数</li>
                    <li>尝试不同的模型</li>
                    <li>增加示例和约束条件</li>
                  </ol>
                </el-collapse-item>
                
                <el-collapse-item title="发布失败" name="4">
                  <p><strong>可能原因：</strong></p>
                  <ul>
                    <li>平台API限制</li>
                    <li>内容违规</li>
                    <li>认证信息过期</li>
                  </ul>
                  <p><strong>解决方案：</strong></p>
                  <ol>
                    <li>检查API调用频率限制</li>
                    <li>审查内容是否符合平台规范</li>
                    <li>更新认证信息</li>
                    <li>联系平台技术支持</li>
                  </ol>
                </el-collapse-item>
              </el-collapse>
            </div>

            <!-- API文档 -->
            <div v-if="activeCategory === 'api'" class="help-section">
              <h2>API文档</h2>
              <el-card class="api-card">
                <h3>RESTful API</h3>
                <p>Autograph.ai 提供完整的RESTful API，支持所有核心功能。</p>
                
                <h4>基础信息</h4>
                <ul>
                  <li><strong>Base URL:</strong> <code>http://localhost:8000/api</code></li>
                  <li><strong>认证方式:</strong> Bearer Token</li>
                  <li><strong>数据格式:</strong> JSON</li>
                </ul>
                
                <h4>主要端点</h4>
                <el-table :data="apiEndpoints" style="width: 100%">
                  <el-table-column prop="method" label="方法" width="80">
                    <template #default="scope">
                      <el-tag :type="getMethodType(scope.row.method)">{{ scope.row.method }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="endpoint" label="端点" />
                  <el-table-column prop="description" label="描述" />
                </el-table>
                
                <h4>示例请求</h4>
                <pre><code>curl -X POST http://localhost:8000/api/data-collection/start \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "web",
    "url": "https://example.com",
    "keywords": ["AI", "技术"]
  }'</code></pre>
              </el-card>
            </div>

            <!-- 常见问题 -->
            <div v-if="activeCategory === 'faq'" class="help-section">
              <h2>常见问题</h2>
              <el-collapse v-model="activeCollapse">
                <el-collapse-item title="如何获取API密钥？" name="1">
                  <p>API密钥可以在系统设置 → 安全配置中生成和管理。每个用户可以创建多个API密钥，建议为不同的应用场景创建不同的密钥。</p>
                </el-collapse-item>
                
                <el-collapse-item title="支持哪些AI模型？" name="2">
                  <p>目前支持：</p>
                  <ul>
                    <li>OpenAI GPT-3.5-turbo</li>
                    <li>OpenAI GPT-4</li>
                    <li>Anthropic Claude</li>
                    <li>本地部署的开源模型（如LLaMA、ChatGLM等）</li>
                  </ul>
                </el-collapse-item>
                
                <el-collapse-item title="数据安全如何保障？" name="3">
                  <p>我们采用多重安全措施：</p>
                  <ul>
                    <li>数据传输采用HTTPS加密</li>
                    <li>敏感信息使用AES-256加密存储</li>
                    <li>支持本地部署，数据不出本地</li>
                    <li>定期安全审计和漏洞扫描</li>
                  </ul>
                </el-collapse-item>
                
                <el-collapse-item title="如何提高生成内容的质量？" name="4">
                  <p>建议：</p>
                  <ul>
                    <li>提供详细、具体的提示词</li>
                    <li>设置合适的内容长度和风格</li>
                    <li>使用高质量的训练数据</li>
                    <li>进行人工审核和编辑</li>
                  </ul>
                </el-collapse-item>
                
                <el-collapse-item title="系统支持多少并发用户？" name="5">
                  <p>系统性能取决于硬件配置：</p>
                  <ul>
                    <li>单机部署：建议不超过100并发用户</li>
                    <li>集群部署：可支持1000+并发用户</li>
                    <li>云端部署：可根据需求弹性扩容</li>
                  </ul>
                </el-collapse-item>
              </el-collapse>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- 联系支持 -->
    <div class="support-section">
      <el-card>
        <h3>需要更多帮助？</h3>
        <p>如果您在使用过程中遇到问题，可以通过以下方式联系我们：</p>
        <div class="support-options">
          <el-button type="primary" @click="openTicket">
            <el-icon><Tickets /></el-icon>
            提交工单
          </el-button>
          <el-button @click="joinCommunity">
            <el-icon><ChatDotRound /></el-icon>
            加入社区
          </el-button>
          <el-button @click="contactEmail">
            <el-icon><Message /></el-icon>
            邮件支持
          </el-button>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Guide, DataAnalysis, MagicStick, Share, Setting, Warning,
  Document, QuestionFilled, Tickets, ChatDotRound, Message
} from '@element-plus/icons-vue'

// 响应式数据
const searchQuery = ref('')
const activeCategory = ref('getting-started')
const activeCollapse = ref(['1'])

// API端点数据
const apiEndpoints = [
  { method: 'GET', endpoint: '/data-collection/tasks', description: '获取采集任务列表' },
  { method: 'POST', endpoint: '/data-collection/start', description: '开始数据采集' },
  { method: 'GET', endpoint: '/ai-generation/models', description: '获取可用AI模型' },
  { method: 'POST', endpoint: '/ai-generation/generate', description: '生成内容' },
  { method: 'GET', endpoint: '/publishing/platforms', description: '获取发布平台列表' },
  { method: 'POST', endpoint: '/publishing/publish', description: '发布内容' },
  { method: 'GET', endpoint: '/config/settings', description: '获取系统配置' },
  { method: 'PUT', endpoint: '/config/settings', description: '更新系统配置' }
]

// 方法
const handleSearch = (query) => {
  // 实现搜索功能
  console.log('搜索:', query)
}

const handleCategorySelect = (category) => {
  activeCategory.value = category
  activeCollapse.value = ['1'] // 重置折叠面板
}

const getMethodType = (method) => {
  const types = {
    'GET': 'success',
    'POST': 'primary',
    'PUT': 'warning',
    'DELETE': 'danger'
  }
  return types[method] || 'info'
}

const openTicket = () => {
  ElMessage.info('工单系统开发中...')
}

const joinCommunity = () => {
  ElMessage.info('社区功能开发中...')
}

const contactEmail = () => {
  window.open('mailto:support@autograph.ai')
}
</script>

<style scoped>
.help-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.help-header {
  text-align: center;
  margin-bottom: 30px;
}

.help-header h1 {
  font-size: 32px;
  color: #303133;
  margin: 0 0 10px 0;
}

.help-header p {
  font-size: 16px;
  color: #606266;
  margin: 0;
}

.search-section {
  margin-bottom: 30px;
}

.help-nav {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 20px;
}

.help-nav h3 {
  margin: 0 0 20px 0;
  color: #303133;
  font-size: 18px;
}

.help-menu {
  border: none;
  background: transparent;
}

.help-main {
  background: white;
  border-radius: 8px;
  padding: 30px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.help-section h2 {
  color: #303133;
  margin: 0 0 20px 0;
  font-size: 24px;
  border-bottom: 2px solid #409eff;
  padding-bottom: 10px;
}

.guide-card {
  margin-bottom: 20px;
}

.guide-steps {
  margin-top: 20px;
}

.trouble-alert {
  margin-bottom: 20px;
}

.api-card h3 {
  color: #303133;
  margin: 0 0 15px 0;
}

.api-card h4 {
  color: #606266;
  margin: 20px 0 10px 0;
  font-size: 16px;
}

.api-card code {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
}

.api-card pre {
  background: #f5f7fa;
  padding: 15px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 15px 0;
}

.api-card pre code {
  background: none;
  padding: 0;
}

.support-section {
  margin-top: 40px;
}

.support-section h3 {
  color: #303133;
  margin: 0 0 15px 0;
}

.support-section p {
  color: #606266;
  margin: 0 0 20px 0;
}

.support-options {
  display: flex;
  gap: 15px;
  flex-wrap: wrap;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .help-container {
    padding: 10px;
  }
  
  .help-header h1 {
    font-size: 24px;
  }
  
  .help-main {
    padding: 20px;
  }
  
  .support-options {
    flex-direction: column;
  }
  
  .support-options .el-button {
    width: 100%;
  }
}

/* 动画效果 */
.help-section {
  animation: fadeIn 0.3s ease-in-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.el-collapse-item {
  margin-bottom: 10px;
}

.el-table {
  margin: 15px 0;
}

.guide-steps .el-step {
  margin-bottom: 20px;
}
</style>