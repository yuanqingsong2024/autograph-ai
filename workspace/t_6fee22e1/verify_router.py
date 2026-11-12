"""路由注册与配额表自检（临时验证脚本）。"""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

import backend.main  # noqa: E402,F401 — 触发 app 装配，验证 import 链
from backend.routers.geo_promotion import router  # noqa: E402
from backend.services.quota_engine import (  # noqa: E402
    QuotaFeature,
    _DEFAULT_PLAN_LIMITS,
    validate_plan_limits,
)


def main() -> None:
    paths = sorted({getattr(r, "path", "") for r in router.routes})
    audit = [p for p in paths if "core-eeat-audit" in p]
    print("audit routes:", audit)
    assert audit, "审计端点未注册"
    print("total geo-promotion routes:", len(paths))

    print("QuotaFeature.CORE_EEAT_AUDIT =", QuotaFeature.CORE_EEAT_AUDIT)
    assert QuotaFeature.CORE_EEAT_AUDIT == "core_eeat_audit"
    assert QuotaFeature.EEAT_ANALYZE != QuotaFeature.CORE_EEAT_AUDIT
    for plan in ("free", "pro", "agency", "enterprise"):
        print(f"  default limit[{plan}] =", _DEFAULT_PLAN_LIMITS[plan]["core_eeat_audit"])

    errors = validate_plan_limits()
    print("validate_plan_limits errors:", len(errors))
    for error in errors[:10]:
        print(" -", error)
    assert not errors, "配额自检失败"

    # pricing.json 派生值（free=2 / 其余 -1）
    from backend.services.quota_engine import QuotaEngine
    for plan in ("free", "pro", "agency", "enterprise"):
        value = QuotaEngine.PLAN_LIMITS[plan]["core_eeat_audit"]
        print(f"  derived limit[{plan}] =", value)
    assert QuotaEngine.PLAN_LIMITS["free"]["core_eeat_audit"] == 2
    assert QuotaEngine.PLAN_LIMITS["pro"]["core_eeat_audit"] == -1

    print("\n=== 路由 + 配额表自检通过 ===")


if __name__ == "__main__":
    main()