import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

import pytest

from backend.services.publish_scheduler import PublishScheduler, PublishStatus
from backend.services.background_scheduler import BackgroundScheduler


@pytest.mark.asyncio
async def test_publish_scheduler_executes_async_handler_and_records_result():
    scheduler = PublishScheduler()
    task_id = await scheduler.schedule_single("weibo", "content", "title")
    handler = AsyncMock(return_value={"id": "published"})

    result = await scheduler.execute_task(task_id, handler)

    assert result == {"success": True, "result": {"id": "published"}}
    assert scheduler.get_task_status(task_id)["status"] == PublishStatus.SUCCESS.value
    handler.assert_awaited_once_with(platform="weibo", content="content", title="title")


@pytest.mark.asyncio
async def test_publish_scheduler_retries_failures_only_three_times():
    scheduler = PublishScheduler()
    task_id = await scheduler.schedule_single("weibo", "content")
    handler = AsyncMock(side_effect=RuntimeError("upstream failed"))

    for _ in range(3):
        result = await scheduler.execute_task(task_id, handler)
        assert result["success"] is False

    assert scheduler.get_task_status(task_id)["retry_count"] == 3
    assert scheduler._task_queue.qsize() == 3


def test_publish_scheduler_does_not_cancel_completed_task():
    scheduler = PublishScheduler()
    task_id = "done"
    from backend.services.publish_scheduler import PublishTask
    scheduler._tasks[task_id] = PublishTask(task_id, "weibo", "content", status=PublishStatus.SUCCESS)

    assert scheduler.cancel_task(task_id) is False


@pytest.mark.asyncio
async def test_background_scheduler_refresh_failure_is_recorded_and_recoverable():
    callback = AsyncMock(side_effect=[RuntimeError("temporary"), {"success_platforms": ["zhihu"], "failed_platforms": []}])
    scheduler = BackgroundScheduler(callback, interval=60)

    await scheduler._execute_refresh()
    assert scheduler.get_status()["last_error"] == "temporary"

    await scheduler._execute_refresh()
    status = scheduler.get_status()
    assert status["last_error"] is None
    assert status["last_refresh_success_count"] == 1
    assert status["last_refresh_total_count"] == 1


@pytest.mark.asyncio
async def test_background_scheduler_skips_refresh_when_data_is_fresh():
    callback = AsyncMock()
    repository = AsyncMock()
    repository.is_data_stale.return_value = False
    repository.get_topic_count.return_value = 5
    scheduler = BackgroundScheduler(callback, interval=60, repository=repository)

    scheduler._status.is_running = True
    task = asyncio.create_task(scheduler._run_loop())
    await asyncio.sleep(0)
    await scheduler.stop()
    await task

    repository.is_data_stale.assert_awaited_once_with(max_age_minutes=30)
    repository.get_topic_count.assert_awaited_once()
    callback.assert_not_awaited()
    assert task.done()


@pytest.mark.asyncio
async def test_background_scheduler_triggers_refresh_when_repository_is_stale():
    callback = AsyncMock(return_value={"success_platforms": ["weibo"], "failed_platforms": ["zhihu"]})
    repository = AsyncMock()
    repository.is_data_stale.return_value = True
    repository.get_topic_count.return_value = 10
    scheduler = BackgroundScheduler(callback, interval=60, repository=repository)

    scheduler._status.is_running = True
    task = asyncio.create_task(scheduler._run_loop())
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    await scheduler.stop()
    await task

    callback.assert_awaited()
    assert scheduler.get_status()["last_refresh_success_count"] == 1
    assert task.done()

@pytest.mark.asyncio
async def test_cancelled_publish_task_is_not_executed():
    scheduler = PublishScheduler()
    task_id = await scheduler.schedule_single("weibo", "content")
    scheduler.cancel_task(task_id)
    handler = AsyncMock()

    result = await scheduler.execute_task(task_id, handler)

    assert result == {"success": False, "error": "Task cancelled"}
    handler.assert_not_awaited()
    assert scheduler.get_task_status(task_id)["status"] == "cancelled"


@pytest.mark.asyncio
@pytest.mark.asyncio
async def test_publish_scheduler_consumes_due_queue_items():
    scheduler = PublishScheduler()
    task_id = await scheduler.schedule_single("weibo", "now")
    handler = AsyncMock(return_value={"id": "published"})

    await scheduler.process_queue(handler, once=True)

    assert scheduler.get_task_status(task_id)["status"] == PublishStatus.SUCCESS.value
    handler.assert_awaited_once()


@pytest.mark.asyncio
async def test_cancel_during_execution_does_not_mark_task_success():
    scheduler = PublishScheduler()
    task_id = await scheduler.schedule_single("weibo", "content")
    started = asyncio.Event()
    release = asyncio.Event()

    async def handler(**kwargs):
        started.set()
        await release.wait()
        return {"id": "published"}

    execution = asyncio.create_task(scheduler.execute_task(task_id, handler))
    await started.wait()
    assert scheduler.cancel_task(task_id) is True
    release.set()

    result = await execution
    assert result == {"success": False, "error": "Task cancelled"}
    assert scheduler.get_task_status(task_id)["status"] == PublishStatus.CANCELLED.value


@pytest.mark.asyncio
async def test_retry_queue_entry_is_not_reexecuted_after_cancellation():
    scheduler = PublishScheduler()
    task_id = await scheduler.schedule_single("weibo", "content")
    scheduler.cancel_task(task_id)
    handler = AsyncMock()

    await scheduler.process_queue(handler, once=True)

    handler.assert_not_awaited()


def test_cleanup_removes_terminal_tasks_but_keeps_pending_tasks():
    scheduler = PublishScheduler()
    scheduler._tasks["done"] = __import__("backend.services.publish_scheduler", fromlist=["PublishTask"]).PublishTask(
        "done", "weibo", "content", status=PublishStatus.SUCCESS,
        created_at=datetime.now() - timedelta(days=2)
    )
    scheduler._tasks["pending"] = __import__("backend.services.publish_scheduler", fromlist=["PublishTask"]).PublishTask(
        "pending", "weibo", "content"
    )

    assert scheduler.cleanup(max_age=timedelta(days=1)) == 1
    assert scheduler.get_task_status("done") is None
    assert scheduler.get_task_status("pending") is not None


@pytest.mark.asyncio
async def test_schedule_batch_enqueues_scheduled_tasks():
    scheduler = PublishScheduler()
    job_id = await scheduler.schedule_batch([
        {"platform": "weibo", "content": "now"},
        {"platform": "zhihu", "content": "later", "scheduled_time": datetime.now() + timedelta(seconds=30)},
    ])

    assert scheduler.get_job_status(job_id)["total_tasks"] == 2
    assert scheduler._task_queue.qsize() == 2


@pytest.mark.asyncio
async def test_background_manual_refresh_is_tracked_and_stopped():
    started = asyncio.Event()
    release = asyncio.Event()

    async def callback():
        started.set()
        await release.wait()

    scheduler = BackgroundScheduler(callback, interval=60)
    await scheduler.start()
    await scheduler.trigger_refresh()
    await asyncio.wait_for(started.wait(), timeout=1)
    assert len(scheduler._refresh_tasks) == 1

    await scheduler.stop()
    assert not scheduler._refresh_tasks
    release.set()
