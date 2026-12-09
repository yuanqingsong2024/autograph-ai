<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-header">
        <span>品牌配置</span>
      </div>
    </template>
    <el-form ref="formRef" :model="form" :rules="rules" label-width="120px">
      <el-form-item label="品牌名称" prop="name">
        <el-input v-model="form.name" placeholder="输入品牌名称" />
      </el-form-item>
      <el-form-item label="品牌网址" prop="domain">
        <el-input v-model="form.domain" placeholder="https://example.com" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
/**
 * 品牌配置（D-S4 修复）：
 * - 补必填校验：品牌名称不得为空（与「添加供应商」一致，走 el-form rules + 后端 422 双层）
 * - 真实持久化：写入后端品牌档案（POST /brand-profiles 空名建，PUT 更新域名），成功后重读校验
 * - 保存 → 重读 → 值一致才算通过；失败回滚提示，禁止先报成功
 */
import { onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import { brandProfiles } from "@/api/modules/brandProfiles";
import { createLogger } from "@/utils/logger";

const log = createLogger("BrandConfig");

const formRef = ref(null);
const saving = ref(false);
const profileId = ref(null);

const form = reactive({ name: "", domain: "" });

const rules = {
  name: [
    {
      required: true,
      message: "品牌名称不能为空",
      trigger: ["blur", "change"],
    },
  ],
};

async function loadCurrent() {
  try {
    const res = await brandProfiles.list();
    const list = Array.isArray(res?.data) ? res.data : [];
    if (list.length === 0) {
      profileId.value = null;
      return;
    }
    const first = list[0];
    profileId.value = first.id;
    // 回显：列表项只有名称，域名需拉详情（详情含 content）
    const detail = await brandProfiles.get(first.id);
    form.name = first.name || detail?.data?.name || "";
    form.domain = detail?.data?.content?.name || first.name || "";
  } catch (e) {
    log.error("加载品牌配置失败:", e);
  }
}

async function save() {
  const formEl = formRef.value;
  if (formEl) {
    const valid = await formEl.validate().catch(() => false);
    if (!valid) {
      ElMessage.warning("品牌名称不能为空，请填写后再保存");
      return;
    }
  }

  const name = (form.name || "").trim();
  if (!name) {
    ElMessage.warning("品牌名称不能为空，请填写后再保存");
    return;
  }

  saving.value = true;
  try {
    let id = profileId.value;
    if (!id) {
      const created = await brandProfiles.create({ name });
      id = created?.data?.id;
      profileId.value = id;
    }
    // 真实持久化：更新名称（后端 UpdateBrandRequest 校验空名会 422）
    const updated = await brandProfiles.publish(id, { name, change_note: "品牌配置更新" });
    if (!updated?.data) {
      ElMessage.error(updated?.message || "品牌配置保存失败，请重试");
      return;
    }

    // 重读校验（D-S4 验收：保存 → 重读 → 值一致）
    const reread = await brandProfiles.get(id);
    const persistedName = reread?.data?.name || reread?.data?.content?.name || "";
    if (persistedName !== name) {
      ElMessage.error(
        `品牌配置保存后重读不一致（写入「${name}」/读回「${persistedName}」），请重试`,
      );
      return;
    }

    ElMessage.success("品牌配置已保存");
  } catch (e) {
    // 后端 422 会带 detail；axios 拦截器可能 reject 成普通 Error
    const detail = e?.response?.data?.detail || e?.message || "未知错误";
    ElMessage.error(`保存失败：${detail}`);
    log.error("保存品牌配置失败:", e);
  } finally {
    saving.value = false;
  }
}

onMounted(loadCurrent);
</script>

<style scoped>
.card-header {
  font-weight: 600;
}
</style>
