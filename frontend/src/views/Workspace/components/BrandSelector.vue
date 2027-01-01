<template>
  <el-card class="brand-selector">
    <template #header>
      <div class="card-header">
        <span>品牌配置</span>
        <el-button
          text
          size="small"
          :disabled="loading || creating"
          @click="showAddDialog = true"
        >
          <el-icon><Plus /></el-icon>
          新建品牌
        </el-button>
      </div>
    </template>

    <div class="brand-content">
      <!-- 品牌下拉选择 -->
      <el-select
        :model-value="modelValue?.id"
        :loading="loading"
        :disabled="loading || creating"
        placeholder="选择品牌"
        clearable
        filterable
        class="brand-select"
        @change="handleChange"
      >
        <el-option
          v-for="brand in brands"
          :key="brand.id"
          :label="brand.name"
          :value="brand.id"
        >
          <div class="brand-option">
            <div class="brand-info">
              <span class="brand-name">{{ brand.name }}</span>
            </div>
            <el-tag size="small" type="success">已启用</el-tag>
          </div>
        </el-option>
      </el-select>

      <div v-if="modelValue" class="brand-preview">
        <div>品牌调性：{{ toneLabel }}</div>
        <div>
          目标受众：{{ modelValue.content?.target_audience || "未设置" }}
        </div>
        <div>审核禁止词：{{ modelValue.words.length }} 个</div>
      </div>
    </div>

    <!-- 新建品牌弹窗 -->
    <el-dialog
      v-model="showAddDialog"
      title="新建品牌"
      width="500px"
      destroy-on-close
    >
      <el-form :model="newBrandForm" label-position="top" :disabled="creating">
        <p>保存到品牌档案，创建时将校验网站额度。</p>
        <el-form-item label="品牌名称" required>
          <el-input v-model="newBrandForm.name" placeholder="如：官方品牌" />
        </el-form-item>
        <el-form-item label="品牌调性">
          <el-select v-model="newBrandForm.tone" placeholder="选择品牌调性">
            <el-option label="专业正式" value="professional" />
            <el-option label="活泼轻松" value="casual" />
            <el-option label="简约时尚" value="minimal" />
            <el-option label="高端奢华" value="premium" />
          </el-select>
        </el-form-item>
        <el-form-item label="目标受众">
          <el-input
            v-model="newBrandForm.target_audience"
            type="textarea"
            :rows="2"
            placeholder="描述目标受众特征"
          />
        </el-form-item>
        <el-form-item label="禁止词（每行一个）">
          <el-input
            v-model="newBrandForm.forbidden_words"
            type="textarea"
            :rows="3"
            placeholder="输入禁止出现的词汇"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate"
          >创建</el-button
        >
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from "vue";
import { ElMessage } from "element-plus";
import { Plus } from "@element-plus/icons-vue";
import {
  brandProfiles,
  type BrandProfileDetail,
  type BrandProfileListItem,
} from "@/api/modules/brandProfiles";

type BrandSelection = BrandProfileDetail & { words: string[] };
const props = defineProps<{ modelValue: BrandSelection | null }>();
const emit = defineEmits<{
  "update:modelValue": [value: BrandSelection | null];
}>();
const brands = ref<BrandProfileListItem[]>([]);
const loading = ref(false);
const creating = ref(false);
const showAddDialog = ref(false);
const newBrandForm = reactive({
  name: "",
  tone: "",
  target_audience: "",
  forbidden_words: "",
});
const tones: Record<string, string> = {
  professional: "专业正式",
  casual: "活泼轻松",
  minimal: "简约时尚",
  premium: "高端奢华",
};
const toneLabel = computed(() => {
  const tone = props.modelValue?.content?.brand_voice?.tone;
  return typeof tone === "string" && tone ? tones[tone] || tone : "未设置";
});

function select(profile: BrandProfileDetail) {
  if (!profile?.id || profile.status !== "active")
    throw new Error("品牌档案不可用，请刷新后重试");
  const raw = profile.content?.brand_voice?.forbidden_words;
  const words =
    typeof raw === "string"
      ? raw
          .split(/\r?\n/)
          .map((w) => w.trim())
          .filter(Boolean)
      : [];
  emit("update:modelValue", { ...profile, words });
}

async function handleChange(id?: number) {
  if (!id) {
    emit("update:modelValue", null);
    return;
  }
  loading.value = true;
  try {
    select((await brandProfiles.get(id)).data);
  } catch (error) {
    ElMessage.error((error as Error).message || "加载品牌失败");
  } finally {
    loading.value = false;
  }
}

async function handleCreate() {
  const name = newBrandForm.name.trim();
  if (!name) return ElMessage.warning("请输入品牌名称");
  if (creating.value) return;
  creating.value = true;
  try {
    const { data } = await brandProfiles.create({
      name,
      target_audience: newBrandForm.target_audience.trim(),
      brand_voice: {
        tone: newBrandForm.tone,
        forbidden_words: newBrandForm.forbidden_words.trim(),
      },
    });
    select(data);
    brands.value.unshift({
      ...data,
      current_version: data.content?.version_no ?? null,
    });
    showAddDialog.value = false;
    Object.assign(newBrandForm, {
      name: "",
      tone: "",
      target_audience: "",
      forbidden_words: "",
    });
    ElMessage.success("品牌档案已保存");
  } catch (error) {
    ElMessage.error((error as Error).message || "保存品牌失败");
  } finally {
    creating.value = false;
  }
}

onMounted(async () => {
  loading.value = true;
  try {
    const { data } = await brandProfiles.list();
    brands.value = data.filter(
      (brand: BrandProfileListItem) => brand.status === "active",
    );
  } catch (error) {
    ElMessage.error((error as Error).message || "获取品牌列表失败");
  } finally {
    loading.value = false;
  }
});
</script>

<style scoped>
.brand-selector {
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.brand-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.brand-select {
  width: 100%;
}

.brand-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  /* A-G7：下拉项内容区给足右侧留白，避免「已启用」徽标被下拉框右缘裁切。
     el-select 下拉面板对选项内容有 overflow 裁剪，紧贴右缘的 tag 会被切掉。 */
  gap: 12px;
  padding-right: 12px;
  box-sizing: border-box;
}

.brand-info {
  display: flex;
  flex-direction: column;
  /* 名称过长时省略，把空间让给徽标，避免徽标被挤出可视区 */
  min-width: 0;
  flex: 1;
}

.brand-name {
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* A-G7：徽标不被裁切 —— 不收缩、不换行、完整显示 */
.brand-option .el-tag {
  flex-shrink: 0;
  white-space: nowrap;
}

.brand-preview {
  padding: 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}
</style>
