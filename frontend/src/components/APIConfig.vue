<template>
  <div class="api-config-container">
    <!-- 页面头部 -->
    <div class="enhanced-header">
      <div class="header-left">
        <div class="ai-header-icon">🔌</div>
        <div class="header-info">
          <h3 class="header-title">数据采集API配置</h3>
          <p class="header-subtitle">
            配置聚合数据、Jina Reader和Dify智能体的API密钥
          </p>
        </div>
      </div>
    </div>

    <!-- 标签页导航 -->
    <el-tabs v-model="activeTab" type="card" class="config-tabs">
      <!-- API服务标签页 -->
      <el-tab-pane name="services">
        <template #label>
          <div class="tab-label">
            <span class="tab-icon">📊</span>
            <span class="tab-text">API服务</span>
            <el-badge
              :value="`${configuredServicesCount}/${services.length}`"
              class="tab-badge"
              :type="
                configuredServicesCount === services.length ? 'success' : 'info'
              "
            />
          </div>
        </template>

        <!-- API服务列表 -->
        <div ref="gridContainer" class="api-services-grid">
          <div
            v-for="(service, index) in services"
            :key="service.id"
            class="api-service-card"
            :class="{
              configured: service.configured,
              expanded: expandedServices[service.id],
            }"
          >
            <!-- 服务卡片头部 - 紧凑模式 -->
            <div
              class="service-header"
              @click="toggleServiceExpand(service.id)"
            >
              <div class="service-info">
                <div
                  class="service-icon"
                  :style="{ backgroundColor: service.color }"
                >
                  {{ service.icon }}
                </div>
                <div class="service-details">
                  <h4 class="service-title">{{ service.name }}</h4>
                  <p class="service-description">{{ service.description }}</p>
                </div>
              </div>
              <div class="service-header-right">
                <div class="service-status">
                  <el-tag
                    :type="service.configured ? 'success' : 'info'"
                    size="small"
                  >
                    {{ service.configured ? "已配置" : "未配置" }}
                  </el-tag>
                </div>
                <el-icon
                  class="expand-icon"
                  :class="{ expanded: expandedServices[service.id] }"
                >
                  <ArrowDown />
                </el-icon>
              </div>
            </div>

            <!-- 快速操作按钮 - 折叠状态下显示 -->
            <div v-show="!expandedServices[service.id]" class="quick-actions">
              <el-button
                type="primary"
                size="small"
                :loading="testing[service.id]"
                :disabled="!service.configured"
                @click.stop="handleQuickTest(service.id)"
              >
                <el-icon v-if="!testing[service.id]"><Connection /></el-icon>
                测试
              </el-button>
              <el-button
                type="default"
                size="small"
                @click.stop="handleQuickEdit(service.id)"
              >
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
            </div>

            <!-- 服务配置表单 - 展开状态下显示 -->
            <transition name="expand">
              <div v-show="expandedServices[service.id]" class="service-config">
                <el-form label-position="top" size="default" @submit.prevent>
                  <!-- 假的输入框用于欺骗密码管理器 -->
                  <input
                    type="password"
                    style="display: none"
                    autocomplete="new-password"
                  />
                  <input type="text" style="display: none" autocomplete="off" />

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
                      <div
                        v-if="
                          field === 'api_key' &&
                          service.configured &&
                          !configs[service.id][field]
                        "
                        class="field-hint"
                        style="color: #67c23a"
                      >
                        ✓ API密钥已安全保存，留空表示保持原密钥不变
                      </div>
                      <div
                        v-else-if="
                          service.field_hints && service.field_hints[field]
                        "
                        class="field-hint"
                      >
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
                      <div
                        v-if="service.field_hints && service.field_hints[field]"
                        class="field-hint"
                      >
                        {{ service.field_hints[field] }}
                      </div>
                    </el-form-item>
                  </div>

                  <!-- 操作按钮 -->
                  <div class="service-actions">
                    <el-button
                      type="primary"
                      :loading="testing[service.id]"
                      :disabled="
                        !service.configured && !isServiceConfigured(service.id)
                      "
                      @click="testConnection(service.id)"
                    >
                      <el-icon v-if="!testing[service.id]"
                        ><Connection
                      /></el-icon>
                      测试连接
                    </el-button>
                    <el-button
                      type="success"
                      :loading="saving"
                      :disabled="
                        !service.configured && !isServiceConfigured(service.id)
                      "
                      @click="saveConfig(service.id)"
                    >
                      <el-icon v-if="!saving"><Check /></el-icon>
                      保存配置
                    </el-button>
                  </div>
                </el-form>
              </div>
            </transition>
          </div>
        </div>
      </el-tab-pane>

      <!-- 免费爬虫标签页 -->
      <el-tab-pane name="crawlers">
        <template #label>
          <div class="tab-label">
            <span class="tab-icon">🕷️</span>
            <span class="tab-text">免费爬虫</span>
            <el-badge
              :value="`${enabledCrawlersCount}/${crawlerPlatforms.length}`"
              class="tab-badge"
              :type="
                enabledCrawlersCount === crawlerPlatforms.length
                  ? 'success'
                  : 'info'
              "
            />
          </div>
        </template>

        <!-- 免费爬虫配置区域 -->
        <div class="crawler-section">
          <div class="section-header">
            <div class="header-left">
              <div class="section-icon">🕷️</div>
              <div class="header-info">
                <h3 class="section-title">免费爬虫</h3>
                <p class="section-subtitle">
                  无需API密钥，免费采集多平台热搜数据
                </p>
              </div>
            </div>
            <div class="header-actions">
              <el-button
                type="primary"
                size="small"
                :loading="testingAllCrawlers"
                @click="testAllCrawlers"
              >
                <el-icon v-if="!testingAllCrawlers"><Connection /></el-icon>
                测试所有爬虫
              </el-button>
            </div>
          </div>

          <!-- 爬虫表格 -->
          <CrawlerTable
            :crawlers="crawlerPlatforms"
            :show-batch-actions="true"
            @toggle="toggleCrawler"
            @test="testCrawler"
            @config="showCrawlerConfig"
            @batch-enable="handleBatchEnable"
            @batch-disable="handleBatchDisable"
            @batch-test="handleBatchTest"
          />
        </div>
      </el-tab-pane>

      <!-- 使用说明标签页 -->
      <el-tab-pane name="guide">
        <template #label>
          <div class="tab-label">
            <span class="tab-icon">📖</span>
            <span class="tab-text">使用说明</span>
          </div>
        </template>

        <!-- 使用说明内容 -->
        <div class="guide-container">
          <div class="guide-intro">
            <el-icon class="intro-icon"><InfoFilled /></el-icon>
            <div class="intro-content">
              <h3 class="intro-title">数据采集服务配置指南</h3>
              <p class="intro-description">
                本系统支持多种数据采集方式，包括付费API服务和免费爬虫。请根据您的需求选择合适的服务进行配置。
              </p>
            </div>
          </div>

          <!-- 可折叠的服务说明 -->
          <el-collapse v-model="activeGuides" class="guide-collapse">
            <!-- 聚合数据说明 -->
            <el-collapse-item name="juhe">
              <template #title>
                <div class="collapse-title">
                  <div class="service-icon" style="background-color: #409eff">
                    📊
                  </div>
                  <div class="title-content">
                    <span class="title-text">聚合数据 (JuheAPI)</span>
                    <span class="title-badge">付费API</span>
                  </div>
                </div>
              </template>
              <div class="collapse-content">
                <div class="service-description">
                  <p class="description-text">
                    聚合数据是国内领先的基础数据服务商，提供微博、知乎、百度等多个平台的热搜数据API接口。
                    数据更新及时，接口稳定可靠，适合对数据质量要求较高的场景。
                  </p>
                </div>

                <div class="guide-steps">
                  <h4 class="steps-title">配置步骤</h4>
                  <ol class="steps-list">
                    <li>
                      访问
                      <a
                        href="https://www.juhe.cn/"
                        target="_blank"
                        class="external-link"
                        >聚合数据官网 ↗</a
                      >
                      注册账号
                    </li>
                    <li>
                      在控制台申请相应的数据接口（如微博热搜、知乎热榜等）
                    </li>
                    <li>获取API Key并复制</li>
                    <li>在"API服务"标签页中找到聚合数据卡片，填入API Key</li>
                    <li>点击"测试连接"验证配置是否正确</li>
                    <li>测试成功后点击"保存配置"</li>
                  </ol>
                </div>

                <div class="guide-tips">
                  <h4 class="tips-title">💡 使用提示</h4>
                  <ul class="tips-list">
                    <li>新注册用户通常有免费试用额度</li>
                    <li>注意查看API调用次数限制，避免超额</li>
                    <li>建议定期检查账户余额，确保服务正常</li>
                  </ul>
                </div>
              </div>
            </el-collapse-item>

            <!-- Jina Reader说明 -->
            <el-collapse-item name="jina">
              <template #title>
                <div class="collapse-title">
                  <div class="service-icon" style="background-color: #67c23a">
                    🤖
                  </div>
                  <div class="title-content">
                    <span class="title-text">Jina Reader</span>
                    <span class="title-badge free">免费可用</span>
                  </div>
                </div>
              </template>
              <div class="collapse-content">
                <div class="service-description">
                  <p class="description-text">
                    Jina
                    Reader是一款AI驱动的网页内容提取服务，能够智能解析任意URL的网页内容，
                    提取正文、标题、图片等关键信息。支持免费版和付费版两种模式。
                  </p>
                </div>

                <div class="guide-steps">
                  <h4 class="steps-title">免费版配置（推荐）</h4>
                  <ol class="steps-list">
                    <li>在"API服务"标签页中找到Jina Reader卡片</li>
                    <li>API密钥字段留空（不填写）</li>
                    <li>点击"保存配置"即可使用免费版</li>
                    <li>免费版每天可使用20次，适合个人用户</li>
                  </ol>
                </div>

                <div class="guide-steps">
                  <h4 class="steps-title">付费版配置</h4>
                  <ol class="steps-list">
                    <li>
                      访问
                      <a
                        href="https://jina.ai/"
                        target="_blank"
                        class="external-link"
                        >Jina AI官网 ↗</a
                      >
                      注册账号
                    </li>
                    <li>在控制台充值并获取API Key</li>
                    <li>在"API服务"标签页中填入API Key</li>
                    <li>点击"测试连接"验证配置</li>
                    <li>测试成功后保存配置</li>
                  </ol>
                </div>

                <div class="guide-tips">
                  <h4 class="tips-title">💡 使用提示</h4>
                  <ul class="tips-list">
                    <li>免费版适合测试和小规模使用</li>
                    <li>付费版提供更高的配额和更快的响应速度</li>
                    <li>支持解析各种复杂网页结构</li>
                    <li>可用于采集新闻、博客、论坛等各类内容</li>
                  </ul>
                </div>
              </div>
            </el-collapse-item>

            <!-- Dify智能体说明 -->
            <el-collapse-item name="dify">
              <template #title>
                <div class="collapse-title">
                  <div class="service-icon" style="background-color: #e6a23c">
                    ✨
                  </div>
                  <div class="title-content">
                    <span class="title-text">Dify智能体</span>
                    <span class="title-badge">AI增强</span>
                  </div>
                </div>
              </template>
              <div class="collapse-content">
                <div class="service-description">
                  <p class="description-text">
                    Dify是一个开源的LLM应用开发平台，支持创建各种AI智能体。
                    在本系统中，可用于内容优化、关键词提取、摘要生成等AI增强功能。
                  </p>
                </div>

                <div class="guide-steps">
                  <h4 class="steps-title">配置步骤</h4>
                  <ol class="steps-list">
                    <li>
                      访问
                      <a
                        href="https://dify.ai/"
                        target="_blank"
                        class="external-link"
                        >Dify官网 ↗</a
                      >
                      注册账号
                    </li>
                    <li>创建一个新的智能体应用</li>
                    <li>在应用设置中获取API Key</li>
                    <li>（可选）复制智能体ID，用于指定特定智能体</li>
                    <li>在"API服务"标签页中填入API Key和智能体ID</li>
                    <li>点击"测试连接"验证配置</li>
                    <li>测试成功后保存配置</li>
                  </ol>
                </div>

                <div class="guide-tips">
                  <h4 class="tips-title">💡 使用提示</h4>
                  <ul class="tips-list">
                    <li>智能体ID为可选项，不填写则使用默认智能体</li>
                    <li>可以创建多个智能体用于不同的内容处理场景</li>
                    <li>建议先在Dify平台测试智能体效果</li>
                    <li>注意查看API调用费用，合理控制使用量</li>
                  </ul>
                </div>
              </div>
            </el-collapse-item>

            <!-- 免费爬虫说明 -->
            <el-collapse-item name="crawlers">
              <template #title>
                <div class="collapse-title">
                  <div
                    class="service-icon"
                    style="
                      background: linear-gradient(
                        135deg,
                        #11998e 0%,
                        #38ef7d 100%
                      );
                    "
                  >
                    🕷️
                  </div>
                  <div class="title-content">
                    <span class="title-text">免费爬虫服务</span>
                    <span class="title-badge free">完全免费</span>
                  </div>
                </div>
              </template>
              <div class="collapse-content">
                <div class="service-description">
                  <p class="description-text">
                    免费爬虫是本系统内置的数据采集功能，无需任何API密钥即可使用。
                    支持微博、知乎、抖音等主流平台的热搜数据采集，完全免费且实时更新。
                  </p>
                </div>

                <div class="guide-steps">
                  <h4 class="steps-title">使用方法</h4>
                  <ol class="steps-list">
                    <li>切换到"免费爬虫"标签页</li>
                    <li>在表格中找到需要使用的平台</li>
                    <li>点击开关按钮启用对应的爬虫</li>
                    <li>点击"测试"按钮验证爬虫是否正常工作</li>
                    <li>启用后即可在数据采集页面使用该平台</li>
                  </ol>
                </div>

                <div class="guide-features">
                  <h4 class="features-title">✨ 核心特性</h4>
                  <div class="features-grid">
                    <div class="feature-item">
                      <div class="feature-icon">🆓</div>
                      <div class="feature-content">
                        <h5>完全免费</h5>
                        <p>无需注册账号或申请API密钥，开箱即用</p>
                      </div>
                    </div>
                    <div class="feature-item">
                      <div class="feature-icon">⚡</div>
                      <div class="feature-content">
                        <h5>实时数据</h5>
                        <p>直接从平台网站采集最新热搜数据</p>
                      </div>
                    </div>
                    <div class="feature-item">
                      <div class="feature-icon">🛡️</div>
                      <div class="feature-content">
                        <h5>智能限流</h5>
                        <p>自动控制请求频率，避免被目标网站封禁</p>
                      </div>
                    </div>
                    <div class="feature-item">
                      <div class="feature-icon">💾</div>
                      <div class="feature-content">
                        <h5>自动缓存</h5>
                        <p>5分钟缓存机制，提高响应速度并减少请求</p>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="guide-tips">
                  <h4 class="tips-title">⚠️ 注意事项</h4>
                  <ul class="tips-list">
                    <li>爬虫可能受目标网站反爬虫机制影响，稳定性不如付费API</li>
                    <li>建议将爬虫作为付费API的备用方案</li>
                    <li>如遇到采集失败，可尝试稍后再试或切换到API服务</li>
                    <li>请遵守目标网站的robots.txt协议和使用条款</li>
                    <li>不建议在生产环境中完全依赖爬虫服务</li>
                  </ul>
                </div>

                <div class="guide-batch-operations">
                  <h4 class="batch-title">🔧 批量操作</h4>
                  <p class="batch-description">
                    在"免费爬虫"标签页中，您可以使用批量操作功能：
                  </p>
                  <ul class="batch-list">
                    <li><strong>全部启用</strong>：一键启用所有爬虫平台</li>
                    <li><strong>全部禁用</strong>：一键禁用所有爬虫平台</li>
                    <li>
                      <strong>批量测试</strong>：同时测试多个爬虫的连接状态
                    </li>
                  </ul>
                </div>
              </div>
            </el-collapse-item>

            <!-- 常见问题 -->
            <el-collapse-item name="faq">
              <template #title>
                <div class="collapse-title">
                  <div class="service-icon" style="background-color: #909399">
                    ❓
                  </div>
                  <div class="title-content">
                    <span class="title-text">常见问题</span>
                  </div>
                </div>
              </template>
              <div class="collapse-content">
                <div class="faq-list">
                  <div class="faq-item">
                    <h5 class="faq-question">
                      Q: 如何选择合适的数据采集方式？
                    </h5>
                    <p class="faq-answer">
                      A:
                      如果您需要稳定可靠的数据源，建议使用付费API服务（如聚合数据）。
                      如果是个人使用或测试场景，可以优先使用免费爬虫或Jina
                      Reader免费版。
                      对于需要AI增强功能的场景，可以配置Dify智能体。
                    </p>
                  </div>

                  <div class="faq-item">
                    <h5 class="faq-question">
                      Q: API密钥保存后为什么显示为空？
                    </h5>
                    <p class="faq-answer">
                      A:
                      出于安全考虑，API密钥保存后不会在前端显示。如果服务显示"已配置"状态，
                      说明密钥已安全保存。如需修改密钥，直接输入新密钥并保存即可。
                    </p>
                  </div>

                  <div class="faq-item">
                    <h5 class="faq-question">Q: 测试连接失败怎么办？</h5>
                    <p class="faq-answer">
                      A: 请检查以下几点：1) API密钥是否正确；2)
                      网络连接是否正常； 3) API服务是否有足够的配额；4)
                      是否已保存配置。如果问题持续，
                      请查看浏览器控制台的详细错误信息。
                    </p>
                  </div>

                  <div class="faq-item">
                    <h5 class="faq-question">Q: 可以同时使用多个数据源吗？</h5>
                    <p class="faq-answer">
                      A: 可以。系统支持同时配置多个API服务和爬虫。在数据采集时，
                      您可以选择使用哪个数据源。建议配置多个数据源作为备份，提高系统可用性。
                    </p>
                  </div>

                  <div class="faq-item">
                    <h5 class="faq-question">Q: 爬虫采集的数据准确吗？</h5>
                    <p class="faq-answer">
                      A: 免费爬虫直接从目标网站采集数据，数据本身是准确的。
                      但由于网站可能随时调整页面结构或启用反爬虫机制，可能会出现采集失败的情况。
                      对于重要业务，建议使用付费API服务。
                    </p>
                  </div>

                  <div class="faq-item">
                    <h5 class="faq-question">Q: 如何查看API使用情况和费用？</h5>
                    <p class="faq-answer">
                      A:
                      请登录对应服务商的官网控制台查看。本系统不存储和统计API调用次数。
                      建议定期检查各服务商的账户余额和使用情况，避免因余额不足导致服务中断。
                    </p>
                  </div>
                </div>
              </div>
            </el-collapse-item>
          </el-collapse>
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 爬虫配置对话框 -->
    <el-dialog
      v-model="crawlerConfigDialog.visible"
      :title="`${crawlerConfigDialog.platformName} 爬虫配置`"
      width="500px"
      @close="closeCrawlerConfigDialog"
    >
      <el-form label-position="top" size="default">
        <el-form-item label="请求频率限制">
          <el-input-number
            v-model="crawlerConfigDialog.config.rate_limit"
            :min="1"
            :max="60"
            :step="1"
            controls-position="right"
            style="width: 100%"
          />
          <div class="field-hint">每分钟最大请求次数（1-60），建议10次以下</div>
        </el-form-item>

        <el-form-item label="缓存时间">
          <el-input-number
            v-model="crawlerConfigDialog.config.cache_ttl"
            :min="0"
            :max="3600"
            :step="60"
            controls-position="right"
            style="width: 100%"
          />
          <div class="field-hint">
            数据缓存时间（秒），0表示不缓存，建议300秒（5分钟）
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="closeCrawlerConfigDialog">取消</el-button>
          <el-button type="primary" @click="saveCrawlerConfig"
            >保存配置</el-button
          >
        </div>
      </template>
    </el-dialog>

    <!-- 测试结果对话框 -->
    <el-dialog
      v-model="testResultDialog.visible"
      :title="`${testResultDialog.platformName} 测试结果`"
      width="700px"
      @close="closeTestResultDialog"
    >
      <!-- 加载状态 -->
      <div v-if="testResultDialog.loading" class="test-loading">
        <el-icon class="is-loading" :size="40"><Loading /></el-icon>
        <p>正在测试采集，请稍候...</p>
      </div>

      <!-- 成功结果 -->
      <div v-else-if="testResultDialog.success" class="test-success">
        <div class="test-summary">
          <el-result icon="success" title="测试成功">
            <template #sub-title>
              <div class="summary-stats">
                <div class="summary-item">
                  <span class="label">采集数量：</span>
                  <span class="value"
                    >{{ testResultDialog.itemsCount }} 条</span
                  >
                </div>
                <div class="summary-item">
                  <span class="label">响应时间：</span>
                  <span class="value"
                    >{{ testResultDialog.responseTime }}秒</span
                  >
                </div>
              </div>
            </template>
          </el-result>
        </div>

        <!-- 数据预览 -->
        <div v-if="testResultDialog.items.length > 0" class="test-preview">
          <h4 class="preview-title">数据预览</h4>
          <div class="preview-list">
            <div
              v-for="(item, index) in testResultDialog.items"
              :key="index"
              class="preview-item"
            >
              <div v-if="item.rank" class="item-rank">{{ item.rank }}</div>
              <div class="item-content">
                <div class="item-title">{{ item.title }}</div>
                <div class="item-meta">
                  <span v-if="item.hot_value" class="meta-item">
                    🔥 {{ item.hot_value }}
                  </span>
                  <span v-if="item.url" class="meta-item">
                    <a :href="item.url" target="_blank" class="item-link"
                      >查看详情</a
                    >
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 失败结果 -->
      <div v-else class="test-error">
        <el-result icon="error" title="测试失败">
          <template #sub-title>
            <div class="error-message">{{ testResultDialog.error }}</div>
          </template>
        </el-result>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button type="primary" @click="closeTestResultDialog"
            >关闭</el-button
          >
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import {
  ref,
  reactive,
  computed,
  onMounted,
  onActivated,
  onBeforeUnmount,
  onDeactivated,
  watch,
} from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  Check,
  Connection,
  Delete,
  ArrowDown,
  InfoFilled,
  Setting,
  Loading,
  Edit,
} from "@element-plus/icons-vue";
import { service } from "@/api";
import CrawlerTable from "./CrawlerTable.vue";
import {
  debounce,
  SmartRefreshManager,
  DataCacheManager,
  RequestQueueManager,
  PerformanceMonitor,
} from "@/utils/api-config-performance";

