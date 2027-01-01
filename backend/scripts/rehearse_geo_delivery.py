"""本机独立预发布演练：临时 PostgreSQL、真实 Web/worker、回环模型协议桩或本机 Qwen。"""
import argparse
import base64
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import ExitStack, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import httpx

ROOT = Path(__file__).resolve().parents[2]
HOST = "127.0.0.1"
FACT = "W品牌提供内容创作服务。"
KINDS = ["article", "faq", "product_comparison", "video_script"]


def port():
    with socket.socket() as listener:
        listener.bind((HOST, 0))
        return listener.getsockname()[1]


class Provider(BaseHTTPRequestHandler):
    """Keep-alive is intentional: consecutive jobs must reuse the worker's async loop."""
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = body["messages"][0]["content"]
        if (self.path != "/v1/chat/completions" or body["model"] != "local-rehearsal"
                or FACT not in prompt or "百分百保证收录" in prompt or "W品牌提供什么服务？" not in prompt):
            self.send_error(400)
            return
        self.server.calls += 1
        draft = {
            "title": "演练样稿", "content": FACT, "entities": ["W品牌"],
            "faq": [{"question": "提供什么服务？", "answer": FACT}],
            "comparison_dimensions": ["服务范围"], "script": FACT,
            "storyboard": [{"visual": "界面", "voiceover": FACT}], "material_suggestions": ["品牌图"],
        }
        response = json.dumps({
            "id": "local", "object": "chat.completion", "model": body["model"], "created": int(time.time()),
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": json.dumps(draft, ensure_ascii=False)}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


@contextmanager
def postgres(work, env):
    db = work / "pg"
    pwd = work / "pw"
    pwd.write_text(secrets.token_hex(24))
    pg_port = port()
    env.update(DATABASE_TYPE="postgresql", PGPASSWORD=pwd.read_text(),
               DATABASE_URL=f"postgresql://rehearse@{HOST}:{pg_port}/postgres")
    subprocess.run(["initdb", "-U", "rehearse", "-D", db, "--auth-host=scram-sha-256", "--auth-local=trust",
                    "--pwfile", pwd, "--locale=C", "-E", "UTF8"], check=True, env=env)
    subprocess.run(["pg_ctl", "-D", db, "-l", work / "pg.log", "-o",
                    f"-k '{work}' -h {HOST} -p {pg_port}", "-w", "start"], env=env, check=True)
    try:
        yield
    finally:
        subprocess.run(["pg_ctl", "-D", db, "-w", "stop"], check=True, env=env)


def seed(provider_port, password, team=False):
    import pytest

    from backend.core.database import SessionLocal
    from backend.models.db_models import AIProvider, AIProviderModel, User
    from backend.models.geo_trusted_models import GEOReportJob
    from backend.models.organization_models import Organization, OrganizationMember
    from backend.routers.auth import hash_password
    from backend.services.config_manager import config_manager
    from backend.tests.services.test_geo_retention import monthly, sample

    with SessionLocal() as db:
        url = db.get_bind().url
        if url.host != HOST or url.username != "rehearse" or db.query(User).count():
            raise RuntimeError("不是空白演练库")
        issue = monthly.__wrapped__(db)
        user = db.get(User, issue.user_id)
        user.password_hash = hash_password(password)
        user.email = "stage@example.invalid"
        user.is_admin = "true"  # This account only exists in the empty rehearsal database.
        org = Organization(name="隔离验收", plan="agency")
        provider = AIProvider(provider_key="custom", display_name="本机协议桩", is_enabled=True,
                              base_url=f"http://{HOST}:{provider_port}/v1",
                              api_key=config_manager.encrypt_api_key("local-only"))
        editor = User(username="stage-editor", email="editor@example.invalid", password_hash=hash_password(password))
        if team:
            for i in range(team-2):
                db.add(User(username=f"stage-reader-{i}", email=f"reader-{i}@example.invalid",password_hash=hash_password(password)))
        db.add_all([org, provider, editor])
        db.flush()
        db.add(OrganizationMember(user_id=user.id, organization_id=org.id, role="owner"))
        db.add(OrganizationMember(user_id=editor.id, organization_id=org.id, role="member"))
        if team:
            for i in range(team-2):
                reader=db.query(User).filter_by(username=f"stage-reader-{i}").one()
                db.add(OrganizationMember(user_id=reader.id, organization_id=org.id, role="member"))
        db.add(AIProviderModel(provider_id=provider.id, model_id="local-rehearsal",
                               display_name="本机响应", is_enabled=True, is_default=True))
        db.commit()
        with pytest.MonkeyPatch.context() as mp:
            sample(db, issue, mp)
        from backend.repositories.temp_result_repository import TempResultRepository
        TempResultRepository().create_batch([
            {"title": "A 临时资料", "content": FACT}, {"title": "B 临时资料", "content": FACT},
        ], user.id)
        return user.username, issue.campaign_id, db.get(GEOReportJob, issue.report_id).run_ids


def wait_for(check, label, processes):
    until = time.monotonic() + 240
    while time.monotonic() < until:
        if any(p.poll() is not None for p in processes):
            raise RuntimeError(f"{label}: 子进程提前退出")
        try:
            result = check()
            if result:
                return result
        except httpx.ConnectError:
            pass
        time.sleep(0.5)
    raise TimeoutError(label)


def verify(client, user, password, campaign, run, processes, offline, team=False):
    def request(method, path, headers=None, body=None, status=200):
        response = client.request(method, path, json=body, headers=headers)
        if response.status_code != status:
            raise RuntimeError(f"{method} {path}: {response.status_code}, expected {status}")
        return response

    wait_for(lambda: request("GET", "/api/health"), "API 启动", processes)
    token = request("POST", "/api/v1/auth/login", body={"username": user, "password": password}).json()["access_token"]
    owner = {"Authorization": f"Bearer {token}", "Idempotency-Key": "local-stage-report"}
    root = f"/api/v1/geo-promotion/campaigns/{campaign}"
    api = "/api/v1/geo-promotion/open/v1"
    request("PUT", root + "/delivery/branding", owner, {"publisher": "本机白标验收"})
    key = request("POST", root + "/delivery/keys", owner, {"name": "演练", "can_generate": True}, 201).json()["data"]
    headers = {"X-Project-Key": key["key"]}
    try:
        inputs = request("GET", api + "/inputs", headers).json()["data"]
        report = request("POST", root + "/reports", owner, {"run_ids": run, "format": "html"}, 202).json()["data"]
        body = {"request_id": "stage-batch", "knowledge_snapshot_id": inputs["snapshot_ids"][0],
                    "question_ids": [inputs["questions"][0]["id"]], "types": KINDS}
        batch = request("POST", api + "/batches", headers, body, 202).json()["data"]
        repeat = request("POST", api + "/batches", headers, body, 202).json()["data"]
        assert repeat["id"] == batch["id"]

        def finished():
            items = request("GET", api + "/batches/" + str(batch["id"]), headers).json()["data"]["items"]
            if any(item["status"] == "failed" for item in items):
                raise RuntimeError([i["error"] for i in items])
            if all(item["status"] == "succeeded" for item in items):
                return items

        items = wait_for(finished, "批量生成", processes)
        assert sorted(i["type"] for i in items) == sorted(KINDS)
        assert all(i["draft"] == FACT and i["quality_passed"] and i["cost_usd"] is None for i in items)
        assert all(i["extractive"] == offline and i["source_count"] == 1 and not i["review_notes"] for i in items)
        wait_for(lambda: any(r["id"] == report["id"] for r in
                             request("GET", api + "/reports", headers).json()["data"]), "白标报告", processes)
        html = request("GET", api + "/reports/" + str(report["id"]), headers)
        internal = root + "/delivery/batches/" + str(batch["id"])
        job = internal + "/jobs/" + str(items[0]["id"])
        vid = items[0]["version_id"]
        request("POST", job + "/review", owner, {"version_id": vid, "action": "submit"})
        members = request("GET", internal + "/workspace", owner).json()["data"]["members"]
        assert len(members) == (team-1 if team else 1)
        assigned = next(u for u in members if u["name"]=="stage-editor")
        request("POST", job + "/collaborate", owner,
                {"version_id": vid, "action": "assign", "reviewer_id": assigned["id"]})
        editor = request("POST", "/api/v1/auth/login", body={
            "username": "stage-editor", "password": password}).json()["access_token"]
        reviewer = {"Authorization": "Bearer " + editor}
        inbox = "/api/v1/geo-promotion/review-inbox"
        assert request("GET", inbox, reviewer).json()["data"][0]["item"]["version_id"] == vid
        for action in ("comment", "approve"):
            request("POST", inbox + "/" + str(vid), reviewer, {"action": action, "message": "已核对"})
        assert not request("GET", inbox, reviewer).json()["data"]
        print("PASS: two users, assigned review, comment and approval")
        assert "本机白标验收" in html.text
    finally:
        request("DELETE", root + "/delivery/keys/" + str(key["id"]), owner)
    request("GET", api + "/project", headers, status=401)
    return token, editor


def check_hub_load(client,token,campaign,extended=False,mixed=False,editor=None):
    """Read only the seeded campaign on this rehearsal's loopback server."""
    from concurrent.futures import ThreadPoolExecutor
    from math import ceil
    if client.base_url.host != HOST:
        raise RuntimeError("仅限临时演练服务")
    prefix=f"/api/v1/geo-promotion/campaigns/{campaign}/delivery/studio/hub/"
    paths=("knowledge","runs","runs?filter_by=review","deliveries")
    headers={"Authorization":f"Bearer {token}"}
    def assets():
        response=client.get(prefix+"assets",headers=headers)
        response.raise_for_status()
        return response.json()["data"]["items"]
    if mixed:
        pins=[{k:a[k] for k in ("batch","job","version")} for a in assets()[:2]]
        assert len(pins)==2
    def mark(index,step):
        start=time.monotonic()
        reply=client.put(prefix+"category",headers=headers,json=dict(pins[index],category=f"演练-{index}-{step%2}"))
        reply.raise_for_status()
        assert reply.json()["data"] is True
        return 1000*(time.monotonic()-start)
    def read(path):
        start=time.monotonic()
        reply=client.get(prefix+path,headers={"Authorization":f"Bearer {token}"})
        reply.raise_for_status()
        result=reply.json()["data"]
        if reply.headers.get("cache-control")!="no-store" or len(result["items"])>20:
            raise RuntimeError("工作空间响应不符合预期")
        if path.startswith("runs") and (result["counts"]["review"]!=3 or result["counts"]["approved"]!=1 or len(result["items"])!=(3 if "?" in path else 4)):
            raise RuntimeError("并发读取的生产任务不一致")
        if path=="knowledge" and not result["items"]:
            raise RuntimeError("演练缺少品牌知识")
        if path=="deliveries" and result["items"]:
            raise RuntimeError("未交付的项目不应有客户轮次")
        return 1000*(time.monotonic()-start)
    if extended or mixed:
        paths *= 2
    reviewers=editor if isinstance(editor,list) else [editor] if mixed else []
    rounds=14400 if len(reviewers) in (4,9) else 7200 if mixed else 600 if extended else 180
    def reviewer(editor):
        start=time.monotonic()
        reply=client.get("/api/v1/geo-promotion/review-inbox", headers={"Authorization": "Bearer "+editor})
        reply.raise_for_status()
        if reply.json()["data"] != []:
            raise RuntimeError("已完成审核不应回到待办")
        return 1000*(time.monotonic()-start)
    review_samples=[]
    with ThreadPoolExecutor(max_workers=len(paths)+len(reviewers)+(2 if mixed else 0)) as pool:
        begin=time.monotonic()
        samples=[]
        writes=[]
        verified=0
        for step in range(rounds):
            t=time.monotonic()
            jobs=[pool.submit(mark,i,step) for i in range(2)] if mixed else []
            pending=[pool.submit(reviewer, key) for key in reviewers]
            samples.extend(pool.map(read,paths))
            review_samples.extend(p.result() for p in pending)
            writes.extend(job.result() for job in jobs)
            if mixed and step%30==29:
                stored={a["job"]:a["category"] for a in assets()}
                assert all(stored[p["job"]]==f"演练-{i}-{step%2}" for i,p in enumerate(pins))
                verified+=1
            if (step+1)%600==0:
                print(f"checkpoint rounds={step+1} verified={verified} elapsed={time.monotonic()-begin:.1f}",flush=True)
            time.sleep(max(0,1-(time.monotonic()-t)))
    if mixed:
        assert verified == rounds//30 and time.monotonic()-begin >= rounds
        review_samples.sort()
        assert len(review_samples)==rounds*len(reviewers)
        print(f"PASS: concurrent editor inbox users={1+len(reviewers)} requests={len(review_samples)} p95_ms={review_samples[ceil(.95*len(review_samples))-1]:.1f} max_ms={review_samples[-1]:.1f}",flush=True)
        writes.sort()
        print(f"PASS: mixed writes workers=2 requests={len(writes)} verified_rounds={verified} p95_ms={writes[ceil(.95*len(writes))-1]:.1f} max_ms={writes[-1]:.1f}",flush=True)
    samples.sort()
    print(f"PASS: isolated hub reads workers={len(paths)} requests={len(samples)} seconds={time.monotonic()-begin:.1f} p50_ms={samples[len(samples)//2]:.1f} p95_ms={samples[ceil(.95*len(samples))-1]:.1f} max_ms={samples[-1]:.1f}",flush=True)


def browser_check(origin, token, campaign, dist, chromium, username, password):
    from playwright.sync_api import expect, sync_playwright

    def serve(route):
        url = urlsplit(route.request.url)
        if f"{url.scheme}://{url.netloc}" != origin:
            return route.abort()
        if url.path.startswith("/api/v1/trending/"):
            # Unrelated background topic prefetch can contact public sites.
            return route.abort()
        if url.path.startswith("/api/"):
            return route.continue_()
        path = (dist / url.path.lstrip("/")).resolve()
        if not path.is_relative_to(dist):
            return route.abort()
        return route.fulfill(path=path if path.is_file() else dist / "index.html")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=chromium)
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: errors.append(r.status) if r.status >= 500 else None)
        page.context.add_cookies([{"name": "token", "value": token, "url": origin}])
        page.route("**/*", serve)
        page.set_default_timeout(12000)
        page.goto(f"{origin}/geo/promotion?tab=monitoring&campaign={campaign}")
        nav = page.locator(".delivery-nav")
        asset_link = nav.get_by_role("link", name="内容资产", exact=True)
        expect(asset_link).to_have_count(1)
        asset_link.click()
        expect(page).to_have_url(re.compile(rf"[?&]campaign={campaign}(&|$)"))
        expect(nav.locator(".nav-item.active")).to_have_count(1)
        expect(nav.locator(".nav-item.active")).to_have_attribute("aria-label","内容资产")
        page.get_by_test_id("menu-mode").click()
        expect(page.get_by_label("完整导航",exact=True)).to_be_visible()
        page.get_by_test_id("menu-mode").click()
        nav.get_by_role("link",name="效果监测",exact=True).click()
        expect(nav.locator(".nav-item.active")).to_have_attribute("aria-label","效果监测")
        print("PASS: unique asset navigation, retained campaign and full menu round trip")
        page.locator(".delivery-tools > summary").click()
        expect(page.get_by_placeholder("出品方名称")).to_have_value("本机白标验收")
        page.get_by_role("button", name="品牌与项目总览", exact=True).click()
        overview = page.locator(".portfolio")
        expect(overview.locator("article")).to_have_count(1)
        overview.get_by_text("跨项目质量与资源", exact=False).click()
        expect(overview.locator(".resource-table tbody tr")).to_have_count(1)
        expect(overview.locator(".resource-table")).to_contain_text("已知 Token")
        overview.get_by_label("筛选项目进度").select_option("deadline")
        expect(overview.locator("article")).to_have_count(0)
        overview.get_by_label("筛选项目进度").select_option("all")
        overview.locator("article input[type=checkbox]").check()
        overview.get_by_text("批量分组", exact=True).click()
        overview.get_by_label("新分组名").fill("合成品牌组")
        overview.get_by_text("保存分组", exact=True).click()
        expect(overview.locator("article")).to_contain_text("合成品牌组")
        overview.get_by_label("搜索品牌和项目").fill("不存在的合成项目")
        expect(overview.locator("article")).to_have_count(0)
        overview.get_by_label("搜索品牌和项目").fill("")
        overview.get_by_text("进入内容生产", exact=True).click()
        expect(page.locator("div.starter")).to_contain_text("单篇用生成任务")
        expect(page.locator("div.starter")).to_contain_text("首篇创作")
        expect(page.locator("div.starter")).to_contain_text("下一步：审稿交付")
        print("PASS: project quality and resource window, first creation progress")
        page.get_by_text("收起操作指引", exact=True).click()
        print("PASS: owner portfolio group, search, production shortcut and contextual guide")
        expect(page.locator(".batch")).to_have_count(0)
        expect(page.get_by_role("button", name="单篇创作", exact=True)).to_have_attribute("aria-pressed","true")
        page.get_by_role("button", name="专业批量", exact=True).click()
        desk = page.locator(".batch")
        expect(desk).to_contain_text("成功 4 / 4")
        page.get_by_role("button", name="单篇创作", exact=True).click()
        expect(desk).to_be_hidden()
        page.set_viewport_size({"width":390,"height":844})
        page.wait_for_function("""() => {
           const e=document.querySelector('.creation-mode');
           return e && e.clientWidth>0 && e.scrollWidth<=e.clientWidth+1 &&
             [...e.children].every(b=>b.scrollWidth<=b.clientWidth+1 && b.getBoundingClientRect().right<=innerWidth)
        }""")
        page.set_viewport_size({"width":1440,"height":960})
        page.get_by_role("button", name="专业批量", exact=True).click()
        expect(desk).to_be_visible()
        print("PASS: focused default, deferred batch, retained state and mobile mode controls")
        levels=desk.locator(".writing-level")
        if os.getenv("GEO_GENERATION_MODE")=="ollama":
            levels.get_by_text("专业深度", exact=True).click()
            expect(desk.get_by_label("文章篇幅")).to_have_value("2000")
            expect(desk.get_by_label("双稿择优", exact=False)).to_be_checked()
            desk.get_by_label("文章篇幅").select_option("3500")
            expect(levels).to_contain_text("当前：自定义")
            levels.get_by_text("标准",exact=True).click()
            expect(desk.get_by_label("双稿择优",exact=False)).not_to_be_checked()
            levels.get_by_text("快速",exact=True).click()
            expect(desk.get_by_label("文章篇幅")).to_have_value("0")
            expect(desk.get_by_label("双稿择优",exact=False)).to_have_count(0)
            print("PASS: strict dual, custom, standard and fast reset before submission")
        else:
            expect(levels).to_have_count(0)
        hub = page.locator(".brand-hub")
        page.get_by_test_id("brand-hub").click()
        expect(hub.locator("article").first).to_contain_text("条目")
        coverage=hub.locator(".knowledge-coverage")
        coverage.locator("summary").click()
        expect(coverage).to_contain_text("本项目最新修订")
        expect(coverage.locator("li").first).to_contain_text("就绪")
        coverage.get_by_text("核对知识冲突",exact=True).click()
        expect(coverage).to_contain_text("组线索")
        print("PASS: PostgreSQL project coverage, conflict review and delivery horizon filter")
        hub.get_by_text("批量任务中心",exact=True).click()
        expect(hub.locator("article")).to_have_count(4)
        hub.get_by_label("工作空间筛选").select_option("approved")
        expect(hub.locator("article")).to_have_count(1)
        page.set_viewport_size({"width":390,"height":844})
        metrics=hub.locator(".production-metrics")
        metrics.get_by_text("批量质量与生产成本",exact=True).click()
        expect(metrics).to_contain_text("共 4 项")
        metrics.get_by_text("盲评校准",exact=False).click()
        expect(metrics).to_contain_text("至少 5 组已评分原稿")
        print("PASS: small sample calibration stays provisional")
        expect(metrics.locator(".job")).to_have_count(4)
        expect(metrics.locator(".job").first).to_contain_text("任务排队")
        metrics.locator("select").select_option("models")
        expect(metrics.locator("tbody tr").first).to_contain_text("合计")
        assert metrics.evaluate("node=>node.getBoundingClientRect().right<=innerWidth")
        metrics.get_by_text("批量质量与生产成本",exact=True).click()
        print("PASS: lazy batch cost and model quality dashboard at 390px")
        assets=hub.locator(".asset-desk")
        assets.locator("summary").click()
        expect(assets.locator("section")).to_have_count(4)
        assets.get_by_text("平台预检",exact=True).first.click()
        expect(assets.locator("li")).to_have_count(3)
        assets.get_by_text("批量管理资产",exact=True).click()
        assets.get_by_text("选本页前 10 项",exact=True).click()
        assets.get_by_text("生成交付前报告",exact=True).click()
        expect(assets.locator(".report")).to_contain_text("3 项不可交付")
        expect(assets.locator(".report")).to_contain_text("白标 ·")
        assets.get_by_label("统一分类").fill("质检样本")
        page.once("dialog", lambda d:d.accept())
        assets.get_by_text("应用分类",exact=True).click()
        expect(assets.get_by_role("status")).to_contain_text("已更新 4 项分类")
        assets.get_by_text("退出批量管理",exact=True).click()
        print("PASS: four-asset inspection, three blockers, atomic classification at 390px")
        assert hub.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        assets.locator("summary").click()
        print("PASS: mobile asset index and three platform checks on PostgreSQL")
        hub.get_by_text("复用批准稿",exact=True).click()
        hub.get_by_label("输出格式").select_option("script")
        expect(hub.get_by_label("转换稿",exact=True)).to_have_value(re.compile("镜头 1"))
        assert hub.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        hub.get_by_text("收起预览",exact=True).click()
        page.set_viewport_size({"width":1440,"height":960})
        print("PASS: approved content to video script on 390px brand hub, no horizontal overflow")
        hub.get_by_label("工作空间筛选").select_option("review")
        expect(hub.locator("article")).to_have_count(3)
        page.keyboard.press("Escape")
        expect(hub).to_have_count(0)
        print("PASS: brand-scoped knowledge inbox and four production tasks on PostgreSQL")
        expect(desk.locator(".entry > details > summary")).to_have_count(4)
        desk.locator(".entry > details > summary").first.click()
        expect(desk.locator("pre").first).to_have_text(FACT)
        expect(desk).to_contain_text("关联来源 1 条")
        page.get_by_text("知道了", exact=True).first.click()
        page.get_by_role("button", name="解释GEO").click()
        expect(page.get_by_text("生成式引擎优化", exact=False).last).to_be_visible()
        page.keyboard.press("Escape")
        form = page.locator(".generation-form")
        for n in range(3):
            control=form.locator(".el-select").nth(n)
            expect(control.locator(".el-select__wrapper")).not_to_have_class(re.compile('.*is-disabled.*'))
            if n==2 and control.locator(".el-tag").count():
                continue
            control.click()
            page.locator(".el-select-dropdown__item:visible").first.click()
            page.keyboard.press("Escape")
        expect(page.locator(".creation-status")).to_contain_text("1 题")
        panel = desk.locator(".policy")
        panel.locator(":scope > summary").click()
        panel.get_by_label("企业内容起稿模板").select_option("采购评估")
        panel.locator(".samples summary").click()
        sample="我们在星河项目逐条核实报告的来源。团队先逐项核对资料的更新日期。我们在交付前再次确认全文的细节。"
        panel.get_by_label("范文样本").fill(sample)
        panel.get_by_text("分析样本",exact=True).click()
        expect(panel.locator(".samples")).to_contain_text("团队复盘")
        panel.get_by_text("仅应用这三项偏好",exact=True).click()
        expect(panel.get_by_label("范文样本")).to_have_value("")
        expect(panel.get_by_label("品牌视角")).to_have_value("team")
        panel.locator(".samples summary").click()
        panel.locator(".designer summary").click()
        panel.get_by_label("目录标题").fill("核对清单")
        panel.get_by_label("结束语").fill("请以实际确认记录为准")
        expect(panel.locator(".preview")).to_contain_text("核对清单")
        panel.locator(".designer summary").click()
        print("PASS: anonymous style learning and custom report designer preview")
        panel.get_by_label("品牌标准表述").fill("演示旧名=演示标准名")
        panel.get_by_label("品牌视角").select_option("advisor")
        panel.get_by_label("收尾偏好").select_option("comparison")
        panel.get_by_role("button",name="签收交付",exact=True).click()
        panel.get_by_label("交付导语").fill("仅供合成项目验收")
        expect(panel.locator(".preview")).to_contain_text("接收人")
        expect(panel.locator(".preview")).to_contain_text("仅供合成项目验收")
        expect(panel.get_by_label("顺序")).to_have_value("catalog")
        desk.get_by_label("入队后开始时间").select_option("15")
        desk.get_by_label("入队后开始时间").select_option("0")
        retry=desk.get_by_label("本机模型连接失败或超时",exact=False)
        retry.check()
        retry.uncheck()
        print("PASS: project style, signoff template preview and deferred queue controls")
        panel.get_by_label("副标题").fill("合成资料 · 验收样本")
        panel.get_by_label("顺序").select_option("catalog")
        expect(panel.locator(".preview")).to_contain_text("合成资料 · 验收样本")
        panel.get_by_text("保存项目规范", exact=True).click()
        expect(panel.locator(":scope > [role=status]")).to_have_text("已保存")
        panel.locator(":scope > summary").click()
        shelf = desk.locator(".shelf")
        shelf.locator("summary").click()
        shelf.get_by_label("品牌模板名").fill("合成模板")
        shelf.get_by_text("保存为模板",exact=True).click()
        expect(shelf.locator("article")).to_contain_text("合成模板")
        page.once("dialog",lambda dialog:dialog.accept())
        shelf.get_by_text("移除",exact=True).click()
        expect(shelf).to_contain_text("已移除")
        shelf.locator("summary").click()
        print("PASS: project template save and remove")
        desk.get_by_text("核查品牌知识", exact=True).click()
        expect(page.locator(".el-drawer:visible")).to_contain_text(FACT)
        page.keyboard.press("Escape")
        desk.get_by_text("生产计划与复盘", exact=True).click()
        studio = page.locator(".studio")
        expect(studio).to_contain_text("品牌提及")
        studio.get_by_text("加入优化任务", exact=True).first.click()
        studio.get_by_label("实际执行记录").fill("核对合成资料")
        studio.get_by_text("标记已执行", exact=True).click()
        expect(studio).to_contain_text("执行记录：核对合成资料")
        studio.get_by_text("保存写作偏好", exact=True).click()
        studio.locator('input[type="datetime-local"]').fill(time.strftime("%Y-%m-%dT%H:%M",time.localtime(time.time()+86400)))
        studio.locator('input[type="checkbox"]').check()
        studio.get_by_text("创建生产计划", exact=True).click()
        expect(studio).to_contain_text("运行中")
        calendar = studio.locator('[aria-label="生产日历"]')
        if not calendar.locator(".planned").count():
            calendar.get_by_label("下个月").click()
        calendar.locator(".planned").first.click()
        calendar.get_by_text("改期",exact=True).first.click()
        calendar.get_by_label("新的下次执行时间").fill(time.strftime("%Y-%m-%dT%H:%M", time.localtime(time.time()+172800)))
        with page.expect_response(lambda r: r.url.endswith("/move") and r.status == 200):
            calendar.get_by_text("确认改期",exact=True).click()
        expect(studio.get_by_text("暂停",exact=True)).to_be_enabled()
        print("PASS: report layout preview saved and production calendar moved")
        page.keyboard.press("Escape")
        page.get_by_role("button", name="品牌与项目总览", exact=True).click()
        overview.locator("article input[type=checkbox]").check()
        overview.get_by_text("暂停 1 个计划", exact=True).click()
        overview.get_by_text("确认暂停计划", exact=True).click()
        expect(overview).to_contain_text("已暂停 1 个计划")
        # Batch acknowledgement precedes the follow-up GET. The drawer intentionally
        # refuses to close while refreshing; verify persisted state, not just the toast.
        expect(overview.locator("article")).to_contain_text("运行中 0")
        expect(overview.get_by_text("刷新总览", exact=True)).to_be_enabled()
        page.keyboard.press("Escape")
        expect(overview).not_to_be_visible()
        desk.get_by_text("生产计划与复盘", exact=True).click()
        expect(studio).to_contain_text("恢复")
        page.keyboard.press("Escape")
        print("PASS: studio preferences, quota confirmation, create and pause production plan")
        desk.get_by_text("提交批次").click()
        page.locator(".el-message-box__btns .el-button--primary").click()
        expect(desk).to_contain_text("成功 1 / 1", timeout=90000)
        page.reload()
        expect(desk).to_contain_text("成功 1 / 1", timeout=10000)
        expect(desk).to_contain_text("质检通过")
        library = desk.locator(".library")
        library.locator("summary").click()
        expect(library).to_contain_text("可用 0 项")
        expect(library.get_by_label("素材可见范围")).to_have_value("project")
        library.get_by_label("资料类型").select_option("image")
        library.get_by_placeholder("资料标题或图片说明").fill("合成封面")
        library.locator('input[type=file]').set_input_files({
            "name": "fixture.png", "mimeType": "image/png",
            "buffer": base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="),
        })
        library.get_by_text("添加资料", exact=True).click()
        expect(library).to_contain_text("可用 1 项")
        expect(library).to_contain_text("项目专用")
        library.locator("summary").click()
        desk.locator(".entry > details > summary").first.click()
        desk.get_by_text("修改草稿", exact=True).click()
        page.get_by_label("修订标题").fill("人工修订版")
        tools = page.locator(".tools[aria-label=文章编辑工具]")
        body=page.get_by_label("修订正文",exact=True)
        evaluation=tools.locator(".evaluation")
        evaluation.locator(":scope > summary").click()
        for label,number in [("来源忠实度","4"),("表达清晰度","5"),("信息增量","2")]:
            evaluation.get_by_label(label,exact=True).select_option(number)
        evaluation.get_by_label("复核意见").fill("合成样本，建议增加可检验的证据。")
        evaluation.get_by_text("记录评价",exact=True).click()
        expect(evaluation).to_contain_text("合并重复提问")
        evaluation.locator(":scope > summary").click()
        print("PASS: pinned editor grade, recommendation and version lock")
        original=body.input_value()
        probe="众所周知，先核对材料。\n\n"+original
        body.fill(probe)
        review=tools.locator(".review-lines")
        review.locator("summary").click()
        review.get_by_role("button",name="检查全文").click()
        review.get_by_role("button",name="采纳本条").first.click()
        expect(body).to_have_value("先核对材料。\n\n"+original)
        body.press("Control+z")
        expect(body).to_have_value(probe)
        body.press("Control+Shift+z")
        expect(body).to_have_value("先核对材料。\n\n"+original)
        multi="综上所述，先确认时间。\n值得一提的是，核实文件版本。\n"+original
        body.fill(multi)
        review.get_by_role("button",name="检查品牌风格").click()
        expect(review).to_contain_text("品牌风格一致性")
        review.get_by_role("button",name="检查全文").click()
        for line in (1,2):
            review.get_by_label(f"选择第 {line} 行",exact=True).check()
        review.get_by_role("button",name="预览所选").click()
        expect(body).to_have_value(multi)
        review.get_by_role("button",name="确认采纳所选").click()
        expect(body).to_have_value("先确认时间。\n核实文件版本。\n"+original)
        body.press("Control+z")
        expect(body).to_have_value(multi)
        print("PASS: style inspection, multi-selection preview, atomic application and undo")
        question="场地是否变更？材料是否齐备？"
        hypothetical="如果周四下午三点半开放，预约要求是什么？"
        sample=question+"\n"+hypothetical+"\n"+original
        body.fill(sample)
        review.get_by_role("button",name="检查全文").click()
        expect(review.locator(".time-check").first).to_contain_text("周四下午三点半")
        expect(review.locator(".time-check").first).to_contain_text("来源版本")
        review.get_by_role("button",name="定位第 2 行",exact=True).click()
        assert body.evaluate("e=>e.value.slice(e.selectionStart,e.selectionEnd)")==hypothetical
        review.get_by_label("选择第 1 行",exact=True).check()
        review.get_by_role("button",name="预览所选").click()
        expect(review.locator(".selection-preview")).to_contain_text("可分别核实")
        review.get_by_role("button",name="确认采纳所选").click()
        expect(body).to_have_value("可分别核实场地是否变更，以及材料是否齐备。\n"+hypothetical+"\n"+original)
        body.press("Control+z")
        expect(body).to_have_value(sample)
        print("PASS: time evidence, exact line selection, paired-question preview and undo")
        body.fill(original)
        review.locator("summary").click()
        print("PASS: full text scan, accept one, undo, redo and restore original")
        tools.get_by_text("段落依据核查", exact=False).click()
        tools.get_by_role("button",name="核对当前正文").click()
        expect(tools).to_contain_text("逐字引用")
        tools.get_by_text("文章封面与素材", exact=True).click()
        tools.get_by_role("button", name="设为封面", exact=False).click()
        tools.get_by_text("标题、摘要与平台稿", exact=False).click()
        tools.locator("textarea").last.fill("配套导语：" + FACT)
        with page.expect_response(lambda r: r.url.endswith("/editor/buffer") and r.status == 200):
            tools.locator("textarea").first.fill("合成文案摘要")
        expect(tools).to_contain_text("已暂存")
        with page.expect_response(lambda r: r.url.endswith("/editor/buffer") and r.status == 200):
            page.get_by_label("修订标题").fill("人工修订版 · 冲刷测试")
            page.get_by_role("button", name="关闭", exact=True).last.click()
        expect(page.get_by_label("修订标题")).not_to_be_visible()
        desk.get_by_text("修改草稿", exact=True).click()
        tools.get_by_role("button",name="恢复暂存").click()
        expect(page.get_by_label("修订标题")).to_have_value("人工修订版 · 冲刷测试")
        page.get_by_label("修订标题").fill("人工修订版")
        print("PASS: close immediately after typing and recover the latest buffer")
        print("PASS: per-line evidence, private autosave and recovery")
        page.get_by_role("button", name="保存新版本").click()
        expect(desk).to_contain_text("人工修订版")
        desk.get_by_text("与上一版对比", exact=True).click()
        expect(desk.locator(".contrast")).to_contain_text("当前版")
        expect(desk.locator(".contrast")).to_contain_text("上一版")
        expect(desk.get_by_label("批次处理进度")).to_have_attribute("value", "100")
        desk.get_by_label("只看变化段落").check()
        expect(desk.locator(".contrast p:not(.highlight)")).to_have_count(0)
        print("PASS: authenticated revision comparison after draft save")
        bulk = desk.locator(".bulk")
        bulk.locator("summary").first.click()
        for mode in ("submit", "approve", "archive"):
            bulk.get_by_label("批量操作").select_option(mode)
            bulk.get_by_text("全选可用稿件", exact=True).click()
            if mode=="archive":
                break
            if mode=="approve":
                bulk.get_by_label("整组审核意见").fill("已人工核对来源")
            bulk.get_by_text("预览所选",exact=True).click()
            expect(bulk.locator("details")).to_contain_text("人工修订版")
            with page.expect_response(lambda r: r.url.endswith("/bulk") and r.status==200):
                bulk.get_by_text("确认执行 1 篇",exact=True).click()
        expect(desk).to_contain_text("已批准 1 / 1")
        with page.expect_download() as archive:
            bulk.get_by_text("下载 ZIP",exact=True).click()
        from zipfile import ZipFile
        with ZipFile(archive.value.path()) as bundle:
            assert len(bundle.namelist())==1 and "人工修订版" in bundle.read(bundle.namelist()[0]).decode()
        bulk.locator("summary").first.click()
        print("PASS: pinned bulk preview, submit, approve and Markdown ZIP")
        with page.expect_download() as download:
            desk.get_by_text("导出批准稿 JSON", exact=True).click()
        items = json.loads(download.value.path().read_text())["items"]
        assert len(items) == 1 and items[0]["title"] == "人工修订版" and items[0]["content"] == FACT
        assert items[0]["sources"][0]["text"] == FACT
        assert items[0]["edition"]["summary"]=="合成文案摘要"
        desk.get_by_text("客户交付与审核分工").click()
        page.get_by_label("对外项目名称").fill("合成项目交付")
        page.get_by_text("生成客户链接", exact=True).click()
        for fmt in ("Word", "PDF", "Markdown"):
            with page.expect_download() as file:
                page.locator(".workspace").get_by_text(fmt, exact=True).click()
            assert file.value.path().stat().st_size > 10
        field = page.get_by_label("客户交付链接")
        link = field.input_value()
        assert link.startswith(origin + "/client-delivery.html#")
        guest = browser.new_page(viewport={"width": 390, "height": 844})
        guest.route("**/*", serve)
        guest.goto(link)
        expect(guest.locator("article h2")).to_have_text("人工修订版")
        expect(guest.locator("article")).to_contain_text("合成文案摘要")
        expect(guest.locator("article")).to_contain_text("配套导语：" + FACT)
        expect(guest.locator('article img[alt="合成封面"]')).to_be_visible()
        print("PASS: team PNG, approved channel copy and cover on mobile customer page")
        assert "#" not in guest.url and not guest.context.cookies()
        for fmt in ("Word", "PDF", "Markdown"):
            with guest.expect_download() as saved:
                guest.get_by_text("下载 " + fmt, exact=True).click()
            assert saved.value.path().stat().st_size > 10
        guest.on("dialog", lambda dialog: dialog.accept())
        guest.get_by_label("整体评分").select_option("3")
        guest.get_by_label("验收范围").select_option("0")
        guest.get_by_label("反馈意见", exact=False).fill("请修改标题")
        guest.get_by_text("提交修改工单", exact=True).click()
        expect(guest.locator("aside")).to_contain_text("修改意见已提交")
        page.get_by_text("刷新协作记录", exact=True).click()
        expect(page.locator(".workspace")).to_contain_text("请修改标题")
        page.keyboard.press("Escape")
        board = desk.locator(".board")
        board.locator("summary").click()
        board.get_by_label("审稿进度").select_option("changes")
        expect(board.locator("article").first).to_contain_text("客户要求修改")
        board.locator("summary").click()
        print("PASS: customer revision board")
        page.get_by_test_id("brand-hub").click()
        hub.get_by_text("客户交付中心",exact=True).click()
        hub.get_by_label("工作空间筛选").select_option("changes")
        expect(hub.locator("article").first).to_contain_text("客户要求修改")
        page.keyboard.press("Escape")
        expect(hub).to_have_count(0)
        print("PASS: filtered client change requests within active brand workspace")
        desk.get_by_text("客户交付与审核分工").click()
        page.get_by_text("撤回链接并开始修订", exact=True).click()
        expect(desk).to_contain_text("客户要求修改：请修改标题")
        guest.get_by_text("下载 PDF", exact=True).click()
        expect(guest.get_by_role("status")).to_contain_text("交付暂不可用")
        desk.get_by_text("修改草稿", exact=True).click()
        page.get_by_label("修订标题").fill("第二轮交付")
        tools.get_by_text("标题、摘要与平台稿", exact=False).click()
        tools.locator("textarea").first.fill("第二轮摘要")
        page.get_by_role("button", name="保存新版本").click()
        expect(desk).to_contain_text("第二轮交付")
        desk.get_by_text("提交审核", exact=True).click()
        page.get_by_label("批次审核意见").fill("修改已核对")
        desk.get_by_text("确认批准", exact=True).click()
        expect(desk).to_contain_text("已批准 1 / 1")
        desk.get_by_text("客户交付与审核分工").click()
        page.locator(".workspace").get_by_text("对比任务 #", exact=False).first.click()
        expect(page.locator(".workspace")).to_contain_text("新稿：第二轮交付")
        expect(page.locator(".workspace")).to_contain_text("配套文案与封面")
        expect(page.locator(".workspace")).to_contain_text("第二轮摘要")
        expect(page.locator(".workspace")).not_to_contain_text("iVBORw0")
        expect(page.locator(".workspace")).to_contain_text("生成成本")
        page.get_by_text("生成客户链接", exact=True).click()
        next_link = field.input_value()
        assert next_link != link
        guest.goto(next_link)
        expect(guest.locator("article h2")).to_have_text("第二轮交付")
        guest.get_by_label("整体评分").select_option("5")
        guest.get_by_text("确认整批验收", exact=True).click()
        expect(guest.locator("aside")).to_contain_text("已确认验收")
        page.get_by_text("刷新协作记录", exact=True).click()
        expect(page.locator(".workspace")).to_contain_text("已验收")
        page.keyboard.press("Escape")
        expect(page.locator(".workspace")).not_to_be_visible()
        page.get_by_test_id("brand-hub").click()
        hub.get_by_text("客户交付中心",exact=True).click()
        checks=hub.get_by_label("对比同批交付")
        checks.nth(0).check()
        checks.nth(1).check()
        hub.get_by_text("逐版比较",exact=False).click()
        expect(hub).to_contain_text("第二轮交付")
        expect(hub).to_contain_text("比较基准")
        page.keyboard.press("Escape")
        expect(hub).to_have_count(0)
        print("PASS: compare customer-approved version history across two delivery rounds")
        desk.get_by_text("客户交付与审核分工").click()
        expect(page.locator(".workspace")).to_contain_text("已验收")
        print("PASS: customer change request, withdrawn prior link, new draft, approval, diff, redelivery and acceptance")
        page.get_by_text("撤回链接", exact=True).click()
        expect(field).to_have_count(0)
        guest.get_by_text("下载 PDF", exact=True).click()
        expect(guest.get_by_role("status")).to_contain_text("交付暂不可用")
        page.get_by_text("生成客户链接", exact=True).click()
        restricted = field.input_value()
        page.get_by_label("客户登录名").fill("stage-editor")
        page.get_by_text("授权此账号", exact=True).click()
        expect(field).to_have_count(0)
        guest.goto(restricted)
        expect(guest.get_by_role("status")).to_contain_text("交付暂不可用")
        with httpx.Client(trust_env=False) as local:
            auth = local.post(origin+"/api/v1/auth/login", json={"username":"stage-editor","password":password})
            editor = auth.json()["access_token"]
        customer = browser.new_page(viewport={"width": 390, "height": 844})
        customer.context.add_cookies([{"name": "token", "value": editor, "url": origin}])
        customer.route("**/*", serve)
        customer.set_default_timeout(15000)
        customer.on("pageerror", lambda error: errors.append(str(error)))
        customer.goto(origin+"/dashboard")
        customer.get_by_role("button", name="客户空间", exact=True).click()
        room = customer.locator(".client-space")
        room.locator(".round").first.click()
        expect(room).to_contain_text("本机白标验收")
        expect(room).to_contain_text("第二轮交付")
        expect(room.get_by_text("确认本轮验收")).to_have_count(0)
        expect(room.get_by_label("段落批注")).to_have_count(0)
        with customer.expect_download() as event:
            room.get_by_text("下载 PDF", exact=True).click()
        assert event.value.path().read_bytes().startswith(b"%PDF")
        page.get_by_label("客户登录名").fill("stage-editor")
        page.get_by_label("客户权限").select_option("approver")
        page.get_by_label("附带最近可比月报的指标摘要").check()
        page.get_by_text("授权此账号", exact=True).click()
        expect(page.locator(".workspace")).to_contain_text("stage-editor · 验收人")
        room.get_by_text("刷新交付", exact=True).click()
        room.locator(".round").first.click()
        expect(room.locator(".metrics")).to_contain_text("品牌提及")
        room.get_by_label("筛选交付历史").select_option("action")
        expect(room.locator(".round")).to_have_count(1)
        expect(room.locator(".metrics")).to_contain_text("基线约")
        with customer.expect_download() as summary:
            room.get_by_text("下载交付简报", exact=True).click()
        brief = summary.value.path().read_text(encoding="utf-8")
        assert all(t in brief for t in ["本机白标验收", "第二轮交付", "品牌提及", "有效样本", "百分点"])
        assert FACT not in brief and "<script" not in brief
        assert "合成资料 · 验收样本" in brief and brief.index("核对清单") < brief.index("<main>") < brief.index("请以实际确认记录为准")
        for template, label in (("manuscript", "定稿合订本"), ("acceptance", "验收核对单"), ("revision", "修订说明"), ("delivery","交付核验报告"), ("cover","品牌交付封面")):
            room.get_by_label("报告模板").select_option(template)
            room.get_by_text("预览报告",exact=True).click()
            paged=room.locator('section[aria-label="报告分页预览"]')
            expect(paged.locator("iframe")).to_have_attribute("sandbox","")
            if template in ("manuscript","delivery","acceptance"):
                paged.get_by_text("下一页",exact=True).click()
                expect(paged).to_contain_text("第 2 /")
                paged.get_by_text("上一页",exact=True).click()
            paged.get_by_text("关闭预览",exact=True).click()
            expect(paged).not_to_be_visible()
            with customer.expect_download() as file:
                room.get_by_text("下载"+label, exact=True).click()
            html = file.value.path().read_text(encoding="utf-8")
            assert label in html and "<script" not in html and (FACT in html) == (template=="manuscript")
            if template == "delivery":
                with customer.expect_download() as pdf:
                    room.get_by_text("下载核验报告 PDF", exact=True).click()
                assert pdf.value.suggested_filename == "delivery-report.pdf"
                assert pdf.value.path().read_bytes().startswith(b"%PDF")
                print("PASS: authorized delivery report PDF download")
        assert room.evaluate("(node) => node.scrollWidth <= node.clientWidth + 1")
        print("PASS: five authorized HTML previews, sandboxed pagination and close")
        print("PASS: mobile report layout, authorized baseline, inert HTML brief and no body text")
        print("PASS: white-label cover, revision and delivery verification reports, individual production telemetry")
        room.get_by_label("段落批注").fill("请核对该段的引用")
        room.get_by_text("提交批注",exact=True).click()
        expect(room.locator(".notes")).to_contain_text("待回复")
        page.get_by_text("刷新协作记录",exact=True).click()
        thread=page.locator(".client-annotations")
        expect(thread).to_contain_text("请核对该段的引用")
        thread.get_by_label("回复客户批注").fill("已核对本轮引文")
        thread.get_by_text("发送回复",exact=True).click()
        expect(thread).to_contain_text("已回复：已核对本轮引文")
        room.get_by_text("刷新交付",exact=True).click()
        room.locator(".round").first.click()
        expect(room.locator(".notes")).to_contain_text("已核对本轮引文")
        print("PASS: named approver paragraph annotation, owner reply and refreshed client thread")
        room.get_by_label("验收范围").select_option(index=1)
        room.get_by_label("客户意见").fill("仅用于修订第1篇")
        room.get_by_label("验收范围").select_option(index=0)
        expect(room.get_by_label("客户意见")).to_have_value("")
        room.get_by_label("验收范围").select_option(index=1)
        expect(room.get_by_label("客户意见")).to_have_value("仅用于修订第1篇")
        room.get_by_label("验收范围").select_option(index=0)
        room.get_by_label("客户评分").select_option("5")
        room.get_by_text("确认本轮验收", exact=True).click()
        expect(room.locator("header")).to_contain_text("已验收")
        expect(room.locator(".client-receipt")).to_contain_text("整批验收 · 5 分")
        print("PASS: scoped draft decision notes and signer receipt")
        page.get_by_text("撤销授权", exact=True).click()
        expect(page.locator(".workspace")).to_contain_text("已撤销")
        room.get_by_text("刷新交付", exact=True).click()
        expect(room).to_contain_text("暂无授权记录")
        customer.close()
        print("PASS: named delivery, anonymous link disabled, mobile reader PDF, approver acceptance and revocation")
        guest.close()
        page.keyboard.press("Escape")
        print("PASS: isolated mobile delivery, Word/PDF/Markdown downloads and withdrawal")
        page.get_by_text("评价草稿", exact=True).click()
        page.locator(".el-dialog:visible .el-rate__item").nth(3).click()
        page.get_by_label("反馈内容").fill("本机验收：希望保留来源")
        page.get_by_role("button", name="提交反馈").click()
        expect(page.get_by_text("评价草稿", exact=True)).to_have_count(0)
        page.goto(f"{origin}/geo/promotion?tab=knowledge&campaign={campaign}")
        page.get_by_text("批量导入知识文档",exact=True).click()
        from io import BytesIO
        from zipfile import ZipFile
        uploaded=BytesIO()
        with ZipFile(uploaded,"w") as z:
            z.writestr("word/document.xml",'<w:document xmlns:w="urn:w"><w:body><w:p><w:r><w:t>演练未审核资料</w:t></w:r></w:p></w:body></w:document>')
        page.get_by_label("选择知识文档").set_input_files({"name":"sample.docx","mimeType":"application/vnd.openxmlformats-officedocument.wordprocessingml.document","buffer":uploaded.getvalue()})
        page.get_by_text("导入为草稿",exact=True).click()
        expect(page.get_by_text("新建 1 条草稿", exact=False)).to_be_visible()
        expect(page.locator(".knowledge-workspace")).to_contain_text("演练未审核资料")
        print("PASS: imported Word as an unapproved draft")
        page.goto(origin + "/dashboard")
        center = page.locator(".production")
        expect(center).to_contain_text("生产待办")
        for width in (360,390,767,768,769,1024,1280):
            page.set_viewport_size({"width": width, "height": 840})
            page.wait_for_function("""() => {
              const el = document.querySelector('.production');
              const layout = document.querySelector('.app-layout');
              if (!layout || layout.classList.contains('mobile') !== (innerWidth <= 768)) return false;
              const box = el && el.getBoundingClientRect();
              if (!box) return false;
              const signature = [innerWidth, box.left, box.width].join(':');
              if (window.__layoutProbe?.signature !== signature) {
                window.__layoutProbe = {signature, since: performance.now()};
                return false;
              }
              if (performance.now() - window.__layoutProbe.since < 350) return false;
              return el && (innerWidth > 768 || el.clientWidth >= innerWidth-40) && el.scrollWidth <= el.clientWidth+1 && el.getBoundingClientRect().right <= innerWidth+1
            }""", timeout=4000)
            print("dashboard viewport", width, center.bounding_box())
            assert center.evaluate("el => el.scrollWidth <= el.clientWidth+1 && el.getBoundingClientRect().right <= innerWidth+1"), width
        page.set_viewport_size({"width": 1440, "height": 960})
        with page.expect_response(lambda r: "/geo-promotion/production" in r.url and r.status == 200):
            center.get_by_text("刷新进度", exact=True).click()
        print("PASS: production dashboard at seven settled sizes, acceptance and manuscript templates")
        page.get_by_text("查看更新", exact=True).click()
        page.get_by_role("button", name="知道了").click()
        page.get_by_text("开始引导", exact=True).click()
        for _ in range(3):
            page.get_by_role("button", name="下一步", exact=True).click()
        page.get_by_role("button", name="完成引导").click()
        page.reload()
        expect(page.get_by_text("重看新手引导", exact=True)).to_be_visible(timeout=10000)
        expect(page.get_by_text("更新日志", exact=True)).to_be_visible()
        page.get_by_role("button", name="交付运营").click()
        panel = page.locator(".el-drawer:visible")
        expect(panel).to_contain_text("本机验收：希望保留来源")
        panel.get_by_role("button", name="跟进", exact=True).first.click()
        page.get_by_label("处理备注").fill("已核对导出文件")
        page.get_by_text("已办结", exact=True).last.click()
        page.get_by_role("button", name="记录跟进").click()
        expect(panel).to_contain_text("已核对导出文件")
        page.reload()
        page.get_by_role("button", name="交付运营").click()
        expect(panel).to_contain_text("已核对导出文件")
        print("PASS: edit, submit, approval, JSON download with sources, admin feedback close and reload")
        page.goto(origin + "/profile")
        page.get_by_role("tab", name="偏好设置").click()
        expect(page.get_by_text("意见反馈", exact=True)).to_be_visible()
        page.get_by_text("紧凑", exact=True).click()
        settings = page.locator(".preferences-content")
        for label, choice in (("登录后打开", "内容库"), ("内容库排序", "标题升序"), ("主题模式", "跟随系统")):
            settings.locator(".el-form-item").filter(has_text=label).locator(".el-select").first.click()
            page.locator(".el-select-dropdown__item:visible").filter(has_text=choice).first.click()
        page.get_by_text("列表", exact=True).last.click()
        page.get_by_role("button", name="保存设置").click()
        expect(page.locator("html")).to_have_attribute("data-density", "compact", timeout=10000)
        page.emulate_media(color_scheme="dark")
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.emulate_media(color_scheme="light")
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        page.goto(origin + "/content-library")
        expect(page.locator("html")).to_have_attribute("data-density", "compact", timeout=10000)
        expect(page.locator(".content-library .el-table").first).to_be_visible(timeout=10000)
        page.goto(f"{origin}/geo/promotion?tab=generation&campaign={campaign}")
        expect(page.locator(".batch")).to_contain_text("成功 1 / 1", timeout=10000)
        expect(page.get_by_text("首次生成：", exact=False)).to_have_count(0)
        expect(page.get_by_text("评价草稿", exact=True)).to_have_count(0)
        from backend.core.database import SessionLocal
        from backend.models.delivery_models import ProductFeedback
        with SessionLocal() as db:
            row = db.query(ProductFeedback).one()
            assert row.rating == 4 and row.source == "generation"
        # Fresh context: login destination and preferences must come from the API, not local storage.
        fresh = browser.new_page()
        fresh.route("**/*", serve)
        fresh.on("response", lambda r: errors.append(r.status) if r.status >= 500 else None)
        fresh.on("pageerror", lambda error: errors.append(str(error)))
        fresh.goto(origin + "/login")
        fresh.locator('input[autocomplete="username"]').first.fill(username)
        fresh.locator('input[autocomplete="current-password"]').first.fill(password)
        fresh.locator(".btn-cta").first.click()
        expect(fresh).to_have_url(origin + "/content-library", timeout=12000)
        expect(fresh.locator("html")).to_have_attribute("data-density", "compact")
        expect(fresh.locator(".content-library .el-table").first).to_be_visible(timeout=10000)
        titles = fresh.locator(".content-library .el-table .title-text")
        expect(titles).to_have_text(["A 临时资料", "B 临时资料"])
        expect(fresh.locator(".content-library .error-alert")).to_have_count(0)
        fresh.locator(".el-table__body .el-checkbox").first.click()
        fresh.locator(".batch-actions").get_by_text("删除", exact=True).click()
        fresh.locator(".el-message-box__btns .el-button--primary").click()
        expect(titles).to_have_text(["B 临时资料"])
        fresh.reload()
        expect(titles).to_have_text(["B 临时资料"], timeout=10000)
        fresh.goto(origin + "/phase-e-missing")
        expect(fresh.get_by_text("报告问题", exact=True)).to_be_visible()
        assert not errors, errors
        browser.close()
        print("PASS: guide, glossary, changelog, feedback receipt, system theme, clean login, library sort and discard")
        print("PASS: Chromium / production bundle, persisted white label, API batch preview, UI submission and refresh")


