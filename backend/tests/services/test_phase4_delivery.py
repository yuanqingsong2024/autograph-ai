"""D01：走真实席位、生成 worker 和 HTML 渲染路径，无外部供应商。"""
import asyncio
import pytest

from backend.tests.services.test_geo_workers import db, _generation_context, _queued_job


@pytest.mark.parametrize("plan,limit", [("free", 0), ("pro", 0), ("agency", 10), ("enterprise", -1)])
def test_member_lifecycle(plan, limit):
    from backend.core.database import SessionLocal
    from backend.routers.organizations import (
        OrganizationMember, OrgModel, User, InviteMemberRequest, invite_member, remove_member,
    )
    from backend.services.resource_quota import PlanLimitExceededError

    with SessionLocal() as session:
        org = OrgModel(id=-41001, name="D01-" + plan, plan=plan)
        session.add(org)
        session.flush()
        users = [User(id=-41001-i, username=f"d01-{plan}-{i}", email=f"d01-{plan}-{i}@example.invalid",
                      password_hash="unused") for i in range(14)]
        session.add_all(users)
        session.flush()
        users[0].organization_id = org.id
        owner = OrganizationMember(organization_id=org.id, user_id=users[0].id, role="owner")
        session.add(owner)
        session.commit()
        org_id, ids = org.id, [u.id for u in users]

        def invite(i):
            request = InviteMemberRequest(email=users[i].email)
            asyncio.run(invite_member(request, org, owner, session))

        try:
            count = 12 if limit == -1 else limit
            for i in range(1, count + 1):
                invite(i)
            if limit != -1:
                with pytest.raises(PlanLimitExceededError):
                    invite(count + 1)
            if count:
                asyncio.run(remove_member(ids[1], org, owner, session))
                assert users[1].organization_id is None
                invite(count + 1)
                assert users[count + 1].organization_id == org_id
            assert session.query(OrganizationMember).filter_by(organization_id=org_id).count() == count + 1
        finally:
            session.rollback()
            session.query(OrganizationMember).filter_by(organization_id=org_id).delete()
            session.query(User).filter(User.id.in_(ids)).delete()
            session.query(OrgModel).filter_by(id=org_id).delete()
            session.commit()


def test_independent_drafts_retry_only_failure(db, monkeypatch):
    from backend.models.geo_trusted_models import GEOAssetVersion
    from backend.services.geo_generation_service import MockModelAdapter
    from backend.services.geo_generation_job_service import GEOGenerationJobService
    from backend.workers import geo_generation_worker as worker

    ctx = _generation_context(db)
    service = GEOGenerationJobService(db)
    jobs = [_queued_job(db, ctx, kind) for kind in ("article", "faq", "product_comparison")]

    class Adapter(MockModelAdapter):
        def generate(self, generation_type, *args, **kwargs):
            if generation_type == "faq":
                raise RuntimeError("验收：单项临时失败")
            return super().generate(generation_type, *args, **kwargs)

    monkeypatch.setattr(worker, "make_generation_adapter", Adapter)
    for job in jobs:
        worker._process_job(db, service, job, "d01")
    assert [job.status for job in jobs] == ["succeeded", "failed", "succeeded"]
    assert db.query(GEOAssetVersion).count() == 2
    failed = jobs[1]
    assert failed.error_code == "GENERATION_FAILED"
    service.repository.update_job_status(ctx["user_id"], failed.id, "queued")
    monkeypatch.setattr(worker, "make_generation_adapter", MockModelAdapter)
    worker._process_job(db, service, failed, "d01")
    assert [job.attempt_count for job in jobs] == [1, 2, 1]
    assert db.query(GEOAssetVersion).count() == 3
    for job in jobs:
        assert job.status == "succeeded" and not job.error_code and not job.error_summary
        version = db.get(GEOAssetVersion, job.asset_version_id)
        assert version.generation_job_id == job.id and version.content
        assert version.quality_report["generation_metadata"]["cost_summary"]["amount"] == 0


def test_storage_failure_keeps_no_orphan_draft(db, monkeypatch):
    from backend.models.geo_trusted_models import GEOContentAsset
    from backend.services.geo_generation_job_service import GEOGenerationJobService
    from backend.services.geo_generation_service import MockModelAdapter
    from backend.workers import geo_generation_worker as worker

    service = GEOGenerationJobService(db)
    job = _queued_job(db, _generation_context(db))

    def fail(*args, **kwargs):
        raise RuntimeError("无法保存版本")

    monkeypatch.setattr(service.asset_repository, "create_version", fail)
    monkeypatch.setattr(worker, "make_generation_adapter", MockModelAdapter)
    worker._process_job(db, service, job, "d01")
    assert job.status == "failed" and job.error_code == "ASSET_CREATION_FAILED"
    assert not db.query(GEOContentAsset).count()


def test_proof_identity_is_separate_and_not_a_signed_report():
    from backend.scripts.review_entitlements import proof
    first, second = proof("a").decode(), proof("b").decode()
    for html, publisher, client, other in [
        (first, "南山示例工作室", "青禾样例商店", "林野"),
        (second, "北岸示例咨询", "林野样例门店", "青禾"),
    ]:
        assert html.count(publisher) == 2 and client in html and other not in html
        assert "未签发" in html and "未测量" in html and "0.00%" not in html
        assert html.startswith("<!doctype html>") and "<script" not in html