// 当前激活的标签页
const activeTab = ref("services");

// 使用说明折叠面板激活项
const activeGuides = ref(["juhe"]);

// 服务定义
const services = ref([
  {
    id: "juhe",
    name: "聚合数据",
    description: "提供微博、知乎、百度等平台的热搜数据",
    icon: "📊",
    color: "#409EFF",
    required_fields: ["api_key"],
    optional_fields: [],
    field_hints: {
      api_key: "从聚合数据官网获取的API Key",
    },
    configured: false,
  },
  {
    id: "jina",
    name: "Jina Reader",
    description: "AI智能网页内容提取服务（免费版每天20次）",
    icon: "🤖",
    color: "#67C23A",
    required_fields: [],
    optional_fields: ["api_key"],
    field_hints: {
      api_key: "留空使用免费版（每天20次），或填入API Key使用付费版",
    },
    configured: false,
  },
  {
    id: "dify",
    name: "Dify智能体",
    description: "AI内容优化和分析服务",
    icon: "✨",
    color: "#E6A23C",
    required_fields: ["api_key"],
    optional_fields: ["agent_id"],
    field_hints: {
      api_key: "Dify平台的API Key",
      agent_id: "智能体ID（可选，用于指定特定智能体）",
    },
    configured: false,
  },
]);

