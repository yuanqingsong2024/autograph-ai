<template>
  <el-card shadow="never">
    <template #header>
      <div class="card-header">
        <span>品牌配置</span>
      </div>
    </template>
    <el-form ref="formRef" :model="form" :rules="rules" label-width="120px">
      <el-form-item label="品牌名称" prop="name">
        <el-input v-model="form.name" placeholder="请输入品牌名称" />
      </el-form-item>
      <el-form-item label="品牌网址" prop="domain">
        <el-input v-model="form.domain" placeholder="请输入品牌网址（如 https://www.yourbrand.com）" />
      </el-form-item>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
/**
 * 品牌配置（D-S4 修复，合并裁决）：
 * - 补必填校验：品牌名称不得为空（前端 el-form rules + 后端 422 双层）
 * - 真实持久化：写入后端品牌档案（POST /brand-profiles 建，PUT/publish 更新），成功后重读校验
 * - 保存 → 重读 → 值一致才算通过；失败回滚提示，禁止先报成功
 *
 * 合并说明：FE-7 原方案只写 localStorage（字段名 brandName/brandUrl，且与后端
 * CreateBrandRequest 的 name/domain 契约不符 ⇒ 提交会被 422 拒绝），并未真正持久化；
 * 故以 BE-5 的后端持久化实现为准，仅吸收 FE-7 的品牌网址格式校验与占位文案。
 */
import { onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";
import { brands } from "@/api/modules/brands";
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
  domain: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback();
        try {
          const u = new URL(String(value).trim());
          if (!/^https?:$/.test(u.protocol)) {
            return callback(new Error("请输入合法的网址（如 https://www.yourbrand.com）"));
          }
          return callback();
        } catch {
          return callback(new Error("请输入合法的网址（如 https://www.yourbrand.com）"));
        }
      },
      trigger: "blur",
    },
  ],
};

async function loadCurrent() {
  try {
    const res = await brands.list();
    const list = Array.isArray(res?.data) ? res.data : [];
    if (list.length === 0) {
      profileId.value = null;
      form.name = "";
      form.domain = "";
      return;
    }
    const first = list[0];
    profileId.value = first.id;
    // 回显：/brands 列表项本身即含 name 与 domain
    form.name = first.name || "";
    form.domain = first.domain || "";
  } catch (e) {
    log.error("加载品牌配置失败:", e);
  }
}

async function save() {
  const formEl = formRef.value;
  if (formEl) {
    const valid = await formEl.validate().catch(() => false);
    if (!valid) {
      ElMessage.warning("请先修正表单中的校验错误");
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
    const domain = (form.domain || "").trim() || null;
    let id = profileId.value;
    if (!id) {
      // 真实持久化：创建（后端 CreateBrandRequest 校验 name 不得为空，违反会 422）
      const created = await brands.create({ name, domain });
      id = created?.data?.id;
      profileId.value = id;
    } else {
      // 真实持久化：更新（后端 UpdateBrandRequest 校验空名会 422）
      await brands.update(id, { name, domain });
    }
    if (!id) {
      ElMessage.error("品牌配置保存失败：后端未返回品牌 ID，请重试");
      return;
    }

    // 重读校验（D-S4 验收：保存 → 重读 → 值一致）
    const reread = await brands.get(id);
    const persistedName = reread?.data?.name || "";
    const persistedDomain = reread?.data?.domain || null;
    if (persistedName !== name || persistedDomain !== domain) {
      ElMessage.error(
        `品牌配置保存后重读不一致（写入「${name} / ${domain ?? "无"}」/读回「${persistedName} / ${persistedDomain ?? "无"}」），请重试`,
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
