#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P2 §233 回归：OAuth state 消费原子性（Redis 竞态防重放）。

缺陷：_consume_oauth_state 的 Redis 路径用 GET + DEL 两条独立命令 ⇒
两个并发 GET 可在任一 DEL 之前完成 ⇒ 两次都返回 payload ⇒ 防重放失效
（静默双向成功 = B 层危害）。降级路径 dict.pop 单步原子反而正确。

修法：A2（Lua eval，与 Redis 版本无关）——GET 与 DEL 在 Redis 内原子执行。

假 Redis 语义要点（编排方 §233 第 38 次认错教训）：
- get() 在【调用瞬间】取值（之后 delete() 不影响已返回值）
- get 与 delete 是两条独立命令 ⇒ 中间存在真实竞态窗口（barrier 模拟）
- eval() 模拟 Lua 原子：GET+DEL 一步完成（无窗口）
"""

import asyncio
import logging

logging.disable(logging.CRITICAL)


class FakeRedis:
    """忠实语义的假 Redis；

    - get(): 调用瞬间取值 → 若 barrier 已装，等待全部并发 get 到齐
    - delete(): 独立命令（与 get 之间有窗口）
    - eval(): 模拟 Lua 原子执行（GET+DEL 一步，无窗口）
    """

    def __init__(self):
        self.data = {}
        self.barrier = None  # {"count": N, "ev": asyncio.Event()}

    async def setex(self, key, ttl, value):
        self.data[key] = value

    async def get(self, key):
        value = self.data.get(key)  # 先取值：忠实语义
        if self.barrier is not None:
            self.barrier["count"] += 1
            if self.barrier["count"] >= self.barrier["need"]:
                self.barrier["ev"].set()
            await self.barrier["ev"].wait()  # 等待窗口内的其它 get
        return value

    async def delete(self, key):
        self.data.pop(key, None)

    async def eval(self, script, numkeys, key, *args):
        # Lua 原子：GET + DEL 一步完成（无窗口）
        value = self.data.get(key)
        if value is not None:
            self.data.pop(key, None)
        return value


class FakeRedisManager:
    def __init__(self):
        self.r = FakeRedis()

    async def get_redis(self):
        return self.r


def _patch_redis(monkeypatch, mgr):
    import backend.core.redis_config as redis_config
    monkeypatch.setattr(redis_config, "get_redis", mgr.get_redis)


def test_redis_consume_is_atomic_under_concurrency(monkeypatch):
    """§233 B 层：并发消费只允许 1 个成功（非 None == 1）。

    鉴别力两态：
    - 当前实现（GET+DEL 两命令）⇒ 2 个非 None（红）
    - 修好后（Lua eval 原子）  ⇒ 1 个非 None（绿）
    """
    import backend.routers.gsc_auth as g

    mgr = FakeRedisManager()
    _patch_redis(monkeypatch, mgr)

    async def _run():
        await g._store_oauth_state("S_R3", 7)
        # 装屏障：两个 get() 都必须先取值、等齐后才允许 delete
        mgr.r.barrier = {"count": 0, "need": 2, "ev": asyncio.Event()}
        results = await asyncio.gather(
            g._consume_oauth_state("S_R3"),
            g._consume_oauth_state("S_R3"),
        )
        non_none = [x for x in results if x is not None]
        return non_none

    non_none = asyncio.run(_run())
    assert len(non_none) == 1, (
        f"并发消费非 None 个数应 == 1（原子防重放），实际 {len(non_none)}"
    )


def test_redis_consume_single_call_ok(monkeypatch):
    """单次消费：正常返回 payload 且删除 key（防重放基线）。"""
    import backend.routers.gsc_auth as g

    mgr = FakeRedisManager()
    _patch_redis(monkeypatch, mgr)

    async def _run():
        await g._store_oauth_state("S_OK", 7)
        first = await g._consume_oauth_state("S_OK")
        second = await g._consume_oauth_state("S_OK")
        return first, second

    first, second = asyncio.run(_run())
    assert first is not None and "user_id" in first
    assert second is None, "二次消费必须 None（防重放）"