// 配置数据
const configs = reactive({
  juhe: {
    api_key: "",
  },
  jina: {
    api_key: "",
  },
  dify: {
    api_key: "",
    agent_id: "",
  },
});

// 展开状态 - 默认全部折叠
const expandedServices = reactive({
  juhe: false,
  jina: false,
  dify: false,
});

// 测试状态
const testing = reactive({
  juhe: false,
  jina: false,
  dify: false,
});

// 保存状态
const saving = ref(false);

// 爬虫平台定义
const crawlerPlatforms = ref([
  {
    id: "weibo",
    name: "微博热搜",
    description: "新浪微博实时热搜榜单",
    icon: "🔥",
    color: "#E6162D",
    enabled: true, // 默认启用
    stats: null,
  },
  {
    id: "zhihu",
    name: "知乎热榜",
    description: "知乎热门问题和话题",
    icon: "💡",
    color: "#0084FF",
    enabled: true, // 默认启用
    stats: null,
  },
  {
    id: "douyin",
    name: "抖音热点",
    description: "抖音热门话题和视频",
    icon: "🎵",
    color: "#000000",
    enabled: false, // 默认禁用
    stats: null,
  },
]);

// 爬虫测试状态
const testingCrawlers = reactive({
  weibo: false,
  zhihu: false,
  douyin: false,
});

// 测试所有爬虫状态
const testingAllCrawlers = ref(false);

// 性能优化工具
const performanceMonitor = new PerformanceMonitor();
const dataCacheManager = new DataCacheManager({ ttl: 5000 }); // 5秒缓存
const requestQueue = new RequestQueueManager({ maxConcurrent: 3 });

// 智能刷新管理器
let smartRefreshManager = null;

// 计算已配置的服务数量
const configuredServicesCount = computed(() => {
  return services.value.filter((s) => s.configured).length;
});

// 计算已启用的爬虫数量
const enabledCrawlersCount = computed(() => {
  return crawlerPlatforms.value.filter((c) => c.enabled).length;
});

// Grid容器引用
const gridContainer = ref(null);

// 切换服务展开状态(手风琴模式:展开一个时关闭其他)
const toggleServiceExpand = (serviceId) => {
  const currentState = expandedServices[serviceId];

  // 关闭所有其他服务
  Object.keys(expandedServices).forEach((key) => {
    expandedServices[key] = false;
  });

  // 切换当前服务的状态
  expandedServices[serviceId] = !currentState;
};

// 快速测试
const handleQuickTest = (serviceId) => {
  testConnection(serviceId);
};

// 快速编辑
const handleQuickEdit = (serviceId) => {
  // 关闭所有其他服务
  Object.keys(expandedServices).forEach((key) => {
    expandedServices[key] = false;
  });
  // 展开当前服务
  expandedServices[serviceId] = true;
};

