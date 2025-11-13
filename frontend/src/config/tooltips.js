/**
 * 导航栏中文Tooltip配置
 * 统一管理所有导航栏元素的中文提示文字
 */

export const tooltipConfig = {
  // 统计区域tooltip
  stats: {
    dataCollection: "数据采集",
    aiGeneration: "AI生成",
    published: "已发布",
    drafts: "草稿",
  },

  // 操作按钮tooltip
  actions: {
    notifications: "通知",
    themeToggle: "切换主题",
    fullscreen: "切换全屏",
    userMenu: "用户菜单",
  },

  // 窗口控制按钮tooltip
  window: {
    minimize: "最小化",
    maximize: "最大化",
    restore: "还原",
    close: "关闭",
  },

  // 侧边栏控制tooltip
  sidebar: {
    toggle: "切换侧边栏",
    collapse: "收起侧边栏",
    expand: "展开侧边栏",
  },

  // 用户菜单项tooltip
  userMenu: {
    profile: "个人资料",
    settings: "设置",
    logout: "退出登录",
  },

  // 通知相关tooltip
  notifications: {
    markAsRead: "标记为已读",
    delete: "删除通知",
    clearAll: "清空所有通知",
  },
};

// 导出默认配置
export default tooltipConfig;
