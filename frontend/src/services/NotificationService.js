/**
 * 通知服务类
 * 负责管理系统通知的发送、存储和显示
 */

import api from "@/api";
import { ElMessage } from "element-plus";
import { createLogger } from "@/utils/logger";
const log = createLogger("NotificationService");

// 通知类型常量
export const NotificationTypes = {
  DATA_COLLECTION_COMPLETE: "data_collection_complete",
  AI_GENERATION_COMPLETE: "ai_generation_complete",
  CONTENT_PUBLISH_COMPLETE: "content_publish_complete",
  SYSTEM_ERROR: "system_error",
  TASK_SUCCESS: "task_success",
  TASK_FAILURE: "task_failure",
  SYSTEM_INFO: "system_info",
};

// 通知优先级
export const NotificationPriority = {
  LOW: "low",
  NORMAL: "normal",
  HIGH: "high",
  URGENT: "urgent",
};

class NotificationService {
  constructor() {
    this.notifications = [];
    this.listeners = [];
    this.maxNotifications = 100; // 最大通知数量

    // 从本地存储加载通知
    this.loadFromStorage();
  }

  /**
   * 发送通知
   * @param {string} type 通知类型
   * @param {string} title 通知标题
   * @param {string} content 通知内容
   * @param {Object} options 选项
   */
  async sendNotification(type, title, content, options = {}) {
    const notification = {
      id: Date.now() + Math.random(), // 临时ID
      type,
      title,
      content,
      priority: options.priority || NotificationPriority.NORMAL,
      metadata: options.metadata || {},
      isRead: false,
      createdAt: new Date().toISOString(),
      source: options.source || "system",
    };

    try {
      // 尝试发送到后端
      if (api.notification && api.notification.create) {
        const response = await api.notification.create({
          title: notification.title,
          content: notification.content,
          type: notification.type,
          priority: notification.priority,
          extra_data: notification.metadata,
        });

        // 使用后端返回的ID替换临时ID
        if (response.data && response.data.id) {
          notification.id = response.data.id;
        }
      }
    } catch (error) {
      log.warn("发送通知到后端失败，使用本地存储:", error);
      // 如果后端失败,保留临时ID,但这个通知只能在本地操作
    }

    // 添加到本地通知列表
    this.addNotification(notification);

    // 显示系统消息（可选）
    if (options.showMessage !== false) {
      this.showSystemMessage(notification);
    }

    return notification;
  }

  /**
   * 添加通知到列表
   */
  addNotification(notification) {
    this.notifications.unshift(notification);

    // 限制通知数量
    if (this.notifications.length > this.maxNotifications) {
      this.notifications = this.notifications.slice(0, this.maxNotifications);
    }

    // 保存到本地存储
    this.saveToStorage();

    // 通知监听器
    this.notifyListeners("add", notification);
  }

  /**
   * 显示系统消息
   */
  showSystemMessage(notification) {
    const messageType = this.getMessageType(notification.type);
    const duration = this.getMessageDuration(notification.priority);

    ElMessage({
      message: notification.title,
      type: messageType,
      duration: duration,
      showClose: true,
    });
  }

  /**
   * 获取消息类型
   */
  getMessageType(notificationType) {
    const typeMap = {
      [NotificationTypes.DATA_COLLECTION_COMPLETE]: "success",
      [NotificationTypes.AI_GENERATION_COMPLETE]: "success",
      [NotificationTypes.CONTENT_PUBLISH_COMPLETE]: "success",
      [NotificationTypes.TASK_SUCCESS]: "success",
      [NotificationTypes.SYSTEM_ERROR]: "error",
      [NotificationTypes.TASK_FAILURE]: "error",
      [NotificationTypes.SYSTEM_INFO]: "info",
    };
    return typeMap[notificationType] || "info";
  }

  /**
   * 获取消息显示时长
   */
  getMessageDuration(priority) {
    const durationMap = {
      [NotificationPriority.LOW]: 3000,
      [NotificationPriority.NORMAL]: 4000,
      [NotificationPriority.HIGH]: 6000,
      [NotificationPriority.URGENT]: 0, // 不自动关闭
    };
    return durationMap[priority] || 4000;
  }

  /**
   * 数据采集完成通知
   */
  async notifyDataCollectionComplete(collectedCount, platform, metadata = {}) {
    return this.sendNotification(
      NotificationTypes.DATA_COLLECTION_COMPLETE,
      "数据采集完成",
      `成功从${this.getPlatformName(platform)}采集了${collectedCount}条数据`,
      {
        priority: NotificationPriority.NORMAL,
        metadata: { count: collectedCount, platform, ...metadata },
        source: "data_collection",
      },
    );
  }

