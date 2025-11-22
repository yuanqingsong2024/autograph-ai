<template>
  <div class="system-config-component">
    <div class="enhanced-header">
      <div class="header-left">
        <div class="ai-header-icon">ℹ️</div>
        <div class="header-info">
          <h3 class="header-title">系统信息</h3>
          <p class="header-subtitle">查看系统运行状态和版本信息</p>
        </div>
      </div>
    </div>

    <div class="config-sections">
      <!-- 系统信息卡片 -->
      <el-card class="config-card" shadow="hover">
        <el-form label-position="top" :model="systemInfo" @submit.prevent>
          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item label="系统名称">
                <el-input
                  v-model="systemInfo.appName"
                  placeholder="系统名称"
                  readonly
                  disabled
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="前端版本">
                <el-input
                  v-model="systemInfo.version"
                  placeholder="前端版本"
                  readonly
                  disabled
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item label="后端API版本">
                <el-input
                  v-model="systemInfo.backendVersion"
                  placeholder="后端API版本"
                  readonly
                  disabled
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="数据库类型">
                <el-input
                  v-model="systemInfo.databaseType"
                  placeholder="数据库类型"
                  readonly
                  disabled
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item label="运行环境">
                <el-input
                  v-model="systemInfo.environment"
                  placeholder="运行环境"
                  readonly
                  disabled
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="启动时间">
                <el-input
                  v-model="systemInfo.startTime"
                  placeholder="启动时间"
                  readonly
                  disabled
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item label="运行时长">
                <el-input
                  v-model="systemInfo.uptime"
                  placeholder="运行时长"
                  readonly
                  disabled
                />
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<script setup>
/**
 * SystemConfig - 系统信息组件
 *
 * @component
 * @description 显示系统运行状态和版本信息
 *
 * @example
 * <SystemConfig />
 */

import { reactive, onMounted } from "vue";
import { service } from "@/api";

// 系统信息数据模型
const systemInfo = reactive({
  appName: "Autograph.ai",
  version: "1.0.0",
  backendVersion: "",
  databaseType: "SQLite",
  environment: "Production",
  startTime: "",
  uptime: "",
});

/**
 * 加载系统信息
 * 从后端API获取系统运行状态和版本信息
 */
const loadSystemInfo = async () => {
  try {
    console.log("开始加载系统信息");
    const response = await service.get("/api/system/info");

    if (response && response.data) {
      const data = response.data;

      // 更新系统信息
      if (data.backend_version)
        systemInfo.backendVersion = data.backend_version;
      if (data.database_type) systemInfo.databaseType = data.database_type;
      if (data.environment) systemInfo.environment = data.environment;
      if (data.start_time) systemInfo.startTime = data.start_time;
      if (data.uptime) systemInfo.uptime = data.uptime;

      console.log("系统信息加载成功:", systemInfo);
    } else {
      console.log("系统信息API返回数据格式不正确，使用默认值");
    }
  } catch (error) {
    console.error("加载系统信息失败:", error);
    // 降级策略：使用默认值，不阻塞页面渲染
    console.log("使用默认系统信息值");
  }
};

// 生命周期
onMounted(() => {
  loadSystemInfo();
});
</script>

<style scoped>
.system-config-component {
  width: 100%;
}

.enhanced-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 24px;
  padding: 20px 24px;
  background: linear-gradient(135deg, #f8f9ff, #e8f0ff);
  border-radius: 12px;
  border: 1px solid rgba(102, 126, 234, 0.1);
  margin-bottom: 20px;
}

.header-left {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  flex: 1;
  min-width: 0;
}

.ai-header-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
  flex-shrink: 0;
  margin-top: 2px;
  font-size: 24px;
}

.header-info {
  flex: 1;
  min-width: 0;
  padding-top: 2px;
}

.header-title {
  font-size: 20px;
  font-weight: 700;
  color: #2c3e50;
  margin: 0 0 6px 0;
  line-height: 1.3;
}

.header-subtitle {
  font-size: 14px;
  color: #7f8c8d;
  margin: 0;
  line-height: 1.4;
}

.config-sections {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.config-card {
  border-radius: 12px;
}

:deep(.el-input.is-disabled .el-input__wrapper) {
  background-color: #f5f7fa;
  cursor: not-allowed;
}

:deep(.el-input.is-disabled .el-input__inner) {
  color: #606266;
  cursor: not-allowed;
}
</style>
