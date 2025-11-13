<template>
  <div class="page-animation-demo">
    <div class="demo-header">
      <h2>页面级动画演示</h2>
      <p>展示各种页面和组件动画效果</p>
    </div>

    <!-- 动画控制面板 -->
    <div class="animation-controls">
      <div class="control-group">
        <label>页面动画:</label>
        <el-button type="primary" size="small" @click="triggerPageLoad">
          页面加载动画
        </el-button>
        <el-button type="success" size="small" @click="triggerPageTransition">
          页面切换动画
        </el-button>
      </div>

      <div class="control-group">
        <label>组件动画:</label>
        <el-select
          v-model="selectedAnimationType"
          size="small"
          style="width: 180px"
        >
          <el-option
            v-for="type in animationTypes"
            :key="type.value"
            :label="type.label"
            :value="type.value"
          />
        </el-select>
        <el-button
          type="warning"
          size="small"
          @click="triggerComponentAnimation"
        >
          播放组件动画
        </el-button>
      </div>

      <div class="control-group">
        <label>批量动画:</label>
        <el-input-number
          v-model="staggerDelay"
          :min="50"
          :max="500"
          :step="50"
          size="small"
          style="width: 120px"
        />
        <span>ms</span>
        <el-button type="info" size="small" @click="triggerStaggerAnimation">
          错开动画
        </el-button>
      </div>

      <div class="control-group">
        <el-button size="small" @click="resetDemo">重置演示</el-button>
        <el-button
          :type="observerEnabled ? 'danger' : 'success'"
          size="small"
          @click="toggleObserver"
        >
          {{ observerEnabled ? "停止" : "启用" }}视口观察
        </el-button>
      </div>
    </div>

    <!-- 页面动画演示区域 -->
    <div class="demo-section">
      <h3>页面级动画</h3>
      <div ref="pageDemo" class="page-demo-container">
        <div class="demo-page" :class="{ 'page-visible': pageVisible }">
          <div class="page-content">
            <h4>模拟页面内容</h4>
            <p>这是一个模拟的页面内容，用于演示页面级动画效果。</p>
            <div class="page-stats">
              <div class="stat-item">
                <span class="stat-number">{{ animatedNumber }}</span>
                <span class="stat-label">动画计数</span>
              </div>
              <div class="stat-item">
                <span class="stat-number"
                  >{{ Math.round(animationProgress) }}%</span
                >
                <span class="stat-label">动画进度</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 组件动画演示区域 -->
    <div class="demo-section">
      <h3>组件入场动画</h3>
      <div class="component-demo-grid">
        <div
          v-for="(item, index) in demoComponents"
          :key="item.id"
          ref="componentItems"
          class="demo-component-item"
          :data-component-id="item.id"
          :style="{ '--delay': index * 100 + 'ms' }"
        >
          <div class="component-icon">
            <i :class="item.icon"></i>
          </div>
          <h4>{{ item.title }}</h4>
          <p>{{ item.description }}</p>
          <div class="component-status" :class="item.status">
            {{ item.statusText }}
          </div>
        </div>
      </div>
    </div>

    <!-- 视口观察演示区域 -->
    <div class="demo-section viewport-demo">
      <h3>视口观察动画</h3>
      <p>滚动页面查看元素进入视口时的动画效果</p>
      <div class="viewport-items">
        <div
          v-for="(item, index) in viewportItems"
          :key="item.id"
          ref="viewportElements"
          class="viewport-item"
          :data-enter-animation="item.animation"
          :data-animation-delay="index * 50"
        >
          <div class="viewport-content">
            <h4>{{ item.title }}</h4>
            <p>{{ item.description }}</p>
            <div class="animation-type">动画类型: {{ item.animationName }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 动画性能监控 -->
    <div class="demo-section">
      <h3>动画性能监控</h3>
      <div class="performance-metrics">
        <div class="metric-item">
          <span class="metric-label">活跃动画:</span>
          <span class="metric-value">{{
            performanceMetrics.activeAnimations
          }}</span>
        </div>
        <div class="metric-item">
          <span class="metric-label">平均FPS:</span>
          <span class="metric-value">{{ performanceMetrics.averageFPS }}</span>
        </div>
        <div class="metric-item">
          <span class="metric-label">动画质量:</span>
          <span class="metric-value">{{
            performanceMetrics.animationQuality
          }}</span>
        </div>
        <div class="metric-item">
          <span class="metric-label">性能模式:</span>
          <span class="metric-value">{{
            performanceMetrics.performanceMode ? "启用" : "禁用"
          }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, onMounted, onUnmounted, nextTick } from "vue";
import {
  pageAnimations,
  globalPageAnimationManager,
} from "@/utils/page-animations.js";
import { globalAnimationConfig, animate } from "@/config/animation.js";

export default {
  name: "PageAnimationDemo",
  setup() {
    // 响应式数据
    const pageDemo = ref(null);
    const componentItems = ref([]);
    const viewportElements = ref([]);
    const pageVisible = ref(true);
    const observerEnabled = ref(true);
    const selectedAnimationType = ref("COMPONENT_ENTER_BOTTOM");
    const staggerDelay = ref(100);
    const animatedNumber = ref(0);
    const animationProgress = ref(0);

    // 性能监控数据
    const performanceMetrics = reactive({
      activeAnimations: 0,
      averageFPS: 60,
      animationQuality: "high",
      performanceMode: false,
    });

    // 动画类型选项
    const animationTypes = [
      { label: "从下入场", value: "COMPONENT_ENTER_BOTTOM" },
      { label: "从上入场", value: "COMPONENT_ENTER_TOP" },
      { label: "从左入场", value: "COMPONENT_ENTER_LEFT" },
      { label: "从右入场", value: "COMPONENT_ENTER_RIGHT" },
      { label: "缩放入场", value: "COMPONENT_SCALE_IN" },
      { label: "旋转入场", value: "COMPONENT_ROTATE_IN" },
    ];

    // 演示组件数据
    const demoComponents = reactive([
      {
        id: "comp-1",
        title: "统计卡片",
        description: "显示关键数据指标",
        icon: "el-icon-data-line",
        status: "active",
        statusText: "活跃",
      },
      {
        id: "comp-2",
        title: "平台选择",
        description: "选择发布平台",
        icon: "el-icon-platform-eleme",
        status: "pending",
        statusText: "待配置",
      },
      {
        id: "comp-3",
        title: "内容预览",
        description: "预览发布内容",
        icon: "el-icon-document",
        status: "active",
        statusText: "已准备",
      },
      {
        id: "comp-4",
        title: "发布进度",
        description: "跟踪发布状态",
        icon: "el-icon-loading",
        status: "processing",
        statusText: "处理中",
      },
      {
        id: "comp-5",
        title: "历史记录",
        description: "查看发布历史",
        icon: "el-icon-time",
        status: "active",
        statusText: "可用",
      },
      {
        id: "comp-6",
        title: "设置选项",
        description: "配置发布参数",
        icon: "el-icon-setting",
        status: "inactive",
        statusText: "未配置",
      },
    ]);

    // 视口观察演示数据
    const viewportItems = reactive([
      {
        id: "viewport-1",
        title: "从下方滑入",
        description: "元素从页面下方滑入视口",
        animation: "COMPONENT_ENTER_BOTTOM",
        animationName: "底部入场",
      },
      {
        id: "viewport-2",
        title: "从左侧滑入",
        description: "元素从页面左侧滑入视口",
        animation: "COMPONENT_ENTER_LEFT",
        animationName: "左侧入场",
      },
      {
        id: "viewport-3",
        title: "缩放入场",
        description: "元素以缩放效果进入视口",
        animation: "COMPONENT_SCALE_IN",
        animationName: "缩放入场",
      },
      {
        id: "viewport-4",
        title: "旋转入场",
        description: "元素以旋转效果进入视口",
        animation: "COMPONENT_ROTATE_IN",
        animationName: "旋转入场",
      },
      {
        id: "viewport-5",
        title: "从右侧滑入",
        description: "元素从页面右侧滑入视口",
        animation: "COMPONENT_ENTER_RIGHT",
        animationName: "右侧入场",
      },
    ]);

    // 性能监控定时器
    let performanceTimer = null;

    // 更新性能指标
    const updatePerformanceMetrics = () => {
      const config = globalAnimationConfig.getConfig();
      performanceMetrics.activeAnimations = config.activeAnimations;
      performanceMetrics.averageFPS = config.averageFPS;
      performanceMetrics.animationQuality = config.animationQuality;
      performanceMetrics.performanceMode = config.performanceMode;
    };

    // 触发页面加载动画
    const triggerPageLoad = async () => {
      if (!pageDemo.value) return;

      pageVisible.value = false;
      await nextTick();

      // 重置数字和进度
      animatedNumber.value = 0;
      animationProgress.value = 0;

      // 执行页面加载动画
      await pageAnimations.loadPage(pageDemo.value.querySelector(".demo-page"));

      pageVisible.value = true;

      // 启动数字动画
      animate.countUp(
        { textContent: animatedNumber.value },
        0,
        1234,
        globalAnimationConfig.getDuration("SLOWER"),
      );

      // 启动进度动画
      const startTime = performance.now();
      const duration = globalAnimationConfig.getDuration("SLOWER");

      const updateProgress = (currentTime) => {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1) * 100;
        animationProgress.value = progress;

        if (progress < 100) {
          requestAnimationFrame(updateProgress);
        }
      };

      requestAnimationFrame(updateProgress);
    };

    // 触发页面切换动画
    const triggerPageTransition = async () => {
      if (!pageDemo.value) return;

      const currentPage = pageDemo.value.querySelector(".demo-page");

      // 创建新页面元素
      const newPage = currentPage.cloneNode(true);
      newPage.querySelector("h4").textContent = "新页面内容";
      newPage.querySelector("p").textContent =
        "这是切换后的新页面内容，演示页面过渡动画效果。";

      pageDemo.value.appendChild(newPage);

      // 执行页面切换动画
      await pageAnimations.transitionPage(currentPage, newPage);

      // 移除旧页面
      currentPage.remove();
    };

    // 触发组件动画
    const triggerComponentAnimation = async () => {
      if (!componentItems.value.length) return;

      // 重置所有组件状态
      componentItems.value.forEach((item) => {
        globalPageAnimationManager.state.loadedComponents.delete(
          item.dataset.componentId || item.id,
        );
      });

      // 随机选择一个组件播放动画
      const randomIndex = Math.floor(
        Math.random() * componentItems.value.length,
      );
      const selectedComponent = componentItems.value[randomIndex];

      await pageAnimations.enterComponent(
        selectedComponent,
        selectedAnimationType.value,
      );
    };

    // 触发错开动画
    const triggerStaggerAnimation = async () => {
      if (!componentItems.value.length) return;

      // 重置所有组件状态
      componentItems.value.forEach((item) => {
        globalPageAnimationManager.state.loadedComponents.delete(
          item.dataset.componentId || item.id,
        );
      });

      await pageAnimations.staggerComponents(
        componentItems.value,
        selectedAnimationType.value,
        staggerDelay.value,
      );
    };

    // 切换视口观察器
    const toggleObserver = () => {
      if (observerEnabled.value) {
        globalPageAnimationManager.stopObserving();
        observerEnabled.value = false;
      } else {
        setupViewportObserver();
        observerEnabled.value = true;
      }
    };

    // 设置视口观察器
    const setupViewportObserver = () => {
      if (!viewportElements.value.length) return;

      viewportElements.value.forEach((element, index) => {
        const animationType = element.dataset.enterAnimation;
        const delay = parseInt(element.dataset.animationDelay) || 0;

        // 重置组件状态
        globalPageAnimationManager.state.loadedComponents.delete(
          element.dataset.componentId || element.id || `viewport-${index}`,
        );

        pageAnimations.observe(element, animationType, delay);
      });
    };

    // 重置演示
    const resetDemo = () => {
      // 重置页面状态
      pageAnimations.reset();

      // 重置数字和进度
      animatedNumber.value = 0;
      animationProgress.value = 0;
      pageVisible.value = true;

      // 重新设置视口观察器
      if (observerEnabled.value) {
        setupViewportObserver();
      }
    };

    // 组件挂载
    onMounted(async () => {
      await nextTick();

      // 启动性能监控
      performanceTimer = setInterval(updatePerformanceMetrics, 1000);

      // 设置视口观察器
      setupViewportObserver();

      // 初始页面加载动画
      setTimeout(() => {
        triggerPageLoad();
      }, 500);
    });

    // 组件卸载
    onUnmounted(() => {
      if (performanceTimer) {
        clearInterval(performanceTimer);
      }
      globalPageAnimationManager.stopObserving();
    });

    return {
      // 模板引用
      pageDemo,
      componentItems,
      viewportElements,

      // 响应式数据
      pageVisible,
      observerEnabled,
      selectedAnimationType,
      staggerDelay,
      animatedNumber,
      animationProgress,
      performanceMetrics,

      // 静态数据
      animationTypes,
      demoComponents,
      viewportItems,

      // 方法
      triggerPageLoad,
      triggerPageTransition,
      triggerComponentAnimation,
      triggerStaggerAnimation,
      toggleObserver,
      resetDemo,
    };
  },
};
</script>

