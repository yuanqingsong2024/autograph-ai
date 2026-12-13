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
        <el-button
          type="success"
          :loading="loading"
          data-testid="gsc-refresh-button"
          @click="refreshAll"
        >
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div v-loading="loading" class="config-sections">
      <!-- D-G7：刷新结果的可读反馈（Toast 之外再留一份页面内可见文字，避免错过提示） -->
      <p
        v-if="lastRefreshSummary"
        class="refresh-summary"
        data-testid="gsc-refresh-summary"
        role="status"
        aria-live="polite"
      >
        {{ lastRefreshSummary }}
      </p>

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
          <el-button
            type="primary"
            :loading="connecting"
            :disabled="connectDisabled"
            data-testid="gsc-connect-button"
            @click="handleConnect"
          >
            <el-icon><Link /></el-icon>
            连接 Google Search Console
          </el-button>
          <p v-if="!connectDisabled" class="connect-hint">
            点击后跳转到 Google 授权页面，通过后自动返回
          </p>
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

      <!-- 连接前准备：按后端真实配置状态分支（未就绪 / 状态未知 / 已就绪待授权） -->
      <el-card
        v-if="!connected"
        class="config-card"
        shadow="hover"
        data-testid="gsc-config-card"
      >
        <template #header>
          <span class="card-title">连接前准备</span>
        </template>

        <!-- ① 配置未就绪：平台侧还没配好，用户自己做什么都没用 -->
        <el-alert
          v-if="configMissing"
          data-testid="gsc-config-missing"
          type="warning"
          :closable="false"
          show-icon
          title="平台尚未配置 Google 授权，请联系管理员"
          :description="missingDetailText"
        />

        <!-- ② 配置状态获取失败：降级为「状态未知」，但不阻断连接尝试 -->
        <el-alert
          v-else-if="configFailed"
          data-testid="gsc-config-unknown"
          type="info"
          :closable="false"
          show-icon
          title="无法获取配置状态"
          description="暂时读不到平台的 Google 授权配置状态。你仍可以尝试连接；若跳转后报错，请联系管理员检查后端配置。"
        />

        <!-- ③ 配置就绪、用户尚未授权：给出操作指引 -->
        <div v-else-if="configReady" data-testid="gsc-config-ready-guide">
          <p class="guide-intro">
            平台已完成 Google 授权配置，你只需用自己的 Google 账号授权一次：
          </p>
          <ol class="guide-steps">
            <!-- D-G7：不再用「上方/下方」描述按钮位置（实际布局会随响应式与卡片顺序变化），
                 改为可直接定位到按钮的动作链接，位置描述与实际永远一致。 -->
            <li>
              <el-button
                type="primary"
                link
                data-testid="gsc-jump-to-connect"
                @click="focusConnectButton"
              >
                定位到「连接 Google Search Console」按钮
              </el-button>
              <span class="step-hint">（即本页「连接状态」卡片中的主按钮）</span>
            </li>
            <li>在 Google 授权页选择你的账号，并同意授予 Search Console 数据读取权限</li>
            <li>授权完成后浏览器会自动返回本页面，已授权的网站随即出现在网站列表</li>
          </ol>
        </div>

        <!-- 首次加载中（配置状态尚未返回） -->
        <p v-else class="connect-hint" data-testid="gsc-config-loading">
          正在检查平台的 Google 授权配置…
        </p>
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
/** 用户侧连接状态（GET /gsc/status） */
const status = ref(null);
/** 平台侧配置就绪状态（GET /gsc/config）；null = 尚未取到 */
const backendConfig = ref(null);
/** config() 请求失败（端点未部署 404 / 网络错误）——与「明确 false」严格区分 */
const configFailed = ref(false);

const connected = computed(() => Boolean(status.value?.connected));

/** 后端配置的三项就绪判定字段（顺序即展示顺序） */
const CONFIG_FIELDS = [
  { key: "credentials_configured", label: "OAuth 客户端凭据" },
  { key: "state_hmac_configured", label: "授权状态签名密钥" },
  { key: "api_base_configured", label: "服务基址" },
];

/**
 * 配置未就绪：后端**明确**返回了 false（或该字段缺失，无法确认就绪）。
 *
 * 只用 `!== true` 而非 `=== false`：字段缺失属于「无法确认就绪」，
 * 按未就绪处理才不会把用户推到必然失败的授权跳转。
 * 请求失败（backendConfig 为 null）不走这里，见 configFailed。
 */
const configMissing = computed(() => {
  const cfg = backendConfig.value;
  if (!cfg) return false;
  return CONFIG_FIELDS.some((f) => cfg[f.key] !== true);
});

/** 配置就绪：三项全部明确为 true */
const configReady = computed(
  () => Boolean(backendConfig.value) && !configMissing.value,
);

/**
 * 连接按钮是否禁用。
 *
 * 仅「明确未就绪」时禁用；config 请求失败时保持可用 —— 后端端点一挂
 * 就永久禁止连接是更差的体验，宁可让用户试一次。
 */
