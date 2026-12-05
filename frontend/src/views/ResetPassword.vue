<script setup>
/**
 * OBS-1 密码重置页
 *
 * 链路：用户点邮件里的 /reset-password?token=xxx → 本页读 token → 表单设新密码 →
 * 提交 POST /auth/reset-password → 成功后跳登录页。
 *
 * 失败路径（无效 / 已使用 / 过期 token）如实展示后端 detail，不给模糊提示。
 */
import { ref, reactive, computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import axios from "axios";
import { apiConfig } from "@/config/api";

const route = useRoute();
const router = useRouter();

const token = ref("");
const loading = ref(false);
const form = reactive({ password: "", confirm: "" });

const tokenMissing = computed(() => !token.value);

onMounted(() => {
  token.value = (route.query.token || "").toString().trim();
});

const validate = () => {
  if (tokenMissing.value) return "重置链接无效：缺少 token，请重新申请";
  if (!form.password) return "请输入新密码";
  if (form.password.length < 8) return "新密码长度至少 8 位";
  if (form.password !== form.confirm) return "两次输入的密码不一致";
  return "";
};

const submit = async () => {
  const err = validate();
  if (err) {
    ElMessage.closeAll();
    ElMessage.error(err);
    return;
  }
  loading.value = true;
  try {
    await axios.post(apiConfig.auth.resetPassword, {
      token: token.value,
      new_password: form.password,
      confirm_password: form.confirm,
    });
    ElMessage.closeAll();
    ElMessage.success("密码重置成功，请使用新密码登录");
    // 成功跳登录页
    router.push("/login");
  } catch (e) {
    const detail =
      e?.response?.data?.detail ||
      (e?.response?.status ? `重置失败（${e.response.status}）` : "") ||
      e?.message ||
      "重置失败，请稍后重试";
    ElMessage.closeAll();
    ElMessage.error(detail);
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <div class="reset-page" data-testid="reset-password-page">
    <div class="reset-card">
      <h2>设置新密码</h2>
      <p v-if="tokenMissing" class="reset-error" data-testid="reset-token-missing">
        重置链接无效或缺少 token，请返回登录页重新申请。
      </p>
      <div v-else class="reset-form">
        <div class="reset-field">
          <label for="new-password">新密码</label>
          <input
            id="new-password"
            v-model="form.password"
            type="password"
            placeholder="至少 8 位"
            data-testid="reset-password-input"
            autocomplete="new-password"
          />
        </div>
        <div class="reset-field">
          <label for="confirm-password">确认新密码</label>
          <input
            id="confirm-password"
            v-model="form.confirm"
            type="password"
            placeholder="再次输入新密码"
            data-testid="reset-confirm-input"
            autocomplete="new-password"
          />
        </div>
        <button
          type="button"
          class="reset-submit"
          :class="{ loading }"
          :disabled="loading"
          data-testid="reset-submit"
          @click="submit"
        >
          {{ loading ? "提交中…" : "重置密码" }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.reset-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
  padding: 24px;
}
.reset-card {
  width: 100%;
  max-width: 420px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 12px 40px rgba(16, 24, 40, 0.12);
  padding: 32px;
}
.reset-card h2 {
  margin: 0 0 8px;
  font-size: 22px;
  color: #1f2937;
}
.reset-error {
  color: #dc2626;
  font-size: 14px;
}
.reset-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 12px;
}
.reset-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.reset-field label {
  font-size: 13px;
  color: #4b5563;
}
.reset-field input {
  height: 40px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  padding: 0 12px;
  font-size: 14px;
}
.reset-field input:focus {
  outline: none;
  border-color: #2563eb;
}
.reset-submit {
  height: 42px;
  border: none;
  border-radius: 8px;
  background: #2563eb;
  color: #fff;
  font-size: 15px;
  cursor: pointer;
}
.reset-submit:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
</style>
