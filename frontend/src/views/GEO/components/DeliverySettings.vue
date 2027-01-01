<template>
  <details
    v-if="state?.white_label || state?.api_access || error"
    class="delivery-tools"
  >
    <summary>
      客户交付设置 · {{ state?.api_access ? "报告白标与开放 API" : "报告白标" }}
    </summary>
    <p v-if="error" role="alert">
      {{ error }} <el-button link @click="load()">重试</el-button>
    </p>
    <div class="panes">
      <section v-if="state?.white_label">
        <h3>报告白标</h3>
        <p>
          仅应用于之后创建的客户 HTML 和月报。打开附件，可用浏览器打印为 PDF。
        </p>
        <el-input
          v-model="form.publisher"
          placeholder="出品方名称"
          maxlength="80"
        />
        <el-input
          v-model="form.footer"
          placeholder="页脚说明或联系方式"
          maxlength="160"
        />
        <label>主题色 <input v-model="form.color" type="color" /></label>
        <label
          >标识 <input type="file" accept="image/png" @change="choose"
        /></label>
        <p>
          静态 PNG，最长边 1024 像素，最多 128 KiB。
          <el-button v-if="form.logo" link @click="form.logo = ''"
            >移除标识</el-button
          >
        </p>
        <div class="paper" :style="{ borderColor: form.color }">
          <img
            v-if="form.logo"
            alt="标识预览"
            :src="'data:image/png;base64,' + form.logo"
          />
          <b>{{ form.publisher || "出品方" }}</b>
          <h3 :style="{ color: form.color }">品牌可见度复测</h3>
          <small>{{ form.footer || "页脚预览" }}</small>
        </div>
        <el-button
          type="primary"
          :disabled="busy || !form.publisher.trim()"
          @click="save"
          >保存白标</el-button
        >
        <el-button v-if="state.branding" :disabled="busy" @click="reset"
          >恢复默认</el-button
        >
      </section>
      <section v-if="state?.api_access">
        <h3>项目开放 API</h3>
        <p>
          仅限项目 #{{ campaignId }}。持有人可读取题目、草稿与报告。90
          天有效，每分钟 60 次，最多 5 个。
        </p>
        <code>GET /api/v1/geo-promotion/open/v1/project</code>
        <details class="docs">
          <summary>查看接口清单</summary>
          <p>
            基址 /api/v1/geo-promotion/open/v1，成功响应读取
            data。以下路径均相对基址。
          </p>
          <code
            >GET /inputs · GET /reports · GET /reports/{id}<br />
            GET /batches · GET /batches/{id}<br />
            POST /batches · POST /batches/{id}/jobs/{job}/retry?attempt=1</code
          >
          <p>先取输入列表，选择同一题集。示例请求体（请替换编号）：</p>
          <code
            >{"request_id":"example-1","knowledge_snapshot_id":1,"question_ids":[1],"types":["article","faq"]}</code
          >
          <p>相同请求重发使用原 request_id。202 表示已排队，请查询批次明细。</p>
        </details>
        <p>从服务器使用 X-Project-Key 请求头，不要放进网页或网址。</p>
        <el-input
          v-model="name"
          placeholder="密钥用途，例如客户看板"
          maxlength="60"
        />
        <el-checkbox v-model="write"
          >允许创建批次和重试（消耗组织额度）</el-checkbox
        >
        <div>
          <el-button
            type="primary"
            :disabled="
              busy || !name.trim() || state.keys.length >= 5 || !!secret
            "
            @click="issue"
            >创建项目密钥</el-button
          >
        </div>
        <div v-if="secret" class="secret">
          <b>只显示一次，请立即复制并保管</b>
          <input
            readonly
            aria-label="新项目密钥"
            :value="secret"
            @focus="selectKey"
          />
          <el-button link @click="secret = ''">已保存，隐藏</el-button>
        </div>
        <div v-for="key in state.keys" :key="key.id" class="key">
          <div>
            {{ key.name }} · {{ key.can_generate ? "可生成" : "只读" }}
            <p>
              {{ day(key.expires) }} 到期 ·
              {{ key.last_used ? "最近使用 " + day(key.last_used) : "未使用" }}
            </p>
          </div>
          <el-button type="danger" link :disabled="busy" @click="revoke(key.id)"
            >撤销</el-button
          >
        </div>
      </section>
    </div>
  </details>
