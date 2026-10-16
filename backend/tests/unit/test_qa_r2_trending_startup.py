"""QA R2: 启动刷新回调不再调用不存在的 save_topic；调度器默认不启用（不访问外部站点）。"""
from pathlib import Path

MAIN = (Path(__file__).resolve().parents[2] / "main.py").read_text(encoding="utf-8")


def test_main_does_not_call_missing_save_topic():
    from backend.repositories.trending_repository import TrendingRepository
    assert "save_topic(" not in MAIN
    assert "upsert_topics(" in MAIN and hasattr(TrendingRepository, "upsert_topics")


def test_trending_scheduler_flag_guarded():
    assert "TRENDING_SCHEDULER_ENABLED" in MAIN
