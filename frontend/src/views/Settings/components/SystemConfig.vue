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
                  v-model="databaseTypeText"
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
                  v-model="environmentText"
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

import { createLogger } from "@/utils/logger";
const log = createLogger("SystemConfig");
import { reactive, onMounted, computed } from "vue";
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

// D-G10：后端返回的 environment / database_type 是英文代码
// （Production / POSTGRESQL 等），界面上直出会让用户看到未翻译代码。
// 这里做展示层文案映射，不改后端返回值本身。
const ENV_LABELS = {
  production: "生产环境",
  development: "开发环境",
  staging: "预发环境",
  test: "测试环境",
};
const DB_LABELS = {
  postgresql: "PostgreSQL",
  postgres: "PostgreSQL",
  mysql: "MySQL",
  sqlite: "SQLite",
  mariadb: "MariaDB",
};
const environmentText = computed(
  () => ENV_LABELS[String(systemInfo.environment).toLowerCase()] || systemInfo.environment,
);
const databaseTypeText = computed(
  () => DB_LABELS[String(systemInfo.databaseType).toLowerCase()] || systemInfo.databaseType,
);

/**
 * 加载系统信息
 * 从后端API获取系统运行状态和版本信息
 */
const loadSystemInfo = async () => {
  try {
    const response = await service.get("/configs/system/info");

    if (response && response.data) {
      const data = response.data;

      // 更新系统信息
      if (data.backend_version)
        systemInfo.backendVersion = data.backend_version;
      if (data.database_type) systemInfo.databaseType = data.database_type;
      if (data.environment) systemInfo.environment = data.environment;
      if (data.start_time) systemInfo.startTime = data.start_time;
      if (data.uptime) systemInfo.uptime = data.uptime;
    }
  } catch (error) {
    log.error("加载系统信息失败:", error);
    // 降级策略：使用默认值，不阻塞页面渲染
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
  border-radius: var(--radius-md, 12px);
}

:deep(.el-input.is-disabled .el-input__wrapper) {
  background-color: var(--el-fill-color-light);
  cursor: not-allowed;
}

:deep(.el-input.is-disabled .el-input__inner) {
  color: var(--el-text-color-regular);
  cursor: not-allowed;
}
</style>
