<template>
  <section v-if="!seen" class="welcome" aria-label="首次使用">
    <div>
      <strong>开始第一个项目</strong>
      <p>了解如何准备事实、生成草稿和查看复测结果。</p>
    </div>
    <div>
      <el-button type="primary" @click="open">开始引导</el-button>
      <el-button text @click="dismiss">跳过</el-button>
    </div>
  </section>
  <el-button v-else link type="primary" @click="open">重看新手引导</el-button>
  <el-dialog
    v-model="visible"
    title="新手引导"
    width="min(440px, 92vw)"
    append-to-body
  >
    <div role="status" aria-live="polite">
      步骤 {{ index + 1 }} / {{ steps.length }}
    </div>
    <el-progress
      :percentage="Math.round((100 * (index + 1)) / steps.length)"
      :show-text="false"
    />
    <h3>{{ current.title }}</h3>
    <p>{{ current.copy }}</p>
    <el-button link type="primary" @click="go"
      >{{ current.action }} →</el-button
    >
    <template #footer>
      <el-button text @click="finish">跳过</el-button>
      <el-button :disabled="index === 0" @click="index--">上一步</el-button>
      <el-button v-if="index < steps.length - 1" type="primary" @click="index++"
        >下一步</el-button
      >
      <el-button v-else type="primary" @click="finish">完成引导</el-button>
    </template>
  </el-dialog>
</template>
<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { useDismissal } from "@/composables/useExperience";
const router = useRouter();
const { seen, dismiss } = useDismissal("tour-v1");
const steps = [
  {
    title: "从一份草稿开始",
    copy: "在创作中心输入主题，生成后核对事实。保存草稿不会自动发布。",
    action: "去创作",
    path: "/creation-center",
  },
  {
    title: "检查搜索表现",
    copy: "SEO 关注网站能否被搜索引擎发现。先审计一个页面，确认优化方向。",
    action: "去网站审计",
    path: "/seo/website-audit",
  },
  {
    title: "建立 GEO 项目",
    copy: "GEO 关注生成式回答如何提及品牌。录入有来源的事实，审核并生成快照，再冻结题集，保留复测基线。",
    action: "打开项目",
    path: "/geo/promotion",
  },
  {
    title: "准备模型和工作区",
    copy: "请管理员确认生成进程和模型配置。付费模型调用可能产生费用。可在个人资料中选择登录后的默认页面。",
    action: "去设置",
    path: "/settings",
  },
];
const index = ref(0);
const visible = ref(false);
const current = computed(() => steps[index.value]);
function open() {
  index.value = 0;
  visible.value = true;
}
function finish() {
  dismiss();
  visible.value = false;
}
function go() {
  visible.value = false;
  void router.push(current.value.path);
}
</script>
<style scoped>
.welcome {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-light);
  padding: 16px;
  border-radius: 12px;
}
p {
  line-height: 1.7;
  margin: 6px 0 12px;
  color: var(--el-text-color-regular);
}
.welcome p {
  margin-bottom: 0;
}
.el-progress {
  margin-top: 10px;
}
</style>
