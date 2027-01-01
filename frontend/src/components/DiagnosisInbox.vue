<template>
  <el-button
    v-if="allowed"
    data-testid="diagnosis-inbox-open"
    size="small"
    @click="open"
    >诊断预约</el-button
  >
  <el-dialog
    v-if="allowed"
    v-model="visible"
    title="诊断预约"
    width="min(720px, 94vw)"
    append-to-body
    destroy-on-close
    :close-on-click-modal="false"
  >
    <section v-if="visible" class="inbox" aria-label="诊断预约列表">
      <p class="muted">
        最近 100 条预约 ·
        仅供管理员人工核对。不会自动联系客户、访问官网或执行诊断。
      </p>
      <el-button
        data-testid="diagnosis-inbox-refresh"
        :disabled="busy"
        @click="load"
        >刷新预约</el-button
      >
      <p v-if="busy" role="status">正在读取预约…</p>
      <p v-else-if="problem" role="alert">{{ problem }}</p>
      <p v-else-if="!rows.length">暂无诊断预约</p>
      <article
        v-for="row in rows"
        :key="row.id"
        data-testid="diagnosis-booking"
      >
        <h3>{{ row.brand }}</h3>
        <dl>
          <dt>回执号</dt>
          <dd>{{ row.id }}</dd>
          <dt>登记时间</dt>
          <dd>
            <time :datetime="row.created_at">{{ stamp(row.created_at) }}</time>
          </dd>
          <dt>提交的官网（未核验）</dt>
          <dd>{{ row.website }}</dd>
          <dt>采购问题</dt>
          <dd>{{ row.question }}</dd>
        </dl>
        <p v-if="!row.email" class="muted">未留邮箱，无法主动联系人。</p>
        <template v-else>
          <el-button
            size="small"
            :aria-expanded="revealed === row.id"
            @click="revealed = revealed === row.id ? null : row.id"
            >{{
              revealed === row.id ? "隐藏联系邮箱" : "查看联系邮箱"
            }}</el-button
          >
          <p v-if="revealed === row.id" data-testid="diagnosis-booking-email">
            {{ row.email }}
          </p>
        </template>
      </article>
    </section>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { request } from "@/api/client";
import { useUserStore } from "@/stores/user";

interface Booking {
  id: string;
  website: string;
  brand: string;
  question: string;
  email: string | null;
  created_at: string;
}

const account = useUserStore();
const allowed = computed(
  () => account.isAdmin && account.isLoggedIn && account.userInfo.id !== null,
);
const visible = ref(false);
const busy = ref(false);
const problem = ref("");
const rows = ref<Booking[]>([]);
const revealed = ref<string | null>(null);
let sequence = 0;

function clear() {
  sequence++;
  busy.value = false;
  rows.value = [];
  revealed.value = null;
  problem.value = "";
}

watch(
  () => [account.userInfo.id, account.isAdmin, account.token],
  () => {
    visible.value = false;
    clear();
  },
  { flush: "sync" },
);
watch(
  visible,
  (shown) => {
    if (!shown) clear();
  },
  { flush: "sync" },
);
onBeforeUnmount(clear);

function open() {
  if (!allowed.value) return;
  visible.value = true;
  void load();
}

async function load() {
  if (!allowed.value || !visible.value || busy.value) return;
  clear();
  const token = sequence;
  busy.value = true;
  try {
    const res = await request.get<{ success: boolean; data: unknown }>(
      "/diagnosis/bookings",
      { silent: true },
    );
    if (token !== sequence || !allowed.value || !visible.value) return;
    if (
      res.success !== true ||
      !Array.isArray(res.data) ||
      !res.data.every(isBooking)
    )
      throw new Error();
    const validRows: Booking[] = res.data;
    rows.value = validRows.map(
      ({ id, website, brand, question, email, created_at }) => ({
        id,
        website,
        brand,
        question,
        email,
        created_at,
      }),
    );
  } catch {
    if (token === sequence) problem.value = "未能读取预约，请刷新重试。";
  } finally {
    if (token === sequence) busy.value = false;
  }
}

function isBooking(value: unknown): value is Booking {
  if (!value || typeof value !== "object") return false;
  const row = value as Record<string, unknown>;
  return (
    typeof row.id === "string" &&
    typeof row.website === "string" &&
    typeof row.brand === "string" &&
    typeof row.question === "string" &&
    typeof row.created_at === "string" &&
    (row.email === null || typeof row.email === "string")
  );
}

function stamp(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "时间未知" : date.toLocaleString();
}
</script>

<style scoped>
.inbox {
  overflow-wrap: anywhere;
}
.muted {
  color: var(--el-text-color-secondary);
}
article {
  border-top: 1px solid var(--el-border-color-light);
  margin-top: 14px;
  padding: 14px 0;
}
h3 {
  margin: 0 0 10px;
}
dl {
  display: grid;
  grid-template-columns: minmax(5em, 8em) minmax(0, 1fr);
  gap: 6px 12px;
}
dt {
  color: var(--el-text-color-secondary);
}
dd {
  margin: 0;
  white-space: pre-wrap;
}
@media (max-width: 480px) {
  dl {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
