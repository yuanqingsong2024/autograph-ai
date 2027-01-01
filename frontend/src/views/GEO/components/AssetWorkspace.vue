<template>
  <div class="asset-workspace">
    <el-card shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>内容资产</span>
        </div>
      </template>
      <el-empty
        v-if="assets.length === 0"
        description="暂无内容资产（先在内容生产视图生成）"
      />
      <el-table v-else :data="assets" size="small" @row-click="selectAsset">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column prop="title" label="标题" min-width="180" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="assetStatusTag(row.status)" size="small">
              {{ assetStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="current_version_id" label="当前版本" width="100">
          <template #default="{ row }">
            <span v-if="row.current_version_id"
              >#{{ row.current_version_id }}</span
            >
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="140">
          <template #default="{ row }">
            {{ formatDateTime(row.updated_at) }}
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card v-if="selectedAsset" shadow="never" class="mb-16">
      <template #header>
        <div class="card-header">
          <span>资产 #{{ selectedAsset.id }} · {{ selectedAsset.title }}</span>
          <div class="card-actions">
            <el-button
              v-if="latestDraftVersion"
              size="small"
              type="primary"
              @click="submitReview"
            >
              提交审核
            </el-button>
            <el-button
              v-if="latestApprovedVersion"
              size="small"
              type="success"
              :disabled="publishing"
              @click="openPublishDialog"
            >
              发布
            </el-button>
          </div>
        </div>
      </template>
      <el-table :data="selectedAsset.versions ?? []" size="small">
        <el-table-column prop="version" label="版本" width="60" />
        <el-table-column prop="approval_status" label="审核状态" width="110">
          <template #default="{ row }">
            <el-tag :type="approvalTag(row.approval_status)" size="small">
              {{ approvalLabel(row.approval_status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="标题" min-width="160" />
        <el-table-column prop="content_hash" label="内容哈希" min-width="150">
          <template #default="{ row }">
            <span class="mono">{{ row.content_hash.slice(0, 16) }}...</span>
          </template>
        </el-table-column>
        <el-table-column label="质量门" width="100">
          <template #default="{ row }">
            <el-tag
              v-if="row.quality_report"
              :type="row.quality_report.overall_passed ? 'success' : 'danger'"
              size="small"
            >
              {{ row.quality_report.overall_passed ? "通过" : "失败" }}
            </el-tag>
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="CORE-EEAT" width="180">
          <template #default="{ row }">
            <CoreEeatBadge :core-eeat="row.quality_report?.core_eeat ?? null" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.approval_status === 'pending_review'"
              link
              type="success"
              size="small"
              @click="openReviewDialog(row, 'approve')"
            >
              批准
            </el-button>
            <el-button
              v-if="row.approval_status === 'pending_review'"
              link
              type="danger"
              size="small"
              @click="openReviewDialog(row, 'reject')"
            >
              驳回
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 发布执行 -->
    <el-card v-if="selectedAsset" shadow="never">
      <template #header>
        <div class="card-header">
          <span>发布执行</span>
        </div>
      </template>
      <el-empty
        v-if="visiblePublications.length === 0"
        description="暂无发布执行"
      />
      <el-table v-else :data="visiblePublications" size="small">
        <el-table-column prop="id" label="#" width="50" />
        <el-table-column prop="channel" label="渠道" width="120" />
        <el-table-column prop="status" label="状态" width="160">
          <template #default="{ row }">
            <el-tag :type="pubStatusTag(row.status)" size="small">
              {{ pubStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="publish_url"
          label="发布地址"
          min-width="180"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span v-if="row.publish_url">{{ row.publish_url }}</span>
            <span v-else class="text-muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button
              v-if="
                row.status === 'awaiting_manual_confirmation' ||
                (row.status === 'published' &&
                  !row.publish_url &&
                  ['manual', 'manual_import', 'offline'].includes(row.channel))
              "
              link
              type="success"
              size="small"
              @click="openConfirmDialog(row)"
            >
              {{ row.status === "published" ? "回填网址" : "确认" }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 发布对话框 -->
    <el-dialog
      v-model="publishDialogVisible"
      title="创建发布执行"
      width="420px"
    >
      <el-form :model="publishForm" label-width="80px">
        <el-form-item label="渠道" required>
          <el-input
            v-model="publishForm.channel"
            placeholder="手动发布填 manual"
          />
        </el-form-item>
        <el-form-item label="配置引用">
          <el-input v-model="publishForm.config_ref" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="publishDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="publishing"
          @click="createPublication"
        >
          创建
        </el-button>
      </template>
    </el-dialog>

    <!-- 审核对话框 -->
    <el-dialog v-model="reviewDialogVisible" title="资产版本审核" width="520px">
      <div v-if="reviewTarget" class="review-dialog-meta">
        <span class="mono">版本 #{{ reviewTarget.version }}</span>
        <span>{{ reviewTarget.title }}</span>
      </div>
      <CoreEeatReviewPanel
        v-if="reviewTarget?.quality_report?.core_eeat"
        :core-eeat="reviewTarget.quality_report.core_eeat"
      />
      <el-input
        v-model="reviewReason"
        type="textarea"
        :rows="3"
        placeholder="请输入审核理由（必填）"
        class="review-reason"
      />
      <template #footer>
        <el-button @click="reviewDialogVisible = false">取消</el-button>
        <el-button
          :type="reviewDecision === 'approve' ? 'success' : 'danger'"
          :disabled="!reviewReason.trim()"
          @click="confirmReview"
        >
          {{ reviewDecision === "approve" ? "批准" : "驳回" }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 人工发布确认对话框 -->
    <el-dialog
      v-model="confirmDialogVisible"
      title="人工发布确认"
      width="460px"
    >
      <el-form :model="confirmForm" label-width="80px">
        <el-form-item label="发布地址">
          <el-input
            v-model="confirmForm.url"
            placeholder="https://... 月报必填"
          />
        </el-form-item>
        <el-form-item label="修改日期">
          <input
            v-model="confirmForm.modified_on"
            type="date"
            aria-label="修改日期"
          />
        </el-form-item>
        <el-form-item label="证据 ID">
          <el-input-number v-model="confirmForm.evidence_id" :min="1" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="confirmDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmPublication">
          确认发布
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import { useGeoTrustedStore } from "@/stores/geo_trusted";
import {
  geoTrustedApi,
  type ContentAsset,
  type AssetVersion,
  type PublicationExecution,
} from "@/api/modules/geo_trusted";
import CoreEeatBadge from "./CoreEeatBadge.vue";
import CoreEeatReviewPanel from "./CoreEeatReviewPanel.vue";
import { extractApiErrorMessage } from "@/utils/api-error";

const store = useGeoTrustedStore();

const selectedAsset = ref<ContentAsset | null>(null);
const publications = ref<PublicationExecution[]>([]);
const visiblePublications = computed(() =>
  publications.value.filter((pub) =>
    selectedAsset.value?.versions?.some((v) => v.id === pub.asset_version_id),
  ),
);

async function loadPublications(id: number) {
  try {
    const rows = await geoTrustedApi.listPublications(id);
    if (campaignId.value === id) publications.value = rows;
  } catch {
    ElMessage.warning("发布记录加载失败，请刷新重试");
  }
}
const publishing = ref(false);
const publishDialogVisible = ref(false);
const reviewDialogVisible = ref(false);
const confirmDialogVisible = ref(false);
const reviewReason = ref("");
const reviewDecision = ref<"approve" | "reject">("approve");
const reviewTarget = ref<AssetVersion | null>(null);
const confirmTarget = ref<PublicationExecution | null>(null);

const publishForm = ref({ channel: "manual", config_ref: "" });
const confirmForm = ref({
  url: "",
  modified_on: "",
  evidence_id: null as number | null,
});

const campaignId = computed(() => store.currentCampaignId);
const assets = computed(() => store.assets);

const latestDraftVersion = computed(() => {
  if (!selectedAsset.value?.versions) return null;
  return (
    selectedAsset.value.versions
      .filter((v) => v.approval_status === "draft")
      .sort((a, b) => b.version - a.version)[0] ?? null
  );
});

const latestApprovedVersion = computed(() => {
  if (!selectedAsset.value?.versions) return null;
  return (
    selectedAsset.value.versions
      .filter((v) => v.approval_status === "approved")
      .sort((a, b) => b.version - a.version)[0] ?? null
  );
});

function assetStatusLabel(s: string): string {
  const map: Record<string, string> = {
    draft: "草稿",
    pending_review: "待审",
    approved: "已批准",
    published: "已发布",
    monitoring: "监测中",
  };
  return map[s] ?? s;
}

function assetStatusTag(s: string): "info" | "warning" | "success" | "primary" {
  const map: Record<string, "info" | "warning" | "success" | "primary"> = {
    draft: "info",
    pending_review: "warning",
    approved: "success",
    published: "primary",
    monitoring: "primary",
  };
  return map[s] ?? "info";
}

function approvalLabel(s: string): string {
  const map: Record<string, string> = {
    draft: "草稿",
    pending_review: "待审",
    approved: "已批准",
    rejected: "已驳回",
  };
  return map[s] ?? s;
}

function approvalTag(s: string): "info" | "warning" | "success" | "danger" {
  const map: Record<string, "info" | "warning" | "success" | "danger"> = {
    draft: "info",
    pending_review: "warning",
    approved: "success",
    rejected: "danger",
  };
  return map[s] ?? "info";
}

function pubStatusLabel(s: string): string {
  const map: Record<string, string> = {
    queued: "排队中",
    publishing: "发布中",
    published: "已发布",
    failed: "失败",
    awaiting_manual_confirmation: "待人工确认",
    recorded_only: "仅记录",
  };
  return map[s] ?? s;
}

function pubStatusTag(
  s: string,
): "info" | "warning" | "success" | "danger" | "primary" {
  const map: Record<
    string,
    "info" | "warning" | "success" | "danger" | "primary"
  > = {
    queued: "info",
    publishing: "warning",
    published: "success",
    failed: "danger",
    awaiting_manual_confirmation: "primary",
    recorded_only: "info",
  };
  return map[s] ?? "info";
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("zh-CN", { hour12: false });
}

async function selectAsset(asset: ContentAsset): Promise<void> {
  selectedAsset.value = asset;
  if (asset.versions?.length) return;
  try {
    const detail = await geoTrustedApi.getAsset(asset.id);
    if (selectedAsset.value?.id === asset.id) selectedAsset.value = detail;
  } catch (err) {
    ElMessage.error((err as Error).message || "获取资产详情失败");
  }
}

async function submitReview(): Promise<void> {
  if (!selectedAsset.value || !latestDraftVersion.value) return;
  try {
    const updated = await geoTrustedApi.submitAssetForReview(
      selectedAsset.value.id,
      latestDraftVersion.value.id,
    );
    ElMessage.success("已提交审核");
    selectedAsset.value = updated;
  } catch (err) {
    // 后端 BLOCK 时以 409 GEO_CORE_EEAT_BLOCKED 拒绝：展示后端消息与错误码，不吞错误
    ElMessage.error(extractApiErrorMessage(err, "提交审核失败"));
  }
}

function openPublishDialog(): void {
  publishForm.value = { channel: "manual", config_ref: "" };
  publishDialogVisible.value = true;
}

async function createPublication(): Promise<void> {
  if (!latestApprovedVersion.value) return;
  if (!publishForm.value.channel.trim()) {
    ElMessage.warning("渠道必填");
    return;
  }
  publishing.value = true;
  try {
    const pub = await geoTrustedApi.createPublication({
      asset_version_id: latestApprovedVersion.value.id,
      channel: publishForm.value.channel.trim(),
      config_ref: publishForm.value.config_ref || undefined,
    });
    ElMessage.success(`发布执行已创建（#${pub.id}）`);
    publishDialogVisible.value = false;
    publications.value.push(pub);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建发布失败");
  } finally {
    publishing.value = false;
  }
}

function openReviewDialog(
  row: AssetVersion,
  decision: "approve" | "reject",
): void {
  reviewTarget.value = row;
  reviewDecision.value = decision;
  reviewReason.value = "";
  reviewDialogVisible.value = true;
}

async function confirmReview(): Promise<void> {
  if (!reviewTarget.value) return;
  try {
    await geoTrustedApi.reviewAssetVersion(
      reviewTarget.value.id,
      reviewDecision.value,
      reviewReason.value.trim(),
    );
    ElMessage.success("审核完成");
    reviewDialogVisible.value = false;
    if (selectedAsset.value) {
      selectedAsset.value = await geoTrustedApi.getAsset(
        selectedAsset.value.id,
      );
    }
  } catch (err) {
    ElMessage.error((err as Error).message || "审核失败");
  }
}

function openConfirmDialog(pub: PublicationExecution): void {
  confirmTarget.value = pub;
  confirmForm.value = { url: "", modified_on: "", evidence_id: null };
  confirmDialogVisible.value = true;
}

async function confirmPublication(): Promise<void> {
  if (!confirmTarget.value) return;
  if (!confirmForm.value.url.trim() && !confirmForm.value.evidence_id) {
    ElMessage.warning("请提供发布地址或证据 ID 至少一项");
    return;
  }
  try {
    await geoTrustedApi.confirmPublication(confirmTarget.value.id, {
      url: confirmForm.value.url.trim() || undefined,
      evidence_id: confirmForm.value.evidence_id ?? undefined,
      modified_on: confirmForm.value.modified_on || undefined,
    });
    ElMessage.success("发布已确认");
    confirmDialogVisible.value = false;
    const id = campaignId.value;
    if (id !== null)
      await Promise.all([loadPublications(id), store.fetchAssets(id)]);
  } catch (err) {
    ElMessage.error((err as Error).message || "确认发布失败");
  }
}

onMounted(async () => {
  if (campaignId.value !== null) {
    await Promise.all([
      loadPublications(campaignId.value),
      store.fetchAssets(campaignId.value),
    ]);
  }
});
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.mb-16 {
  margin-bottom: 16px;
}
.text-muted {
  color: var(--el-text-color-secondary);
}
.mono {
  font-family: monospace;
}
.review-dialog-meta {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}
.review-reason {
  margin-top: 12px;
}
</style>
