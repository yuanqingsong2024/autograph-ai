<template>
  <div class="brand-profile page-background">
    <div class="page-track">
      <div class="page-container">
        <div class="main-content-area">
          <PageHeader
            title="品牌档案"
            subtitle="沉淀品牌定位、受众与顾客原话，营销生成与 AI 内容将自动注入品牌上下文"
            :icon="PriceTag"
            :stats="headerStats"
            :compact="true"
          />

          <!-- 档案列表 -->
          <el-card class="profiles-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>我的品牌档案</span>
                <el-button type="primary" @click="openCreateDialog">
                  <el-icon><Plus /></el-icon>
                  新建品牌档案
                </el-button>
              </div>
            </template>

            <!-- N3：加载中只显示加载态——数据未回来前不判空，避免先闪「暂无品牌档案」
               再跳表格（首帧 profiles=[] 且 loading 未收敛 ⇒ 命中 v-else 空态）。 -->
            <el-skeleton
              v-if="loading"
              :rows="5"
              animated
              class="profiles-loading"
              data-testid="profiles-loading"
            />

            <el-table
              v-else-if="profiles.length"
              :data="profiles"
              highlight-current-row
              @current-change="handleSelectProfile"
            >
              <el-table-column label="名称" prop="name" min-width="180">
                <template #default="{ row }">
                  <span class="profile-name">{{
                    row.name || "未命名档案"
                  }}</span>
                </template>
              </el-table-column>
              <el-table-column label="状态" width="100">
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    :type="row.status === 'active' ? 'success' : 'info'"
                  >
                    {{ row.status === "active" ? "启用中" : "已归档" }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="当前版本" width="110" align="center">
                <template #default="{ row }">
                  <span>v{{ row.current_version ?? "-" }}</span>
                </template>
              </el-table-column>
              <el-table-column label="更新时间" prop="updated_at" width="170">
                <template #default="{ row }">
                  <span class="update-time">{{
                    formatTime(row.updated_at)
                  }}</span>
                </template>
              </el-table-column>
            </el-table>

            <!-- 空态（D-G9）：重复的「创建第一个品牌档案」入口只留一个——顶部页眉已有「新建品牌档案」主按钮，
               空态不再重复放一个同级入口，只补一句指引说明。 -->
            <el-empty
              v-else
              description="暂无品牌档案，点击右上角「新建品牌档案」开始创建"
            />
          </el-card>

          <!-- 详情 + 版本时间线 -->
          <template v-if="selectedProfile">
            <el-card class="detail-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span class="detail-title">
                    {{ selectedProfile.name || "未命名档案" }}
                    <el-tag
                      size="small"
                      :type="
                        selectedProfile.status === 'active' ? 'success' : 'info'
                      "
                      class="status-tag"
                    >
                      {{
                        selectedProfile.status === "active"
                          ? "启用中"
                          : "已归档"
                      }}
                    </el-tag>
                    <el-tag size="small" type="info" class="version-tag">
                      v{{ selectedProfile.content?.version_no ?? 1 }}
                    </el-tag>
                  </span>
                  <div class="card-actions">
                    <el-button
                      type="primary"
                      :disabled="selectedProfile.status !== 'active'"
                      @click="openEditDialog"
                    >
                      <el-icon><Edit /></el-icon>
                      提交新版本
                    </el-button>
                    <!-- D-M4：EP 的 el-popconfirm 默认 width=150px，装不下 20 字中文标题
                       ⇒ 会断在「注/入」「确/定」中间。显式加宽到 320px，
                       并配合下方 :deep() 的 word-break 规则禁止 CJK 逐字断行。 -->
                    <el-popconfirm
                      title="归档后将不再注入营销生成，确定归档？"
                      :width="320"
                      confirm-button-text="归档"
                      cancel-button-text="取消"
                      popper-class="archive-confirm-popper"
                      :disabled="selectedProfile.status !== 'active'"
                      @confirm="handleArchive"
                    >
                      <template #reference>
                        <el-button
                          type="danger"
                          plain
                          :disabled="selectedProfile.status !== 'active'"
                        >
                          <el-icon><Delete /></el-icon>
                          归档
                        </el-button>
                      </template>
                    </el-popconfirm>
                  </div>
                </div>
              </template>

              <el-descriptions v-if="content" :column="2" border>
                <el-descriptions-item label="一句话定位" :span="2">
                  {{ content.one_liner || "-" }}
                </el-descriptions-item>
                <el-descriptions-item label="产品做什么" :span="2">
                  {{ content.what_it_does || "-" }}
                </el-descriptions-item>
                <el-descriptions-item label="品类">
                  {{ content.category || "-" }}
                </el-descriptions-item>
                <el-descriptions-item label="商业模式">
                  {{ content.business_model || "-" }}
                </el-descriptions-item>
                <el-descriptions-item label="目标受众" :span="2">
                  {{ content.target_audience || "-" }}
                </el-descriptions-item>
                <el-descriptions-item label="用户画像" :span="2">
                  <div class="tag-list">
                    <el-tag
                      v-for="(p, i) in content.personas"
                      :key="i"
                      size="small"
                      >{{ p }}</el-tag
                    >
                    <span v-if="!content.personas.length" class="empty-hint"
                      >-</span
                    >
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="痛点" :span="2">
                  <div class="tag-list">
                    <el-tag
                      v-for="(p, i) in content.pain_points"
                      :key="i"
                      size="small"
                      type="warning"
                      >{{ p }}</el-tag
                    >
                    <span v-if="!content.pain_points.length" class="empty-hint"
                      >-</span
                    >
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="竞品" :span="2">
                  <div class="tag-list">
                    <el-tag
                      v-for="(c, i) in content.competitors"
                      :key="i"
                      size="small"
                      type="info"
                      >{{ c }}</el-tag
                    >
                    <span v-if="!content.competitors.length" class="empty-hint"
                      >-</span
                    >
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="差异化" :span="2">
                  <div class="tag-list">
                    <el-tag
                      v-for="(d, i) in content.differentiators"
                      :key="i"
                      size="small"
                      type="success"
                      >{{ d }}</el-tag
                    >
                    <span
                      v-if="!content.differentiators.length"
                      class="empty-hint"
                      >-</span
                    >
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="常见异议" :span="2">
                  <div class="tag-list">
                    <el-tag
                      v-for="(o, i) in content.objections"
                      :key="i"
                      size="small"
                      type="danger"
                      >{{ o }}</el-tag
                    >
                    <span v-if="!content.objections.length" class="empty-hint"
                      >-</span
                    >
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="顾客原话" :span="2">
                  <div class="tag-list">
                    <el-tag
                      v-for="(l, i) in content.customer_language"
                      :key="i"
                      size="small"
                      type="warning"
                      effect="plain"
                      >{{ l }}</el-tag
                    >
                    <span
                      v-if="!content.customer_language.length"
                      class="empty-hint"
                      >-</span
                    >
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="品牌语气" :span="2">
                  <div
                    v-if="Object.keys(content.brand_voice || {}).length"
                    class="kv-list"
                  >
                    <el-tag
                      v-for="(val, key) in content.brand_voice"
                      :key="key"
                      size="small"
                      effect="plain"
                      class="kv-tag"
                      >{{ key }}：{{ val }}</el-tag
                    >
                  </div>
                  <span v-else class="empty-hint">-</span>
                </el-descriptions-item>
                <el-descriptions-item label="佐证点" :span="2">
                  <div class="tag-list">
                    <el-tag
                      v-for="(p, i) in content.proof_points"
                      :key="i"
                      size="small"
                      type="success"
                      effect="plain"
                      >{{ p }}</el-tag
                    >
                    <span v-if="!content.proof_points.length" class="empty-hint"
                      >-</span
                    >
                  </div>
                </el-descriptions-item>
                <el-descriptions-item label="目标" :span="2">
                  <div
                    v-if="Object.keys(content.goals || {}).length"
                    class="kv-list"
                  >
                    <el-tag
                      v-for="(val, key) in content.goals"
                      :key="key"
                      size="small"
                      effect="plain"
                      class="kv-tag"
                      >{{ key }}：{{ val }}</el-tag
                    >
                  </div>
                  <span v-else class="empty-hint">-</span>
                </el-descriptions-item>
              </el-descriptions>
              <el-empty
                v-else
                description="该档案暂无版本内容"
                :image-size="60"
              />
            </el-card>

            <!-- 版本时间线 -->
            <el-card class="timeline-card" shadow="never">
              <template #header>
                <div class="card-header">
                  <span>版本历史</span>
                </div>
              </template>
              <el-timeline v-if="versions.length">
                <el-timeline-item
                  v-for="v in versions"
                  :key="v.version_no"
                  :timestamp="formatTime(v.created_at)"
                  :type="
                    v.version_no === (selectedProfile.content?.version_no ?? 0)
                      ? 'success'
                      : 'primary'
                  "
                  placement="top"
                >
                  <div class="version-item">
                    <span class="version-no">v{{ v.version_no }}</span>
                    <span class="version-note">{{
                      v.change_note || "（无变更说明）"
                    }}</span>
                  </div>
                </el-timeline-item>
              </el-timeline>
              <el-empty v-else description="暂无版本记录" :image-size="60" />
            </el-card>
          </template>
        </div>
      </div>

      <!-- 新建 / 提交新版本 共用的档案内容表单 -->
      <el-dialog
        v-model="dialogVisible"
        :title="
          dialogMode === 'create'
            ? '新建品牌档案'
            : `提交新版本 v${nextVersionNo}`
        "
        width="860px"
        top="4vh"
        destroy-on-close
      >
        <el-form :model="form" label-position="top">
          <div class="form-section-title">基本信息</div>
          <el-row :gutter="16">
            <el-col :span="8">
              <el-form-item label="档案名称">
                <el-input
                  v-model="form.name"
                  placeholder="如：Autograph.ai"
                  clearable
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="品类">
                <el-input
                  v-model="form.category"
                  placeholder="如：AI 内容创作 SaaS"
                  clearable
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="商业模式">
                <el-input
                  v-model="form.business_model"
                  placeholder="如：订阅制 SaaS"
                  clearable
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="一句话定位">
            <el-input
              v-model="form.one_liner"
              placeholder="用一句话说明你是谁、给谁带来什么价值"
              clearable
            />
          </el-form-item>
          <el-form-item label="产品做什么">
            <el-input
              v-model="form.what_it_does"
              type="textarea"
              :rows="2"
              placeholder="清晰描述产品的核心功能与价值"
            />
          </el-form-item>
          <el-form-item label="目标受众">
            <el-input
              v-model="form.target_audience"
              type="textarea"
              :rows="2"
              placeholder="描述你的目标用户人群"
            />
          </el-form-item>

          <div class="form-section-title">受众与差异化</div>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="用户画像">
                <el-select
                  v-model="form.personas"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  :reserve-keyword="false"
                  placeholder="输入后回车添加"
                  class="tag-select"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="痛点">
                <el-select
                  v-model="form.pain_points"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  :reserve-keyword="false"
                  placeholder="输入后回车添加"
                  class="tag-select"
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="竞品">
                <el-select
                  v-model="form.competitors"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  :reserve-keyword="false"
                  placeholder="输入后回车添加"
                  class="tag-select"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="差异化">
                <el-select
                  v-model="form.differentiators"
                  multiple
                  filterable
                  allow-create
                  default-first-option
                  :reserve-keyword="false"
                  placeholder="输入后回车添加"
                  class="tag-select"
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="常见异议">
            <el-select
              v-model="form.objections"
              multiple
              filterable
              allow-create
              default-first-option
              :reserve-keyword="false"
              placeholder="输入后回车添加"
              class="tag-select"
            />
          </el-form-item>
          <el-form-item label="顾客原话">
            <template #label>
              <span class="customer-language-label"
                >顾客原话
                <span class="label-note"
                  >（填顾客真实说过的原话，不要润色）</span
                ></span
              >
            </template>
            <el-select
              v-model="form.customer_language"
              multiple
              filterable
              allow-create
              default-first-option
              :reserve-keyword="false"
              placeholder="输入后回车添加，尽量记录顾客原话"
              class="tag-select"
            />
          </el-form-item>

          <div class="form-section-title">品牌语气 / 佐证 / 目标</div>
          <el-form-item label="品牌语气（键：值，回车添加）">
            <KVEditor v-model="form.brand_voice" />
          </el-form-item>
          <el-form-item label="佐证点">
            <el-select
              v-model="form.proof_points"
              multiple
              filterable
              allow-create
              default-first-option
              :reserve-keyword="false"
              placeholder="输入后回车添加"
              class="tag-select"
            />
          </el-form-item>
          <el-form-item label="目标（键：值，回车添加）">
            <KVEditor v-model="form.goals" />
          </el-form-item>

          <el-form-item
            :label="
              dialogMode === 'create' ? '变更说明（可选）' : '变更说明（必填）'
            "
          >
            <el-input
              v-model="form.change_note"
              type="textarea"
              :rows="2"
              :placeholder="
                dialogMode === 'create'
                  ? '说明本次填写的版本变更，如：首次填写完整档案'
                  : '请说明本次版本改了什么，方便追溯'
              "
            />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="handleSubmit">
            {{ dialogMode === "create" ? "创建档案" : "提交新版本" }}
          </el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { PriceTag, Plus, Edit, Delete } from "@element-plus/icons-vue";
import PageHeader from "@/components/PageHeader.vue";
import {
  brandProfiles,
  type BrandProfileListItem,
  type BrandProfileDetail,
  type BrandProfileContent,
} from "@/api/modules/brandProfiles";

/** 档案表单（覆盖 12 节内容） */
interface ProfileForm {
  name: string;
  one_liner: string;
  what_it_does: string;
  category: string;
  business_model: string;
  target_audience: string;
  personas: string[];
  pain_points: string[];
  competitors: string[];
  differentiators: string[];
  objections: string[];
  customer_language: string[];
  brand_voice: Record<string, string>;
  proof_points: string[];
  goals: Record<string, string>;
  change_note: string;
}

const emptyForm = (): ProfileForm => ({
  name: "",
  one_liner: "",
  what_it_does: "",
  category: "",
  business_model: "",
  target_audience: "",
  personas: [],
  pain_points: [],
  competitors: [],
  differentiators: [],
  objections: [],
  customer_language: [],
  brand_voice: {},
  proof_points: [],
  goals: {},
  change_note: "",
});

// 状态
// N3：首帧即视为加载中。onMounted 才触发 loadProfiles，若初值为 false，
// 首次渲染会以 profiles=[] 命中「暂无品牌档案」空态，数据回来再跳表格 ⇒ 闪烁。
const loading = ref(true);
const profiles = ref<BrandProfileListItem[]>([]);
const selectedProfile = ref<BrandProfileDetail | null>(null);
const versions = ref<BrandProfileContent[]>([]);

// 新建/编辑弹窗
const dialogVisible = ref(false);
const dialogMode = ref<"create" | "edit">("create");
const saving = ref(false);
const form = ref<ProfileForm>(emptyForm());

const headerStats = computed(() => [
  { value: profiles.value.length, label: "品牌档案", type: "primary" },
]);

const content = computed(() => selectedProfile.value?.content || null);

const nextVersionNo = computed(() => {
  const cur = selectedProfile.value?.content?.version_no ?? 0;
  return cur + 1;
});

const formatTime = (dateStr?: string) => {
  if (!dateStr) return "-";
  return new Date(dateStr).toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
};

// ==================== 数据加载 ====================

const loadProfiles = async () => {
  loading.value = true;
  try {
    const res = await brandProfiles.list();
    profiles.value = res.data || [];
  } catch (e) {
    profiles.value = [];
  } finally {
    loading.value = false;
  }
};

const loadDetail = async (id: number) => {
  const [detailRes, versionsRes] = await Promise.all([
    brandProfiles.get(id),
    brandProfiles.versions(id),
  ]);
  selectedProfile.value = detailRes.data || null;
  versions.value = versionsRes.data || [];
};

const handleSelectProfile = async (row: BrandProfileListItem | null) => {
  if (!row) return;
  try {
    await loadDetail(row.id);
  } catch (e) {
    ElMessage.error("加载档案详情失败");
  }
};

// ==================== 新建 / 编辑 ====================

const openCreateDialog = () => {
  dialogMode.value = "create";
  form.value = emptyForm();
  dialogVisible.value = true;
};

const openEditDialog = () => {
  if (!selectedProfile.value) return;
  const c = selectedProfile.value.content;
  dialogMode.value = "edit";
  form.value = {
    name: selectedProfile.value.name || "",
    one_liner: c?.one_liner ?? "",
    what_it_does: c?.what_it_does ?? "",
    category: c?.category ?? "",
    business_model: c?.business_model ?? "",
    target_audience: c?.target_audience ?? "",
    personas: c?.personas ?? [],
    pain_points: c?.pain_points ?? [],
    competitors: c?.competitors ?? [],
    differentiators: c?.differentiators ?? [],
    objections: c?.objections ?? [],
    customer_language: c?.customer_language ?? [],
    brand_voice: toStrDict(c?.brand_voice),
    proof_points: c?.proof_points ?? [],
    goals: toStrDict(c?.goals),
    change_note: "",
  };
  dialogVisible.value = true;
};

/** 把任意对象值转成字符串（表单 KV 编辑器只接受字符串值） */
const toStrDict = (obj?: Record<string, unknown>): Record<string, string> => {
  const out: Record<string, string> = {};
  if (obj) {
    for (const [k, v] of Object.entries(obj)) {
      out[k] = typeof v === "string" ? v : JSON.stringify(v);
    }
  }
  return out;
};

const handleSubmit = async () => {
  if (dialogMode.value === "edit" && !form.value.change_note.trim()) {
    ElMessage.warning("请填写变更说明后再提交新版本");
    return;
  }

  const payload = {
    name: form.value.name,
    one_liner: form.value.one_liner,
    what_it_does: form.value.what_it_does,
    category: form.value.category,
    business_model: form.value.business_model,
    target_audience: form.value.target_audience,
    personas: form.value.personas,
    pain_points: form.value.pain_points,
    competitors: form.value.competitors,
    differentiators: form.value.differentiators,
    objections: form.value.objections,
    customer_language: form.value.customer_language,
    brand_voice: form.value.brand_voice,
    proof_points: form.value.proof_points,
    goals: form.value.goals,
    change_note: form.value.change_note || "初始资料填写",
  };

  saving.value = true;
  try {
    if (dialogMode.value === "create") {
      // D-G3 修复：创建时一并提交初始内容（后端 create 已支持初始字段），
      // v1 即为真实资料；不再「create 空 v1 → 再 publish 补内容 → 凭空多出 v2」。
      const createRes = await brandProfiles.create({ ...payload });
      const id = createRes.data?.id;
      if (id === undefined || id === null) {
        throw new Error("创建档案未返回 id");
      }
      ElMessage.success("品牌档案创建成功");
    } else {
      if (!selectedProfile.value) return;
      await brandProfiles.publish(selectedProfile.value.id, payload);
      ElMessage.success("新版本发布成功");
    }

    dialogVisible.value = false;
    await loadProfiles();
    if (selectedProfile.value) {
      await loadDetail(selectedProfile.value.id);
    }
  } catch (e) {
    ElMessage.error("保存失败，请重试");
  } finally {
    saving.value = false;
  }
};

// ==================== 归档 ====================

const handleArchive = async () => {
  if (!selectedProfile.value) return;
  try {
    await brandProfiles.archive(selectedProfile.value.id);
    ElMessage.success("档案已归档");
    selectedProfile.value = null;
    versions.value = [];
    await loadProfiles();
  } catch (e) {
    ElMessage.error("归档失败，请重试");
  }
};

onMounted(() => {
  loadProfiles();
});
</script>

<script lang="ts">
/**
 * 键值对编辑器组件（用于 brand_voice / goals 对象字段）
 * 声明于普通 script 块，供 <script setup> 模板直接引用。
 */
import { defineComponent, reactive, watch } from "vue";
import {
  Delete as IconDelete,
  Plus as IconPlus,
} from "@element-plus/icons-vue";

const KVEditor = defineComponent({
  name: "KVEditor",
  props: {
    modelValue: { type: Object, default: () => ({}) },
  },
  emits: ["update:modelValue"],
  setup(props, { emit }) {
    const rows = reactive<{ key: string; value: string }[]>([]);

    const syncFrom = (obj: Record<string, unknown>) => {
      rows.length = 0;
      for (const [k, v] of Object.entries(obj)) {
        rows.push({
          key: k,
          value: typeof v === "string" ? v : JSON.stringify(v),
        });
      }
    };
    const syncTo = () => {
      const out: Record<string, string> = {};
      for (const r of rows) {
        if (r.key.trim()) out[r.key.trim()] = r.value;
      }
      emit("update:modelValue", out);
    };

    watch(
      () => props.modelValue,
      (val) => syncFrom(val as Record<string, unknown>),
      { immediate: true },
    );
    // 行变更即同步回父级，保证最后一次输入也能被提交
    watch(rows, syncTo, { deep: true });

    const addRow = () => {
      rows.push({ key: "", value: "" });
    };
    const removeRow = (i: number) => {
      rows.splice(i, 1);
      syncTo();
    };

    return { rows, addRow, removeRow, syncTo, IconDelete, IconPlus };
  },
  template: `
    <div class="kv-editor">
      <div v-for="(row, i) in rows" :key="i" class="kv-row">
        <el-input v-model="row.key" placeholder="键" class="kv-key" />
        <el-input v-model="row.value" placeholder="值" class="kv-value" />
        <el-button type="danger" text size="small" @click="removeRow(i)">
          <el-icon><component :is="IconDelete" /></el-icon>
        </el-button>
      </div>
      <el-button type="primary" text size="small" @click="addRow">
        <el-icon><component :is="IconPlus" /></el-icon>
        添加键值
      </el-button>
    </div>
  `,
});
</script>

<style lang="scss" scoped>
.brand-profile {
  min-height: 100vh;
  /* background owned by .page-background */
  background: transparent;
}

.page-container {
  /* width/padding owned by .page-track */
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
}

.main-content-area {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.detail-title {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.card-actions {
  display: flex;
  gap: 8px;
}

.profile-name {
  font-weight: 500;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 2px 0;
}

.kv-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.empty-hint {
  color: var(--text-muted, var(--el-text-color-secondary));
}

.version-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.version-no {
  font-weight: 700;
  color: var(--el-color-primary);
}

.version-note {
  color: var(--text-color, #303133);
}

/* 表单 */
.form-section-title {
  font-weight: 600;
  font-size: 14px;
  margin: 8px 0 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.tag-select {
  width: 100%;
}

.customer-language-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.label-note {
  font-size: 12px;
  font-weight: 400;
  color: var(--el-color-warning);
}

:deep(.kv-editor) {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

:deep(.kv-row) {
  display: flex;
  gap: 8px;
  align-items: center;
}

:deep(.kv-key) {
  width: 200px;
}

:deep(.kv-value) {
  flex: 1;
}

@media (max-width: 768px) {
  .page-container {
    padding: 12px;
  }
}
</style>

<style>
/* D-M4：归档确认气泡的 popper 被 teleport 到 body，scoped 样式覆盖不到，
   必须用非 scoped 块按 popper-class 命中。
   - word-break: keep-all：禁止 CJK 在任意两字之间断行（默认 CJK 规则允许「注/入」处断开）
   - overflow-wrap: break-word：真的超宽时按词整体换行，而不是逐字拆开 */
.archive-confirm-popper {
  max-width: min(92vw, 340px);
}

.archive-confirm-popper .el-popconfirm__main {
  word-break: keep-all;
  overflow-wrap: break-word;
  line-height: 1.6;
  white-space: normal;
}
</style>
