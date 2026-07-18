<template>
  <div class="seo-quota-admin">
    <!-- 顶部说明 -->
    <el-card class="header-card" shadow="never">
      <div class="header-row">
        <div class="header-text">
          <h3 class="title">🛡️ SEO 套餐管理</h3>
          <p class="desc">查看所有用户的 SEO 优化配额，并升级/降级其套餐。仅管理员可见。</p>
        </div>
        <el-button :loading="loading" @click="refresh">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </el-card>

    <!-- 用户配额表 -->
    <el-card class="table-card" shadow="never">
      <el-table
        :data="users"
        v-loading="loading"
        stripe
        class="quota-table"
      >
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="用户名" min-width="120" show-overflow-tooltip />
        <el-table-column prop="email" label="邮箱" min-width="180" show-overflow-tooltip />
        <el-table-column label="当前套餐" width="120">
          <template #default="{ row }">
            <el-tag :type="planTagType(row.seo_quota?.plan)" effect="dark" size="small">
              {{ planLabel(row.seo_quota?.plan) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="今日用量" width="140">
          <template #default="{ row }">
            <span v-if="row.seo_quota">
              {{ row.seo_quota.daily.used }} / {{ row.seo_quota.daily.limit }}
              <span class="remaining-hint">（剩 {{ row.seo_quota.daily.remaining }}）</span>
            </span>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="本月用量" width="140">
          <template #default="{ row }">
            <span v-if="row.seo_quota">
              {{ row.seo_quota.monthly.used }} / {{ row.seo_quota.monthly.limit }}
              <span class="remaining-hint">（剩 {{ row.seo_quota.monthly.remaining }}）</span>
            </span>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag
              v-if="row.seo_quota"
              :type="row.seo_quota.is_active ? 'success' : 'info'"
              size="small"
            >
              {{ row.seo_quota.is_active ? '启用' : '停用' }}
            </el-tag>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="切换套餐" width="280" fixed="right">
          <template #default="{ row }">
            <div class="plan-action">
              <el-select
                v-model="pendingPlan[row.id]"
                :placeholder="row.seo_quota?.plan || 'free'"
                size="small"
                style="width: 180px"
                @change="(val: unknown) => onPlanSelect(row.id, val as string)"
              >
                <el-option
                  v-for="opt in planOptions"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </el-select>
              <el-button
                size="small"
                type="primary"
                :loading="saving && savingUserId === row.id"
                :disabled="pendingPlan[row.id] === undefined || pendingPlan[row.id] === row.seo_quota?.plan"
                @click="applyPlan(row.id)"
              >
                应用
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-row">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="total"
          layout="total, sizes, prev, pager, next"
          @size-change="onPageChange"
          @current-change="onPageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue";
import { Refresh } from "@element-plus/icons-vue";
import { useSEOQuotaAdmin, type UserQuotaRow } from "../composables/useSEOQuotaAdmin";

const { users, total, loading, saving, savingUserId, fetchUsers, setUserPlan } =
  useSEOQuotaAdmin();

const currentPage = ref(1);
const pageSize = ref(20);
// 每行待应用的套餐选择 { [userId]: plan }
const pendingPlan = reactive<Record<number, string>>({});

const planOptions = [
  { value: "free", label: "免费版（1次/日，1次/月）" },
  { value: "personal", label: "个人版（10次/日，30次/月）" },
  { value: "team", label: "团队版（100次/日，300次/月）" },
];

function planLabel(plan?: string): string {
  if (plan === "personal") return "个人版";
  if (plan === "team") return "团队版";
  return "免费版";
}

function planTagType(plan?: string): "primary" | "success" | "warning" {
  if (plan === "team") return "success";
  if (plan === "personal") return "primary";
  return "warning";
}

function onPlanSelect(userId: number, _val: string) {
  // 仅记录选择，实际应用在点「应用」时触发
  void userId;
}

async function applyPlan(userId: number) {
  const plan = pendingPlan[userId];
  if (!plan) return;
  const ok = await setUserPlan(userId, plan, true);
  if (ok) {
    delete pendingPlan[userId];
  }
}

async function onPageChange() {
  await fetchUsers({
    limit: pageSize.value,
    offset: (currentPage.value - 1) * pageSize.value,
  });
}

async function refresh() {
  await fetchUsers({
    limit: pageSize.value,
    offset: (currentPage.value - 1) * pageSize.value,
  });
}

onMounted(() => {
  fetchUsers({ limit: pageSize.value, offset: 0 });
});
</script>

<style scoped lang="scss">
.seo-quota-admin {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.header-card {
  .header-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .title {
    font-size: 16px;
    font-weight: 600;
    margin: 0 0 6px 0;
  }

  .desc {
    font-size: 13px;
    color: var(--el-text-color-secondary);
    margin: 0;
  }
}

.quota-table {
  width: 100%;
}

.remaining-hint {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.muted {
  color: var(--el-text-color-placeholder);
}

.plan-action {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pagination-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>