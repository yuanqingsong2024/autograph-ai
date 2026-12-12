"""BE-R2c · N15 AI 平台归属（Claude 只挂 Anthropic；字节跳动只挂豆包）。

走查残留：监控页同时出现「Claude 字节跳动 即将上线」与「Claude Anthropic 可用」。

根因（本卡定位并修正的两处**后端数据源**）：
  1. `backend/routers/geo.py` 平台全枚举里 `hailuoai` 条目被写成
     `name="Claude"` / `provider="字节跳动"` —— 与 `claude` 条目并列，页面出现两个 Claude；
  2. `autograph_content_sdk/analyzers/cross_platform_sim.py` 的平台配置同样把
     `hailuoai` 标成 `Claude AI / 字节跳动`。

（前端展示层归属规范化由 FE-R2b 负责，本卡修后端数据源。）

鉴别力（变异 → 打红 → 还原 → 转绿）：
  把 `hailuoai` 的 name/provider 改回 `Claude` / `字节跳动` ⇒ 本文件 3 条用例打红。
"""

from __future__ import annotations

import asyncio

import pytest

from autograph_content_sdk.analyzers.cross_platform_sim import CrossPlatformSimulator

#: 允许 Claude 归属的厂商（只此一家）
CLAUDE_PROVIDER = "Anthropic"

#: 字节跳动名下允许出现的产品（豆包）
BYTEDANCE_PRODUCTS = {"豆包", "doubao"}


def _platforms() -> dict[str, dict]:
    """取 /api/v1/geo/platforms 返回的平台全枚举（纯数据，不触网、不查库）。"""
    from backend.routers import geo as geo_router

    resp = asyncio.run(geo_router.list_platforms(current_user={"id": 1, "role": "user"}))
    return resp.data["platforms"]


# =============================================================================
# ① 后端平台全枚举（监控页下拉的数据源）
# =============================================================================


def test_claude_only_belongs_to_anthropic():
    """N15：任何名为 Claude 的平台条目，provider 只能是 Anthropic。"""
    platforms = _platforms()
    claude_items = [p for p in platforms if "claude" in str(p["name"]).lower()]

    assert claude_items, "平台枚举里应有 Claude 条目"
    for item in claude_items:
        assert item["provider"] == CLAUDE_PROVIDER, (
            f"平台 {item['id']}（{item['name']}）被错标为 {item['provider']}"
        )
    # Claude 只有一个 id（不得出现 hailuoai 冒充 Claude 的第二条）
    assert len({p["id"] for p in claude_items}) == 1


def test_bytedance_only_owns_doubao():
    """N15：字节跳动名下只应有豆包，不得挂 Claude。"""
    platforms = _platforms()
    bytedance = [p for p in platforms if p["provider"] == "字节跳动"]

    assert bytedance, "平台枚举里应有字节跳动条目（豆包）"
    for item in bytedance:
        assert item["name"] in BYTEDANCE_PRODUCTS, (
            f"字节跳动名下出现了 {item['name']}（id={item['id']}）"
        )
    assert any(p["name"] == "豆包" for p in bytedance)


def test_no_duplicate_platform_names():
    """N15 的表征：同一 name 不得在枚举里出现两次（原缺陷是 Claude 出现两行）。"""
    platforms = _platforms()
    names = [p["name"] for p in platforms]
    duplicates = {n for n in names if names.count(n) > 1}
    assert not duplicates, f"平台名重复: {duplicates}"


def test_hailuoai_is_minimax_not_claude():
    """N15：hailuoai 是海螺 AI（MiniMax），不是 Claude，也不属于字节跳动。"""
    platforms = _platforms()
    hailuo = next((p for p in platforms if p["id"] == "hailuoai"), None)
    assert hailuo is not None, "平台枚举应保留 hailuoai 条目"
    assert "claude" not in str(hailuo["name"]).lower()
    assert hailuo["provider"] != "字节跳动"
    assert hailuo["provider"] == "MiniMax"


# =============================================================================
# ② SDK 跨平台模拟器（另一处错标源）
# =============================================================================


def test_cross_platform_sim_has_correct_attribution():
    """N15：SDK 平台配置同样不得把 Claude 挂到字节跳动。"""
    configs = CrossPlatformSimulator.PLATFORM_CONFIGS

    claude_like = [cfg for cfg in configs.values() if "claude" in str(cfg["name"]).lower()]
    assert claude_like
    for cfg in claude_like:
        assert cfg["provider"] == CLAUDE_PROVIDER

    for key, cfg in configs.items():
        if cfg["provider"] == "字节跳动":
            assert cfg["name"] in BYTEDANCE_PRODUCTS, f"{key} 被错标为字节跳动"


@pytest.mark.parametrize("platform_id", ["doubao", "claude", "chatgpt"])
def test_platform_ids_resolve_to_expected_providers(platform_id):
    """N15 回归护栏：三个关键平台的 id → 厂商映射固定下来。"""
    expected = {"doubao": "字节跳动", "claude": "Anthropic", "chatgpt": "OpenAI"}
    platforms = _platforms()
    item = next(p for p in platforms if p["id"] == platform_id)
    assert item["provider"] == expected[platform_id]
