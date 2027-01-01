"""Version-pinned batch editing. No partial changes or implicit customer release."""

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import HTTPException, Response

from backend.models.geo_trusted_models import GEOEditorBuffer, GEOReviewTask
from backend.services import geo_documents, geo_editorial


def ordered(batch, items):
    by_job = {i.job: i.version for i in items}
    if len(by_job) != len(items) or not set(by_job).issubset(batch.job_ids):
        raise HTTPException(422, "请选择当前批次中不重复的任务")
    return [(job, by_job[job]) for job in batch.job_ids if job in by_job]


def action(db, batch, job, expected, command):
    _, task, v = geo_editorial.latest(db, batch, job)
    editing = command.action in ("save", "repair")
    needs_draft = editing or command.action == "submit"
    if expected != v.id or v.approval_status != (
        "draft" if needs_draft else "pending_review"
    ):
        raise HTTPException(409, "稿件版本或审核状态已变化，请刷新")
    report = v.quality_report or {}
    if needs_draft and db.query(GEOEditorBuffer.id).filter_by(version_id=v.id).first():
        raise HTTPException(409, "存在私有暂存，请先恢复保存或清除")
    if not needs_draft:
        if not command.reason:
            raise HTTPException(422, "批准或退回须填写审核意见")
        if (
            db.query(GEOReviewTask.id)
            .filter_by(version_id=v.id)
            .filter(GEOReviewTask.reviewer_id.isnot(None))
            .first()
        ):
            raise HTTPException(409, "已指派他人，请由审核人处理")
    if command.action != "reject":
        snapshot = geo_editorial.live_snapshot(db, batch, v)
    if command.action in ("submit", "approve") and (
        not report.get("overall_passed")
        or (report.get("core_eeat") or {}).get("verdict") == "BLOCK"
    ):
        raise HTTPException(409, "请先修订质检未通过的稿件")
    title = v.title
    content = v.content
    count = 0
    edits = []
    if command.action == "repair":
        from backend.services.geo_consistency import repair

        if task.generation_type != "article":
            raise HTTPException(422, "批量修复仅支持文章草稿")
        content, edits = repair(content, report["structured_fields"])
        count = len(edits)
    elif editing:
        title = command.prefix + title
        if command.find:
            if task.generation_type != "article":
                raise HTTPException(422, "正文替换仅支持文章")
            count = content.count(command.find)
            if not count:
                raise HTTPException(422, "未找到要替换的正文，请调整选择")
            if (
                len(content) + count * (len(command.replacement) - len(command.find))
                > 30000
            ):
                raise HTTPException(422, "替换后正文超长")
            new = content.replace(command.find, command.replacement).strip()
            fields = report["structured_fields"]
            if any(
                new.count(f["text"]) != content.count(f["text"])
                for f in fields["facts"]
            ):
                raise HTTPException(422, "不能批量改动已绑定的引文")
            if fields.get("depth"):
                from backend.services.geo_chapters import split

                try:
                    if (
                        split(new, fields["depth"])[0]
                        != split(content, fields["depth"])[0]
                    ):
                        raise HTTPException(422, "请保留依据和阅读说明")
                except ValueError as exc:
                    raise HTTPException(422, str(exc)) from exc
            content = new
        if (
            len(title) > 500
            or not content
            or (title == v.title and content == v.content)
        ):
            raise HTTPException(422, "无有效更改、正文为空或标题超长")
    body = geo_editorial.ReviewAction(
        action="save" if editing else command.action,
        version_id=v.id,
        reason=command.reason,
        title=title if editing else "",
        content=content if editing else "",
    )
    preview = {
        "job": job,
        "version": v.id,
        "before": v.title,
        "title": title,
        "replacements": count,
        "edits": edits[:10],
        "content": content,
        "warnings": (report.get("semantic_review") or {}).get("uncertain", []),
    }
    if command.action == "repair":
        updated = (
            geo_editorial.revise(
                geo_editorial.GEOAssetReviewService(db),
                task,
                v,
                body,
                snapshot,
                preview=True,
            )
            if count
            else report
        )
        before = (report.get("scores") or {}).get("overall")
        after = (updated.get("scores") or {}).get("overall")
        preview["quality"] = {
            "before": before,
            "after": after,
            "delta": after - before
            if before is not None and after is not None
            else None,
            "passed": bool(updated.get("overall_passed")),
        }
        preview["warnings"] = (updated.get("semantic_review") or {}).get(
            "uncertain", []
        )
    return body, preview


def process(db, batch, command):
    if command.action != "save" and (
        command.prefix or command.find or command.replacement
    ):
        raise HTTPException(422, "审核和修改请分开操作")
    if not command.find and command.replacement:
        raise HTTPException(422, "请先指定待替换文本")
    prepared = []
    job = None
    try:
        for job, expected in ordered(batch, command.items):
            prepared.append(action(db, batch, job, expected, command))
        if command.action == "repair" and not any(
            row["replacements"] for _, row in prepared
        ):
            raise HTTPException(422, "未发现可以自动修复的内容")
        if command.apply:
            for body, row in prepared:
                if command.action == "repair" and not row["replacements"]:
                    continue
                job = row["job"]
                geo_editorial.change(db, batch, job, body, commit=False)
                if body.action == "save":
                    _, _, v = geo_editorial.latest(db, batch, job)
                    if not v.quality_report.get("overall_passed"):
                        raise HTTPException(409, "修改后质检未通过，本次全部撤销")
            db.commit()
        return [row for _, row in prepared]
    except HTTPException as exc:
        db.rollback()
        raise HTTPException(
            exc.status_code,
            f"任务 #{job}：{exc.detail}" if job is not None else exc.detail,
        ) from exc


def archive(db, batch, selection, branding):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as bundle:
        for job, expected in ordered(batch, selection.items):
            task, v, fields = geo_editorial.approved(db, batch, job, expected)
            from backend.services.geo_batches import EDITABLE_FIELDS

            item = {
                "title": v.title,
                "content": v.content,
                "type": task.generation_type,
                "structure": {k: fields[k] for k in EDITABLE_FIELDS if k in fields},
                "edition": fields.get("edition", {}),
            }
            doc = geo_documents.projection({"items": [item]}, f"稿件 {job}", branding)
            for fmt in dict.fromkeys(selection.formats):
                bundle.writestr(
                    f"job-{job}-v{expected}.{fmt}",
                    geo_documents.download(doc, fmt).body,
                )
    return Response(
        stream.getvalue(),
        media_type="application/zip",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="batch-{batch.id}.zip"',
        },
    )
