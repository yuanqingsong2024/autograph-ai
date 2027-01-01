import sys
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from backend.scripts import geo_backup, geo_parallel_soak
from backend.services import geo_depth, geo_performance, geo_revision_report
from backend.tests.services import test_phase8_handoff as handoff
from backend.tests.services import test_phase9_studio as studio
from backend.tests.services import test_phase19_enterprise as f

db, site, monthly, manuscript, deep_case = (
    f.db,
    f.site,
    f.monthly,
    f.manuscript,
    f.deep_case,
)
ok = f.ok


def test_telemetry_and_coverage(db, deep_case):
    c, base, _ = deep_case
    hub = base + "/studio/hub/"
    job, path = f.deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    queued = ok(c.get(hub + "performance"))["items"][0]
    assert queued["elapsed_ms"] is None and queued["tokens"] is None
    f.deep.process(db, job)
    row = ok(c.get(hub + "performance"))["items"][0]
    assert row["job"] == job.id and row["version"] == job.asset_version_id
    assert row["usd"] is None and row["tokens"] > 0 and row["requests"] >= 11
    assert row["inference_ms"] >= row["model_wait_ms"] >= 0
    assert "content" not in row and "votes" not in row and "title" not in row
    assert "chapter_stats" in ok(c.get(path))["items"][0]["writing"]
    response = c.get(hub + "coverage")
    assert response.headers["cache-control"] == "no-store"
    k = ok(response)
    assert k["totals"]["total"] == ok(c.get(hub + "knowledge"))["counts"]["all"]
    assert k["totals"]["sourced"] >= 2 and k["source_percent"] <= 100
    assert "content" not in response.text
    other = handoff.client_for(db, job.user_id + 50)
    assert other.get(hub + "coverage").status_code == 404
    assert other.get(hub + "performance").status_code == 404


@pytest.mark.parametrize("chapter", [3, 5])
def test_early_retry_no_cross_model_or_checkpoint_leak(
    monkeypatch, db, deep_case, chapter
):
    original = geo_depth.local._chat
    count = 0

    async def short_tail(port, body):
        nonlocal count
        # Interrupt the specified chapter only on the first alternate seed.
        first_seed = 10072 + (chapter - 1) * 7
        if first_seed <= body["options"]["seed"] <= first_seed + 4:
            count += 1
            if count == 1:
                return (
                    {
                        next(
                            iter(body["format"]["properties"])
                        ): "对照项目资料确认是否需要复核适用条件。"
                    },
                    "",
                    5,
                )
            return {}, "", 1
        return await original(port, body)

    monkeypatch.setattr(geo_depth.local, "_chat", short_tail)
    job, path = f.deep.create(db, deep_case, compare=True, routing="auto", strict=True)
    f.deep.process(db, job)
    writing = ok(deep_case[0].get(path))["items"][0]["writing"]
    assert count > 0 and writing["comparison"]["tail_retry"]
    assert writing["comparison"]["tail_carried"] > 0
    assert len(writing["comparison"]["scores"]) == 2
    assert "_tail" not in job.quality_report and "_resume" not in job.quality_report


def test_resource_signals():
    now = datetime.now(UTC)
    row = SimpleNamespace(
        job=4,
        batch=2,
        status="succeeded",
        kind="article",
        passed=False,
        requested=True,
        scores=[88],
        density=15,
        available=2,
        linked=1,
        model="local",
        sections=[{"chapter": 2, "fixes": ["请复核"]}],
        cost={"tokens": 30},
        version=3,
        approval="draft",
        score=50,
        created=now,
        started=now + timedelta(seconds=1),
        finished=now + timedelta(seconds=3),
        attempt=1,
        inference_ms=1300,
        model_wait_ms=100,
    )
    result = geo_performance.signals(row)
    assert result["elapsed_ms"] == 2000 and result["queue_ms"] == 1000
    assert len(result["alerts"]) == 5 and result["chapters"] == [2]
    row.attempt = 2
    assert geo_performance.signals(row)["queue_ms"] is None
    assert geo_performance.elapsed(row.started, row.created) is None


def test_revision_and_cover_for_named_seat(db, manuscript):
    c, root, url, vid = manuscript
    handoff.approve(c, url, vid)
    key = handoff.send(c, root, vid)
    payload = {
        "decision": "changes",
        "item": 0,
        "rating": 3,
        "note": "内部客户验收意见",
    }
    ok(c.post(handoff.PORTAL + "/decision", json=payload, headers=key))
    ticket = ok(c.get(root + "/workspace"))["receipts"][0]
    draft = ok(c.post(root + f"/tickets/{ticket['id']}/start"))
    current = ok(
        c.post(
            url,
            json={
                "action": "save",
                "version_id": draft,
                "content": handoff.FACT,
                "title": "改后标题",
            },
        )
    )["items"][0]["version_id"]
    handoff.approve(c, url, current)
    handoff.send(c, root, current)
    person = studio.User(username="client-22", password_hash="hash", is_active="true")
    db.add(person)
    db.commit()
    other = handoff.client_for(db, person.id)
    latest = ok(c.get(root + "/workspace"))["receipts"][0]
    sid = ok(
        c.post(
            root + "/seats",
            json={
                "username": person.username,
                "role": "reader",
                "ticket_id": latest["id"],
            },
        )
    )
    brief = studio.SPACE + f"/{sid}/brief"
    assert c.get(brief, params={"template": "revision"}).status_code == 404
    for template, heading in [
        ("revision", "与上次退回稿对照"),
        ("cover", "品牌交付封面"),
    ]:
        response = other.get(brief, params={"template": template})
        assert (
            response.status_code == 200
            and heading in response.text
            and "改后标题" in response.text
        )
        for private in ("旧稿", "内部客户验收意见", "内部核准", handoff.FACT):
            assert private not in response.text