<style scoped>
.page-animation-demo {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.demo-header {
  text-align: center;
  margin-bottom: 30px;
}

.demo-header h2 {
  color: var(--primary-color, #667eea);
  margin-bottom: 10px;
}

.demo-header p {
  color: var(--text-secondary, #666);
  font-size: 14px;
}

.animation-controls {
  background: var(--bg-secondary, #f8f9fa);
  padding: 20px;
  border-radius: 12px;
  margin-bottom: 30px;
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  align-items: center;
}

.control-group {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.control-group label {
  font-weight: 500;
  color: var(--text-primary, #333);
  min-width: 80px;
}

.demo-section {
  margin-bottom: 40px;
}

.demo-section h3 {
  color: var(--text-primary, #333);
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 2px solid var(--primary-color, #667eea);
}

.page-demo-container {
  height: 300px;
  border: 2px dashed var(--border-color, #ddd);
  border-radius: 12px;
  position: relative;
  overflow: hidden;
}

.demo-page {
  width: 100%;
  height: 100%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  position: absolute;
  top: 0;
  left: 0;
}

.page-content {
  text-align: center;
  padding: 20px;
}

.page-content h4 {
  margin-bottom: 10px;
  font-size: 24px;
}

.page-content p {
  margin-bottom: 20px;
  opacity: 0.9;
}

.page-stats {
  display: flex;
  gap: 30px;
  justify-content: center;
}

.stat-item {
  text-align: center;
}

.stat-number {
  display: block;
  font-size: 28px;
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 12px;
  opacity: 0.8;
}

.component-demo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.demo-component-item {
  background: var(--bg-primary, white);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 12px;
  padding: 20px;
  text-align: center;
  transition: all var(--duration-normal, 300ms) var(--easing-smooth, ease);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.demo-component-item:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
}

.component-icon {
  font-size: 32px;
  color: var(--primary-color, #667eea);
  margin-bottom: 15px;
}

.demo-component-item h4 {
  margin-bottom: 10px;
  color: var(--text-primary, #333);
}

.demo-component-item p {
  color: var(--text-secondary, #666);
  font-size: 14px;
  margin-bottom: 15px;
}

.component-status {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.component-status.active {
  background: #e8f5e8;
  color: #52c41a;
}

.component-status.pending {
  background: #fff7e6;
  color: #fa8c16;
}

.component-status.processing {
  background: #e6f7ff;
  color: #1890ff;
}

.component-status.inactive {
  background: #f5f5f5;
  color: #999;
}

.viewport-demo {
  min-height: 800px;
}

.viewport-items {
  display: flex;
  flex-direction: column;
  gap: 100px;
  margin-top: 50px;
}

.viewport-item {
  background: var(--bg-primary, white);
  border: 1px solid var(--border-color, #ddd);
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.viewport-content h4 {
  color: var(--text-primary, #333);
  margin-bottom: 10px;
}

.viewport-content p {
  color: var(--text-secondary, #666);
  margin-bottom: 15px;
}

.animation-type {
  font-size: 12px;
  color: var(--primary-color, #667eea);
  font-weight: 500;
}

.performance-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
  background: var(--bg-secondary, #f8f9fa);
  padding: 20px;
  border-radius: 12px;
}

.metric-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px;
  background: var(--bg-primary, white);
  border-radius: 8px;
}

.metric-label {
  font-weight: 500;
  color: var(--text-primary, #333);
}

.metric-value {
  font-weight: bold;
  color: var(--primary-color, #667eea);
}

@media (max-width: 768px) {
  .animation-controls {
    flex-direction: column;
    align-items: stretch;
  }

  .control-group {
    justify-content: center;
  }

  .component-demo-grid {
    grid-template-columns: 1fr;
  }

  .page-stats {
    flex-direction: column;
    gap: 15px;
  }

  .performance-metrics {
    grid-template-columns: 1fr;
  }
}
</style>
