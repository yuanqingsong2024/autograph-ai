"""Local, offline release window. No HTTP listener, subprocess shell or DB URL in the DOM."""

import subprocess
from copy import copy
from pathlib import Path

from backend.scripts.geo_release import deploy, diagnose

LABELS = {
    "bundle": "发布包与摘要",
    "tools": "数据库工具",
    "database": "数据库连接",
    "migration": "版本一致",
    "preflight": "交付环境",
}
HTML = """<!doctype html><html lang="zh-CN"><meta charset=utf-8>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>私有化交付 · 版本管理</title>
<style>
body{margin:0 auto;padding:28px;max-width:900px;background:#f3f6f7;color:#152f39;font:16px/1.6 system-ui}
small{color:#366570;letter-spacing:.08em}h1{margin:.25em 0}section,aside{background:white;padding:18px;border-radius:14px;margin:14px 0}
ol{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:8px;padding:0;list-style:none}
li{border-left:3px solid #a4b6c1;padding-left:10px}b{display:block}
.pass{border-color:#097664;color:#056054}.stop{border-color:#ce421e;color:#9d3219}
label{display:block;margin:10px 0}input:not([type=checkbox]){box-sizing:border-box;padding:8px;width:100%}
button{padding:10px 15px;color:#fff;border:0;background:#07665e;border-radius:8px;margin:4px;cursor:pointer}
button:disabled{background:#809197;cursor:default}#commit{background:#983c22}#message{font-weight:bold;overflow-wrap:anywhere}
</style>
<small>GEO / LOCAL · 28</small><h1>私有化交付管理</h1>
<p>仅本机 · 不自动切换服务。发布包和可信清单摘要由启动参数指定。</p>
<section><ol id="checks"></ol><p id="next"></p><div id="plan"></div>
<button data-op="refresh">重新自检</button><button data-op="plan">查看升级计划</button>
<button data-open="backup">新建独立恢复点</button><button data-open="inspect-backup">校验备份</button>
<button data-open="apply">安装或升级</button><button data-open="rollback">恢复至新库</button>
<button data-op="quit">退出</button><p role="status" id="message"></p></section>
<aside hidden><h2 id="title"></h2>
<label><input type=checkbox id="stopped"> 已停止所有写入者、调度和消费者</label>
<label>源数据库名称<input id="database" autocomplete="off"></label>
<label id="pathLabel">独立备份绝对路径（迁移时填新路径，恢复时填已有备份）<input id="archive" autocomplete="off"></label>
<div id="restore"><label>独立保存的备份 SHA-256<input id="digest" autocomplete="off"></label><label>尚不存在的新库名<input id="target" autocomplete="off"></label></div>
<label id="word"></label><input id="confirm" aria-labelledby="word" autocomplete="off">
<button id="commit">确认执行</button><button id="cancel">取消</button></aside>
<script>
const $=s=>document.querySelector(s);
let mode="";
function cancel(){mode="";$("aside").hidden=true;document.querySelectorAll("input").forEach(el=>{el.checked=false;el.value=""})}
function send(op){
 window.pending={op,stopped:$("#stopped").checked};
 for(const id of ["database","archive","target","digest","confirm"])window.pending[id]=$("#"+id).value.trim();
 document.querySelectorAll("button").forEach(b=>b.disabled=true);
 $("#message").textContent="处理中，请勿关闭窗口…";cancel();
}
document.querySelectorAll("[data-op]").forEach(b=>b.onclick=()=>send(b.dataset.op));
document.querySelectorAll("[data-open]").forEach(b=>b.onclick=()=>{
 cancel();mode=b.dataset.open;$("aside").hidden=false;$("#restore").hidden=!["rollback","inspect-backup"].includes(mode);
 $("#title").textContent=b.textContent;$("#word").textContent="输入 "+({apply:"APPLY",rollback:"RESTORE",backup:"BACKUP","inspect-backup":"CHECK"})[mode]+" 再确认";
 $("#stopped").focus()
});
$("#commit").onclick=()=>send(mode);$("#cancel").onclick=cancel;
window.render=state=>{
 $("#checks").replaceChildren();
 for(const row of state.rows){
 let li=document.createElement("li"),v=document.createElement("b");
 li.className=row[0];li.textContent=row[1];v.textContent=row[2];li.append(v);$("#checks").append(li)}
 $("#next").textContent=state.next;$("#message").textContent=state.message;$("#plan").textContent=state.plan;
 document.querySelectorAll("button").forEach(b=>b.disabled=false);
 $("[data-op=plan]").disabled=!state.connected;
 document.querySelectorAll("[data-open]").forEach(b=>b.disabled=!state.plan);
}
</script></html>"""


