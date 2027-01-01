import json
import time
from io import BytesIO
from zipfile import ZipFile

import pytest

from backend.models.geo_trusted_models import (
    GEODraftBatch,
    GEOKnowledgeBase,
    GEOKnowledgeRevision,
    GEOProductionPlan,
)
from backend.services import geo_argument, geo_depth, geo_dispatch, geo_edition
from backend.tests.services import test_phase17_hub as fixture
from backend.tests.services.test_phase12_publication import word

db, site, monthly, manuscript, deep_case = (
    fixture.db,
    fixture.site,
    fixture.monthly,
    fixture.manuscript,
    fixture.deep_case,
)
ok, deep, f = fixture.ok, fixture.deep, fixture.f


def test_concepts_and_reference_boundaries():
    a = "请核实场馆的预约时间。"
    b = "预订日期应向场地方确认。"
    assert geo_argument.related(geo_argument.signature(a), geo_argument.signature(b))
    assert not geo_argument.related(
        geo_argument.signature(a), geo_argument.signature("无需" + b)
    )
    assert not geo_argument.related(
        geo_argument.signature(a + "2"), geo_argument.signature(b + "3")
    )
    assert geo_argument.outline_review([a, b])[0]["earlier"] == 1
    rows = geo_edition.paragraphs(
        a + "\n" + b,
        [{"entry_type": "fact", "content": a, "revision_id": 2, "source_ids": [4]}],
    )
    assert (
        rows[0]["refs"]
        and not rows[1]["refs"]
        and rows[1]["related"][0]["sources"] == [4]
    )


def test_competition_keeps_evidence_and_costs(db, deep_case):
    c, root, body = deep_case
    assert c.post(root + "/batches", json=dict(body, compare=True)).status_code == 422
    j, path = deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    deep.process(db, j)
    row = ok(c.get(path))["items"][0]
    detail = row["writing"]["comparison"]
    assert len(detail["scores"]) == 2
    assert detail["scores"][detail["selected"] - 1] == max(detail["scores"])
    assert len(row["writing"]["roadmap"]) == 5
    assert detail["shared_plan"]
    assert j.quality_report["generation_metadata"]["cost_summary"]["requests"] >= 11


@pytest.mark.asyncio
async def test_candidate_failure_keeps_first(monkeypatch):
    async def compose(*args, **kw):
        if args[8]:
            raise TimeoutError
        return {"writing": {"rank_score": 89}}

    monkeypatch.setattr(geo_depth, "compose", compose)
    result = await geo_depth.choose(
        ([], [], 2000, {}, {"compare": True}, [], "", None, None, None),
        "geo-qwen:7b",
        {},
        lambda _: "valid",
        float("inf"),
    )
    assert result["final_draft"] == "valid"
    assert result["writing"]["comparison"]["scores"] == [89]


def test_weighted_slots_release_partial_reservations(tmp_path, monkeypatch):
    monkeypatch.setenv("GEO_LOCAL_ADAPTIVE", "1")
    monkeypatch.setenv("GEO_LOCAL_SLOTS", "3")
    monkeypatch.setattr(geo_depth, "gettempdir", lambda: str(tmp_path))
    with (
        geo_depth.capacity({"depth": 5000}) as a,
        geo_depth.capacity({"depth": 3500}) as b,
    ):
        assert a and not b
        with geo_depth.capacity() as last:
            assert last
    with (
        geo_depth.capacity({"depth": 5000, "_rules": {"compare": True}}) as all_slots,
        geo_depth.capacity() as extra,
    ):
        assert all_slots and not extra


def test_clean_preview(db, site):
    c, root, _ = site
    url = (
        root
        + "/studio/knowledge/"
        + str(db.query(GEOKnowledgeBase).one().id)
        + "/documents"
    )
    files = [
        ("files", ("a.docx", word("项目\u200b成员  样表"))),
        ("files", ("b.docx", word("项目成员 样表"))),
    ]
    before = db.query(GEOKnowledgeRevision).count()
    out = ok(c.post(url + "?preview=true", files=files))
    assert out["new"] == 1 and out["duplicates"] == 1 and out["cleaned"] == 1
    assert db.query(GEOKnowledgeRevision).count() == before
    assert len(ok(c.post(url, files=files))["drafts"]) == 1
    assert ok(c.post(url + "?preview=true", files=files))["existing"] == 1


def test_rules_and_platform_review(site):
    c, root, _ = site
    addr = root + "/studio/publication"
    assert (
        c.put(
            addr, json={"rules": {"standards": {"别称": "禁用表达"}, "avoid": ["禁用"]}}
        ).status_code
        == 422
    )
    rule = {"standards": {"别称": "标准名"}, "avoid": ["独家"]}
    ok(c.put(addr, json={"rules": rule}))
    assert ok(c.get(addr))["rules"]["standards"] == rule["standards"]
    fact = "核实时间。"
    checks = geo_dispatch.check(
        "问答",
        "别称" + fact,
        {
            "facts": [{"text": fact, "source_ids": [1]}],
            "edition": {"channels": {"social": "独家" + fact}},
        },
        rule,
    )
    assert "标准名" in str(checks[0]["issues"]) and "禁用" in str(checks[1]["issues"])
    assert "问题" in str(checks[2]["issues"])


