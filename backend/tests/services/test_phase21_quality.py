from backend.models.geo_trusted_models import GEOAssetVersion, GEOEditorBuffer
from backend.services import geo_ballot, geo_depth, geo_inspection
from backend.tests.services import test_phase19_enterprise as f

db, site, monthly, manuscript, deep_case = (
    f.db,
    f.site,
    f.monthly,
    f.manuscript,
    f.deep_case,
)
ok = f.ok


def test_compose_metrics_and_conflicts(db, deep_case):
    c, base, _ = deep_case
    hub = base + "/studio/hub/"
    job, path = f.deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    assert ok(c.get(hub + "performance"))["summary"]["checked"] == 0
    f.deep.process(db, job)
    pin = {
        "batch": ok(c.get(path))["id"],
        "job": job.id,
        "version": job.asset_version_id,
    }
    pair = ok(c.post(hub + "candidates", json=pin))
    assert pair["editable"] and len(pair["outline"]) == 5
    stats = ok(c.get(hub + "performance"))
    assert stats["summary"]["paired"] == stats["summary"]["passed"] == 1
    assert stats["summary"]["requests"] > 1 and stats["summary"]["available"] >= 2
    assert stats["summary"]["usd"] is None and stats["summary"]["unknown_cost"] == 1
    assert "content" not in str(stats) and "_ballot" not in str(stats)

    def post(**kwargs):
        return c.post(hub + "compose", json={**pin, "base": 2, **kwargs})

    assert post(batch=99999).status_code == 404
    assert post(chapters=[1, 2]).status_code == 422
    assert post(base=3).status_code == 422
    n = db.query(GEOAssetVersion).count()
    assert ok(post())["content"] == pair["candidates"][1]["content"]
    choices = [1, 2, 1, 2, 1]
    preview = ok(post(chapters=choices))
    assert preview["changed"] and preview["passed"]
    assert db.query(GEOAssetVersion).count() == n
    buffer = GEOEditorBuffer(version_id=pin["version"], serial=1, payload={})
    db.add(buffer)
    db.commit()
    assert post(chapters=choices, apply=True).status_code == 409
    db.delete(buffer)
    db.commit()
    saved = ok(post(chapters=choices, apply=True))
    v = db.get(GEOAssetVersion, saved["version"])
    assert v.content == preview["content"] and v.approval_status == "draft"
    assert (
        v.quality_report["generation_metadata"]["writing"]["coverage"]["available"] >= 2
    )
    assert post(chapters=choices, apply=True).status_code == 409
    assert post(version=v.id, apply=True).status_code == 409
    assert db.query(GEOAssetVersion).count() == n + 1


def test_bias_excludes_skips_and_ties():
    grade = {"fidelity": 4, "clarity": 4, "substance": 4}
    votes = {"a": {"choice": "skip"}, "b": {"choice": 1, "grades": [grade, grade]}}
    assert geo_ballot.bias([90, 70], votes) == {
        "count": 1,
        "comparable": 1,
        "agree": 1,
        "delta": 0,
        "mae": 10,
    }
    assert geo_ballot.bias([80, 80], votes)["comparable"] == 0
    assert geo_ballot.bias([80, 80], {})["delta"] is None


def test_usage_and_capacity(monkeypatch):
    quote = "允许导出文档。"
    data = geo_inspection.coverage(
        "第一章：准备\n\n" + quote + "\n\n第二章：交付\n\n检查导出格式是否一致。",
        [quote, "按时预约。"],
    )
    assert data["chapters"] == [[], [1]] and data["linked"] == 1
    monkeypatch.setenv("GEO_LOCAL_ADAPTIVE", "1")
    params = {"depth": 2000, "_rules": {"auto_route": True}, "_evidence_count": 5}
    assert geo_depth.slot_weight(params, 3) == 2
    assert (
        geo_depth.slot_weight(dict(params, _resume_model=geo_depth.local.MODELS[1]), 3)
        == 1
    )


def test_failed_quality_is_never_shown_as_passing_or_saved(db, deep_case, monkeypatch):
    from backend.services.geo_editorial import GEOQualityGateService

    c, base, _ = deep_case
    job, path = f.deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    f.deep.process(db, job)
    url = base + "/studio/hub/compose"
    body = {
        "batch": ok(c.get(path))["id"],
        "job": job.id,
        "version": job.asset_version_id,
        "base": 1,
        "chapters": [1, 2, 1, 2, 1],
    }
    evaluate = GEOQualityGateService.evaluate

    def conflict(*args, **kw):
        result = evaluate(*args, **kw)
        result.update(overall_passed=False, semantic_review={"conflicts": ["篇幅不足"]})
        return result

    monkeypatch.setattr(GEOQualityGateService, "evaluate", conflict)
    result = ok(c.post(url, json=body))
    assert not result["passed"] and "篇幅不足" in result["issues"]
    n = db.query(GEOAssetVersion).count()
    assert c.post(url, json=dict(body, apply=True)).status_code == 422
    assert db.query(GEOAssetVersion).count() == n


def test_mixed_amounts_are_not_assumed_free():
    from types import SimpleNamespace

    from backend.services.geo_performance import summarize

    def row(currency, amount):
        return SimpleNamespace(
            status="succeeded",
            model="test",
            batch=1,
            passed=True,
            score=85,
            cost={"currency": currency, "amount": amount, "tokens": 0},
            requested=False,
            density=None,
            linked=None,
            available=None,
        )

    result = summarize(
        [row("USD", "0.10"), row("USD", "0.20"), row("USD", None), row("CNY", "2")]
    )["summary"]
    assert (
        result["usd"] == "0.300000000"
        and result["unknown_cost"] == 2
        and result["tokens"] == 0
    )


def test_supervisor_stops_after_three_restarts(monkeypatch):
    import threading
    from unittest.mock import MagicMock

    import pytest

    from backend.scripts import geo_local_supervisor as supervisor

    spawn = MagicMock()
    spawn.return_value.poll.return_value = 1
    monkeypatch.setattr(supervisor.subprocess, "Popen", spawn)
    monkeypatch.setattr(supervisor.socket, "socket", MagicMock())
    with pytest.raises(RuntimeError, match="停止自动重启"):
        supervisor.supervise(18517, threading.Event(), cooldown=0)
    assert spawn.call_count == 4
    assert spawn.call_args.kwargs["env"]["OLLAMA_HOST"] == "127.0.0.1:18517"


def test_switch_waits_for_active_small_jobs_and_cancels_cleanly(tmp_path, monkeypatch):
    import asyncio

    import pytest

    monkeypatch.setenv("GEO_LOCAL_SLOTS", "3")
    monkeypatch.delenv("GEO_LOCAL_MULTI_MODEL", raising=False)
    monkeypatch.setattr(geo_depth, "gettempdir", lambda: str(tmp_path))
    small, large = geo_depth.local.MODELS[1:]

    async def enter(model):
        async with geo_depth.model_lane(model):
            return model

    async def exercise():
        async with geo_depth.model_lane(small):
            assert await asyncio.wait_for(enter(small), 1) == small
            waiter = asyncio.create_task(enter(large))
            await asyncio.sleep(0.15)
            assert not waiter.done()
            waiter.cancel()
            with pytest.raises(asyncio.CancelledError):
                await waiter
            assert await asyncio.wait_for(enter(small), 1) == small
            next_job = asyncio.create_task(enter(large))
            await asyncio.sleep(0.15)
            assert not next_job.done()
        assert await asyncio.wait_for(next_job, 1) == large

    asyncio.run(exercise())