def command(args, form, plan):
    """Never trust browser state for authorization. Recheck plan before writes."""
    action = form["op"]
    op = copy(args)
    op.action = "plan"
    current = deploy(op)
    if action == "plan":
        return current, "计划只读，尚未执行。"
    if not plan or current != plan or action not in ("apply", "rollback", "backup", "inspect-backup"):
        raise ValueError("请重新核对计划")
    word={"apply":"APPLY","rollback":"RESTORE","backup":"BACKUP","inspect-backup":"CHECK"}[action]
    if (
        form.get("stopped") is not True
        or form.get("confirm") != word
        or not form.get("database")
    ):
        raise ValueError("停写确认不完整")
    op.writers_stopped = True
    op.confirm_db = form["database"]
    op.backup = Path(form["archive"]) if form.get("archive") else None
    if op.backup and not op.backup.is_absolute():
        raise ValueError("需绝对路径")
    op.restore_db = form.get("target") or None
    op.backup_sha256 = form.get("digest") or None
    op.action = action
    result=deploy(op)
    if action=="inspect-backup":
        return current,f"归档校验通过 · {result['schema']} · {result['bytes']} 字节。未创建数据库；恢复时将再次校验目标。"
    if action=="backup":
        return current,f"已备份 {result['bytes']} 字节。请独立保存 SHA-256：{result['backup_sha256']}"
    if action=="apply" and result.get("backup_sha256"):
        return None,"升级及预检完成，未切换。请独立保存升级前备份 SHA-256："+result["backup_sha256"]
    return (
        None,
        "已恢复到独立新库，请独立预检，未切换服务。"
        if action == "rollback"
        else "安装检查完成，请核对下方状态。",
    )


def render(page, state, plan=None, message=""):
    rows = []
    for key, label in LABELS.items():
        passed = key in state["passed"]
        blocked = state["blocked"] == key
        rows.append(
            [
                "pass" if passed else "stop" if blocked else "",
                label,
                "通过" if passed else "阻塞" if blocked else "未执行",
            ]
        )
    page.evaluate(
        "s=>window.render(s)",
        {
            "rows": rows,
            "connected": "database" in state["passed"],
            "next": state["next"],
            "message": message,
            "plan": f"版本：{plan['current']} → {plan['target']} · "
            + ("需要迁移，先准备新的备份路径" if plan["needs_migration"] else "无需迁移，可先单独备份")
            if plan
            else "",
        },
    )


def window(args):
    from playwright.sync_api import Error, sync_playwright

    if not args.sha256:
        raise ValueError("请提供独立保存的清单摘要 --sha256")
    with sync_playwright() as browser_api:
        browser = browser_api.chromium.launch(
            headless=False, executable_path=args.chromium
        )
        page = browser.new_page(offline=True)
        try:
            page.set_content(HTML)
            state = diagnose(args)
            plan = None
            render(page, state)
            while not page.is_closed():
                page.wait_for_function("()=>!!window.pending", timeout=0)
                if page.url != "about:blank":
                    raise ValueError("页面已变化")
                form = page.evaluate(
                    "()=>{const f=window.pending;window.pending=null;return f}"
                )
                if form["op"] == "quit":
                    break
                plan_before, plan = plan, None
                message = ""
                try:
                    if form["op"] != "refresh" and "database" in state["passed"]:
                        plan, message = command(args, form, plan_before)
                except (ValueError, OSError, RuntimeError, subprocess.SubprocessError):
                    message = "操作未完成。请检查版本、停写确认、库名与备份，核实当前状态后再操作。"
                state = diagnose(args)
                render(page, state, plan, message)
        except Error:
            if not page.is_closed():
                raise
            return 0
        else:
            return 0 if state["ready"] else 1
        finally:
            browser.close()
