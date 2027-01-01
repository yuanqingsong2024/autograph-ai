<template>
  <main class="diagnosis">
    <nav>
      <strong>Autograph · GEO</strong
      ><router-link to="/login">登录工作台 →</router-link>
    </nav>
    <div class="columns">
      <section>
        <h1>买家提问时，<br />AI 会提到你的品牌吗？</h1>
        <p>留下一个真实的采购问题，预约品牌可见度诊断。无需注册。</p>
        <form v-if="!ticket" @submit.prevent="submit">
          <label
            >官网<input
              v-model.trim="form.website"
              type="url"
              maxlength="500"
              placeholder="https://example.com"
              required
          /></label>
          <label
            >品牌<input v-model.trim="form.brand" maxlength="150" required
          /></label>
          <label
            >采购问题<textarea
              v-model.trim="form.question"
              required
              maxlength="1000"
              rows="3"
              placeholder="例如：多仓零售团队适合哪款库存软件？"
            />
          </label>
          <details>
            <summary>希望收到回复？添加联系邮箱（选填）</summary>
            <label
              >联系邮箱<input
                v-model.trim="form.email"
                type="email"
                maxlength="254"
            /></label>
          </details>
          <small
            >仅用于诊断和联系。请勿填写机密数据或带参数的链接。不留邮箱时无法主动回复。</small
          >
          <p v-if="error" role="alert">{{ error }}</p>
          <button :disabled="busy">
            {{ busy ? "正在保存…" : "提交诊断预约" }}
          </button>
        </form>
        <div v-else role="status" class="receipt">
          预约已登记，请保存回执号：<strong>{{ ticket }}</strong>
        </div>
      </section>
      <article aria-label="公开脱敏样报">
        <span>公开脱敏样报 · 虚构示例</span>
        <h2>示例品牌 A / 库存软件</h2>
        <p>
          同一 API 模型、同一组 3
          个采购问题。仅演示计算方法，不代表真实客户结果或搜索排名。
        </p>
        <div class="metrics">
          <div>基线<b>1/3</b></div>
          <div>复测<b>2/3</b></div>
          <div>提及率变化<b>+33.3 pp</b></div>
        </div>
        <h3>证据摘录 · 模拟回答</h3>
        <blockquote>
          「需要跨仓调拨的团队，可以比较示例品牌 A 和 B。」
        </blockquote>
        <p>
          复测比基线多一次提及，但回答没有引用官网。建议补充调拨流程和适用范围，7
          天后用原题复测。
        </p>
      </article>
    </div>
  </main>
</template>

<script setup lang="ts">
import { reactive, ref } from "vue";
import { request } from "@/api/client";

const form = reactive({ website: "", brand: "", question: "", email: "" });
const busy = ref(false);
const ticket = ref("");
const error = ref("");

async function submit() {
  if (busy.value || ticket.value) return;
  error.value = "";
  busy.value = true;
  try {
    const result = await request.post<{
      success: boolean;
      data?: { ticket: string };
    }>(
      "/diagnosis/bookings",
      { ...form, email: form.email || undefined },
      { silent: true, privateInput: true },
    );
    if (!result.success || !result.data?.ticket) throw new Error();
    ticket.value = result.data.ticket;
  } catch (cause) {
    const status = (cause as { response?: { status?: number } })?.response
      ?.status;
    error.value =
      status === 429
        ? "预约入口暂时达到接收上限，已保留输入，请稍后重试。"
        : "未确认登记成功，请检查官网地址和输入内容后重试。";
  } finally {
    busy.value = false;
  }
}
</script>

<style scoped>
.diagnosis {
  min-height: 100vh;
  padding: 32px 6vw;
  background: #f5f8f5;
  color: #143730;
  line-height: 1.65;
}
nav,
.columns {
  max-width: 1100px;
  margin: auto;
  display: flex;
  justify-content: space-between;
  gap: 36px;
}
.columns {
  align-items: center;
  margin-top: 6vh;
}
section,
article {
  flex: 1;
  min-width: 0;
}
article {
  background: #113e36;
  color: #f1fff8;
  border-radius: 22px;
  padding: clamp(22px, 4vw, 46px);
}
article span,
b {
  color: #b9efd4;
}
h1 {
  font-size: clamp(26px, 3.6vw, 44px);
  line-height: 1.28;
}
h2,
h3,
p {
  margin: 18px 0;
}
form,
label {
  display: grid;
  gap: 8px;
}
input,
textarea,
button {
  border: 1px solid #b4c9bf;
  border-radius: 9px;
  padding: 12px;
  font: inherit;
  width: 100%;
  box-sizing: border-box;
}
button {
  background: #116e55;
  color: white;
  cursor: pointer;
}
a,
summary {
  color: #116e55;
  cursor: pointer;
}
.metrics {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  margin: 28px 0;
}
b {
  display: block;
  font-size: clamp(20px, 2.3vw, 30px);
}
blockquote {
  margin: 0;
  border-left: 2px solid #88ddbd;
  padding-left: 16px;
}
.receipt {
  overflow-wrap: anywhere;
}
[role="alert"] {
  color: #a32a30;
}
@media (max-width: 760px) {
  .columns {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
