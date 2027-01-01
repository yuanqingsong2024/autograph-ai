import json
import time
from types import SimpleNamespace

import pytest

from backend.models.db_models import User
from backend.models.geo_trusted_models import (
    GEOBrandProfile,
    GEOCampaign,
    GEOProductionPlan,
)
from backend.routers.geo_portfolio import next_step
from backend.scripts.geo_benchmark import SAMPLES, capacity
from backend.scripts.geo_release import database_env, publish, revision
from backend.services.geo_features import DESKS, diagnostics, feature, focus
from backend.services.geo_production import Voice, adaptive
from backend.services.geo_summary import report
from backend.services.geo_writing import TEMPLATES
from backend.tests.services import test_phase6_delivery as fixture
from backend.tests.services.test_geo_retention import (
    client_for,
    reconcile_monthly,
    render,
    sample,
)
from backend.tests.services.test_phase6_delivery import FACT, batch
from backend.tests.services.test_phase8_handoff import approve, send
from backend.tests.services.test_phase9_studio import SPACE

db, monthly, site, manuscript = (
    fixture.db,
    fixture.monthly,
    fixture.site,
    fixture.manuscript,
)
BASE = "/api/v1/geo-promotion/portfolio"


@pytest.mark.parametrize("industry", list(DESKS))
def test_original_evidence_and_similar_advice(industry):
    assert industry in TEMPLATES
    assert Voice(industry=industry).industry == industry
    a, b = "先河的条款已更新。", "先河服务按合同交接。"
    advice = "把签收手续和资料交接时间写进同一份记录。"
    body = "\n\n".join(
        [
            "以下原文来自审核资料。",
            "应从哪里开始？",
            "已核实原文：" + a,
            "准备工作：" + advice,
            "核实方法：" + advice,
            "谁来交接？",
            "已核实原文：" + b,
            "准备工作：写下交接双方的意见。",
        ]
    )
    title, text, cuts = feature(industry, "合成文章", [a, b], body)
    assert (
        title
        and cuts == 1
        and text.count(advice) == text.count(a) == text.count(b) == 1
    )
    assert "准备工作：" not in text and "资料原文｜" in text
    assert feature(industry, title, [a, b], body, ["如何核对？"])[1] != text
    assert feature(industry, title, [a, b], body.replace(a, b)) is None
    assert diagnostics(text, [a, b])["quoted"] == 2


def test_narrowing_and_comparison_boundaries():
    assert len(SAMPLES) == 12 and len({s[0] for s in SAMPLES}) == 6
    facts = [
        {"content": value}
        for value in (
            "测试产品支持导出",
            "其他产品提供退款",
            "测试产品包含指南",
            "丙",
            "丁",
        )
    ]
    assert focus(facts, ["《测试产品》的功能？"]) == [facts[0], facts[2]]
    for q in (
        ["比较《测试产品》价格"],
        ["《测试产品》《其他产品》"],
        ["测试产品有哪些用途？"],
        ["《测试产品》", "另一问题"],
        ["《其他产品》服务"],
    ):
        assert focus(facts, q) == facts
    assert (
        capacity([{"passed": True, "ms": 10}, {"passed": False, "ms": 50}], 60)[
            "suggested_per_hour"
        ]
        == 36
    )
    with pytest.raises(ValueError):
        capacity([], 30)


@pytest.mark.asyncio
async def test_complex_route_with_local_fallback():
    models = []

    async def generate(*args, model, style):
        models.append(model)
        if len(models) == 1:
            raise TimeoutError
        data = {
            "title": "比较",
            "content": FACT,
            "entities": ["品牌"],
            "comparison_dimensions": ["交付"],
        }
        return {"text": json.dumps(data), "tokens_used": 7}

    facts = [{"content": v} for v in (FACT, "甲", "乙", "丙", "丁")]
    result = await adaptive(generate, "product_comparison", "prompt", facts, None)
    assert models == ["geo-qwen:14b", "geo-qwen:7b"]
    assert result["route"]["reason"] == "多来源复杂结构"
    assert result["route"]["evidence_count"] == 5
    assert result["tokens_used"] is None


