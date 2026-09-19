<template>
  <div class="gsc-config-component">
    <!-- 统一配置头部 -->
    <div class="settings-config-header">
      <div class="config-header-left">
        <div class="config-header-icon">🔎</div>
        <div class="config-header-info">
          <h3 class="config-header-title">Google Search Console</h3>
          <p class="config-header-subtitle">连接 Google Search Console，同步搜索表现数据</p>
        </div>
      </div>
      <div class="config-header-actions">
        <el-button type="success" :loading="loading" @click="loadStatus">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div v-loading="loading" class="config-sections">
      <!-- 连接状态 -->
      <el-card class="config-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span class="card-title">连接状态</span>
            <el-tag :type="connected ? 'success' : 'info'" size="small">
              {{ connected ? '已连接' : '未连接' }}
            </el-tag>
          </div>
        </template>

        <el-empty
          v-if="!connected"
          description="尚未连接 Google Search Console"
          :image-size="80"
        >
          <el-button type="primary" :loading="connecting" @click="handleConnect">
            <el-icon><Link /></el-icon>
            连接 Google Search Console
          </el-button>
          <p class="connect-hint">点击后跳转到 Google 授权页面，通过后自动返回</p>
        </el-empty>

        <template v-else>
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="账号">
              {{ status.email || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="已授权网站">
              {{ (status.sites || []).length }} 个
            </el-descriptions-item>
          </el-descriptions>
          <div class="action-row">
            <el-button type="danger" plain @click="handleDisconnect">
              <el-icon><Close /></el-icon>
              断开连接
            </el-button>
          </div>
        </template>
      </el-card>

      <!-- 网站列表 -->
      <el-card v-if="connected" class="config-card" shadow="hover">
        <template #header>
          <span class="card-title">已授权的网站</span>
        </template>
        <el-table :data="status.sites" size="small" border>
          <el-table-column prop="site_url" label="网站" min-width="280" show-overflow-tooltip />
          <el-table-column prop="permission_level" label="权限" width="140" />
        </el-table>
        <el-empty v-if="!status.sites || status.sites.length === 0" description="暂无网站" :image-size="60" />
      </el-card>

      <!-- 配置说明 -->
      <el-card v-if="!connected" class="config-card" shadow="hover">
        <template #header>
          <span class="card-title">需要 Google 凭证</span>
        </template>
        <el-alert
          type="info"
          :closable="false"
          show-icon
          title="连接前请确保后端已配置 Google OAuth 客户端凭证"
          description="需要在后端配置 credentials.json（Google Cloud Console 创建 OAuth 2.0 凭证）以及 GSC 服务账号相关配置。配置完成后点击上方按钮完成授权。"
        />
      </el-card>
    </div>
  </div>
</template>

<script setup>
/**
 * GSCConfig - Google Search Console 集成组件
 *
 * @description 连接/断开 GSC，展示授权状态与已验证网站列表
 */
import { createLogger } from "@/utils/logger";
const log = createLogger("GSCConfig");
import { ref, computed, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Refresh, Link, Close } from "@element-plus/icons-vue";
import { gsc } from "@/api/modules/gsc";

const loading = ref(false);
const connecting = ref(false);
const status = ref(null);

const connected = computed(() => Boolean(status.value?.connected));

async function loadStatus() {
  loading.value = true;
  try {
    const res = await gsc.status();
    status.value = res;
  } catch (err) {
    log.error("加载 GSC 状态失败:", err);
  } finally {
    loading.value = false;
  }
}

async function handleConnect() {
  connecting.value = true;
  try {
    const res = await gsc.connect();
    if (res?.auth_url) {
      // 跳转到 Google 授权页，授权后回调处理完成跳回
      window.location.href = res.auth_url;
    } else {
      const message = typeof res?.message === 'string' ? res.message : '连接失败，请检查配置'
      ElMessage.error(message)
      loadStatus()
    }
  } catch (err) {
    const detail = err?.response?.data?.detail
    ElMessage.error(typeof detail === 'string' ? detail : 'GSC 连接失败，请检查后端凭证配置')
    loadStatus()
  } finally {
    connecting.value = false;
  }
}

async function handleDisconnect() {
  try {
    await ElMessageBox.confirm('确定要断开 Google Search Console 连接吗？', '断开连接', {
      confirmButtonText: '断开',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return // 用户取消
  }
  try {
    await gsc.disconnect()
    ElMessage.success('已断开 GSC 连接')
    loadStatus()
  } catch (err) {
    ElMessage.error('断开失败：' + (err?.message || '未知错误'))
  }
}

onMounted(loadStatus)
</script>

<style scoped>
.gsc-config-component {
  width: 100%;
}

.config-sections {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.connect-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 8px;
}

.action-row {
  margin-top: 12px;
}
</style>