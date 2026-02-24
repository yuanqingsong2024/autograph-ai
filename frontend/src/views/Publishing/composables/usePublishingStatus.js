import { ref, computed } from "vue";
import { ElMessage } from "element-plus";

/**
 * 发布状态管理 composable
 * 处理发布状态、进度和历史记录
 */
export function usePublishingStatus() {
  const currentStatus = ref("idle"); // idle, publishing, success, failed, scheduled
  const progress = ref(0);
  const progressText = ref("");
  const lastPublishTime = ref(null);
  const errorMessage = ref("");
  const platforms = ref([]);
  const history = ref([]);

  /**
   * 开始发布
   */
  const startPublishing = (selectedPlatforms = []) => {
    currentStatus.value = "publishing";
    progress.value = 0;
    progressText.value = "准备发布...";
    errorMessage.value = "";

    // 初始化平台状态
    platforms.value = selectedPlatforms.map((platform) => ({
      id: platform.id,
      name: platform.name,
      type: platform.type,
      status: "pending",
    }));
  };

  /**
   * 更新发布进度
   */
  const updateProgress = (value, text = "") => {
    progress.value = Math.min(100, Math.max(0, value));
    if (text) {
      progressText.value = text;
    }
  };

  /**
   * 更新平台状态
   */
  const updatePlatformStatus = (platformId, status) => {
    const platform = platforms.value.find((p) => p.id === platformId);
    if (platform) {
      platform.status = status;
    }
  };

  /**
   * 发布成功
   */
  const publishSuccess = () => {
    currentStatus.value = "success";
    progress.value = 100;
    progressText.value = "发布完成";
    lastPublishTime.value = new Date();

    // 添加到历史记录
    addToHistory({
      title: "发布成功",
      status: "success",
      platforms: platforms.value.map((p) => p.name),
      time: new Date(),
    });

    ElMessage.success("发布成功");
  };

  /**
   * 发布失败
   */
  const publishFailed = (error) => {
    currentStatus.value = "failed";
    errorMessage.value = error || "发布失败，请重试";

    // 添加到历史记录
    addToHistory({
      title: "发布失败",
      status: "failed",
      platforms: platforms.value.map((p) => p.name),
      time: new Date(),
    });

    ElMessage.error(errorMessage.value);
  };

  /**
   * 设置定时发布
   */
  const schedulePublish = (scheduleTime) => {
    currentStatus.value = "scheduled";
    lastPublishTime.value = scheduleTime;

    // 添加到历史记录
    addToHistory({
      title: "设置定时发布",
      status: "scheduled",
      platforms: platforms.value.map((p) => p.name),
      time: new Date(),
    });

    ElMessage.success("定时发布设置成功");
  };

  /**
   * 重置状态
   */
  const resetStatus = () => {
    currentStatus.value = "idle";
    progress.value = 0;
    progressText.value = "";
    errorMessage.value = "";
    platforms.value = [];
  };

  /**
   * 添加到历史记录
   */
  const addToHistory = (item) => {
    history.value.unshift({
      id: Date.now(),
      ...item,
    });

    // 限制历史记录数量
    if (history.value.length > 20) {
      history.value = history.value.slice(0, 20);
    }
  };

  /**
   * 清空历史记录
   */
  const clearHistory = () => {
    history.value = [];
    ElMessage.success("历史记录已清空");
  };

  /**
   * 获取发布统计
   */
  const getPublishStats = computed(() => {
    const total = history.value.length;
    const success = history.value.filter(
      (item) => item.status === "success",
    ).length;
    const failed = history.value.filter(
      (item) => item.status === "failed",
    ).length;
    const successRate = total > 0 ? ((success / total) * 100).toFixed(1) : 0;

    return {
      total,
      success,
      failed,
      successRate,
    };
  });

  /**
   * 是否可以发布
   */
  const canPublish = computed(() => {
    return currentStatus.value === "idle" || currentStatus.value === "failed";
  });

  /**
   * 是否正在发布
   */
  const isPublishing = computed(() => {
    return currentStatus.value === "publishing";
  });

  /**
   * 模拟发布流程
   */
  const simulatePublish = async (selectedPlatforms) => {
    try {
      startPublishing(selectedPlatforms);

      // 模拟发布过程
      for (let i = 0; i < selectedPlatforms.length; i++) {
        const platform = selectedPlatforms[i];

        updateProgress(
          (i / selectedPlatforms.length) * 100,
          `正在发布到 ${platform.name}...`,
        );
        updatePlatformStatus(platform.id, "publishing");

        // 模拟网络延迟
        await new Promise((resolve) =>
          setTimeout(resolve, 1000 + Math.random() * 1000),
        );

        // 模拟成功/失败（90%成功率）
        if (Math.random() > 0.1) {
          updatePlatformStatus(platform.id, "success");
        } else {
          updatePlatformStatus(platform.id, "failed");
        }
      }

      // 检查是否全部成功
      const allSuccess = platforms.value.every((p) => p.status === "success");
      const anyFailed = platforms.value.some((p) => p.status === "failed");

      if (allSuccess) {
        publishSuccess();
      } else if (anyFailed) {
        const failedPlatforms = platforms.value
          .filter((p) => p.status === "failed")
          .map((p) => p.name)
          .join("、");
        publishFailed(`以下平台发布失败：${failedPlatforms}`);
      } else {
        publishSuccess();
      }

      return true;
    } catch (error) {
      publishFailed(error.message);
      return false;
    }
  };

  /**
   * 重试失败的平台
   */
  const retryFailedPlatforms = async () => {
    const failedPlatforms = platforms.value.filter(
      (p) => p.status === "failed",
    );

    if (failedPlatforms.length === 0) {
      ElMessage.info("没有需要重试的平台");
      return;
    }

    currentStatus.value = "publishing";

    for (const platform of failedPlatforms) {
      updatePlatformStatus(platform.id, "publishing");

      // 模拟重试
      await new Promise((resolve) => setTimeout(resolve, 1000));

      // 模拟成功/失败
      if (Math.random() > 0.3) {
        updatePlatformStatus(platform.id, "success");
      } else {
        updatePlatformStatus(platform.id, "failed");
      }
    }

    // 检查结果
    const stillFailed = platforms.value.filter((p) => p.status === "failed");
    if (stillFailed.length === 0) {
      publishSuccess();
    } else {
      publishFailed(`仍有 ${stillFailed.length} 个平台发布失败`);
    }
  };

  return {
    // 状态
    currentStatus,
    progress,
    progressText,
    lastPublishTime,
    errorMessage,
    platforms,
    history,

    // 计算属性
    getPublishStats,
    canPublish,
    isPublishing,

    // 方法
    startPublishing,
    updateProgress,
    updatePlatformStatus,
    publishSuccess,
    publishFailed,
    schedulePublish,
    resetStatus,
    addToHistory,
    clearHistory,
    simulatePublish,
    retryFailedPlatforms,
  };
}