def recovery_drill(work, env):
    """Only on a freshly created rehearsal cluster. Compare actual restored business rows."""
    import hashlib

    from backend.scripts.geo_backup import (
        backup,
        check_restored,
        restore_new,
        verify_archive,
    )
    source = urlsplit(env["DATABASE_URL"])
    if source.hostname != HOST or source.username != "rehearse" or not (work / "pg/PG_VERSION").is_file():
        raise RuntimeError("仅限隔离演练库")
    pg = dict(env, PGHOST=HOST, PGPORT=str(source.port), PGUSER="rehearse", PGDATABASE="postgres")
    archive = work / "rehearsal.dump"
    target = "geo_restore_rehearsal"
    digest = backup(archive, pg)
    verify_archive(archive,digest,pg)
    restore_new(archive, target, digest, pg)
    assert check_restored(target,pg)==0
    print("PASS: archive verification, restored references, no in-flight jobs")

    def sql(name, statement):
        return subprocess.check_output(["psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-d", name,
                                        "-c", statement], env=pg)

    tables = ("alembic_version", "geo_client_annotations", "geo_shared_items", "geo_editor_buffers", "geo_generation_jobs", "geo_asset_versions", "geo_monthly_issues",
              "geo_report_jobs", "geo_draft_batches", "product_feedback", "operations_events",
                  "geo_production_plans", "geo_improvements", "geo_client_seats", "geo_studio_profiles",
                  "geo_handoffs", "geo_client_releases", "geo_review_comments", "geo_review_tasks")
    for table in tables:
        query = f"SELECT row_to_json(t) FROM {table} t ORDER BY " + (
            "version_num" if table == "alembic_version" else "id")
        original = sql("postgres", query)
        assert hashlib.sha256(original).digest() == hashlib.sha256(sql(target, query)).digest(), table
    print("PASS: pg_dump, pg_restore to fresh database and exact comparison of", len(tables), "tables")
    restored = dict(pg, PGDATABASE=target, DATABASE_URL=env["DATABASE_URL"].rsplit("/", 1)[0] + "/" + target)
    cmd = [sys.executable, "-m", "backend.workers.delivery_health", "--read-only"]
    doctor = [sys.executable, "-m", "backend.scripts.geo_doctor"]
    if env.get("GEO_WEB_DIST"):
        subprocess.run(doctor, env=restored, check=True)
    subprocess.run(cmd, env=restored, check=True)
    sql(target, "UPDATE geo_generation_jobs SET status='failed',updated_at=now() "
                "WHERE id=(SELECT min(id) FROM geo_generation_jobs)")
    if env.get("GEO_WEB_DIST"):
        diagnostic = subprocess.run(doctor, env=restored, stdout=subprocess.PIPE, text=True, check=False)
        assert diagnostic.returncode == 1 and '"generation_failed": 1' in diagnostic.stdout
        print("PASS: private deployment diagnostics on healthy and failed restored queues")
    alert = subprocess.run(cmd, env=restored, stdout=subprocess.PIPE, text=True, check=False)
    assert alert.returncode == 1 and any('"generation_failed": 1' in line for line in alert.stdout.splitlines())
    subprocess.run(cmd, env=env, check=True)
    print("PASS: read-only health, injected restored-DB failure signals exit 1; source remains healthy")
    if env.get("GEO_WEB_DIST"):
        # Only manipulate the second, restored temp DB. No worker consumes its queue.
        sql(target, "UPDATE geo_production_plans SET state='active', due=1 WHERE state='paused'")
        monitor = [sys.executable, "-m", "backend.workers.geo_studio_health"]
        check = subprocess.run(monitor, env=restored, stdout=subprocess.PIPE, text=True, check=False)
        assert check.returncode == 1 and '"late": 1' in check.stdout
        tick = [sys.executable, "-m", "backend.workers.geo_plans"]
        with subprocess.Popen(tick, env=restored) as first, subprocess.Popen(tick, env=restored) as second:
            assert first.wait(timeout=60) == second.wait(timeout=60) == 0
        assert sql(target, "SELECT count(*) FROM geo_draft_batches WHERE request_id LIKE 'schedule-%'").strip() == b"1"
        assert sql(target, "SELECT count(*) FROM geo_production_plans WHERE state='finished' AND attempts=1").strip() == b"1"
        assert sql("postgres", "SELECT count(*) FROM geo_draft_batches WHERE request_id LIKE 'schedule-%'").strip() == b"0"
        subprocess.run(monitor, env=restored, check=True)
        print("PASS: late plan alert, concurrent schedulers, one batch, zero replays, restored DB only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team-users",type=int,choices=(5,10),default=5,help="团队回归人数，与 --team-load 合用")
    parser.add_argument("--team-load",action="store_true",help="临时 PostgreSQL，五个独立用户并发四小时")
    parser.add_argument("--mixed-load", action="store_true", help="临时库双用户两小时九读两写")
    parser.add_argument("--extended-load", action="store_true", help="临时库八路只读，持续十分钟")
    parser.add_argument("--hub-load",action="store_true",help="临时 PostgreSQL，四路工作空间读取，持续至少三分钟")
    parser.add_argument("--verify-recovery", action="store_true", help="仅在临时集群演练备份、恢复和告警")
    parser.add_argument("--offline-qwen", action="store_true", help="使用回环地址的本机 Qwen，禁止供应商回退")
    parser.add_argument("--local-model", choices=("geo-qwen:0.5b", "geo-qwen:7b", "geo-qwen:14b"), default="geo-qwen:0.5b")
    parser.add_argument("--local-style", choices=("extract", "briefing", "auto"), default="extract")
    parser.add_argument("--ollama-port", type=int, default=11434)
    parser.add_argument("--web-dist", type=Path, help="可选：使用同源 API 的前端构建目录")
    parser.add_argument("--chromium", type=Path, help="可选：本机 Chromium 可执行文件")
    args = parser.parse_args()
    if not args.team_load and args.team_users!=5:
        parser.error("请同时设置 --team-load")
    team_size=args.team_users if args.team_load else 0
    dist = args.web_dist.resolve() if args.web_dist else None
    if dist and not (dist / "index.html").is_file():
        parser.error("前端目录缺少 index.html")
    chromium = args.chromium.resolve() if args.chromium else None
    browser_cache = os.getenv("PLAYWRIGHT_BROWSERS_PATH")
    cwd = Path.cwd()
    if not __debug__:
        raise RuntimeError("演练不能使用优化模式")
    with ExitStack() as stack:
        work = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="geo-stage-", dir="/tmp")))
        env = {name: os.environ[name] for name in ("PATH", "LANG", "TMPDIR") if name in os.environ}
        env.update(HOME=str(work), PYTHONPATH=os.pathsep.join(map(str, (ROOT, ROOT / "backend", ROOT / "autograph-content-sdk"))),
                   PYTHON_DOTENV_DISABLED="1", ENVIRONMENT="production", JWT_SECRET_KEY=secrets.token_hex(32),
                   ENCRYPTION_MASTER_KEY=secrets.token_hex(32), CORS_ORIGINS="http://127.0.0.1",
                   SKIP_SCHEDULER="1", SAMPLING_WORKER_ENABLED="0", BILLING_PILOT_MODE="off")
        if dist:
            env["GEO_WEB_DIST"] = str(dist)
        if args.offline_qwen:
            env.update(GEO_GENERATION_MODE="ollama", GEO_OLLAMA_PORT=str(args.ollama_port),
                       GEO_OLLAMA_MODEL=args.local_model, GEO_LOCAL_STYLE=args.local_style)
        stack.enter_context(postgres(work, env))
        os.chdir(work)
        stack.callback(os.chdir, cwd)
        if browser_cache:
            env["PLAYWRIGHT_BROWSERS_PATH"] = browser_cache
        stack.enter_context(patch.dict(os.environ, env, clear=True))
        python = [sys.executable, "-m"]
        subprocess.run([*python, "alembic", "-c", ROOT / "backend/alembic.ini", "upgrade", "head"], check=True)
        if args.verify_recovery:
            subprocess.run([*python, "backend.scripts.geo_preflight"], check=True, env=env)
            print("PASS: deployment preflight")
        server = stack.enter_context(ThreadingHTTPServer((HOST, 0), Provider))
        server.calls = 0
        threading.Thread(target=server.serve_forever, daemon=True).start()
        stack.callback(server.shutdown)
        password = secrets.token_hex(24)
        username, campaign, run = seed(server.server_port, password, team_size)
        web_port = port()
        processes = []
        for command in (["uvicorn", "backend.main:app", "--host", HOST, "--port", str(web_port)],
                        ["backend.workers.geo_report_worker"], ["backend.workers.geo_generation_worker"]):
            process = stack.enter_context(subprocess.Popen([*python, *command], env=env))
            stack.callback(process.terminate)
            processes.append(process)
        with httpx.Client(base_url=f"http://{HOST}:{web_port}", timeout=15, trust_env=False) as client:
            token, editor = verify(client, username, password, campaign, run, processes, args.offline_qwen,team_size)
            if args.team_load:
                editors=[editor]
                for i in range(team_size-2):
                    response=client.post("/api/v1/auth/login",json={"username":f"stage-reader-{i}","password":password})
                    response.raise_for_status()
                    editors.append(response.json()["access_token"])
                assert len({token,*editors})==team_size
                check_hub_load(client,token,campaign,mixed=True,editor=editors)
            elif args.hub_load or args.extended_load or args.mixed_load:
                check_hub_load(client,token,campaign,args.extended_load,args.mixed_load,editor)
        assert server.calls == (0 if args.offline_qwen else 4), server.calls
        if dist:
            browser_check(f"http://{HOST}:{web_port}", token, campaign, dist, chromium, username, password)
            assert server.calls == (0 if args.offline_qwen else 5), server.calls
        if args.offline_qwen:
            from backend.core.database import SessionLocal
            from backend.models.geo_trusted_models import GEOGenerationJob
            with SessionLocal() as db:
                jobs = db.query(GEOGenerationJob).order_by(GEOGenerationJob.id).all()
                assert len(jobs) == (5 if dist else 4)
                for job in jobs:
                    info = job.quality_report["generation_metadata"]
                    if args.local_style == "auto":
                        assert info["route"]["selected"] == info["model_version"]
                    else:
                        assert info["model_version"] == args.local_model
                    assert info["cost_summary"]["tokens"] > 0
                    print("LOCAL", info["model_version"], job.generation_type, info["cost_summary"]["tokens"], "tokens")
        subprocess.run([*python, "backend.workers.delivery_health", "--read-only"], check=True, env=env)
        subprocess.run([*python, "backend.workers.geo_plans"], check=True, env=env)
        subprocess.run([*python, "backend.workers.geo_studio_health"], check=True, env=env)
        if args.verify_recovery:
            subprocess.run([*python, "backend.workers.geo_handoff"], check=True, env=env)
            recovery_drill(work, env)
        print("PASS: isolated PostgreSQL, production startup, login, branded HTML, 4 drafts, dedup, revocation, health")


if __name__ == "__main__":
    main()