def test_assets_and_delivery(db, site, manuscript, monkeypatch):
    c, _, review, vid = manuscript
    url = site[1] + "/studio/hub"
    assert not ok(c.get(url + "/assets", params={"q": "%"}))["items"]
    row = ok(c.get(url + "/assets", params={"q": "内容创作", "kind": "article"}))[
        "items"
    ][0]
    pin = {k: row[k] for k in ("job", "version", "batch")}
    assert (
        c.put(
            url + "/category", json=dict(pin, category="展览", version=999)
        ).status_code
        == 409
    )
    ok(c.put(url + "/category", json=dict(pin, category="展览")))
    assert (
        ok(c.get(url + "/assets", params={"category": "展览"}))["items"][0]["category"]
        == "展览"
    )
    assert len(ok(c.post(url + "/precheck", json=pin))) == 3
    assert c.post(url + "/package", json={"items": [pin]}).status_code == 409
    f.f.approve(c, review, vid)
    assert c.post(url + "/package", json={"items": [pin, pin]}).status_code == 422
    res = c.post(url + "/package", json={"items": [pin]})
    assert res.status_code == 200, res.text[:120]
    with ZipFile(BytesIO(res.content)) as z:
        index = json.loads(z.read("catalog.json"))
        assert (
            len(index) == 1
            and len(z.namelist()) == 3
            and "quality_report" not in str(index)
        )
    original = geo_dispatch.geo_editorial.approved

    def versions(*args):
        job, version, fields = original(*args)
        fact = next(f["text"] for f in fields["facts"] if f.get("source_ids"))
        channels = {"wechat": "仅供平台：" + fact, "social": "待填写未核准：" + fact}
        return job, version, {**fields, "edition": {"channels": channels}}

    monkeypatch.setattr(geo_dispatch.geo_editorial, "approved", versions)
    res = c.post(url + "/package", json={"items": [pin]})
    assert res.status_code == 200
    with ZipFile(BytesIO(res.content)) as z:
        info = json.loads(z.read("catalog.json"))[0]
        assert info["included"] == ["wechat"]
        folder = info["folder"] + "/"
        assert "仅供平台" in z.read(folder + "wechat.txt").decode()
        assert folder + "social.txt" not in z.namelist()
        with ZipFile(BytesIO(z.read(folder + "manuscript.docx"))) as doc:
            for body in (
                z.read(folder + "manuscript.md"),
                doc.read("word/document.xml"),
            ):
                assert "待填写未核准" not in body.decode()
                assert "仅供平台" not in body.decode()
    assert not ok(c.get(url + "/assets?before=" + str(row["id"])))["items"]


def test_pinned_dispatch_is_atomic(db, site, monthly):
    c, root, _ = site
    url = "/api/v1/geo-promotion/portfolio/dispatch"
    when = int(time.time()) + 3600
    from backend.tests.services.test_geo_workers import (
        GEOBrandProfile,
        GEOCampaign,
        User,
        _generation_context,
    )

    recipe = f.f.batch(db)
    db.query(GEOBrandProfile).one().canonical_name = "云岭"
    db.query(GEOCampaign).one().name = "云岭活动"
    db.flush()
    second = _generation_context(db, db.get(User, monthly.user_id))
    other = root.replace(f"/{monthly.campaign_id}/", f"/{second['campaign_id']}/")
    pins = []
    for i, (path, params) in enumerate(
        [
            (root, recipe),
            (
                other,
                dict(
                    recipe,
                    knowledge_snapshot_id=second["snapshot_id"],
                    question_ids=[second["question_id"]],
                ),
            ),
        ]
    ):
        plan = ok(
            c.post(
                path + "/studio/plans",
                json={"recipe": params, "days": 1, "runs": 2, "due": when + i},
            )
        )
        pins.append({"id": plan["id"], "due": when + i})
    assert ok(c.post(url, json={"items": pins})) == {
        "jobs": 4,
        "projects": 2,
        "batches": [],
    }
    assert not db.query(GEODraftBatch).count()
    assert (
        c.post(
            url, json={"items": [pins[0], dict(pins[1], due=1)], "confirm": True}
        ).status_code
        == 409
    )
    assert not db.query(GEODraftBatch).count()
    assert len(ok(c.post(url, json={"items": pins, "confirm": True}))["batches"]) == 2
    assert c.post(url, json={"items": pins, "confirm": True}).status_code == 409
    assert db.query(GEODraftBatch).count() == 2
    assert {batch.campaign_id for batch in db.query(GEODraftBatch)} == {
        monthly.campaign_id,
        second["campaign_id"],
    }
    assert all(p.remaining == 1 for p in db.query(GEOProductionPlan))
