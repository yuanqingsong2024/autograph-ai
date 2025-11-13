<template>
  <div class="micro-interaction-demo">
    <div class="demo-header">
      <h2>微交互动画演示</h2>
      <p>展示各种按钮、表单和状态变化的微交互动画效果</p>
    </div>

    <!-- 按钮交互演示 -->
    <div class="demo-section">
      <h3>按钮交互动画</h3>
      <div class="button-demo-grid">
        <div class="button-group">
          <h4>基础按钮</h4>
          <div class="button-row">
            <el-button type="primary" @click="handleButtonClick">
              <el-icon><Check /></el-icon>
              主要按钮
            </el-button>
            <el-button type="success" @click="handleButtonClick">
              <el-icon><Upload /></el-icon>
              成功按钮
            </el-button>
            <el-button type="warning" @click="handleButtonClick">
              <el-icon><Warning /></el-icon>
              警告按钮
            </el-button>
            <el-button type="danger" @click="handleButtonClick">
              <el-icon><Delete /></el-icon>
              危险按钮
            </el-button>
          </div>
        </div>

        <div class="button-group">
          <h4>图标按钮</h4>
          <div class="button-row">
            <el-button circle @click="handleIconClick">
              <el-icon><Star /></el-icon>
            </el-button>
            <el-button circle @click="handleIconClick">
              <el-icon><Star /></el-icon>
            </el-button>
            <el-button circle @click="handleIconClick">
              <el-icon><Share /></el-icon>
            </el-button>
            <el-button circle @click="handleIconClick">
              <el-icon><Download /></el-icon>
            </el-button>
          </div>
        </div>

        <div class="button-group">
          <h4>加载状态</h4>
          <div class="button-row">
            <el-button :loading="loading1" @click="toggleLoading1">
              {{ loading1 ? "加载中..." : "开始加载" }}
            </el-button>
            <el-button
              :loading="loading2"
              type="primary"
              @click="toggleLoading2"
            >
              {{ loading2 ? "处理中..." : "处理数据" }}
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 卡片交互演示 -->
    <div class="demo-section">
      <h3>卡片交互动画</h3>
      <div class="card-demo-grid">
        <div
          v-for="(card, index) in demoCards"
          :key="card.id"
          class="demo-card"
          @click="handleCardClick(card)"
        >
          <div class="card-header">
            <div class="card-icon" :style="{ color: card.color }">
              <el-icon>
                <component :is="card.icon" />
              </el-icon>
            </div>
            <div class="card-status" :class="card.status">
              {{ card.statusText }}
            </div>
          </div>
          <div class="card-body">
            <h4>{{ card.title }}</h4>
            <p>{{ card.description }}</p>
            <div class="card-stats">
              <span class="stat-item">
                <el-icon><View /></el-icon>
                {{ card.views }}
              </span>
              <span class="stat-item">
                <el-icon><Star /></el-icon>
                {{ card.likes }}
              </span>
            </div>
          </div>
          <div class="card-footer">
            <el-button
              size="small"
              text
              @click.stop="handleCardAction(card, 'edit')"
            >
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button
              size="small"
              text
              @click.stop="handleCardAction(card, 'share')"
            >
              <el-icon><Share /></el-icon>
              分享
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 表单交互演示 -->
    <div class="demo-section">
      <h3>表单交互动画</h3>
      <div class="form-demo-container">
        <el-form :model="demoForm" label-width="120px" class="demo-form">
          <el-form-item label="用户名">
            <el-input
              v-model="demoForm.username"
              placeholder="请输入用户名"
              @focus="handleInputFocus"
              @blur="handleInputBlur"
            >
              <template #prefix>
                <el-icon><User /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="邮箱">
            <el-input
              v-model="demoForm.email"
              placeholder="请输入邮箱地址"
              @focus="handleInputFocus"
              @blur="handleInputBlur"
            >
              <template #prefix>
                <el-icon><Message /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="选择平台">
            <el-select
              v-model="demoForm.platform"
              placeholder="请选择平台"
              @focus="handleSelectFocus"
              @blur="handleSelectBlur"
            >
              <el-option label="微信公众号" value="wechat" />
              <el-option label="微博" value="weibo" />
              <el-option label="知乎" value="zhihu" />
              <el-option label="抖音" value="douyin" />
            </el-select>
          </el-form-item>

          <el-form-item label="内容描述">
            <el-input
              v-model="demoForm.description"
              type="textarea"
              :rows="3"
              placeholder="请输入内容描述"
              @focus="handleTextareaFocus"
              @blur="handleTextareaBlur"
            />
          </el-form-item>

          <el-form-item label="发布选项">
            <el-checkbox-group v-model="demoForm.options">
              <el-checkbox label="auto" @change="handleCheckboxChange"
                >自动优化</el-checkbox
              >
              <el-checkbox label="watermark" @change="handleCheckboxChange"
                >添加水印</el-checkbox
              >
              <el-checkbox label="comments" @change="handleCheckboxChange"
                >开启评论</el-checkbox
              >
            </el-checkbox-group>
          </el-form-item>

          <el-form-item>
            <el-button type="primary" @click="handleFormSubmit">
              <el-icon><Check /></el-icon>
              提交表单
            </el-button>
            <el-button @click="handleFormReset">
              <el-icon><Refresh /></el-icon>
              重置表单
            </el-button>
          </el-form-item>
        </el-form>
      </div>
    </div>

    <!-- 状态变化演示 -->
    <div class="demo-section">
      <h3>状态变化动画</h3>
      <div class="status-demo-container">
        <div class="status-group">
          <h4>成功状态</h4>
          <div class="status-items">
            <div ref="successStatus" class="status-item">
              <el-icon class="status-icon success"><SuccessFilled /></el-icon>
              <span class="status-text">操作成功</span>
              <el-button size="small" @click="triggerSuccessAnimation"
                >触发动画</el-button
              >
            </div>
          </div>
        </div>

        <div class="status-group">
          <h4>错误状态</h4>
          <div class="status-items">
            <div ref="errorStatus" class="status-item">
              <el-icon class="status-icon error"><CircleCloseFilled /></el-icon>
              <span class="status-text">操作失败</span>
              <el-button size="small" @click="triggerErrorAnimation"
                >触发动画</el-button
              >
            </div>
          </div>
        </div>

        <div class="status-group">
          <h4>警告状态</h4>
          <div class="status-items">
            <div ref="warningStatus" class="status-item">
              <el-icon class="status-icon warning"><Warning /></el-icon>
              <span class="status-text">注意事项</span>
              <el-button size="small" @click="triggerWarningAnimation"
                >触发动画</el-button
              >
            </div>
          </div>
        </div>

        <div class="status-group">
          <h4>加载状态</h4>
          <div class="status-items">
            <div ref="loadingStatus" class="status-item">
              <el-icon class="status-icon loading"><Loading /></el-icon>
              <span class="status-text">{{ loadingText }}</span>
              <el-button size="small" @click="toggleLoadingStatus">
                {{ isLoadingActive ? "停止加载" : "开始加载" }}
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 图标动画演示 -->
    <div class="demo-section">
      <h3>图标动画效果</h3>
      <div class="icon-demo-container">
        <div class="icon-group">
          <h4>弹跳动画</h4>
          <div class="icon-items">
            <div
              v-for="icon in bounceIcons"
              :key="icon.name"
              class="icon-item"
              @click="triggerIconBounce($event.currentTarget)"
            >
              <el-icon class="demo-icon" :style="{ color: icon.color }">
                <component :is="icon.component" />
              </el-icon>
              <span class="icon-label">{{ icon.name }}</span>
            </div>
          </div>
        </div>

        <div class="icon-group">
          <h4>旋转动画</h4>
          <div class="icon-items">
            <div
              v-for="icon in spinIcons"
              :key="icon.name"
              class="icon-item"
              @click="triggerIconSpin($event.currentTarget)"
            >
              <el-icon class="demo-icon" :style="{ color: icon.color }">
                <component :is="icon.component" />
              </el-icon>
              <span class="icon-label">{{ icon.name }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 波纹效果演示 -->
    <div class="demo-section">
      <h3>波纹效果演示</h3>
      <div class="ripple-demo-container">
        <div class="ripple-buttons">
          <button class="ripple-btn primary" @click="handleRippleClick">
            主要按钮
          </button>
          <button class="ripple-btn success" @click="handleRippleClick">
            成功按钮
          </button>
          <button class="ripple-btn warning" @click="handleRippleClick">
            警告按钮
          </button>
          <button class="ripple-btn danger" @click="handleRippleClick">
            危险按钮
          </button>
        </div>

        <div class="ripple-cards">
          <div
            v-for="(item, index) in rippleCards"
            :key="index"
            class="ripple-card"
            @click="handleRippleClick"
          >
            <div class="ripple-card-content">
              <h4>{{ item.title }}</h4>
              <p>{{ item.description }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 交互统计 -->
    <div class="demo-section">
      <h3>交互统计</h3>
      <div class="interaction-stats">
        <div class="stat-card">
          <div class="stat-number">{{ interactionStats.buttonClicks }}</div>
          <div class="stat-label">按钮点击</div>
        </div>
        <div class="stat-card">
          <div class="stat-number">{{ interactionStats.cardClicks }}</div>
          <div class="stat-label">卡片点击</div>
        </div>
        <div class="stat-card">
          <div class="stat-number">{{ interactionStats.inputFocuses }}</div>
          <div class="stat-label">输入聚焦</div>
        </div>
        <div class="stat-card">
          <div class="stat-number">{{ interactionStats.statusChanges }}</div>
          <div class="stat-label">状态变化</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, onMounted, onUnmounted } from "vue";
import {
  Check,
  Upload,
  Warning,
  Delete,
  Star,
  Share,
  Download,
  View,
  Edit,
  User,
  Message,
  SuccessFilled,
  CircleCloseFilled,
  Loading,
  Refresh,
  Setting,
  DataAnalysis,
  Calendar,
  Platform,
} from "@element-plus/icons-vue";
import {
  microInteractions,
  globalMicroInteractionManager,
  useMicroInteractions,
} from "@/utils/micro-interactions.js";
import { ElMessage } from "element-plus";

export default {
  name: "MicroInteractionDemo",
  components: {
    Check,
    Upload,
    Warning,
    Delete,
    Star,
    Share,
    Download,
    View,
    Edit,
    User,
    Message,
    SuccessFilled,
    CircleCloseFilled,
    Loading,
    Refresh,
    Setting,
    DataAnalysis,
    Calendar,
    Platform,
  },
  setup() {
    // 响应式数据
    const loading1 = ref(false);
    const loading2 = ref(false);
    const isLoadingActive = ref(false);
    const loadingText = ref("等待中...");
    const loadingAnimationId = ref(null);

    // 表单数据
    const demoForm = reactive({
      username: "",
      email: "",
      platform: "",
      description: "",
      options: [],
    });

    // 交互统计
    const interactionStats = reactive({
      buttonClicks: 0,
      cardClicks: 0,
      inputFocuses: 0,
      statusChanges: 0,
    });

    // 模板引用
    const successStatus = ref(null);
    const errorStatus = ref(null);
    const warningStatus = ref(null);
    const loadingStatus = ref(null);

    // 演示卡片数据
    const demoCards = reactive([
      {
        id: 1,
        title: "内容创作",
        description: "使用AI技术生成高质量内容",
        icon: "Edit",
        color: "#667eea",
        status: "active",
        statusText: "活跃",
        views: 1234,
        likes: 89,
      },
      {
        id: 2,
        title: "平台发布",
        description: "一键发布到多个社交平台",
        icon: "Upload",
        color: "#52c41a",
        status: "success",
        statusText: "成功",
        views: 2345,
        likes: 156,
      },
      {
        id: 3,
        title: "数据分析",
        description: "深入分析内容表现和用户反馈",
        icon: "DataAnalysis",
        color: "#fa8c16",
        status: "warning",
        statusText: "待优化",
        views: 987,
        likes: 45,
      },
      {
        id: 4,
        title: "用户管理",
        description: "管理用户账号和权限设置",
        icon: "User",
        color: "#722ed1",
        status: "inactive",
        statusText: "未激活",
        views: 567,
        likes: 23,
      },
    ]);

    // 图标动画数据
    const bounceIcons = [
      { name: "收藏", component: "Star", color: "#fadb14" },
      { name: "喜欢", component: "Star", color: "#f5222d" },
      { name: "分享", component: "Share", color: "#1890ff" },
      { name: "下载", component: "Download", color: "#52c41a" },
    ];

    const spinIcons = [
      { name: "设置", component: "Setting", color: "#8c8c8c" },
      { name: "刷新", component: "Refresh", color: "#1890ff" },
      { name: "加载", component: "Loading", color: "#722ed1" },
      { name: "平台", component: "Platform", color: "#fa541c" },
    ];

    // 波纹卡片数据
    const rippleCards = [
      { title: "波纹卡片 1", description: "点击查看波纹效果" },
      { title: "波纹卡片 2", description: "点击查看波纹效果" },
      { title: "波纹卡片 3", description: "点击查看波纹效果" },
      { title: "波纹卡片 4", description: "点击查看波纹效果" },
    ];

    // 微交互工具
    const { microInteractions: microUtils } = useMicroInteractions();

    // 按钮点击处理
    const handleButtonClick = (event) => {
      interactionStats.buttonClicks++;
      // 微交互动画会自动触发
      ElMessage.success("按钮点击动画已触发");
    };

    // 图标按钮点击处理
    const handleIconClick = (event) => {
      interactionStats.buttonClicks++;
      const icon = event.currentTarget.querySelector(".el-icon");
      if (icon) {
        microUtils.iconBounce(icon);
      }
    };

    // 卡片点击处理
    const handleCardClick = (card) => {
      interactionStats.cardClicks++;
      ElMessage.info(`点击了卡片: ${card.title}`);
    };

    // 卡片操作处理
    const handleCardAction = (card, action) => {
      ElMessage.success(
        `${action === "edit" ? "编辑" : "分享"}: ${card.title}`,
      );
    };

    // 输入框聚焦处理
    const handleInputFocus = (event) => {
      interactionStats.inputFocuses++;
      // 微交互动画会自动触发
    };

    const handleInputBlur = (event) => {
      // 微交互动画会自动触发
    };

    // 选择框聚焦处理
    const handleSelectFocus = (event) => {
      interactionStats.inputFocuses++;
    };

    const handleSelectBlur = (event) => {
      // 处理选择框失焦
    };

    // 文本域聚焦处理
    const handleTextareaFocus = (event) => {
      interactionStats.inputFocuses++;
    };

    const handleTextareaBlur = (event) => {
      // 处理文本域失焦
    };

    // 复选框变化处理
    const handleCheckboxChange = (value) => {
      ElMessage.info(`选项变化: ${value}`);
    };

    // 表单提交处理
    const handleFormSubmit = () => {
      ElMessage.success("表单提交成功");
    };

    // 表单重置处理
    const handleFormReset = () => {
      Object.keys(demoForm).forEach((key) => {
        if (Array.isArray(demoForm[key])) {
          demoForm[key] = [];
        } else {
          demoForm[key] = "";
        }
      });
      ElMessage.info("表单已重置");
    };

    // 加载状态切换
    const toggleLoading1 = () => {
      loading1.value = !loading1.value;
      setTimeout(() => {
        loading1.value = false;
      }, 3000);
    };

    const toggleLoading2 = () => {
      loading2.value = !loading2.value;
      setTimeout(() => {
        loading2.value = false;
      }, 2000);
    };

    // 状态动画触发
    const triggerSuccessAnimation = () => {
      if (successStatus.value) {
        microUtils.statusSuccess(successStatus.value);
        interactionStats.statusChanges++;
      }
    };

    const triggerErrorAnimation = () => {
      if (errorStatus.value) {
        microUtils.statusError(errorStatus.value);
        interactionStats.statusChanges++;
      }
    };

    const triggerWarningAnimation = () => {
      if (warningStatus.value) {
        microUtils.statusWarning(warningStatus.value);
        interactionStats.statusChanges++;
      }
    };

    const toggleLoadingStatus = () => {
      if (isLoadingActive.value) {
        // 停止加载动画
        if (loadingAnimationId.value) {
          microUtils.stopLoading(loadingAnimationId.value);
          loadingAnimationId.value = null;
        }
        isLoadingActive.value = false;
        loadingText.value = "等待中...";
      } else {
        // 开始加载动画
        if (loadingStatus.value) {
          loadingAnimationId.value = microUtils.startLoading(
            loadingStatus.value,
          );
          isLoadingActive.value = true;
          loadingText.value = "加载中...";
          interactionStats.statusChanges++;
        }
      }
    };

    // 图标动画触发
    const triggerIconBounce = (element) => {
      const icon = element.querySelector(".demo-icon");
      if (icon) {
        microUtils.iconBounce(icon);
      }
    };

    const triggerIconSpin = (element) => {
      const icon = element.querySelector(".demo-icon");
      if (icon) {
        microUtils.iconSpin(icon);
      }
    };

    // 波纹效果处理
    const handleRippleClick = (event) => {
      // 波纹效果会自动触发
      ElMessage.success("波纹效果已触发");
    };

    // 组件挂载
    onMounted(() => {
      // 设置批量微交互
      microUtils.setupBatch(".demo-card", {
        hoverAnimation: "CARD_HOVER",
        clickAnimation: "CARD_CLICK",
        enableRipple: true,
      });

      microUtils.setupBatch(".ripple-btn", {
        enableRipple: true,
      });

      microUtils.setupBatch(".ripple-card", {
        hoverAnimation: "CARD_HOVER",
        enableRipple: true,
      });
    });

    // 组件卸载
    onUnmounted(() => {
      // 清理加载动画
      if (loadingAnimationId.value) {
        microUtils.stopLoading(loadingAnimationId.value);
      }
    });

    return {
      // 响应式数据
      loading1,
      loading2,
      isLoadingActive,
      loadingText,
      demoForm,
      interactionStats,

      // 模板引用
      successStatus,
      errorStatus,
      warningStatus,
      loadingStatus,

      // 静态数据
      demoCards,
      bounceIcons,
      spinIcons,
      rippleCards,

      // 方法
      handleButtonClick,
      handleIconClick,
      handleCardClick,
      handleCardAction,
      handleInputFocus,
      handleInputBlur,
      handleSelectFocus,
      handleSelectBlur,
      handleTextareaFocus,
      handleTextareaBlur,
      handleCheckboxChange,
      handleFormSubmit,
      handleFormReset,
      toggleLoading1,
      toggleLoading2,
      triggerSuccessAnimation,
      triggerErrorAnimation,
      triggerWarningAnimation,
      toggleLoadingStatus,
      triggerIconBounce,
      triggerIconSpin,
      handleRippleClick,
    };
  },
};
</script>

<style scoped>
.micro-interaction-demo {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.demo-header {
  text-align: center;
  margin-bottom: 40px;
}

.demo-header h2 {
  color: var(--primary-color, #667eea);
  margin-bottom: 10px;
}

.demo-header p {
  color: var(--text-secondary, #666);
  font-size: 14px;
}

.demo-section {
  margin-bottom: 50px;
}

.demo-section h3 {
  color: var(--text-primary, #333);
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 2px solid var(--primary-color, #667eea);
}

/* 按钮演示样式 */
.button-demo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 30px;
}

.button-group h4 {
  color: var(--text-primary, #333);
  margin-bottom: 15px;
}

.button-row {
  display: flex;
  gap: 15px;
  flex-wrap: wrap;
}

/* 卡片演示样式 */
.card-demo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 20px;
}

.demo-card {
  background: var(--bg-primary, white);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all var(--duration-normal, 300ms) var(--easing-smooth, ease);
  position: relative;
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.card-icon {
  font-size: 24px;
}

.card-status {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.card-status.active {
  background: #e8f5e8;
  color: #52c41a;
}

.card-status.success {
  background: #e6f7ff;
  color: #1890ff;
}

.card-status.warning {
  background: #fff7e6;
  color: #fa8c16;
}

.card-status.inactive {
  background: #f5f5f5;
  color: #999;
}

.card-body h4 {
  color: var(--text-primary, #333);
  margin-bottom: 8px;
}

.card-body p {
  color: var(--text-secondary, #666);
  font-size: 14px;
  margin-bottom: 15px;
}

.card-stats {
  display: flex;
  gap: 15px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary, #666);
}

.card-footer {
  display: flex;
  gap: 10px;
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid var(--border-color, #f0f0f0);
}

/* 表单演示样式 */
.form-demo-container {
  background: var(--bg-secondary, #f8f9fa);
  padding: 30px;
  border-radius: 12px;
}

.demo-form {
  max-width: 600px;
}

/* 状态演示样式 */
.status-demo-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 30px;
}

.status-group h4 {
  color: var(--text-primary, #333);
  margin-bottom: 15px;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 15px;
  background: var(--bg-primary, white);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 8px;
}

.status-icon {
  font-size: 20px;
}

.status-icon.success {
  color: var(--success-color, #52c41a);
}

.status-icon.error {
  color: var(--error-color, #ff4d4f);
}

.status-icon.warning {
  color: var(--warning-color, #fa8c16);
}

.status-icon.loading {
  color: var(--primary-color, #1890ff);
}

.status-text {
  flex: 1;
  color: var(--text-primary, #333);
}

/* 图标演示样式 */
.icon-demo-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 30px;
}

.icon-group h4 {
  color: var(--text-primary, #333);
  margin-bottom: 15px;
}

.icon-items {
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
}

.icon-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 15px;
  background: var(--bg-primary, white);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 8px;
  cursor: pointer;
  transition: all var(--duration-normal, 300ms) var(--easing-smooth, ease);
}

.icon-item:hover {
  background: var(--bg-secondary, #f8f9fa);
}

.demo-icon {
  font-size: 24px;
}

.icon-label {
  font-size: 12px;
  color: var(--text-secondary, #666);
}

/* 波纹演示样式 */
.ripple-demo-container {
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.ripple-buttons {
  display: flex;
  gap: 15px;
  flex-wrap: wrap;
}

.ripple-btn {
  padding: 12px 24px;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: all var(--duration-normal, 300ms) var(--easing-smooth, ease);
}

.ripple-btn.primary {
  background: var(--primary-color, #667eea);
  color: white;
}

.ripple-btn.success {
  background: var(--success-color, #52c41a);
  color: white;
}

.ripple-btn.warning {
  background: var(--warning-color, #fa8c16);
  color: white;
}

.ripple-btn.danger {
  background: var(--error-color, #ff4d4f);
  color: white;
}

.ripple-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
}

.ripple-card {
  background: var(--bg-primary, white);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 8px;
  padding: 20px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: all var(--duration-normal, 300ms) var(--easing-smooth, ease);
}

.ripple-card-content h4 {
  color: var(--text-primary, #333);
  margin-bottom: 8px;
}

.ripple-card-content p {
  color: var(--text-secondary, #666);
  font-size: 14px;
}

/* 交互统计样式 */
.interaction-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 20px;
}

.stat-card {
  background: var(--bg-primary, white);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 8px;
  padding: 20px;
  text-align: center;
}

.stat-number {
  font-size: 32px;
  font-weight: bold;
  color: var(--primary-color, #667eea);
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: var(--text-secondary, #666);
}

/* 波纹效果样式 */
:deep(.micro-ripple-effect) {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.6);
  transform: scale(0);
  pointer-events: none;
  z-index: 1000;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .button-demo-grid,
  .card-demo-grid,
  .status-demo-container,
  .icon-demo-container {
    grid-template-columns: 1fr;
  }

  .button-row {
    justify-content: center;
  }

  .ripple-buttons {
    justify-content: center;
  }

  .icon-items {
    justify-content: center;
  }
}
</style>
