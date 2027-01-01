<template>
  <el-dialog
    :model-value="open"
    :title="isNew ? '新建品牌档案' : '编辑品牌档案'"
    :width="isMobile ? '92%' : '520px'"
    :close-on-click-modal="false"
    append-to-body
    data-testid="brand-drawer"
    @update:model-value="emit('update:open', $event)"
    @closed="resetForm"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-position="top"
      @submit.prevent
    >
      <el-form-item label="Campaign 名称" prop="campaign_name">
        <el-input
          v-model="form.campaign_name"
          :disabled="!isNew"
          :maxlength="200"
          placeholder="例如：Q1 品牌曝光活动"
          data-testid="field-campaign-name"
        />
      </el-form-item>
      <el-form-item v-if="isNew" label="品牌档案名" prop="canonical_name">
        <el-input
          v-model="form.canonical_name"
          :maxlength="200"
          placeholder="例如：Example 科技"
          data-testid="field-canonical-name"
        />
      </el-form-item>
      <el-form-item label="官网（可选）" prop="website_url">
        <el-input
          v-model="form.website_url"
          :maxlength="1000"
          placeholder="https://example.com"
          data-testid="field-website-url"
        />
      </el-form-item>
      <el-alert
        v-if="isNew"
        type="info"
        :closable="false"
        show-icon
        title="Campaign 随品牌档案一并创建，创建后可在顶部「选择 Campaign」下拉中切换。"
        data-testid="brand-drawer-hint"
      />
    </el-form>
    <template #footer>
      <el-button
        data-testid="brand-drawer-cancel"
        @click="emit('update:open', false)"
        >取消</el-button
      >
      <el-button
        type="primary"
        :loading="submitting"
        data-testid="brand-drawer-submit"
        @click="submit"
        >{{ isNew ? "创建" : "保存" }}</el-button
      >
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { ElMessage, type FormInstance, type FormRules } from "element-plus";
import {
  createBrand,
  updateBrand,
  type BrandDetail,
} from "@/api/modules/geo_trusted";
import { useAppStore } from "@/stores/app";

const props = defineProps<{
  open: boolean;
  /** 编辑目标；null 表示新建 */
  brand: BrandDetail | null;
}>();

const emit = defineEmits<{
  "update:open": [value: boolean];
  saved: [detail: BrandDetail];
}>();

const appStore = useAppStore();
const isMobile = computed(() => appStore.isMobile);
const isNew = computed(() => props.brand === null);

const formRef = ref<FormInstance | null>(null);
const submitting = ref(false);

const form = reactive<{
  campaign_name: string;
  canonical_name: string;
  website_url: string;
}>({
  campaign_name: "",
  canonical_name: "",
  website_url: "",
});

// 校验与后端 backend/schemas/geo_trusted.py BrandCreate / BrandPatch 对齐：
// campaign_name、canonical_name 必填（1-200）；website_url 可选但必须以 http(s):// 开头。
const rules: FormRules = {
  campaign_name: [
    { required: true, message: "请输入 Campaign 名称", trigger: "blur" },
    { max: 200, message: "Campaign 名称不超过 200 字符", trigger: "blur" },
  ],
  canonical_name: [
    { required: true, message: "请输入品牌档案名", trigger: "blur" },
    { max: 200, message: "品牌档案名不超过 200 字符", trigger: "blur" },
  ],
  website_url: [
    {
      validator: (
        _rule: unknown,
        value: string,
        callback: (_error?: Error) => void,
      ) => {
        if (
          !value ||
          value.startsWith("http://") ||
          value.startsWith("https://")
        ) {
          callback();
          return;
        }
        callback(new Error("URL 必须以 http:// 或 https:// 开头"));
      },
      trigger: "blur",
    },
  ],
};

function resetForm(): void {
  form.campaign_name = "";
  form.canonical_name = "";
  form.website_url = "";
  formRef.value?.clearValidate();
}

watch(
  () => props.open,
  (open) => {
    if (!open) return;
    if (props.brand) {
      form.campaign_name = props.brand.campaign.name;
      form.canonical_name = props.brand.brand.canonical_name;
      form.website_url = props.brand.brand.website_url ?? "";
    } else {
      resetForm();
    }
  },
  { immediate: true },
);

async function submit(): Promise<void> {
  const valid = await formRef.value?.validate().catch(() => false);
  if (valid === false) return;

  submitting.value = true;
  try {
    if (props.brand) {
      const detail = await updateBrand(props.brand.brand.id, {
        canonical_name: form.canonical_name.trim(),
        website_url: form.website_url.trim() || null,
      });
      ElMessage.success("品牌档案已更新");
      emit("saved", detail);
      emit("update:open", false);
      return;
    }

    const detail = await createBrand({
      campaign_name: form.campaign_name.trim(),
      canonical_name: form.canonical_name.trim(),
      website_url: form.website_url.trim() || undefined,
    });
    ElMessage.success("品牌档案与 Campaign 已创建");
    emit("saved", detail);
    emit("update:open", false);
  } catch (err) {
    const message = err instanceof Error ? err.message : "";
    ElMessage.error(message || "提交失败，请重试");
  } finally {
    submitting.value = false;
  }
}
</script>
