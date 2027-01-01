"""Resolve an immutable GEO manifest for generation without changing the stored snapshot."""
import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.models.geo_trusted_models import (
    GEOKnowledgeEntry, GEOKnowledgeRevision, GEOKnowledgeSnapshot,
)


class UnavailableFacts(ValueError):
    pass


def _utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def generation_snapshot(db: Session, user_id: int, campaign_id: int, snapshot_id: int) -> GEOKnowledgeSnapshot:
    snapshot = db.query(GEOKnowledgeSnapshot).filter_by(
        id=snapshot_id, user_id=user_id, campaign_id=campaign_id,
    ).first()
    if not snapshot:
        raise UnavailableFacts("知识快照不存在或不属于当前活动")
    manifest = snapshot.member_manifest
    members = manifest.get("members", [])
    canonical = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if (not members or snapshot.member_count != len(members)
            or hashlib.sha256(canonical.encode()).hexdigest() != snapshot.snapshot_hash):
        raise UnavailableFacts("知识快照清单不完整，请重新创建快照")

    rows = db.query(GEOKnowledgeRevision, GEOKnowledgeEntry.entry_type).join(
        GEOKnowledgeEntry, GEOKnowledgeEntry.id == GEOKnowledgeRevision.entry_id,
    ).filter(
        GEOKnowledgeRevision.id.in_([m["revision_id"] for m in members]),
        GEOKnowledgeRevision.user_id == user_id,
        GEOKnowledgeRevision.review_status == "approved",
        GEOKnowledgeEntry.knowledge_base_id == snapshot.knowledge_base_id,
        GEOKnowledgeEntry.user_id == user_id,
    )
    revisions = {rev.id: (rev, kind) for rev, kind in rows}
    resolved = []
    now = datetime.now(timezone.utc)
    for member in members:
        rev, kind = revisions.get(member["revision_id"], (None, None))
        if (not rev or rev.entry_id != member["entry_id"] or rev.revision_no != member["revision_no"]
                or rev.content_hash != member["content_hash"]
                or hashlib.sha256(rev.content.encode()).hexdigest() != rev.content_hash
                or (rev.valid_from and _utc(rev.valid_from) > now)
                or (rev.expires_at and _utc(rev.expires_at) <= now)):
            raise UnavailableFacts("快照修订已失效或不一致，请重新审核并创建快照")
        resolved.append({**member, "entry_type": kind, "content": rev.content})
    if not any(m["entry_type"] != "prohibited_claim" and m["content"].strip() for m in resolved):
        raise UnavailableFacts("快照至少需要一条可用于生成的事实")

    # A transient instance, never added to the session: no writeback of source text.
    return GEOKnowledgeSnapshot(
        id=snapshot.id, user_id=user_id, campaign_id=campaign_id, knowledge_base_id=snapshot.knowledge_base_id,
        snapshot_hash=snapshot.snapshot_hash, member_count=snapshot.member_count,
        member_manifest={**manifest, "members": resolved},
    )