  /**
   * AI内容生成完成通知
   */
  async notifyAiGenerationComplete(contentTitle, contentType, metadata = {}) {
    return this.sendNotification(
      NotificationTypes.AI_GENERATION_COMPLETE,
      "AI内容生成完成",
      `成功生成${contentType}：${contentTitle}`,
      {
        priority: NotificationPriority.NORMAL,
        metadata: { contentTitle, contentType, ...metadata },
        source: "ai_generation",
      },
    );
  }

  /**
   * 内容发布完成通知
   */
  async notifyContentPublishComplete(
    title,
    platform,
    success = true,
    metadata = {},
  ) {
    const type = success
      ? NotificationTypes.CONTENT_PUBLISH_COMPLETE
      : NotificationTypes.TASK_FAILURE;
    const message = success
      ? `内容"${title}"已成功发布到${this.getPlatformName(platform)}`
      : `内容"${title}"发布到${this.getPlatformName(platform)}失败`;

    return this.sendNotification(
      type,
      success ? "内容发布成功" : "内容发布失败",
      message,
      {
        priority: success
          ? NotificationPriority.NORMAL
          : NotificationPriority.HIGH,
        metadata: { title, platform, success, ...metadata },
        source: "publishing",
      },
    );
  }

  /**
   * 系统错误通知
   */
  async notifySystemError(errorMessage, context = "", metadata = {}) {
    return this.sendNotification(
      NotificationTypes.SYSTEM_ERROR,
      "系统错误",
      `${context ? context + ": " : ""}${errorMessage}`,
      {
        priority: NotificationPriority.HIGH,
        metadata: { errorMessage, context, ...metadata },
        source: "system",
        showMessage: true,
      },
    );
  }

  /**
   * 任务成功通知
   */
  async notifyTaskSuccess(taskName, result = "", metadata = {}) {
    return this.sendNotification(
      NotificationTypes.TASK_SUCCESS,
      "任务完成",
      `${taskName}${result ? ": " + result : ""}`,
      {
        priority: NotificationPriority.NORMAL,
        metadata: { taskName, result, ...metadata },
        source: "task",
      },
    );
  }

  /**
   * 获取平台名称
   */
  getPlatformName(platform) {
    const platformNames = {
      weibo: "微博",
      wechat: "微信",
      zhihu: "知乎",
      douyin: "抖音",
      xiaohongshu: "小红书",
      bilibili: "B站",
    };
    return platformNames[platform] || platform;
  }

  /**
   * 标记通知为已读
   */
  markAsRead(notificationId) {
    const notification = this.notifications.find(
      (n) => n.id === notificationId,
    );
    if (notification) {
      notification.isRead = true;
      this.saveToStorage();
      this.notifyListeners("update", notification);
    }
  }

  /**
   * 删除通知
   */
  removeNotification(notificationId) {
    const index = this.notifications.findIndex((n) => n.id === notificationId);
    if (index > -1) {
      const notification = this.notifications.splice(index, 1)[0];
      this.saveToStorage();
      this.notifyListeners("remove", notification);
    }
  }

  /**
   * 清空所有通知
   */
  clearAllNotifications() {
    this.notifications = [];
    this.saveToStorage();
    this.notifyListeners("clear");
  }

  /**
   * 获取未读通知数量
   */
  getUnreadCount() {
    return this.notifications.filter((n) => !n.isRead).length;
  }

  /**
   * 获取所有通知
   */
  getAllNotifications() {
    return [...this.notifications];
  }

  /**
   * 获取未读通知
   */
  getUnreadNotifications() {
    return this.notifications.filter((n) => !n.isRead);
  }

  /**
   * 添加监听器
   */
  addListener(callback) {
    this.listeners.push(callback);
  }

  /**
   * 移除监听器
   */
  removeListener(callback) {
    const index = this.listeners.indexOf(callback);
    if (index > -1) {
      this.listeners.splice(index, 1);
    }
  }

  /**
   * 通知监听器
   */
  notifyListeners(action, notification = null) {
    this.listeners.forEach((callback) => {
      try {
        callback(action, notification, this.notifications);
      } catch (error) {
        log.error("通知监听器执行失败:", error);
      }
    });
  }

  /**
   * 保存到本地存储
   */
  saveToStorage() {
    try {
      localStorage.setItem("notifications", JSON.stringify(this.notifications));
    } catch (error) {
      log.error("保存通知到本地存储失败:", error);
    }
  }

  /**
   * 从本地存储加载
   */
  loadFromStorage() {
    try {
      const stored = localStorage.getItem("notifications");
      if (stored) {
        this.notifications = JSON.parse(stored);
      }
    } catch (error) {
      log.error("从本地存储加载通知失败:", error);
      this.notifications = [];
    }
  }
}

// 创建单例实例
const notificationService = new NotificationService();

export default notificationService;
