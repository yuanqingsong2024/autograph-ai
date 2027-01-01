<template>
  <div v-if="user.token && (!survey || !seen)" class="feedback">
    <span v-if="survey">这次生成的草稿有帮助吗？</span>
    <el-button link type="primary" @click="visible = true">{{
      label
    }}</el-button>
    <el-button v-if="survey" link @click="dismiss">不再提示</el-button>
    <el-dialog
      v-model="visible"
      :title="label"
      width="min(420px, 92vw)"
      append-to-body
      :close-on-click-modal="false"
      :show-close="!sending"
      :close-on-press-escape="!sending"
    >
      <p>仅提交你的评分和意见，请勿填写账号密钥或客户资料。</p>
      <el-rate
        v-model="rating"
        aria-label="满意度"
        :disabled="sending"
        show-text
      />
      <el-input
        v-model="message"
        type="textarea"
        :rows="4"
        maxlength="1000"
        show-word-limit
        :disabled="sending"
        aria-label="反馈内容"
        placeholder="遇到了什么问题？希望如何改进？"
      />
      <p v-if="error" role="alert" class="problem">{{ error }}</p>
      <template #footer>
        <el-button :disabled="sending" @click="visible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="sending"
          :disabled="!rating && !message.trim()"
          @click="send"
          >提交反馈</el-button
        >
      </template>
    </el-dialog>
  </div>
</template>
<script setup lang="ts">
import { ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { useDismissal } from "@/composables/useExperience";
import { useUserStore } from "@/stores/user";
import api from "@/api";
const props = defineProps<{
  source: "preferences" | "not_found" | "generation";
}>();
const survey = props.source === "generation";
const label = survey
  ? "评价草稿"
  : props.source === "not_found"
    ? "报告问题"
    : "意见反馈";
const user = useUserStore();
const { seen, dismiss } = useDismissal("rating-v1");
const message = ref(""),
  rating = ref(0),
  error = ref(""),
  visible = ref(false),
  sending = ref(false);
let requestId = "";
watch([message, rating], () => {
  requestId = "";
  error.value = "";
});
watch(
  () => user.userInfo?.id,
  () => {
    visible.value = false;
    message.value = "";
    rating.value = 0;
  },
);
async function send() {
  if (sending.value || (!rating.value && !message.value.trim())) return;
  const owner = user.userInfo?.id;
  sending.value = true;
  error.value = "";
  try {
    requestId ||= crypto.randomUUID();
    const result: any = await api.user.feedback({
      source: props.source,
      request_id: requestId,
      rating: rating.value || null,
      message: message.value.trim(),
    });
    if (owner !== user.userInfo?.id) return;
    if (!result?.success || !result.data?.id) throw new Error();
    ElMessage.success("已收到反馈，编号 #" + result.data.id);
    if (survey) dismiss();
    visible.value = false;
    message.value = "";
    rating.value = 0;
  } catch {
    if (owner === user.userInfo?.id)
      error.value = "未确认提交成功，内容已保留，请重试。";
  } finally {
    sending.value = false;
  }
}
</script>
<style scoped>
.feedback {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
  font-size: 14px;
  margin-top: 12px;
}
.problem {
  color: var(--el-color-danger);
}
</style>