// 判断是否为密码字段
const isPasswordField = (field) => {
  return (
    field.toLowerCase().includes("key") ||
    field.toLowerCase().includes("secret") ||
    field.toLowerCase().includes("password")
  );
};

// 获取字段标签
const getFieldLabel = (service, field) => {
  const labels = {
    api_key: "API密钥",
    api_secret: "API密钥",
    agent_id: "智能体ID",
    base_url: "API基础URL",
  };
  return labels[field] || field;
};

// 获取字段占位符
const getFieldPlaceholder = (service, field) => {
  // 如果是API密钥字段且服务已配置，显示特殊占位符
  if ((field === "api_key" || field === "api_secret") && service.configured) {
    return "密钥已安全保存，如需修改请输入新密钥";
  }

  const placeholders = {
    api_key: `请输入${service.name}的API密钥`,
    api_secret: `请输入${service.name}的API密钥`,
    agent_id: "请输入智能体ID（可选）",
    base_url: "请输入API基础URL（可选）",
  };
  return placeholders[field] || `请输入${field}`;
};

// 判断服务是否已配置
const isServiceConfigured = (serviceId) => {
  const service = services.value.find((s) => s.id === serviceId);
  if (!service) return false;

  // 检查必填字段
  for (const field of service.required_fields) {
    if (!configs[serviceId][field]) {
      return false;
    }
  }

  return true;
};

// 更新服务状态
const updateServiceStatus = (serviceId) => {
  const service = services.value.find((s) => s.id === serviceId);
  if (service) {
    service.configured = isServiceConfigured(serviceId);
  }
};

// 加载配置
const loadConfigs = async () => {
  try {
    const response = await service.get("/api/api-config");

    if (response && response.status === "success" && response.data) {
      // 更新配置数据
      for (const item of response.data) {
        if (configs[item.service]) {
          // 如果已配置，获取详细信息
          if (item.configured) {
            try {
              const detailResponse = await service.get(
                `/api/api-config/${item.service}`,
              );
              if (
                detailResponse &&
                detailResponse.status === "success" &&
                detailResponse.data
              ) {
                const detail = detailResponse.data;

                // 不覆盖用户输入的API密钥，保持用户输入的内容
                // 只有当输入框为空时，才不设置（保持为空）

                // 设置其他非敏感字段
                if (detail.agent_id) {
                  configs[item.service].agent_id = detail.agent_id;
                }
                if (detail.base_url) {
                  configs[item.service].base_url = detail.base_url;
                }
              }
            } catch (error) {
              console.error(`获取${item.service}详细配置失败:`, error);
            }
          }

          // 更新配置状态
          const serviceObj = services.value.find((s) => s.id === item.service);
          if (serviceObj) {
            serviceObj.configured = item.configured;
          }
        }
      }
    }
  } catch (error) {
    console.error("加载API配置失败:", error);
    ElMessage.error("加载API配置失败");
  }
};

// 测试连接
const testConnection = async (serviceId) => {
  // 检查配置是否已保存（使用 service.configured 状态）
  const serviceObj = services.value.find((s) => s.id === serviceId);
  if (!serviceObj || !serviceObj.configured) {
    ElMessage.warning("请先保存配置后再测试");
    return;
  }

  testing[serviceId] = true;

  try {
    // 调用新的测试接口 /api/api-config/test/{service} 而不是传递密钥
    const response = await service.post(`/api/api-config/test/${serviceId}`);

    if (
      response &&
      response.status === "success" &&
      response.data &&
      response.data.valid
    ) {
      ElMessage.success(`${serviceObj.name} API连接测试成功`);
    } else {
      ElMessage.error(response.message || `${serviceObj.name} API连接测试失败`);
    }
  } catch (error) {
    console.error("测试连接失败:", error);
    // 改进错误处理，显示详细的错误信息
    ElMessage.error(
      "测试连接失败: " +
        (error.response?.data?.detail || error.message || "未知错误"),
    );
  } finally {
    testing[serviceId] = false;
  }
};

// 保存单个配置
const saveConfig = async (serviceId) => {
  const serviceObj = services.value.find((s) => s.id === serviceId);

  // Jina Reader 特殊处理：允许空配置（使用免费版）
  if (serviceId === "jina") {
    // Jina Reader 可以保存空配置
    if (!serviceObj.configured && !configs[serviceId].api_key) {
      // 首次保存空配置，使用免费版
      ElMessage.info("将使用 Jina Reader 免费版（每天20次）");
    }
  } else {
    // 其他服务的验证逻辑
    // 如果服务已配置且API密钥为空，说明用户想保持原密钥不变
    if (serviceObj && serviceObj.configured && !configs[serviceId].api_key) {
      // 检查是否有其他字段需要更新
      const hasOtherFields =
        configs[serviceId].agent_id || configs[serviceId].base_url;
      if (!hasOtherFields) {
        ElMessage.info("没有需要更新的配置项");
        return;
      }
    } else if (!isServiceConfigured(serviceId)) {
      // 新配置必须填写必填项
      ElMessage.warning("请先完成必填配置项");
      return;
    }
  }

  saving.value = true;

  try {
    const configData = {
      service: serviceId,
      ...configs[serviceId],
    };

    const response = await service.post("/api/api-config", configData);

    if (response && response.status === "success") {
      ElMessage.success(response.message || "配置保存成功");

      // 不清空输入框，保持用户输入的密钥显示
      // 这样用户可以看到自己输入的内容

      // 重新加载配置状态（会从后端获取最新状态）
      await loadConfigs();

      // 确保服务状态已更新为已配置（在loadConfigs之后再次设置，防止被覆盖）
      if (serviceObj) {
        serviceObj.configured = true;
      }
    } else {
      ElMessage.error(response.message || "配置保存失败");
    }
  } catch (error) {
    console.error("保存配置失败:", error);
    ElMessage.error("保存配置失败: " + (error.message || "未知错误"));
  } finally {
    saving.value = false;
  }
};

// 保存所有配置
const saveAllConfigs = async () => {
  const configuredServices = services.value.filter((s) =>
    isServiceConfigured(s.id),
  );

  if (configuredServices.length === 0) {
    ElMessage.warning("没有可保存的配置");
    return;
  }

  saving.value = true;

  try {
    let successCount = 0;
    let failCount = 0;

    for (const service of configuredServices) {
      try {
        const configData = {
          service: service.id,
          ...configs[service.id],
        };

        const response = await service.post("/api/api-config", configData);

        if (response && response.status === "success") {
          successCount++;
          service.configured = true;
        } else {
          failCount++;
        }
      } catch (error) {
        console.error(`保存${service.name}配置失败:`, error);
        failCount++;
      }
    }

    if (failCount === 0) {
      ElMessage.success(`成功保存${successCount}个配置`);
    } else {
      ElMessage.warning(`保存完成：成功${successCount}个，失败${failCount}个`);
    }
  } catch (error) {
    console.error("批量保存配置失败:", error);
    ElMessage.error("批量保存配置失败");
  } finally {
    saving.value = false;
  }
};

// 清空配置
const clearConfig = async (serviceId) => {
  try {
    await ElMessageBox.confirm(
      "确定要清空此服务的配置吗？此操作不可恢复。",
      "确认清空",
      {
        confirmButtonText: "确定",
        cancelButtonText: "取消",
        type: "warning",
      },
    );

    // 清空配置数据
    Object.keys(configs[serviceId]).forEach((key) => {
      configs[serviceId][key] = "";
    });

    // 更新服务状态
    const serviceObj = services.value.find((s) => s.id === serviceId);
    if (serviceObj) {
      serviceObj.configured = false;
    }

    // 调用后端删除接口
    try {
      await service.delete(`/api/api-config/${serviceId}`);
      ElMessage.success("配置已清空");
    } catch (error) {
      console.error("删除配置失败:", error);
      ElMessage.warning("本地配置已清空，但服务器删除失败");
    }
  } catch {
    // 用户取消操作
  }
};

// 加载爬虫统计信息(优化版 - 带缓存和性能监控)
const loadCrawlerStats = async (force = false) => {
  // 检查缓存
  if (!force) {
    const cached = dataCacheManager.get("crawler-stats");
    if (cached) {
      // 使用缓存数据
      for (const platform of crawlerPlatforms.value) {
        const stats = cached[platform.id];
        if (stats) {
          platform.stats = stats.stats;
          platform.enabled = stats.enabled;
        }
      }
      return;
    }
  }

  performanceMonitor.mark("load-crawler-stats-start");

  try {
    // 使用请求队列避免并发过多
    const response = await requestQueue.add(() =>
      service.get("/api/data-collection/crawler/statistics"),
    );

    if (response && response.status === "success" && response.data) {
      const cacheData = {};

      // 更新每个平台的统计信息
      for (const platform of crawlerPlatforms.value) {
        const stats = response.data[platform.id];
        if (stats) {
          platform.stats = {
            today_count: stats.total_requests || 0,
            success_rate: stats.success_rate || 0,
            avg_response_time: stats.average_response_time || 0,
          };
          platform.enabled = stats.enabled !== false;

          // 缓存数据
          cacheData[platform.id] = {
            stats: platform.stats,
            enabled: platform.enabled,
          };
        }
      }

      // 保存到缓存
      dataCacheManager.set("crawler-stats", cacheData);
    }

    performanceMonitor.mark("load-crawler-stats-end");
    const duration = performanceMonitor.measure(
      "load-crawler-stats",
      "load-crawler-stats-start",
      "load-crawler-stats-end",
    );
    performanceMonitor.log("Load Crawler Stats", duration);
  } catch (error) {
    console.error("加载爬虫统计失败:", error);
  }
};