def test_portfolio_group_is_atomic_and_private(site, monthly, db):
    owner, _, _ = site
    client = client_for(db, monthly.user_id + 999)
    project = db.get(GEOCampaign, monthly.campaign_id)
    project.settings = {"client_name": "合成客户", "persist": True}
    brand = GEOBrandProfile(
        user_id=monthly.user_id, canonical_name="第二品牌", locale="zh-CN"
    )
    db.add(brand)
    db.flush()
    second = GEOCampaign(
        user_id=monthly.user_id,
        brand_profile_id=brand.id,
        name="第二项目",
        locale="zh-CN",
    )
    db.add(second)
    db.commit()
    assert client.get(BASE).json()["data"]["items"] == []
    body = {"projects": [project.id, second.id], "label": "交付一组"}
    assert client.put(BASE + "/group", json=body).status_code == 409
    assert (
        owner.put(
            BASE + "/group", json=dict(body, projects=[project.id, 999999])
        ).status_code
        == 409
    )
    assert "portfolio_group" not in project.settings
    assert owner.put(BASE + "/group", json=body).json()["data"] == 2
    assert project.settings["persist"]
    result = owner.get(BASE)
    assert result.headers["cache-control"] == "no-store"
    rows = result.json()["data"]["items"]
    assert len(rows) == 2 and all(r["group"] == body["label"] for r in rows)
    assert rows[0]["tab"] == "knowledge" and rows[1]["client"] == "合成客户"
    assert rows[1]["snapshots"] and rows[1]["frozen"]
    assert owner.put(BASE + "/group", json=dict(body, label="")).status_code == 200


def test_pause_exact_set_revalidates_rights(site, monthly, db):
    owner, root, org = site
    due = int(time.time()) + 600
    ids = []
    for i in range(2):
        payload = {"recipe": batch(db), "days": 1, "runs": 3, "due": due + i}
        ids.append(
            owner.post(root + "/studio/plans", json=payload).json()["data"]["id"]
        )
    assert owner.get(BASE).json()["data"]["items"][0]["active"] == ids
    pause = BASE + "/pause"
    assert owner.post(pause, json={"plans": ids + [999]}).status_code == 409
    assert db.query(GEOProductionPlan).filter_by(state="active").count() == 2
    org.plan = "free"
    db.commit()
    assert not owner.get(BASE).json()["data"]["items"][0]["active"]
    assert owner.post(pause, json={"plans": ids}).status_code == 403
    org.plan = "agency"
    db.commit()
    assert owner.post(pause, json={"plans": ids}).json()["data"] == 2
    assert owner.post(pause, json={"plans": ids}).status_code == 409
    assert db.query(GEOProductionPlan).filter_by(state="paused").count() == 2


def test_onboarding_respects_progress():
    row = {
        "snapshots": 0,
        "frozen": 0,
        "changes": 0,
        "blocked": 0,
        "pending": 0,
        "assets": 0,
        "approved": 0,
        "tasks": 0,
    }
    for field, tab in (
        ("snapshots", "knowledge"),
        ("frozen", "diagnosis"),
        ("assets", "generation"),
        ("approved", "assets"),
    ):
        assert next_step(row)[0] == tab
        row[field] = 1
    assert next_step(row)[0] == "monitoring"
    assert next_step(dict(row, changes=1))[1] == "处理客户修改"


def test_receipt_projection_inert_and_minimal():
    ticket = SimpleNamespace(state="pending", label="<b>项目</b>", created=12)
    doc = {
        "publisher": "合成",
        "label": ticket.label,
        "items": [{"title": "<em>标题</em>", "content": "不应输出正文"}],
    }
    brief = report(
        doc,
        ticket,
        [{"name": "提及", "period": "2026-10", "count": 3, "value": 25, "change": -10}],
    )
    html = brief.body.decode()
    assert "&lt;em&gt;" in html and "<b>项目" not in html and "不应输出正文" not in html
    assert "≈ 35%" in html and "-10 个百分点" in html and "有效样本 3" in html
    assert brief.headers["cache-control"] == "no-store"


