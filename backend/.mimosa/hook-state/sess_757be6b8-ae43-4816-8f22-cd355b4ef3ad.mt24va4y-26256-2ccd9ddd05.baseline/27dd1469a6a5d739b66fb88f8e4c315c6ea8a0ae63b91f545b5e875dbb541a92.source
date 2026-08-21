"""采集成本与调用统计。"""

from datetime import datetime
from typing import Any, Dict


class CollectorCostTracker:
    """记录采集器累计成本和各适配器调用次数。"""

    DEFAULT_CALL_STATS = {
        "juhe": 0,
        "jina": 0,
        "dify": 0,
        "crawler": 0,
        "rsshub": 0,
    }

    def __init__(self) -> None:
        self.total_cost = 0.0
        self.call_stats: Dict[str, int] = dict(self.DEFAULT_CALL_STATS)

    def add_cost(self, amount: float) -> None:
        """增加累计成本。"""
        self.total_cost += float(amount or 0)

    def add_call(self, adapter: str, count: int = 1) -> None:
        """增加适配器调用次数，未知适配器自动建立统计项。"""
        self.call_stats[adapter] = self.call_stats.get(adapter, 0) + count

    def snapshot(self) -> Dict[str, Any]:
        """返回可序列化的统计快照。"""
        return {
            "total_cost": round(self.total_cost, 4),
            "call_stats": self.call_stats.copy(),
            "timestamp": datetime.now().isoformat(),
        }

    def reset(self) -> None:
        """重置累计成本和调用次数。"""
        self.total_cost = 0.0
        self.call_stats = dict(self.DEFAULT_CALL_STATS)