// 切换爬虫启用状态
const toggleCrawler = async (platformId, enabled) => {
  try {
    const endpoint = enabled
      ? `/api/data-collection/crawler/enable/${platformId}`
      : `/api/data-collection/crawler/disable/${platformId}`;

    const response = await service.post(endpoint);

    if (response && response.status === "success") {
      ElMessage.success(
        response.message || `${platformId} 爬虫已${enabled ? "启用" : "禁用"}`,
      );
    } else {
      // 恢复原状态
      const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
      if (platform) {
        platform.enabled = !enabled;
      }
      ElMessage.error(response.message || "操作失败");
    }
  } catch (error) {
    console.error("切换爬虫状态失败:", error);
    // 恢复原状态
    const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
    if (platform) {
      platform.enabled = !enabled;
    }
    ElMessage.error("操作失败: " + (error.message || "未知错误"));
  }
};

// 测试单个爬虫
const testCrawler = async (platformId) => {
  const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
  if (!platform) return;

  // 显示测试结果对话框
  testResultDialog.platformName = platform.name;
  testResultDialog.loading = true;
  testResultDialog.success = false;
  testResultDialog.items = [];
  testResultDialog.error = "";
  testResultDialog.visible = true;

  testingCrawlers[platformId] = true;

  try {
    const response = await service.post(
      `/api/data-collection/crawler/test/${platformId}?count=5`,
    );

    if (response && response.status === "success" && response.data) {
      const data = response.data;

      // 更新测试结果
      testResultDialog.success = true;
      testResultDialog.responseTime = data.response_time;
      testResultDialog.itemsCount = data.items_count;
      testResultDialog.items = data.items_preview || [];

      // 刷新统计信息
      await loadCrawlerStats();
    } else {
      testResultDialog.success = false;
      testResultDialog.error = response.message || "测试失败";
    }
  } catch (error) {
    console.error("测试爬虫失败:", error);
    testResultDialog.success = false;
    testResultDialog.error =
      error.response?.data?.detail || error.message || "未知错误";
  } finally {
    testResultDialog.loading = false;
    testingCrawlers[platformId] = false;
  }
};

// 关闭测试结果对话框
const closeTestResultDialog = () => {
  testResultDialog.visible = false;
};

// 测试所有爬虫
const testAllCrawlers = async () => {
  testingAllCrawlers.value = true;

  try {
    const response = await service.post(
      "/api/data-collection/crawler/test-all",
    );

    if (response && response.status === "success" && response.data) {
      const data = response.data;

      ElMessage.success({
        message: `测试完成：${data.success_count}/${data.total_count} 个平台连接正常`,
        duration: 3000,
      });

      // 刷新统计信息
      await loadCrawlerStats();
    } else if (response && response.status === "warning") {
      const data = response.data;
      ElMessage.warning({
        message: `测试完成：${data.success_count}/${data.total_count} 个平台连接正常`,
        duration: 3000,
      });

      // 刷新统计信息
      await loadCrawlerStats();
    } else {
      ElMessage.error(response.message || "测试失败");
    }
  } catch (error) {
    console.error("测试所有爬虫失败:", error);
    ElMessage.error("测试失败: " + (error.message || "未知错误"));
  } finally {
    testingAllCrawlers.value = false;
  }
};

// 爬虫配置对话框
const crawlerConfigDialog = reactive({
  visible: false,
  platformId: "",
  platformName: "",
  config: {
    rate_limit: 10,
    cache_ttl: 300,
  },
});

// 测试结果对话框
const testResultDialog = reactive({
  visible: false,
  platformName: "",
  loading: false,
  success: false,
  responseTime: 0,
  itemsCount: 0,
  items: [],
  error: "",
});

// 显示爬虫配置对话框
const showCrawlerConfig = async (platformId) => {
  const platform = crawlerPlatforms.value.find((p) => p.id === platformId);
  if (!platform) return;

  crawlerConfigDialog.platformId = platformId;
  crawlerConfigDialog.platformName = platform.name;

  // 加载当前配置
  try {
    const response = await service.get(
      `/api/data-collection/crawler/status?platform=${platformId}`,
    );
    if (response && response.status === "success" && response.data) {
      // 从统计信息中获取配置（如果有的话）
      crawlerConfigDialog.config.rate_limit = 10; // 默认值
      crawlerConfigDialog.config.cache_ttl = 300; // 默认值
    }
  } catch (error) {
    console.error("加载爬虫配置失败:", error);
  }

  crawlerConfigDialog.visible = true;
};

// 保存爬虫配置
const saveCrawlerConfig = async () => {
  try {
    const response = await service.put(
      `/api/data-collection/crawler/config/${crawlerConfigDialog.platformId}`,
      null,
      {
        params: {
          rate_limit: crawlerConfigDialog.config.rate_limit,
          cache_ttl: crawlerConfigDialog.config.cache_ttl,
        },
      },
    );

    if (response && response.status === "success") {
      ElMessage.success(response.message || "配置保存成功");
      crawlerConfigDialog.visible = false;

      // 刷新统计信息
      await loadCrawlerStats();
    } else {
      ElMessage.error(response.message || "配置保存失败");
    }
  } catch (error) {
    console.error("保存爬虫配置失败:", error);
    ElMessage.error("保存配置失败: " + (error.message || "未知错误"));
  }
};

// 关闭配置对话框
const closeCrawlerConfigDialog = () => {
  crawlerConfigDialog.visible = false;
};

// 批量启用爬虫
const handleBatchEnable = async (platformIds) => {
  try {
    await ElMessageBox.confirm(
      `确定要启用选中的 ${platformIds.length} 个爬虫吗？`,
      "批量启用确认",
      {
        confirmButtonText: "确定启用",
        cancelButtonText: "取消",
        type: "info",
        confirmButtonClass: "el-button--success",
      },
    );

    let successCount = 0;
    let failCount = 0;

    for (const platformId of platformIds) {
      try {
        const response = await service.post(
          `/api/data-collection/crawler/enable/${platformId}`,
        );

        if (response && response.status === "success") {
          successCount++;
          // 更新本地状态
          const platform = crawlerPlatforms.value.find(
            (p) => p.id === platformId,
          );
          if (platform) {
            platform.enabled = true;
          }
        } else {
          failCount++;
        }
      } catch (error) {
        console.error(`启用${platformId}失败:`, error);
        failCount++;
      }
    }

    if (failCount === 0) {
      ElMessage.success(`成功启用 ${successCount} 个爬虫`);
    } else {
      ElMessage.warning(
        `启用完成：成功 ${successCount} 个，失败 ${failCount} 个`,
      );
    }

    // 刷新统计信息
    await loadCrawlerStats();
  } catch {
    // 用户取消操作
  }
};

// 批量禁用爬虫
const handleBatchDisable = async (platformIds) => {
  try {
    await ElMessageBox.confirm(
      `确定要禁用选中的 ${platformIds.length} 个爬虫吗？禁用后将无法采集数据。`,
      "批量禁用确认",
      {
        confirmButtonText: "确定禁用",
        cancelButtonText: "取消",
        type: "warning",
      },
    );

    let successCount = 0;
    let failCount = 0;

    for (const platformId of platformIds) {
      try {
        const response = await service.post(
          `/api/data-collection/crawler/disable/${platformId}`,
        );

        if (response && response.status === "success") {
          successCount++;
          // 更新本地状态
          const platform = crawlerPlatforms.value.find(
            (p) => p.id === platformId,
          );
          if (platform) {
            platform.enabled = false;
          }
        } else {
          failCount++;
        }
      } catch (error) {
        console.error(`禁用${platformId}失败:`, error);
        failCount++;
      }
    }

    if (failCount === 0) {
      ElMessage.success(`成功禁用 ${successCount} 个爬虫`);
    } else {
      ElMessage.warning(
        `禁用完成：成功 ${successCount} 个，失败 ${failCount} 个`,
      );
    }

    // 刷新统计信息
    await loadCrawlerStats();
  } catch {
    // 用户取消操作
  }
};