const connectDisabled = computed(() => configMissing.value);

/** 「配置未就绪」分支的具体缺项（可对用户展示，不含任何路径/密钥） */
const missingDetailText = computed(() => {
  const cfg = backendConfig.value;
  if (!cfg) return "";
  const missing = CONFIG_FIELDS.filter((f) => cfg[f.key] !== true).map(
    (f) => f.label,
  );
  if (missing.length === 0) return "";
  return `缺少：${missing.join("、")}。请管理员完成配置后再连接，在此之前你无需操作。`;
});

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

/**
 * 加载平台配置就绪状态。
 *
 * 失败时只置 configFailed，不抛错、不落 status，保证面板其余部分照常渲染。
 */
async function loadConfig() {
  try {
    const res = await gsc.config();
    backendConfig.value = res ?? null;
    configFailed.value = !backendConfig.value;
  } catch (err) {
    backendConfig.value = null;
    configFailed.value = true;
    log.warn("加载 GSC 配置状态失败，降级为「状态未知」:", err);
  }
}

/**
 * 并行拉取两端状态。
 *
 * 刻意不串行 await：串行会让首屏等待两个 RTT 叠加。两个请求各自 独立 try/catch，
 * 任一失败都不影响另一个。
 */
function loadAll() {
  return Promise.all([loadStatus(), loadConfig()]);
}

/** 刷新后的结果摘要（D-G7：未连接时也必须给出可读反馈，不能「点了没反应」） */
const lastRefreshSummary = ref("");

/**
 * D-G7：刷新按钮的显式反馈。
 *
 * 根因：此前刷新按钮直接绑 loadAll，未连接状态下两个请求都很快返回且页面内容不变
 * （未连接 → 空态不变），用户看不到加载、也看不到任何结果 ⇒ 像是「点了没反应」。
 *
 * 现在：loading 由按钮自身 loading 态承接；结束后按真实状态给出差异化结果文案
 * （仍未连接 / 配置未就绪 / 已连接且站点数），并写到页面可见的 refresh-summary 上。
 */
async function refreshAll() {
  if (loading.value) return; // 防抖：刷新进行中不重复发起
  lastRefreshSummary.value = "";

  await Promise.all([loadStatus(), loadConfig()]);

  let summary;
  if (connected.value) {
    const siteCount = (status.value?.sites || []).length;
    summary = `已刷新：已连接 ${status.value?.email || "Google 账号"}，授权网站 ${siteCount} 个`;
    ElMessage.success(summary);
  } else if (configMissing.value) {
    summary = "已刷新：仍未连接，平台侧的 Google 授权配置尚未就绪";
    ElMessage.warning(summary);
  } else if (configFailed.value) {
    summary = "已刷新：仍未连接，暂时读不到平台配置状态，可尝试连接或联系管理员";
    ElMessage.warning(summary);
  } else {
    summary = "已刷新：仍未连接 Google Search Console，可点击「连接状态」卡片中的按钮开始授权";
    ElMessage.info(summary);
  }

  lastRefreshSummary.value = summary;
}

/** 指引步骤 1 的动作：把焦点直接落到真实的连接按钮上（不靠「上方/下方」描述位置） */
function focusConnectButton() {
  const btn = document.querySelector(
    '[data-testid="gsc-connect-button"]',
  );
  if (!btn) return;
  btn.scrollIntoView({ behavior: "smooth", block: "center" });
  btn.focus?.();
}

async function handleConnect() {
  // 防御：按钮已禁用时不应发起请求（避免用户点到必然失败的链路）
  if (connectDisabled.value) return;
  connecting.value = true;
  try {
    const res = await gsc.connect();
    if (res?.auth_url) {
      // 跳转到 Google 授权页，授权后回调处理完成跳回
      window.location.href = res.auth_url;
    } else {
      const message = typeof res?.message === 'string' ? res.message : '连接失败，请检查配置'
      ElMessage.error(message)
      loadAll()
    }
  } catch (err) {
    const detail = err?.response?.data?.detail
    ElMessage.error(typeof detail === 'string' ? detail : 'GSC 连接失败，请检查后端凭证配置')
    loadAll()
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
    loadAll()
  } catch (err) {
    ElMessage.error('断开失败：' + (err?.message || '未知错误'))
  }
}

onMounted(loadAll)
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

.guide-intro {
  font-size: 13px;
  color: var(--el-text-color-regular);
  margin: 0 0 8px;
}

.guide-steps {
  margin: 0;
  padding-left: 20px;
  font-size: 13px;
  line-height: 1.9;
  color: var(--el-text-color-regular);
}

.step-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* D-G7：刷新结果反馈条，未连接时也能看到「刚才那次刷新查到了什么」 */
.refresh-summary {
  margin: 0;
  padding: 8px 12px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--el-text-color-regular);
  background: var(--el-color-info-light-9);
  border-left: 3px solid var(--el-color-info);
  border-radius: var(--el-border-radius-base);
}
</style>
