<template>
  <!-- 需求 8.3: 独立页面返回创作中心入口 -->
  <transition name="slide-fade">
    <div v-if="visible" class="return-to-creation-center">
      <div class="return-content">
        <el-icon class="return-icon"><Back /></el-icon>
        <span class="return-text">{{ message }}</span>
        <el-button
          type="primary"
          size="small"
          class="return-btn"
          @click="handleReturn"
        >
          <el-icon><HomeFilled /></el-icon>
          返回创作中心继续
        </el-button>
        <el-button text size="small" @click="handleDismiss">
          留在此页面
        </el-button>
      </div>
    </div>
  </transition>
</template>

<script setup>
/**
 * ReturnToCreationCenter - 返回创作中心入口组件
 *
 * 需求 8.3: 在独立页面添加"返回创作中心继续"按钮
 * 支持携带当前操作结果返回
 *
 * @component
 */
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { Back, HomeFilled } from "@element-plus/icons-vue";
import { useWorkflowStore } from "@/stores/workflow";
import { ElMessage } from "element-plus";

const props = defineProps({
  // 当前页面标识
  sourcePage: {
    type: String,
    required: true,
    validator: (value) =>
      ["data-collection", "ai-generation", "publishing"].includes(value),
  },
  // 是否显示（可由父组件控制）
  show: {
    type: Boolean,
    default: null,
  },
  // 自定义消息
  customMessage: {
    type: String,
    default: "",
  },
  // 操作结果数据（用于携带返回）
  resultData: {
    type: Object,
    default: () => ({}),
  },
});

const emit = defineEmits(["return", "dismiss"]);

const router = useRouter();
const workflowStore = useWorkflowStore();

// 是否已被用户关闭
const dismissed = ref(false);

// 默认消息
const defaultMessages = {
  "data-collection": "数据采集完成，可以返回创作中心继续生成内容",
  "ai-generation": "内容生成完成，可以返回创作中心继续发布",
  publishing: "内容发布完成，可以返回创作中心查看工作流",
};

// 显示消息
const message = computed(() => {
  return (
    props.customMessage ||
    defaultMessages[props.sourcePage] ||
    "操作完成，可以返回创作中心继续"
  );
});

// 是否显示组件
const visible = computed(() => {
  if (dismissed.value) return false;
  if (props.show !== null) return props.show;
  // 默认：如果是从创作中心跳转过来的，显示返回入口
  return (
    workflowStore.hasNavigationContext() &&
    workflowStore.getNavigationContext().from === "creation-center"
  );
});

/**
 * 处理返回创作中心
 */
const handleReturn = () => {
  // 准备返回上下文
  workflowStore.prepareReturnToCreationCenter(
    props.sourcePage,
    props.resultData,
  );

  // 确定返回后应该激活的Tab
  const tabMap = {
    "data-collection": "generation", // 采集完成后跳转到生成
    "ai-generation": "publishing", // 生成完成后跳转到发布
    publishing: "collection", // 发布完成后回到采集（新一轮）
  };

  const targetTab = tabMap[props.sourcePage] || "collection";

  emit("return", { targetTab, resultData: props.resultData });

  // 跳转到创作中心
  router.push({
    path: "/creation-center",
    query: { tab: targetTab },
  });

  ElMessage.success("已返回创作中心");
};

/**
 * 处理关闭提示
 */
const handleDismiss = () => {
  dismissed.value = true;
  emit("dismiss");
};

// 组件挂载时检查是否应该显示
onMounted(() => {
  // 如果有导航上下文且显示返回提示，则显示组件
  if (workflowStore.hasNavigationContext()) {
    const navContext = workflowStore.getNavigationContext();
    if (navContext.showBackHint) {
      dismissed.value = false;
    }
  }
});
</script>

<style lang="scss" scoped>
.return-to-creation-center {
  padding: 12px 16px;
  background: linear-gradient(
    135deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-color-info-light-9) 100%
  );
  border-radius: 8px;
  border: 1px solid var(--el-color-primary-light-7);
  margin-bottom: 16px;
}

.return-content {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.return-icon {
  font-size: 20px;
  color: var(--el-color-primary);
}

.return-text {
  font-size: 14px;
  color: var(--el-text-color-primary);
  flex: 1;
  min-width: 200px;
}

.return-btn {
  flex-shrink: 0;
}

/* 过渡动画 */
.slide-fade-enter-active,
.slide-fade-leave-active {
  transition: all 0.3s ease;
}

.slide-fade-enter-from,
.slide-fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

/* 深色主题 */
.dark {
  .return-to-creation-center {
    background: linear-gradient(
      135deg,
      rgba(var(--el-color-primary-rgb), 0.15) 0%,
      rgba(var(--el-color-info-rgb), 0.15) 100%
    );
    border-color: var(--el-border-color-darker);
  }
}

/* 响应式 */
@media (max-width: 768px) {
  .return-content {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .return-text {
    min-width: auto;
  }

  .return-btn {
    width: 100%;
  }
}
</style>