// 批量测试爬虫
const handleBatchTest = async (platformIds) => {
  try {
    await ElMessageBox.confirm(
      `确定要测试选中的 ${platformIds.length} 个爬虫吗？这可能需要一些时间。`,
      "批量测试确认",
      {
        confirmButtonText: "开始测试",
        cancelButtonText: "取消",
        type: "info",
        confirmButtonClass: "el-button--primary",
      },
    );

    // 显示加载提示
    const loadingMessage = ElMessage({
      message: `正在测试 ${platformIds.length} 个爬虫，请稍候...`,
      type: "info",
      duration: 0,
      iconClass: "el-icon-loading",
    });

    let successCount = 0;
    let failCount = 0;
    const results = [];

    for (const platformId of platformIds) {
      try {
        const response = await service.post(
          `/api/data-collection/crawler/test/${platformId}?count=5`,
        );

        if (response && response.status === "success" && response.data) {
          successCount++;
          results.push({
            platformId,
            success: true,
            itemsCount: response.data.items_count,
            responseTime: response.data.response_time,
          });
        } else {
          failCount++;
          results.push({
            platformId,
            success: false,
            error: response.message || "测试失败",
          });
        }
      } catch (error) {
        console.error(`测试${platformId}失败:`, error);
        failCount++;
        results.push({
          platformId,
          success: false,
          error: error.response?.data?.detail || error.message || "未知错误",
        });
      }
    }

    // 关闭加载提示
    loadingMessage.close();

    // 显示测试结果
    if (failCount === 0) {
      ElMessage.success({
        message: `批量测试完成：${successCount}/${platformIds.length} 个爬虫连接正常`,
        duration: 3000,
      });
    } else {
      ElMessage.warning({
        message: `批量测试完成：成功 ${successCount} 个，失败 ${failCount} 个`,
        duration: 3000,
      });
    }

    // 刷新统计信息
    await loadCrawlerStats();
  } catch {
    // 用户取消操作
  }
};

// 启动智能刷新(优化版 - 根据页面可见性和用户活动自动调整频率)
const startStatsAutoRefresh = () => {
  if (smartRefreshManager) {
    smartRefreshManager.destroy();
  }

  smartRefreshManager = new SmartRefreshManager({
    normalInterval: 30000, // 正常: 30秒
    slowInterval: 60000, // 慢速: 60秒(页面不可见时)
    fastInterval: 15000, // 快速: 15秒(用户活跃时)
    callback: () => {
      // 只在爬虫标签页激活时刷新
      if (activeTab.value === "crawlers") {
        loadCrawlerStats();
      }
    },
  });

  smartRefreshManager.start();
};

// 停止智能刷新
const stopStatsAutoRefresh = () => {
  if (smartRefreshManager) {
    smartRefreshManager.destroy();
    smartRefreshManager = null;
  }
};

// 格式化成功率
const formatSuccessRate = (rate) => {
  if (rate === null || rate === undefined) return "-";
  return `${rate.toFixed(1)}%`;
};

// 获取成功率样式类
const getSuccessRateClass = (rate) => {
  if (rate === null || rate === undefined) return "";
  if (rate >= 90) return "success";
  if (rate >= 70) return "warning";
  return "danger";
};

// 格式化响应时间
const formatResponseTime = (time) => {
  if (time === null || time === undefined) return "-";
  if (time < 1) return `${(time * 1000).toFixed(0)}ms`;
  return `${time.toFixed(2)}s`;
};

// 标签页懒加载标记
const tabsLoaded = reactive({
  services: false,
  crawlers: false,
  guide: false,
});

// 监听标签页切换,实现懒加载
watch(activeTab, (newTab) => {
  performanceMonitor.mark(`tab-switch-${newTab}-start`);

  // 懒加载标签页内容
  if (newTab === "crawlers" && !tabsLoaded.crawlers) {
    loadCrawlerStats(true); // 强制加载,不使用缓存
    tabsLoaded.crawlers = true;
  } else if (newTab === "services" && !tabsLoaded.services) {
    // API服务标签页已在初始化时加载
    tabsLoaded.services = true;
  } else if (newTab === "guide" && !tabsLoaded.guide) {
    // 使用说明标签页是静态内容,无需加载
    tabsLoaded.guide = true;
  }

  performanceMonitor.mark(`tab-switch-${newTab}-end`);
  const duration = performanceMonitor.measure(
    `tab-switch-${newTab}`,
    `tab-switch-${newTab}-start`,
    `tab-switch-${newTab}-end`,
  );
  performanceMonitor.log(`Tab Switch to ${newTab}`, duration);
});

// 暴露方法给父组件调用
defineExpose({
  loadConfigs,
  loadCrawlerStats,
  performanceMonitor, // 暴露性能监控器用于调试
});

// 组件挂载时加载配置(优化版 - 提前加载爬虫统计以更新角标)
onMounted(() => {
  performanceMonitor.mark("component-mount-start");

  // 加载API服务配置
  loadConfigs();

  // 标记services标签页已加载
  tabsLoaded.services = true;

  // 立即加载爬虫统计信息,以便角标显示正确的数量
  // 即使当前不在爬虫标签页,也需要加载以更新角标
  loadCrawlerStats();

  // 如果当前是爬虫标签页,标记为已加载
  if (activeTab.value === "crawlers") {
    tabsLoaded.crawlers = true;
  }

  // 启动智能刷新
  startStatsAutoRefresh();

  performanceMonitor.mark("component-mount-end");
  const duration = performanceMonitor.measure(
    "component-mount",
    "component-mount-start",
    "component-mount-end",
  );
  performanceMonitor.log("Component Mount", duration);

  // 定期清理过期缓存
  setInterval(() => {
    dataCacheManager.clearExpired();
  }, 60000); // 每分钟清理一次
});

// 组件激活时重新加载配置（用于 keep-alive 缓存的组件）
onActivated(() => {
  // 重新加载当前标签页的数据
  if (activeTab.value === "services") {
    loadConfigs();
  } else if (activeTab.value === "crawlers") {
    loadCrawlerStats(true); // 强制刷新
  }

  // 重启智能刷新
  startStatsAutoRefresh();
});

// 组件卸载前清理资源
onBeforeUnmount(() => {
  stopStatsAutoRefresh();
  dataCacheManager.clear();
  requestQueue.clear();
  performanceMonitor.clear();
});

// 组件失活时清理资源（用于 keep-alive 缓存的组件）
onDeactivated(() => {
  stopStatsAutoRefresh();
});
</script>

<style scoped lang="scss">
@use "sass:color";
@use "@/styles/api-config-variables.scss" as *;
@import "@/styles/api-config-animations.css";
@import "@/styles/api-config-responsive.css";

.api-config-container {
  padding: 12px; // 减小容器padding
  max-width: 100%;
  width: 100%;
  overflow-x: hidden;
  box-sizing: border-box;
  max-height: calc(100vh - 120px); // 限制最大高度，避免滚动条

  // 确保所有子元素不超出
  > * {
    max-width: 100%;
    box-sizing: border-box;
  }
}

// 标签页样式
.config-tabs {
  margin-top: 16px; // 减小顶部间距

  :deep(.el-tabs__header) {
    margin-bottom: 16px; // 减小底部间距
    background: white;
    border-radius: 8px;
    padding: 6px; // 减小padding
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  }

  :deep(.el-tabs__nav) {
    border: none;
  }

  :deep(.el-tabs__item) {
    border: none;
    border-radius: 6px;
    padding: 10px 16px; // 减小padding
    transition: all 0.3s ease;

    &:hover {
      background: #f5f7fa;
    }

    &.is-active {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white;

      .tab-label {
        .tab-icon,
        .tab-text {
          color: white;
        }
      }
    }
  }

  :deep(.el-tabs__content) {
    padding: 0;
  }

  .tab-label {
    display: flex;
    align-items: center;
    gap: 6px; // 减小间距

    .tab-icon {
      font-size: 16px; // 减小图标
    }

    .tab-text {
      font-size: 13px; // 减小字体
      font-weight: 500;
    }

    .tab-badge {
      margin-left: 4px;

      :deep(.el-badge__content) {
        font-size: 11px;
        height: 18px;
        line-height: 18px;
        padding: 0 6px;
      }
    }
  }
}

.enhanced-header {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
  border-radius: 8px;
  border: 1px solid rgba(102, 126, 234, 0.1);
  margin-bottom: 16px;
  max-width: 400px;

  .header-left {
    display: flex;
    align-items: center;
    gap: 10px;

    .ai-header-icon {
      width: 32px;
      height: 32px;
      border-radius: 8px;
      background: linear-gradient(135deg, #667eea, #764ba2);
      color: white;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
      flex-shrink: 0;
      font-size: 18px;
    }

    .header-info {
      .header-title {
        font-size: 16px;
        font-weight: 600;
        color: #2c3e50;
        margin: 0;
        line-height: 1.2;
        white-space: nowrap;
      }

      .header-subtitle {
        display: none;
      }
    }
  }
}

// 简单的垂直列表布局：避免重叠
.api-services-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
  box-sizing: border-box;

  // 中等屏幕
  @media (max-width: 1024px) {
    gap: 14px;
    max-width: 700px;
  }

  // 小屏幕
  @media (max-width: 767px) {
    gap: 12px;
    max-width: 100%;
  }
}

