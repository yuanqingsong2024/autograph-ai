from sqlalchemy import event, inspect
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Mapper

from backend.models.geo_trusted_models import GEOKnowledgeRevision, GEOKnowledgeSnapshot


class ImmutableKnowledgeRecordError(RuntimeError):
    pass


_REVISION_IMMUTABLE_FIELDS = (
    "user_id",
    "entry_id",
    "revision_no",
    "content",
    "content_hash",
    "valid_from",
    "expires_at",
    "created_by",
    "created_at",
)
_REVISION_LIFECYCLE_FIELDS = (
    "review_status",
    "submitted_by",
    "reviewed_by",
    "submitted_at",
    "reviewed_at",
    "review_reason",
)


@event.listens_for(GEOKnowledgeRevision, "before_update")
def reject_revision_content_update(
    _mapper: Mapper[GEOKnowledgeRevision],
    _connection: Connection,
    target: GEOKnowledgeRevision,
) -> None:
    state = inspect(target)
    if any(state.attrs[field].history.has_changes() for field in _REVISION_IMMUTABLE_FIELDS):
        raise ImmutableKnowledgeRecordError("修订内容和创建字段不可修改")
    lifecycle_changed = any(
        state.attrs[field].history.has_changes()
        for field in _REVISION_LIFECYCLE_FIELDS
    )
    if lifecycle_changed and not getattr(target, "_geo_status_transition_allowed", False):
        raise ImmutableKnowledgeRecordError("修订状态只能通过仓储状态方法修改")
    target.__dict__.pop("_geo_status_transition_allowed", None)


@event.listens_for(GEOKnowledgeRevision, "before_delete")
def reject_revision_delete(
    _mapper: Mapper[GEOKnowledgeRevision],
    _connection: Connection,
    _target: GEOKnowledgeRevision,
) -> None:
    raise ImmutableKnowledgeRecordError("修订创建后不可删除")


@event.listens_for(GEOKnowledgeSnapshot, "before_update")
def reject_snapshot_update(
    _mapper: Mapper[GEOKnowledgeSnapshot],
    _connection: Connection,
    _target: GEOKnowledgeSnapshot,
) -> None:
    raise ImmutableKnowledgeRecordError("快照创建后不可修改")


@event.listens_for(GEOKnowledgeSnapshot, "before_delete")
def reject_snapshot_delete(
    _mapper: Mapper[GEOKnowledgeSnapshot],
    _connection: Connection,
    _target: GEOKnowledgeSnapshot,
) -> None:
    raise ImmutableKnowledgeRecordError("快照创建后不可删除")
