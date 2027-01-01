"use strict";
// No app session, analytics or persistent token storage.
(async () => {
  const token = location.hash.slice(1);
  history.replaceState(null, "", location.pathname);
  const status = document.querySelector('[role="status"]');
  const nav = document.querySelector("nav");
  const section = document.querySelector("section");
  const feedback = document.querySelector("aside");
  const endpoint = "/api/v1/geo-promotion/client-delivery";
  function clear() {
    section.replaceChildren();
    nav.replaceChildren();
    feedback.replaceChildren();
    feedback.hidden = true;
    document.querySelector("h1").textContent = "项目交付稿";
    document.querySelector("#publisher").textContent = "项目交付";
    status.textContent = "交付暂不可用，请重新打开原链接或联系交付方。";
  }
  window.addEventListener("pagehide", clear);
  // A second delivery link in the same tab changes only the fragment. Drop all prior state.
  window.addEventListener("hashchange", () => {
    clear();
    if (location.hash) location.reload();
  });
  async function read(path) {
    if (!token) throw Error();
    const result = await fetch(endpoint + path, {
      credentials: "omit", cache: "no-store", redirect: "error", headers: { "X-Delivery-Link": token }
    });
    if (!result.ok) throw Error();
    return result;
  }
  function add(parent, tag, text) {
    const el = document.createElement(tag);
    el.textContent = text;
    parent.append(el);
    return el;
  }
  function panel(data) {
    feedback.hidden = false;
    feedback.replaceChildren();
    if (data.decision !== "pending") {
      add(feedback, "strong", data.decision === "accepted" ? "已确认验收" : "修改意见已提交，等待交付方处理");
      return;
    }
    add(feedback, "h2", "交付验收");
    add(feedback, "p", "本轮仅能提交一次。任何持有链接的人均可提交，请由约定的验收人操作。");
    function select(title, entries) {
      const label = add(feedback, "label", title);
      const field = add(label, "select", "");
      for (const [key, name] of entries) add(field, "option", name).value = key;
      return field;
    }
    const rating = select("整体评分", [["","请选择"], ...[5,4,3,2,1].map(n => [n,n+" 分"])]);
    const item = select("验收范围", [["","通过整个批次"], ...data.items.map((r,i) => [i,"修改："+r.title])]);
    const note = add(add(feedback,"label","反馈意见（修改时必填）"), "textarea", "");
    note.maxLength = 1000;
    note.rows = 4;
    const submit = add(feedback,"button","确认整批验收");
    item.onchange = () => { submit.textContent = item.value ? "提交修改工单" : "确认整批验收"; };
    const hint = add(feedback, "p", "");
    hint.setAttribute("aria-live","polite");
    submit.onclick = async () => {
      if (!rating.value || (item.value && !note.value.trim())) {
        hint.textContent = "请选择评分，申请修改时请填写具体意见。";
        return;
      }
      if (!window.confirm(submit.textContent + "？本轮提交后无法覆盖。")) return;
      const decision = item.value ? "changes" : "accepted";
      submit.disabled = true;
      try {
        const result = await fetch(endpoint+"/decision", {
          method:"POST", credentials:"omit", cache:"no-store", redirect:"error",
          headers:{"Content-Type":"application/json","X-Delivery-Link":token},
          body:JSON.stringify({decision, rating:Number(rating.value), note:note.value.trim(),
            item:item.value ? Number(item.value) : null})
        });
        if (!result.ok) throw Error();
        panel({decision});
      } catch {
        hint.textContent = "未确认提交结果，请重新打开原链接核对。";
        submit.disabled = false;
      }
    };
  }
  try {
    const { data } = await (await read("")).json();
    document.querySelector("h1").textContent = data.label;
    document.querySelector("#publisher").textContent = data.publisher || "项目交付";
    status.textContent = "已批准 · 共 " + data.items.length + " 篇";
    nav.hidden = false;
    panel(data);
    for (const [format, title] of Object.entries({ docx: "Word", pdf: "PDF", md: "Markdown" })) {
      add(nav, "button", "下载 " + title).onclick = async () => {
        try {
          const url = URL.createObjectURL(await (await read("/" + format)).blob());
          const link = document.createElement("a");
          link.href = url;
          link.download = "delivery." + format;
          link.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
        } catch { clear(); }
      };
    }
    const labels = { faq:"常见问题", comparison_dimensions:"对比维度", script:"脚本", storyboard:"分镜",
      material_suggestions:"素材建议", entities:"相关实体", question:"问", answer:"答", visual:"画面", voiceover:"旁白" };
    for (const item of data.items) {
      const article = add(section, "article", "");
      add(article, "h2", item.title);
      const edition = item.edition || {};
      if (edition.cover) {
        const cover = add(article, "img", "");
        cover.src = "data:image/png;base64," + edition.cover.png;
        cover.alt = edition.cover.alt;
      }
      if (edition.summary) add(article, "p", "摘要："+edition.summary);
      if (edition.keywords?.length) add(article, "p", "关键词："+edition.keywords.join("、"));
      add(article, "p", item.content);
      for (const [key, copy] of Object.entries(edition.channels || {})) {
        add(article, "strong", {qa:"问答",wechat:"公众号",social:"社交短帖"}[key]);
        add(article, "p", copy);
      }
      for (const [key, value] of Object.entries(item.structure)) {
        if (!value || !value.length || value === item.content) continue;
        add(article, "strong", labels[key] || key);
        for (const row of Array.isArray(value) ? value : [value]) {
          add(article, "p", typeof row === "string" ? row :
            Object.entries(row).map(([k, v]) => (labels[k] || k) + "：" + v).join("\n"));
        }
      }
    }
  } catch { clear(); }
})();
