<template>
  <div v-if="!seen" class="news" role="status">
    <el-tag size="small" effect="plain">新功能</el-tag>
    <span>批量草稿现可核对事实来源，工作区偏好可跨设备同步。</span>
    <el-button link type="primary" @click="open">查看更新</el-button>
    <el-button link aria-label="关闭公告" @click="dismiss">关闭</el-button>
  </div>
  <el-button v-else link type="primary" @click="open">更新日志</el-button>
  <el-dialog
    v-model="visible"
    title="产品更新"
    width="min(480px, 92vw)"
    append-to-body
  >
    <h3>第五阶段 · 个性化工作区</h3>
    <p>
      在个人资料的偏好设置中选择首页、界面密度及内容库视图。新手引导可以随时重看。
    </p>
    <p>
      本地小模型支持短事实摘录。生成失败不再保存占位稿，未绑定来源的内容仍需复核。
    </p>
    <h3>第四阶段 · 客户交付</h3>
    <p>代理版支持项目密钥。企业版和代理版可定制报告、批量生成和逐项重试。</p>
    <template #footer
      ><el-button type="primary" @click="visible = false"
        >知道了</el-button
      ></template
    >
  </el-dialog>
</template>
<script setup lang="ts">
import { ref } from "vue";
import { useDismissal } from "@/composables/useExperience";
const { seen, dismiss } = useDismissal("release-e1");
const visible = ref(false);
function open() {
  visible.value = true;
  dismiss();
}
</script>
<style scoped>
.news {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 14px;
  align-items: center;
  color: var(--el-text-color-regular);
}
.news span {
  flex: 1;
  min-width: 160px;
}
p {
  line-height: 1.65;
}
</style>
