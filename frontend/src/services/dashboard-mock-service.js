// Dashboard数据模拟服务
// 当后端API不可用时，提供模拟数据

export class DashboardMockService {
  // 模拟数据采集统计
  static getDataCollectionStats() {
    return {
      total: Math.floor(Math.random() * 1000) + 500,
      today: Math.floor(Math.random() * 50) + 10,
      growth: (Math.random() * 20 - 5).toFixed(1), // -5% 到 15%
    };
  }

  // 模拟AI生成统计
  static getAiGenerationStats() {
    return {
      total: Math.floor(Math.random() * 500) + 200,
      successRate: (Math.random() * 20 + 80).toFixed(1), // 80% 到 100%
      growth: (Math.random() * 25 - 5).toFixed(1), // -5% 到 20%
    };
  }

  // 模拟发布统计
  static getPublishingStats() {
    return {
      totalPublished: Math.floor(Math.random() * 800) + 300,
      successRate: (Math.random() * 15 + 85).toFixed(1), // 85% 到 100%
      pending: Math.floor(Math.random() * 10),
      growth: (Math.random() * 15 - 3).toFixed(1), // -3% 到 12%
    };
  }

  // 模拟系统状态
  static getSystemStatus() {
    return {
      api: Math.random() > 0.1, // 90% 正常
      database: Math.random() > 0.05, // 95% 正常
      aiService: Math.random() > 0.15, // 85% 正常
      storageUsed: (Math.random() * 5 + 1).toFixed(1), // 1-6 GB
      storageTotal: 10,
      apiResponseTime: Math.floor(Math.random() * 100) + 20, // 20-120ms
      dbConnections: Math.floor(Math.random() * 20) + 5, // 5-25
      aiQueueSize: Math.floor(Math.random() * 10), // 0-9
    };
  }

  // 模拟最近活动
  static getRecentActivities() {
    const activities = [
      {
        id: 1,
        type: "data_collection",
        title: "数据采集完成",
        description: `成功采集了${Math.floor(Math.random() * 100) + 20}条新数据`,
        time: new Date(Date.now() - Math.random() * 3600000), // 1小时内
        status: "success",
      },
      {
        id: 2,
        type: "ai_generation",
        title: "AI内容生成",
        description: `生成了${Math.floor(Math.random() * 10) + 1}篇高质量文章`,
        time: new Date(Date.now() - Math.random() * 7200000), // 2小时内
        status: "success",
      },
      {
        id: 3,
        type: "publishing",
        title: "内容发布",
        description: "发布到微博平台成功",
        time: new Date(Date.now() - Math.random() * 10800000), // 3小时内
        status: "success",
      },
      {
        id: 4,
        type: "config",
        title: "平台配置更新",
        description: "更新了微信平台配置",
        time: new Date(Date.now() - Math.random() * 14400000), // 4小时内
        status: "success",
      },
    ];

    return activities.slice(0, Math.floor(Math.random() * 4) + 1);
  }

  // 模拟趋势数据
  static getTrendData(period = "7d") {
    const days = period === "7d" ? 7 : period === "30d" ? 30 : 90;
    const data = [];

    for (let i = 0; i < days; i++) {
      const date = new Date();
      date.setDate(date.getDate() - (days - 1 - i));

      data.push({
        date: date.toISOString().split("T")[0],
        dataCollection: Math.floor(Math.random() * 100) + 20,
        aiGeneration: Math.floor(Math.random() * 80) + 10,
        publishing: Math.floor(Math.random() * 60) + 15,
      });
    }

    return data;
  }

  // 模拟平台分布数据
  static getPlatformDistribution() {
    return [
      {
        name: "微博",
        value: Math.floor(Math.random() * 20) + 30,
        color: "#ff6b6b",
      },
      {
        name: "微信",
        value: Math.floor(Math.random() * 15) + 25,
        color: "#4ecdc4",
      },
      {
        name: "抖音",
        value: Math.floor(Math.random() * 15) + 20,
        color: "#45b7d1",
      },
      {
        name: "小红书",
        value: Math.floor(Math.random() * 10) + 10,
        color: "#f093fb",
      },
      {
        name: "其他",
        value: Math.floor(Math.random() * 10) + 5,
        color: "#96ceb4",
      },
    ];
  }
}

// 使用示例:
// import { DashboardMockService } from './dashboard-mock-service.js'
// const mockData = DashboardMockService.getDataCollectionStats()
