"""P1-8 变异脚本：**外科式**改 pricing.json 的 free.ai_visibility_sample 单行。

用法：
  python mutate_surgical.py null   # 变异为 null（模拟 revert）
  python mutate_surgical.py 4      # 变异为 4（模拟错误值）
  python mutate_surgical.py 3      # 还原为 3（本卡定稿值）

⚠️ 用文本替换（不是 json.load + json.dump），避免重排整个文件。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRICING = ROOT / "pricing.json"

# 文件里 free 段是第一个 ai_visibility_sample（第 354 行），pro/agency/enterprise
# 都是 `null`，free 是唯一的非 null 候选——按第一次出现替换。
OLD_LINE = '        "ai_visibility_sample": null\n'
# free 段前一行是 core_eeat_audit: 2，用于锁定 free 段（付费段都是 -1 前缀）
FREE_ANCHOR = '        "core_eeat_audit": 2,\n        "ai_visibility_sample": null\n'


def set_free_value(new_value):
    text = PRICING.read_text(encoding="utf-8")
    rendered = "null" if new_value is None else str(int(new_value))
    new_block = (
        '        "core_eeat_audit": 2,\n'
        f'        "ai_visibility_sample": {rendered}\n'
    )
    if new_block in text:
        print(f"already: free.ai_visibility_sample = {rendered}")
        return
    if FREE_ANCHOR not in text:
        # 已变异过一次，可能是 3/4 等值状态；先找回锚点
        for probe in (3, 4):
            alt = (
                '        "core_eeat_audit": 2,\n'
                f'        "ai_visibility_sample": {probe}\n'
            )
            if alt in text:
                text = text.replace(alt, new_block, 1)
                PRICING.write_text(text, encoding="utf-8")
                print(f"mutated: free.ai_visibility_sample -> {rendered}")
                return
        raise RuntimeError("找不到 free 段锚点，请手工检查 pricing.json")

    text = text.replace(FREE_ANCHOR, new_block, 1)
    PRICING.write_text(text, encoding="utf-8")
    print(f"mutated: free.ai_visibility_sample -> {rendered}")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "3"
    val = None if arg == "null" else int(arg)
    set_free_value(val)
