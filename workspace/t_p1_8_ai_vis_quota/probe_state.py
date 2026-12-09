"""P1-8 探针：读取 pricing.json quota_features.by_plan.ai_visibility_sample 现状"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# workspace/t_p1_8_ai_vis_quota/probe_state.py → ROOT = 仓库根
pricing_path = os.path.join(ROOT, "pricing.json")
with open(pricing_path, encoding="utf-8") as f:
    data = json.load(f)

bp = data["quota_features"]["by_plan"]
print("=== pricing.json quota_features.by_plan.ai_visibility_sample ===")
for plan in ("free", "pro", "agency", "enterprise"):
    print(f"  {plan:12s} = {bp[plan]['ai_visibility_sample']!r}")