</template>
<script setup lang="ts">
import { ref, onMounted } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  delivery,
  type Branding,
  type DeliverySettings,
} from "@/api/modules/geo_delivery";

const props = defineProps<{ campaignId: number }>();
const state = ref<DeliverySettings>();
const defaults = (): Branding => ({
  publisher: "",
  color: "#075c5a",
  footer: "",
  logo: "",
});
const form = ref(defaults());
const name = ref(""),
  secret = ref(""),
  error = ref("");
const write = ref(false),
  busy = ref(false);
const day = (t: number) => new Date(t * 1000).toLocaleDateString();
const selectKey = (e: Event) => (e.target as HTMLInputElement).select();
async function load(reset = true) {
  try {
    state.value = await delivery.settings(props.campaignId);
    if (reset) form.value = { ...(state.value.branding || defaults()) };
    error.value = "";
  } catch {
    error.value = "交付设置读取失败";
  }
}
function choose(e: Event) {
  const input = e.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  if (file.type !== "image/png" || file.size > 131072)
    return ElMessage.warning("请选择 128 KiB 以内的 PNG");
  const reader = new FileReader();
  reader.onload = () => {
    form.value.logo = String(reader.result).split(",")[1];
  };
  reader.onerror = () => ElMessage.error("无法读取标识");
  reader.readAsDataURL(file);
}
async function action(run: () => Promise<unknown>, resetForm = false) {
  if (busy.value) return;
  busy.value = true;
  try {
    await run();
    await load(resetForm);
  } catch (e) {
    ElMessage.error((e as Error).message || "操作失败");
  } finally {
    busy.value = false;
  }
}
const save = () =>
  action(async () => {
    await delivery.brand(props.campaignId, form.value);
    ElMessage.success("白标已保存，新报告将使用此版式");
  }, true);
const reset = async () => {
  if (
    await ElMessageBox.confirm("恢复默认版式？历史报告保持不变。").catch(
      () => false,
    )
  )
    await action(() => delivery.reset(props.campaignId), true);
};
const issue = () =>
  action(async () => {
    const created = await delivery.issue(
      props.campaignId,
      name.value.trim(),
      write.value,
    );
    secret.value = created.key;
    name.value = "";
    write.value = false;
  });
const revoke = async (id: number) => {
  if (
    await ElMessageBox.confirm("该密钥将立即停用，确认撤销？").catch(
      () => false,
    )
  )
    await action(async () => {
      await delivery.revoke(props.campaignId, id);
      secret.value = "";
    });
};
onMounted(() => load());
</script>
<style scoped>
.delivery-tools {
  margin-bottom: 16px;
  padding: 16px 20px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-bg-color);
}
summary {
  cursor: pointer;
  font-weight: 600;
}
.panes {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 330px), 1fr));
  gap: 28px;
}
section {
  min-width: 0;
  overflow-wrap: anywhere;
}
p,
label {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.6;
}
label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin: 6px 14px 0 0;
  max-width: 100%;
}
input {
  max-width: 100%;
  min-width: 0;
}
.el-input {
  margin-bottom: 10px;
}
.docs {
  margin-top: 10px;
  font-size: 13px;
  line-height: 1.75;
}
.paper,
.secret {
  background: var(--el-fill-color-light);
  padding: 16px;
  margin: 12px 0;
  border-radius: 5px;
}
.paper {
  background: white;
  color: #243d49;
  border-top: 4px solid;
}
.paper img {
  max-width: 100px;
  max-height: 42px;
  margin-right: 12px;
  vertical-align: middle;
}
.secret input {
  display: block;
  width: 95%;
  padding: 6px;
  margin-top: 10px;
}
.key {
  margin-top: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1px solid var(--el-border-color);
  padding-top: 14px;
}
.key p {
  margin: 4px 0;
}
</style>