def test_brief_follows_current_seat(manuscript, monthly, db, monkeypatch):
    owner, root, url, vid = manuscript
    sample(db, monthly, monkeypatch)
    render(db, monthly)
    reconcile_monthly(db)
    approve(owner, url, vid)
    send(owner, root, vid)
    ticket = owner.get(root + "/workspace").json()["data"]["receipts"][0]
    customer = User(username="brief-reader", password_hash="hash", is_active="true")
    db.add(customer)
    db.commit()
    client = client_for(db, customer.id)
    grant = {"username": customer.username, "role": "reader", "ticket_id": ticket["id"]}
    sid = owner.post(root + "/seats", json=grant).json()["data"]
    path = SPACE + "/" + str(sid) + "/brief"
    assert owner.get(path).status_code == 404
    assert "不包含月报指标" in client.get(path).text
    assert (
        owner.post(root + "/seats", json=dict(grant, include_metrics=True)).status_code
        == 200
    )
    res = client.get(path)
    assert "品牌提及" in res.text and "内部核准" not in res.text
    assert res.headers["content-disposition"].startswith("attachment")
    assert owner.delete(root + "/seats/" + str(sid)).status_code == 200
    assert client.get(path).status_code == 404


def test_release_refuses_ambiguous_binding(tmp_path, monkeypatch):
    env = {
        "DATABASE_TYPE": "postgresql",
        "DATABASE_URL": "postgresql://deploy@localhost:5432/staging",
    }
    assert database_env(env)["PGDATABASE"] == "staging"
    for patch in (
        {"DATABASE_TYPE": "sqlite"},
        {"PGHOST": "other"},
        {"PGDATABASE": "different"},
        {"PGOPTIONS": "custom"},
        {"DATABASE_URL": env["DATABASE_URL"] + "?other=db"},
    ):
        with pytest.raises(ValueError):
            database_env(dict(env, **patch))
    target = tmp_path / "stamp.json"
    publish(target, {"n": 1})
    with pytest.raises(FileExistsError):
        publish(target, {"n": 2})
    assert json.loads(target.read_bytes()) == {"n": 1}
    monkeypatch.setattr("backend.scripts.geo_release.sql", lambda *args: "unknown")
    with pytest.raises(ValueError):
        revision(env)


@pytest.mark.parametrize(
    "plan,expected",
    [
        ("free", (False, False, False)),
        ("pro", (False, False, False)),
        ("agency", (True, True, True)),
        ("enterprise", (True, True, False)),
    ],
)
def test_edition_dashboard_visibility(site, db, plan, expected):
    client, _, org = site
    org.plan = plan
    db.commit()
    cards = client.get(BASE).json()["data"]
    assert (
        tuple(cards[k] for k in ("batch_generation", "white_label", "api_access"))
        == expected
    )


def test_similarity_does_not_count_quotes_as_original_prose():
    from backend.services.geo_insights import prose_grams

    quote = "这是审核过的品牌正式介绍，每次引用必须完整保留。" * 4
    analysis = "接收人不妨独立试用文件，核对历史信息有无遗漏。" * 5
    report = {"structured_fields": {"facts": [{"text": quote}]}}
    assert not prose_grams("资料原文｜" + quote, report)
    assert prose_grams(quote + analysis, report) == prose_grams(analysis, {})


def test_revised_copy_refreshes_prose_stats(manuscript, db):
    from backend.models.geo_trusted_models import GEOAssetVersion

    owner, _, url, vid = manuscript
    original = db.get(GEOAssetVersion, vid)
    original.quality_report = {
        **original.quality_report,
        "generation_metadata": {
            "writing": {"sections": 1, "steps": ["选材"], "diagnostics": {"quoted": 99}}
        },
    }
    db.commit()
    result = owner.post(
        url,
        json={
            "action": "save",
            "version_id": vid,
            "title": "更新稿",
            "content": FACT + "请保留核实记录。",
        },
    )
    assert result.status_code == 200, result.text
    updated = result.json()["data"]["items"][0]["writing"]["diagnostics"]
    assert updated["quoted"] == 1 and updated["prose_chars"] > 0
    assert (
        db.get(GEOAssetVersion, vid).quality_report["generation_metadata"]["writing"][
            "diagnostics"
        ]["quoted"]
        == 99
    )
