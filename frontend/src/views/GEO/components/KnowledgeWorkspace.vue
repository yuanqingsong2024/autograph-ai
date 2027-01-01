<template>
  <div class="knowledge-workspace">
    <DocumentImport
      v-if="baseId && store.currentCampaignId"
      :key="baseId"
      :campaign="store.currentCampaignId"
      :kb="baseId"
      @done="reloadDocuments"
    />
    <el-row :gutter="16">
      <el-col :span="12">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>知识条目</span>
              <el-button type="primary" size="small" @click="openEntryDialog()">
                新建条目
              </el-button>
            </div>
          </template>
          <el-input
            v-model="searchQuery"
            placeholder="搜索条目"
            clearable
            size="small"
            class="mb-12"
          />
          <el-table
            :data="filteredEntries"
            highlight-current-row
            empty-text="暂无条目"
            size="small"
            @current-change="selectEntry"
          >
            <el-table-column
              prop="title"
              label="标题"
              min-width="140"
              show-overflow-tooltip
            />
            <el-table-column prop="entry_type" label="类型" width="120">
              <template #default="{ row }">
                <el-tag :type="entryTypeTag(row.entry_type)" size="small">
                  {{ entryTypeLabel(row.entry_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="is_active" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                  {{ row.is_active ? "启用" : "停用" }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
          <el-empty
            v-if="filteredEntries.length === 0"
            description="暂无知识条目"
          />
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>修订历史</span>
              <template v-if="selectedEntry">
                <el-button
                  type="primary"
                  size="small"
                  :disabled="!selectedEntry"
                  @click="openRevisionDialog"
                >
                  新建修订
                </el-button>
                <el-button
                  type="success"
                  size="small"
                  :disabled="!eligibleRevisions.length"
                  @click="createSnapshot"
                >
                  创建快照
                </el-button>
              </template>
            </div>
          </template>
          <el-empty
            v-if="!selectedEntry"
            description="请先选择左侧条目查看修订"
          />
          <el-empty v-else-if="revisions.length === 0" description="暂无修订" />
          <el-table v-else :data="revisions" size="small" empty-text="暂无修订">
            <el-table-column prop="revision_no" label="#" width="50" />
            <el-table-column prop="review_status" label="审核状态" width="110">
              <template #default="{ row }">
                <el-tag :type="reviewStatusTag(row.review_status)" size="small">
                  {{ reviewStatusLabel(row.review_status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="expires_at" label="到期时间" width="120">
              <template #default="{ row }">
                <span v-if="row.expires_at">{{
                  formatDate(row.expires_at)
                }}</span>
                <span v-else class="text-muted">长期有效</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="180" fixed="right">
              <template #default="{ row }">
                <el-button
                  v-if="row.review_status === 'draft'"
                  link
                  type="primary"
                  size="small"
                  @click="submitRevision(row)"
                >
                  提交审核
                </el-button>
                <template v-else-if="row.review_status === 'pending_review'">
                  <el-button
                    link
                    type="success"
                    size="small"
                    @click="reviewRevision(row, 'approve')"
                  >
                    批准
                  </el-button>
                  <el-button
                    link
                    type="danger"
                    size="small"
                    @click="openRejectDialog(row)"
                  >
                    驳回
                  </el-button>
                </template>
                <el-button
                  v-else-if="
                    row.review_status === 'approved' && !row.expires_at
                  "
                  link
                  type="warning"
                  size="small"
                  @click="expireRevision(row)"
                >
                  过期
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 新建/编辑条目对话框 -->
    <el-dialog
      v-model="entryDialogVisible"
      :title="'新建知识条目'"
      width="480px"
    >
      <el-form :model="entryForm" label-width="80px">
        <el-form-item label="条目键" required>
          <el-input
            v-model="entryForm.entry_key"
            placeholder="如 brand_intro"
          />
        </el-form-item>
        <el-form-item label="标题" required>
          <el-input v-model="entryForm.title" placeholder="条目标题" />
        </el-form-item>
        <el-form-item label="类型" required>
          <el-select v-model="entryForm.entry_type" class="w-full">
            <el-option
              v-for="(label, value) in ENTRY_TYPE_LABELS"
              :key="value"
              :label="label"
              :value="value"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="entryDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingEntry" @click="saveEntry">
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 新建修订对话框 -->
    <el-dialog
      v-model="revisionDialogVisible"
      title="新建知识修订"
      width="560px"
    >
      <el-form :model="revisionForm" label-width="80px">
        <el-form-item label="正文" required>
          <el-input
            v-model="revisionForm.content"
            type="textarea"
            :rows="6"
            placeholder="事实正文（创建后不可修改）"
          />
        </el-form-item>
        <el-form-item label="有效起">
          <el-date-picker
            v-model="revisionForm.valid_from"
            type="datetime"
            placeholder="可选"
          />
        </el-form-item>
        <el-form-item label="到期">
          <el-date-picker
            v-model="revisionForm.expires_at"
            type="datetime"
            placeholder="可选，留空为长期有效"
          />
        </el-form-item>
        <el-form-item label="关联来源">
          <el-select
            v-model="revisionForm.source_ids"
            multiple
            filterable
            class="w-full"
            placeholder="选择来源（至少一个才能提交审核）"
          >
            <el-option
              v-for="source in store.sources"
              :key="source.id"
              :label="source.title"
              :value="source.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="revisionDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="savingRevision"
          @click="saveRevision"
        >
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 驳回理由对话框 -->
    <el-dialog v-model="rejectDialogVisible" title="驳回修订" width="420px">
      <el-input
        v-model="rejectReason"
        type="textarea"
        :rows="3"
        placeholder="请输入驳回理由（必填）"
      />
      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button
          type="danger"
          :disabled="!rejectReason.trim()"
          @click="confirmReject"
        >
          确认驳回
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
  type EntryType,
  type KnowledgeEntry,
  type KnowledgeRevision,
} from "@/api/modules/geo_trusted";

const emit = defineEmits<{ snapshot: [] }>();
const ENTRY_TYPE_LABELS: Record<EntryType, string> = {
  brand_fact: "品牌事实",
  product: "产品",
  service: "服务",
  case: "案例",
  qualification: "资质",
  prohibited_claim: "禁用表述",
  competitor: "竞品",
};

function entryTypeLabel(t: string): string {
  return ENTRY_TYPE_LABELS[t as EntryType] ?? t;
}

function entryTypeTag(
  t: string,
): "success" | "info" | "warning" | "danger" | "primary" {
  const map: Record<
    string,
    "success" | "info" | "warning" | "danger" | "primary"
  > = {
    brand_fact: "success",
    product: "primary",
    service: "primary",
    case: "info",
    qualification: "warning",
    prohibited_claim: "danger",
    competitor: "info",
  };
  return map[t] ?? "info";
}

function reviewStatusLabel(s: string): string {
  const map: Record<string, string> = {
    draft: "草稿",
    pending_review: "待审",
    approved: "已批准",
    rejected: "已驳回",
    expired: "已过期",
  };
  return map[s] ?? s;
}

function reviewStatusTag(s: string): "success" | "info" | "warning" | "danger" {
  const map: Record<string, "success" | "info" | "warning" | "danger"> = {
    draft: "info",
    pending_review: "warning",
    approved: "success",
    rejected: "danger",
    expired: "danger",
  };
  return map[s] ?? "info";
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("zh-CN");
}

const store = useGeoTrustedStore();

const searchQuery = ref("");
const selectedEntry = ref<KnowledgeEntry | null>(null);
const revisions = ref<KnowledgeRevision[]>([]);
const entryDialogVisible = ref(false);
const revisionDialogVisible = ref(false);
const rejectDialogVisible = ref(false);
const savingEntry = ref(false);
const savingRevision = ref(false);
const rejectReason = ref("");
const rejectTarget = ref<Record<string, unknown> | null>(null);

const entryForm = ref({
  entry_key: "",
  title: "",
  entry_type: "brand_fact" as EntryType,
});
const revisionForm = ref({
  content: "",
  valid_from: null as string | null,
  expires_at: null as string | null,
  source_ids: [] as number[],
});

import DocumentImport from "./DocumentImport.vue";
async function reloadDocuments(id: number) {
  if (baseId.value === id)
    await Promise.all([store.fetchEntries(id), store.fetchSources(id)]);
}
const baseId = computed(() => store.knowledgeBases[0]?.id ?? null);

const filteredEntries = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  if (!q) return store.entries;
  return store.entries.filter(
    (e) =>
      e.title.toLowerCase().includes(q) ||
      e.entry_key.toLowerCase().includes(q),
  );
});

const eligibleRevisions = computed(() =>
  revisions.value.filter((r) => {
    const status = r.review_status;
    const expired =
      r.expires_at !== null && new Date(r.expires_at as string) <= new Date();
    return status === "approved" && !expired;
  }),
);

function openEntryDialog(): void {
  entryForm.value = { entry_key: "", title: "", entry_type: "brand_fact" };
  entryDialogVisible.value = true;
}

function openRevisionDialog(): void {
  revisionForm.value = {
    content: "",
    valid_from: null,
    expires_at: null,
    source_ids: [],
  };
  revisionDialogVisible.value = true;
}

async function selectEntry(entry: KnowledgeEntry | null): Promise<void> {
  selectedEntry.value = entry;
  if (entry) {
    revisions.value = await store.fetchEntryDetail(entry.id);
  } else {
    revisions.value = [];
  }
}

async function saveEntry(): Promise<void> {
  if (!baseId.value) {
    ElMessage.warning("请先在顶部选择 Campaign 并创建知识库");
    return;
  }
  if (!entryForm.value.entry_key.trim() || !entryForm.value.title.trim()) {
    ElMessage.warning("条目键和标题必填");
    return;
  }
  savingEntry.value = true;
  try {
    await geoTrustedApi.createEntry(baseId.value, {
      entry_key: entryForm.value.entry_key.trim(),
      entry_type: entryForm.value.entry_type,
      title: entryForm.value.title.trim(),
    });
    ElMessage.success("条目创建成功");
    entryDialogVisible.value = false;
    await store.fetchEntries(baseId.value);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建条目失败");
  } finally {
    savingEntry.value = false;
  }
}

async function saveRevision(): Promise<void> {
  if (!selectedEntry.value) return;
  if (!revisionForm.value.content.trim()) {
    ElMessage.warning("修订正文必填");
    return;
  }
  savingRevision.value = true;
  try {
    await geoTrustedApi.createRevision(selectedEntry.value.id, {
      content: revisionForm.value.content.trim(),
      valid_from: revisionForm.value.valid_from ?? undefined,
      expires_at: revisionForm.value.expires_at ?? undefined,
      source_ids: revisionForm.value.source_ids,
    });
    ElMessage.success("修订创建成功");
    revisionDialogVisible.value = false;
    revisions.value = await store.fetchEntryDetail(selectedEntry.value.id);
  } catch (err) {
    ElMessage.error((err as Error).message || "创建修订失败");
  } finally {
    savingRevision.value = false;
  }
}

async function submitRevision(row: Record<string, unknown>): Promise<void> {
  try {
    await geoTrustedApi.submitRevision(row.id as number);
    ElMessage.success("已提交审核");
    await refreshRevisions();
  } catch (err) {
    ElMessage.error((err as Error).message || "提交审核失败");
  }
}

async function reviewRevision(
  row: Record<string, unknown>,
  decision: "approve" | "reject",
): Promise<void> {
  try {
    await geoTrustedApi.reviewRevision(
      row.id as number,
      decision,
      "管理员审核通过",
    );
    ElMessage.success("审核完成");
    await refreshRevisions();
  } catch (err) {
    ElMessage.error((err as Error).message || "审核失败");
  }
}

function openRejectDialog(row: Record<string, unknown>): void {
  rejectTarget.value = row;
  rejectReason.value = "";
  rejectDialogVisible.value = true;
}

async function confirmReject(): Promise<void> {
  if (!rejectTarget.value) return;
  try {
    await geoTrustedApi.reviewRevision(
      rejectTarget.value.id as number,
      "reject",
      rejectReason.value.trim(),
    );
    ElMessage.success("已驳回");
    rejectDialogVisible.value = false;
    await refreshRevisions();
  } catch (err) {
    ElMessage.error((err as Error).message || "驳回失败");
  }
}

async function expireRevision(row: Record<string, unknown>): Promise<void> {
  try {
    await geoTrustedApi.expireRevision(row.id as number, "管理员手动过期");
    ElMessage.success("修订已过期");
    await refreshRevisions();
  } catch (err) {
    ElMessage.error((err as Error).message || "过期操作失败");
  }
}

async function createSnapshot(): Promise<void> {
  const revisionIds = eligibleRevisions.value.map((r) => r.id as number);
  if (revisionIds.length === 0) {
    ElMessage.warning("没有符合条件（已批准且未过期）的修订");
    return;
  }
  try {
    const snapshot = await geoTrustedApi.createSnapshot(
      baseId.value as number,
      revisionIds,
    );
    emit("snapshot");
    ElMessage.success(
      `快照创建成功：${snapshot.snapshot_hash.slice(0, 12)}...`,
    );
  } catch (err) {
    ElMessage.error((err as Error).message || "创建快照失败");
  }
}

async function refreshRevisions(): Promise<void> {
  if (selectedEntry.value) {
    revisions.value = await store.fetchEntryDetail(selectedEntry.value.id);
  }
}

onMounted(async () => {
  if (baseId.value && store.entries.length === 0) {
    await store.fetchEntries(baseId.value);
  }
});
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.mb-12 {
  margin-bottom: 12px;
}
.text-muted {
  color: var(--el-text-color-secondary);
}
.w-full {
  width: 100%;
}
</style>