.api-service-card {
  background: $bg-white;
  border-radius: $card-border-radius;
  border: $card-border-width solid $border-light;
  padding: 0;
  transition: $transition-all;
  overflow: visible;
  position: relative;
  width: 100%;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  word-wrap: break-word;
  word-break: break-word;
  z-index: 1;

  // 展开时提升层级
  &.expanded {
    z-index: 10;
  }

  // 小屏幕优化
  @media (max-width: #{$breakpoint-md - 1px}) {
    min-height: 100px;

    .service-header {
      padding: 12px;
    }

    .quick-actions,
    .service-config {
      padding: 0 12px 12px 12px;
    }

    .service-info {
      .service-icon {
        width: 40px;
        height: 40px;
        font-size: 20px;
      }

      .service-details {
        .service-title {
          font-size: 15px;
        }

        .service-description {
          font-size: 12px;
        }
      }
    }
  }

  &.configured {
    border-color: $success-color;
    background: color.scale($success-color, $lightness: 88.95%);

    // 左侧状态指示器
    &::before {
      content: "";
      position: absolute;
      top: 0;
      left: 0;
      width: 4px;
      height: 100%;
      background: $success-color;
      border-radius: $border-radius-base 0 0 $border-radius-base;
    }
  }

  &:hover {
    box-shadow: $box-shadow-hover;
    transform: translateY(-2px);
    z-index: 5; // hover时提升层级，避免被其他卡片遮挡
  }

  // 折叠状态：固定高度
  &:not(.expanded) {
    .service-header {
      padding-bottom: $element-gap; // 使用变量 12px
    }
  }

  // 服务卡片头部 (紧凑模式)
  .service-header {
    @include flex-align-center;
    justify-content: space-between;
    padding: 10px; // 进一步减小padding
    min-height: 50px; // 进一步减小最小高度
    cursor: pointer;
    user-select: none;
    transition: $transition-background;

    &:hover {
      background: $bg-light;
    }

    .service-info {
      @include flex-align-center;
      gap: $element-gap; // 12px
      flex: 1;
      min-width: 0; // 关键:允许flex子元素收缩
      overflow: hidden; // 防止溢出

      .service-icon {
        width: 36px; // 进一步减小图标尺寸
        height: 36px;
        border-radius: 6px;
        @include flex-center;
        font-size: 18px; // 进一步减小字体
        color: white;
        flex-shrink: 0; // 图标不收缩
        box-shadow: $box-shadow-light;
        transition: $transition-transform;

        &:hover {
          transform: scale(1.05);
        }
      }

      .service-details {
        flex: 1;
        min-width: 0; // 关键:防止文本溢出
        overflow: hidden; // 防止溢出

        .service-title {
          margin: 0 0 2px 0;
          font-size: $service-title-font-size; // 16px
          font-weight: $service-title-font-weight; // 600
          color: $text-primary;
          @include text-ellipsis; // 文本省略
          max-width: 100%; // 确保不超出
        }

        .service-description {
          margin: 0;
          font-size: $service-description-font-size; // 13px
          color: $service-description-color;
          line-height: $line-height-tight; // 1.4
          @include text-ellipsis; // 单行省略
          max-width: 100%; // 确保不超出
        }
      }
    }

    .service-header-right {
      @include flex-align-center;
      gap: 6px; // 减少间距
      flex-shrink: 0;

      .expand-icon {
        font-size: 18px;
        color: $text-secondary;
        transition: $transition-transform;

        &.expanded {
          transform: rotate(180deg);
        }
      }
    }
  }

  // 快速操作按钮 (紧凑模式)
  .quick-actions {
    display: flex;
    gap: 6px;
    padding: 0 10px 10px 10px; // 进一步减小padding
    flex-wrap: nowrap; // 不换行，保持在一行
    justify-content: flex-start; // 左对齐

    :deep(.el-button) {
      @include button-style;
      flex: 0 1 auto; // 不扩展，根据内容自适应
      min-width: 55px; // 进一步减小最小宽度
      max-width: 75px; // 进一步减小最大宽度
      height: 26px; // 进一步减小按钮高度
      padding: 3px 8px; // 进一步减小padding
      font-size: 11px; // 进一步减小字体
      white-space: nowrap; // 文本不换行
      overflow: hidden; // 隐藏溢出
      text-overflow: ellipsis; // 文本省略
      box-sizing: border-box; // 包含padding和border

      .el-icon {
        margin-right: 4px;
        font-size: 12px;
        flex-shrink: 0; // 图标不收缩
      }

      // 确保按钮内容不溢出
      span {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }
  }

  // 服务配置表单 (紧凑模式)
  .service-config {
    padding: 0 10px 10px 10px; // 进一步减小padding
    border-top: 1px solid $border-light;
    overflow: visible; // 改为visible，避免裁剪内容
    width: 100%; // 确保占满容器
    box-sizing: border-box;

    // 表单样式优化 - 紧凑模式
    :deep(.el-form) {
      width: 100%; // 确保表单占满容器

      .el-form-item {
        margin-bottom: $element-gap; // 12px
        width: 100%; // 确保表单项占满
        box-sizing: border-box;

        .el-form-item__label {
          font-size: $font-size-small; // 13px
          font-weight: $font-weight-medium;
          color: $text-regular;
          padding-bottom: 4px;
          line-height: $line-height-tight;
          word-break: break-word; // 允许标签换行
        }

        .el-form-item__content {
          width: 100%; // 确保内容区域占满
        }

        .el-input {
          font-size: $font-size-base; // 14px
          width: 100%; // 确保输入框占满

          .el-input__inner {
            height: $input-height-default; // 36px
            line-height: $input-height-default;
            width: 100%;
            box-sizing: border-box;
          }
        }

        .el-input__wrapper {
          box-shadow: 0 0 0 1px $border-base inset;
          transition: $transition-fast;
          padding: $input-padding;
          width: 100%;
          box-sizing: border-box;

          &:hover {
            box-shadow: 0 0 0 1px color.scale($border-base, $lightness: -11.33%)
              inset;
          }
        }

        .el-input.is-focus .el-input__wrapper {
          box-shadow: 0 0 0 1px $primary-color inset;
        }

        // 密码显示按钮优化
        .el-input__suffix {
          .el-input__suffix-inner {
            .el-icon {
              font-size: $font-size-base;
            }
          }
        }
      }
    }

    .form-fields {
      margin-top: $card-padding; // 使用变量 16px

      .form-field-item {
        margin-bottom: $form-item-margin; // 使用变量 16px

        &.optional-field {
          :deep(.el-form-item__label) {
            &::after {
              content: "（可选）";
              color: $text-secondary;
              font-size: $font-size-mini; // 使用变量 11px
              margin-left: 4px;
            }
          }
        }

        .field-hint {
          margin-top: 6px;
          font-size: $font-size-extra-small; // 使用变量 12px
          color: $text-secondary;
          line-height: $line-height-base;
          padding-left: 2px;
        }
      }
    }

    .service-actions {
      display: flex;
      gap: 6px;
      margin-top: 8px; // 进一步减小margin
      padding-top: 8px;
      border-top: 1px solid $border-light;
      flex-wrap: nowrap; // 不换行，保持在一行
      justify-content: flex-start; // 左对齐

      :deep(.el-button) {
        flex: 0 1 auto; // 不扩展，根据内容自适应
        min-width: 75px; // 进一步减小最小宽度
        max-width: 100px; // 进一步减小最大宽度
        height: 30px; // 进一步减小按钮高度
        padding: 5px 10px; // 进一步减小padding
        font-size: 12px; // 进一步减小字体
        white-space: nowrap; // 文本不换行
        overflow: hidden; // 隐藏溢出
        text-overflow: ellipsis; // 文本省略
        box-sizing: border-box;

        .el-icon {
          margin-right: 3px;
          font-size: 12px;
          flex-shrink: 0; // 图标不收缩
        }

        // 确保按钮内容不溢出
        span {
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
      }
    }
  }
}

// 展开/折叠动画 - 使用简单的opacity动画避免布局问题
.expand-enter-active {
  transition: opacity 0.2s ease;
  overflow: visible;
}

.expand-leave-active {
  transition: opacity 0.15s ease;
  overflow: visible;
}

.expand-enter-from,
.expand-leave-to {
  opacity: 0;
}

.expand-enter-to,
.expand-leave-from {
  opacity: 1;
}

// 爬虫配置区域
.crawler-section {
  .section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
    padding: 16px;
    min-height: 80px;
    background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
    border-radius: 12px;
    color: white;

    .header-left {
      display: flex;
      align-items: center;
      gap: 12px;

      .section-icon {
        font-size: 40px;
        line-height: 1;
      }

      .header-info {
        .section-title {
          margin: 0 0 4px 0;
          font-size: 20px;
          font-weight: 600;
        }

        .section-subtitle {
          margin: 0;
          font-size: 13px;
          opacity: 0.9;
        }
      }
    }

    .header-actions {
      :deep(.el-button) {
        background: rgba(255, 255, 255, 0.2);
        border: 1px solid rgba(255, 255, 255, 0.3);
        color: white;
        height: 32px;
        padding: 7px 12px;
        font-size: 13px;

        &:hover {
          background: rgba(255, 255, 255, 0.3);
        }

        .el-icon {
          font-size: 13px;
        }
      }
    }
  }
}

// 使用说明容器
.guide-container {
  max-width: 1200px;
  margin: 0 auto;
}

// 使用说明介绍 - 与enhanced-header样式统一
.guide-intro {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  margin-bottom: 16px;
  background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
  border-radius: 8px;
  border: 1px solid rgba(102, 126, 234, 0.1);
  max-width: 400px;

  .intro-icon {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
    flex-shrink: 0;
    font-size: 18px;
  }

  .intro-content {
    .intro-title {
      font-size: 16px;
      font-weight: 600;
      color: #2c3e50;
      margin: 0;
      line-height: 1.2;
      white-space: nowrap;
    }

    .intro-description {
      display: none;
    }
  }
}

// 折叠面板样式
.guide-collapse {
  border: none;

  :deep(.el-collapse-item) {
    margin-bottom: 16px;
    background: white;
    border-radius: 12px;
    border: 1px solid #e4e7ed;
    overflow: hidden;

    &:last-child {
      margin-bottom: 0;
    }

    .el-collapse-item__header {
      height: auto;
      padding: 16px 20px;
      border: none;
      background: white;
      transition: all 0.3s ease;

      &:hover {
        background: #f5f7fa;
      }

      &.is-active {
        border-bottom: 1px solid #e4e7ed;
      }

      .el-collapse-item__arrow {
        margin-left: auto;
        font-size: 16px;
        color: #909399;
      }
    }

    .el-collapse-item__wrap {
      border: none;
      background: white;
    }

    .el-collapse-item__content {
      padding: 20px;
      color: #606266;
    }
  }

  .collapse-title {
    display: flex;
    align-items: center;
    gap: 12px;
    flex: 1;

    .service-icon {
      width: 40px;
      height: 40px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      color: white;
      flex-shrink: 0;
    }

    .title-content {
      display: flex;
      align-items: center;
      gap: 12px;
      flex: 1;

      .title-text {
        font-size: 16px;
        font-weight: 600;
        color: #303133;
      }

      .title-badge {
        padding: 2px 8px;
        font-size: 12px;
        font-weight: 500;
        background: #409eff;
        color: white;
        border-radius: 4px;

        &.free {
          background: #67c23a;
        }
      }
    }
  }
}

// 折叠内容样式
.collapse-content {
  .service-description {
    margin-bottom: 24px;
    padding: 16px;
    background: #f5f7fa;
    border-radius: 8px;
    border-left: 4px solid #409eff;

    .description-text {
      margin: 0;
      font-size: 14px;
      line-height: 1.8;
      color: #606266;
    }
  }

  .guide-steps {
    margin-bottom: 24px;

    .steps-title {
      margin: 0 0 12px 0;
      font-size: 15px;
      font-weight: 600;
      color: #303133;
      display: flex;
      align-items: center;
      gap: 8px;

      &::before {
        content: "📋";
        font-size: 16px;
      }
    }

    .steps-list {
      margin: 0;
      padding-left: 24px;

      li {
        margin-bottom: 10px;
        font-size: 14px;
        line-height: 1.8;
        color: #606266;

        &::marker {
          color: #409eff;
          font-weight: 600;
        }

        .external-link {
          color: #409eff;
          text-decoration: none;
          font-weight: 500;

          &:hover {
            text-decoration: underline;
          }
        }
      }
    }
  }

  .guide-tips {
    margin-bottom: 24px;
    padding: 16px;
    background: #fff9e6;
    border-radius: 8px;
    border-left: 4px solid #e6a23c;

    .tips-title {
      margin: 0 0 12px 0;
      font-size: 15px;
      font-weight: 600;
      color: #303133;
    }

    .tips-list {
      margin: 0;
      padding-left: 20px;

      li {
        margin-bottom: 8px;
        font-size: 14px;
        line-height: 1.6;
        color: #606266;

        &:last-child {
          margin-bottom: 0;
        }
      }
    }
  }

  .guide-features {
    margin-bottom: 24px;

    .features-title {
      margin: 0 0 16px 0;
      font-size: 15px;
      font-weight: 600;
      color: #303133;
    }

    .features-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
      gap: 16px;

      .feature-item {
        display: flex;
        gap: 12px;
        padding: 16px;
        background: #f5f7fa;
        border-radius: 8px;
        transition: all 0.3s ease;

        &:hover {
          background: #e4e7ed;
          transform: translateY(-2px);
        }

        .feature-icon {
          font-size: 24px;
          flex-shrink: 0;
        }

        .feature-content {
          flex: 1;

          h5 {
            margin: 0 0 4px 0;
            font-size: 14px;
            font-weight: 600;
            color: #303133;
          }

          p {
            margin: 0;
            font-size: 13px;
            line-height: 1.5;
            color: #909399;
          }
        }
      }
    }
  }

  .guide-batch-operations {
    margin-bottom: 24px;
    padding: 16px;
    background: #f0f9ff;
    border-radius: 8px;
    border-left: 4px solid #409eff;

    .batch-title {
      margin: 0 0 8px 0;
      font-size: 15px;
      font-weight: 600;
      color: #303133;
    }

    .batch-description {
      margin: 0 0 12px 0;
      font-size: 14px;
      line-height: 1.6;
      color: #606266;
    }

    .batch-list {
      margin: 0;
      padding-left: 20px;

      li {
        margin-bottom: 8px;
        font-size: 14px;
        line-height: 1.6;
        color: #606266;

        strong {
          color: #303133;
          font-weight: 600;
        }

        &:last-child {
          margin-bottom: 0;
        }
      }
    }
  }

  .faq-list {
    .faq-item {
      margin-bottom: 24px;
      padding-bottom: 24px;
      border-bottom: 1px solid #e4e7ed;

      &:last-child {
        margin-bottom: 0;
        padding-bottom: 0;
        border-bottom: none;
      }

      .faq-question {
        margin: 0 0 8px 0;
        font-size: 15px;
        font-weight: 600;
        color: #303133;
      }

      .faq-answer {
        margin: 0;
        font-size: 14px;
        line-height: 1.8;
        color: #606266;
      }
    }
  }
}