def test_long_revision_shows_changed_span():
    prefix = "相同\n" * 700
    diff = geo_revision_report.changes(prefix + "末尾", prefix + "甲\n乙\n末尾")
    assert len(diff) == 1
    assert (
        diff[0]["target"] == 701
        and diff[0]["kind"] == "insert"
        and diff[0]["added"] == 2
    )


def test_brand_report_and_diffs():
    h = geo_revision_report.changes("甲\n原文\n乙", "甲\n修改\n乙\n补充")
    assert len(h) == 2 and h[0]["target"] == 2 and h[1]["added"] == 1
    config = {"publisher": "甲", "footer": "保留", "color": "#123456", "logo": "png"}
    rules = {"standards": {"错称": "新称"}, "avoid": ["夸张"], "preferred": ["品牌"]}
    result = geo_revision_report.brand_check(
        config, {"accent": "#123457"}, rules, "错称", "品牌夸张", {}
    )
    assert len(result["warnings"]) == 3
    assert not geo_revision_report.brand_check(config, {}, rules, "品牌", "新称", {})[
        "warnings"
    ]
    assert not geo_revision_report.changes("相同", "相同")


def test_archive_read_only_guards(monkeypatch, tmp_path):
    fake = Mock()
    monkeypatch.setattr(geo_backup.subprocess, "run", fake)
    archive = tmp_path / "copy.dump"
    archive.write_bytes(b"synthetic")
    with pytest.raises(ValueError):
        geo_backup.verify_archive(archive, "a" * 64, {})
    fake.assert_not_called()
    geo_backup.verify_archive(archive, geo_backup.checksum(archive), {})
    assert fake.call_args.args[0][1] == "--list"
    env = {
        "PGHOST": "localhost",
        "PGPORT": "12345",
        "PGUSER": "test",
        "PGDATABASE": "source",
    }
    proc = Mock(return_value="diagnosis_booking_guard_v1|0|0|3\n")
    monkeypatch.setattr(geo_backup.subprocess, "check_output", proc)
    with pytest.raises(ValueError):
        geo_backup.check_restored("source", env)
    assert geo_backup.check_restored("geo_restore_clean", env) == 3
    assert "read_only=on" in proc.call_args.kwargs["env"]["PGOPTIONS"]
    proc.return_value = "diagnosis_booking_guard_v1|1|0|0\n"
    with pytest.raises(RuntimeError):
        geo_backup.check_restored("geo_restore_bad", env)


def test_model_affinity_and_bounded_backfill(db, deep_case, monkeypatch, tmp_path):
    from backend.workers import geo_generation_worker as worker

    monkeypatch.setenv("GEO_LOCAL_ADAPTIVE", "1")
    monkeypatch.setenv("GEO_LOCAL_SLOTS", "3")
    monkeypatch.setattr(geo_depth, "gettempdir", lambda: str(tmp_path))
    heavy, _ = f.deep.create(db, deep_case, depth=3500, routing="auto", compare=True)
    light, _ = f.deep.create(db, deep_case, request_id="backfill-test", routing="auto")
    with worker._dispatch(db, "geo-qwen:7b") as available:
        assert available.id == light.id
    heavy.created_at = datetime.now(UTC) - timedelta(seconds=50)
    db.commit()
    with worker._dispatch(db, "geo-qwen:7b") as available:
        assert available.id == heavy.id
    with geo_depth.capacity() as busy:
        assert busy
        with worker._dispatch(db) as available:
            assert available.id == light.id
        light.input_params = dict(light.input_params, _priority=-1)
        db.commit()
        with worker._dispatch(db) as available:
            assert available is None
        light.input_params = dict(light.input_params, _priority=0)
        heavy.created_at = datetime.now(UTC) - timedelta(minutes=3)
        db.commit()
        with worker._dispatch(db) as available:
            assert available is None
    assert heavy.status == light.status == "queued" and heavy.attempt_count == 0


@pytest.mark.parametrize(("singles", "exit_code"), [(1, 0), (2, 1)])
def test_expanded_counts_both_rounds(monkeypatch, capsys, singles, exit_code):
    def fixture(i, target, *, strict, compare, trial):
        assert strict and compare and target == 2000
        return {
            "passed": True,
            "trial": trial,
            "case": i,
            "candidates": [] if trial == 1 and i < singles else ["A", "B"],
        }

    monkeypatch.setattr(sys, "argv", ["soak", "--expanded"])
    monkeypatch.setattr(geo_parallel_soak, "capacity", lambda: nullcontext(True))
    monkeypatch.setattr(geo_parallel_soak, "run", fixture)
    monkeypatch.setenv("GEO_GENERATION_MODE", "test")
    monkeypatch.setenv("GEO_LOCAL_STYLE", "test")
    assert geo_parallel_soak.main() == exit_code
    assert len(capsys.readouterr().out.splitlines()) == 16
