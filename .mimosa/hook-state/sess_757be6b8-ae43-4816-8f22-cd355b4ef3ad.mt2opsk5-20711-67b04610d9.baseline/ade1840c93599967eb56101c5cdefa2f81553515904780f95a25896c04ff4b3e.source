/**
 * 消息中心 Composable
 * 封装消息 CRUD、筛选、分页、格式化等全部业务逻辑
 */
import { ref, computed, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { createLogger } from "@/utils/logger";

const log = createLogger("Messages");

interface Message {
  id: number | string;
  type: 'system' | 'task' | 'error' | 'success' | string;
  title: string;
  content: string;
  source?: string;
  isRead: boolean;
  createdAt: string;
}

export function useMessages() {
  // ==================== 响应式数据 ====================
  const loading = ref(false);
  const activeFilter = ref("all");
  const searchKeyword = ref("");
  const currentPage = ref(1);
  const pageSize = ref(10);
  const messages = ref<Message[]>([]);

  // ==================== Computed ====================

  const totalMessages = computed(() => messages.value.length);
  const unreadCount = computed(
    () => messages.value.filter((m) => !m.isRead).length,
  );
  const todayMessages = computed(() => {
    const today = new Date().toDateString();
    return messages.value.filter(
      (m) => new Date(m.createdAt).toDateString() === today,
    ).length;
  });
  const systemMessages = computed(
    () => messages.value.filter((m) => m.type === "system").length,
  );

  const filteredMessages = computed(() => {
    let filtered = messages.value;

    if (activeFilter.value !== "all") {
      if (activeFilter.value === "unread") {
        filtered = filtered.filter((m) => !m.isRead);
      } else {
        filtered = filtered.filter((m) => m.type === activeFilter.value);
      }
    }

    if (searchKeyword.value) {
      const keyword = searchKeyword.value.toLowerCase();
      filtered = filtered.filter(
        (m) =>
          m.title.toLowerCase().includes(keyword) ||
          m.content.toLowerCase().includes(keyword),
      );
    }

    return filtered.sort(
      (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime(),
    );
  });

  const paginatedMessages = computed(() => {
    const start = (currentPage.value - 1) * pageSize.value;
    return filteredMessages.value.slice(start, start + pageSize.value);
  });

  // ==================== 持久化 ====================

  const saveMessages = () => {
    localStorage.setItem("dashboard_messages", JSON.stringify(messages.value));
  };

  // ==================== CRUD ====================

  const loadMessages = async () => {
    try {
      loading.value = true;
      const saved = localStorage.getItem("dashboard_messages");
      messages.value = saved ? JSON.parse(saved) : [];
    } catch (error) {
      log.error("加载消息失败:", error);
      ElMessage.error("加载消息失败");
    } finally {
      loading.value = false;
    }
  };

  const generateSampleMessages = () => {
    const now = Date.now();
    messages.value = [
      {
        id: now + 1,
        type: "system",
        title: "系统启动成功",
        content: "Autograph.ai 系统已成功启动，所有服务运行正常。",
        source: "系统监控",
        isRead: false,
        createdAt: new Date().toISOString(),
      },
      {
        id: now + 2,
        type: "success",
        title: "数据采集完成",
        content: "成功采集了50条新的内容数据，数据质量良好。",
        source: "数据采集",
        isRead: false,
        createdAt: new Date(now - 5 * 60_000).toISOString(),
      },
      {
        id: now + 3,
        type: "task",
        title: "AI内容生成中",
        content: "正在使用AI模型生成3篇文章，预计完成时间5分钟。",
        source: "AI生成",
        isRead: true,
        createdAt: new Date(now - 15 * 60_000).toISOString(),
      },
      {
        id: now + 4,
        type: "success",
        title: "内容发布成功",
        content: "文章《AI技术发展趋势》已成功发布到微博平台。",
        source: "内容发布",
        isRead: false,
        createdAt: new Date(now - 30 * 60_000).toISOString(),
      },
      {
        id: now + 5,
        type: "error",
        title: "平台连接失败",
        content: "微信平台API连接超时，请检查网络连接或API配置。",
        source: "平台配置",
        isRead: false,
        createdAt: new Date(now - 60 * 60_000).toISOString(),
      },
    ];
    saveMessages();
    ElMessage.success("已生成示例消息");
  };

  const refreshMessages = () => {
    loadMessages();
    ElMessage.success("消息已刷新");
  };

  const markAsRead = (message: Message) => {
    if (!message.isRead) {
      message.isRead = true;
      saveMessages();
      ElMessage.success("已标记为已读");
    }
  };

  const markAllAsRead = async () => {
    try {
      await ElMessageBox.confirm("确定要将所有消息标记为已读吗？", "确认操作");
      messages.value.forEach((m) => {
        m.isRead = true;
      });
      saveMessages();
      ElMessage.success("所有消息已标记为已读");
    } catch {
      // 用户取消
    }
  };

  const deleteMessage = async (message: Message) => {
    try {
      await ElMessageBox.confirm("确定要删除这条消息吗？", "确认删除");
      const messageId =
        typeof message.id === "string" ? parseInt(message.id) : message.id;
      const index = messages.value.findIndex((m) => {
        const mId = typeof m.id === "string" ? parseInt(m.id) : m.id;
        return mId === messageId;
      });
      if (index > -1) {
        messages.value.splice(index, 1);
        saveMessages();
        ElMessage.success("消息已删除");
      } else {
        ElMessage.warning("未找到要删除的消息");
      }
    } catch {
      // 用户取消
    }
  };

  // ==================== 筛选/分页 ====================

  const filterMessages = () => {
    currentPage.value = 1;
  };
  const searchMessages = () => {
    currentPage.value = 1;
  };
  const handlePageChange = (page: number) => {
    currentPage.value = page;
  };

  // ==================== 工具方法 ====================

  const formatRelativeTime = (dateString: string) => {
    const diff = Date.now() - new Date(dateString).getTime();
    const minutes = Math.floor(diff / 60_000);
    const hours = Math.floor(diff / 3_600_000);
    const days = Math.floor(diff / 86_400_000);
    if (days > 0) return `${days}天前`;
    if (hours > 0) return `${hours}小时前`;
    if (minutes > 0) return `${minutes}分钟前`;
    return "刚刚";
  };

  const getMessageIconClass = (type: string) =>
    ({
      system: "icon-system",
      task: "icon-task",
      error: "icon-error",
      success: "icon-success",
    })[type] || "icon-default";

  const getMessageTagType = (type: string) =>
    ({
      system: "info",
      task: "warning",
      error: "danger",
      success: "success",
    })[type] || "info";

  const getMessageTypeText = (type: string) =>
    ({
      system: "系统",
      task: "任务",
      error: "错误",
      success: "成功",
    })[type] || "未知";

  // ==================== 生命周期 ====================

  onMounted(() => {
    loadMessages();
  });

  // ==================== 返回 ====================

  return {
    loading,
    activeFilter,
    searchKeyword,
    currentPage,
    pageSize,
    messages,
    totalMessages,
    unreadCount,
    todayMessages,
    systemMessages,
    filteredMessages,
    paginatedMessages,
    refreshMessages,
    markAsRead,
    markAllAsRead,
    deleteMessage,
    generateSampleMessages,
    filterMessages,
    searchMessages,
    handlePageChange,
    formatRelativeTime,
    getMessageIconClass,
    getMessageTagType,
    getMessageTypeText,
  };
}