// 对话框样式
:deep(.el-dialog) {
  .el-form {
    .el-form-item {
      margin-bottom: 16px; // 统一表单项间距

      .el-form-item__label {
        font-size: 13px;
        font-weight: 500;
        color: #606266;
        padding-bottom: 6px;
        line-height: 1.4;
      }

      .el-input-number {
        width: 100%;

        .el-input__inner {
          height: 36px;
          line-height: 36px;
          font-size: 14px;
        }
      }
    }
  }

  .field-hint {
    margin-top: 6px; // 统一提示文本间距
    font-size: 12px;
    color: #909399;
    line-height: 1.5;
    padding-left: 2px;
  }

  .dialog-footer {
    display: flex;
    justify-content: flex-end;
    gap: 12px;

    .el-button {
      height: 36px;
      padding: 8px 15px;
      font-size: 14px;
    }
  }
}

// 测试结果对话框样式
.test-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;

  p {
    margin-top: 16px;
    font-size: 14px;
    color: #606266;
  }
}

.test-success {
  .test-summary {
    margin-bottom: 24px;

    .summary-stats {
      display: flex;
      justify-content: center;
      gap: 32px;
      margin-top: 16px;

      .summary-item {
        display: flex;
        align-items: center;
        gap: 8px;

        .label {
          font-size: 14px;
          color: #606266;
        }

        .value {
          font-size: 16px;
          font-weight: 600;
          color: #303133;
        }
      }
    }
  }

  .test-preview {
    .preview-title {
      margin: 0 0 16px 0;
      font-size: 16px;
      font-weight: 600;
      color: #303133;
    }

    .preview-list {
      max-height: 400px;
      overflow-y: auto;

      .preview-item {
        display: flex;
        gap: 12px;
        padding: 12px;
        margin-bottom: 8px;
        background: #f5f7fa;
        border-radius: 8px;
        transition: background 0.3s ease;

        &:hover {
          background: #e4e7ed;
        }

        .item-rank {
          flex-shrink: 0;
          width: 32px;
          height: 32px;
          display: flex;
          align-items: center;
          justify-content: center;
          background: #409eff;
          color: white;
          border-radius: 6px;
          font-weight: 600;
          font-size: 14px;
        }

        .item-content {
          flex: 1;

          .item-title {
            font-size: 14px;
            color: #303133;
            line-height: 1.6;
            margin-bottom: 4px;
          }

          .item-meta {
            display: flex;
            gap: 16px;
            font-size: 12px;
            color: #909399;

            .meta-item {
              display: flex;
              align-items: center;
              gap: 4px;
            }

            .item-link {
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
}

.test-error {
  .error-message {
    padding: 12px;
    background: #fef0f0;
    border: 1px solid #fde2e2;
    border-radius: 8px;
    color: #f56c6c;
    font-size: 14px;
    line-height: 1.6;
    margin-top: 16px;
  }
}
</style>
