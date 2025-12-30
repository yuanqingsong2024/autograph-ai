<template>
  <div class="system-config-component">
    <!-- 统一配置头部 -->
    <div class="settings-config-header">
      <div class="config-header-left">
        <div class="config-header-icon">ℹ️</div>
        <div class="config-header-info">
          <h3 class="config-header-title">系统信息</h3>
          <p class="config-header-subtitle">查看系统运行状态和版本信息</p>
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

/* 使用统一的 settings-config-header 样式 */

.config-sections {
  display: flex;
  flex-direction: column;
  gap: 0;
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
