"""
敏感词检测器

支持双模式：
1. 词列表模式（word list）：通过 sensitive_words 参数注入，substring 匹配
2. 正则模式（regex）：通过 rules 参数注入，re.findall 匹配，支持复杂 pattern

默认使用正则模式，规则集从 backend services/content_filter.py 迁入，成为单一来源。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Pattern

__all__ = ["SensitiveWordDetector", "DEFAULT_SENSITIVE_RULES"]


# ---------------------------------------------------------------------------
# 默认敏感词正则规则集（单一来源：从 backend/services/content_filter.py 迁入）
# ---------------------------------------------------------------------------
DEFAULT_SENSITIVE_RULES: List[str] = [
    # 政治敏感（使用通用占位模式，避免硬编码具体词）
    r"政治敏感(?:词|内容|信息|话题)",
    r"(?:国家|政府|政党|机构).{0,6}(?:颠覆|推翻|分裂|煽动)",
    r"(?:领导人|公职人员).{0,4}(?:侮辱|诽谤|攻击)",
    r"(?:非法集会|暴乱|颠覆政权|分裂国家)",
    # 色情低俗
    r"(?:约炮|嫖娼|援交|一夜情|乱伦|迷奸|强奸)",
    r"(?:成人视频|裸聊|色情网|黄片|色图|成人视频)",
    r"(?:下药|迷药|催情|性服务|特殊服务)",
    # 赌博诈骗
    r"(?:博彩|赌球|六合\u5f00|澳门赌场|线上赌场|网赌平台)",
    r"(?:刷单返利|兼职日结|先付款后返现|杀猪盘|资金盘)",
    r"(?:代办信用卡|无抵押贷款|征信修复|内部渠道放款)",
    r"(?:冒充客服|验证码|转账解冻|保证金解封)",
    # 暴力恐怖
    r"(?:炸药配方|自制炸弹|枪支改装|刀具开刃教程)",
    r"(?:恐怖袭击|极端组织|圣战|人肉炸弹)",
    r"(?:教唆自杀|直播自残|虐杀|斩首)",
    # 违法广告/虚假宣传
    r"(?:包治百病|药到病除|根治不复发|祖传秘方)",
    r"(?:稳赚不赔|躺赚|保本高收益|日赚\d+[元万]|月入\d+[元万])",
    r"(?:快速致富|内幕消息|一夜暴富|稳赚套利)",
    r"(?:绝对有效|100%有效|零风险高回报|官方唯一指定)",
    # AI 幻觉与拒答痕迹
    r"作为AI语言模型",
    r"作为人工智能",
    r"我无法(?:满足|提供|协助)",
    r"我不能(?:满足|提供|协助)",
    r"根据我的训练数据",
    r"由于(?:伦理|安全)限制",
]

# 向后兼容：保留占位词列表（新版默认使用正则规则）
DEFAULT_SENSITIVE_WORDS: List[str] = [
    "政治敏感词", "暴力", "色情", "赌博", "毒品",
]


class SensitiveWordDetector:
    """敏感词检测器（支持词列表 + 正则双模式）"""

    def __init__(
        self,
        sensitive_words: Optional[List[str]] = None,
        rules: Optional[List[str]] = None,
    ) -> None:
        """
        Args:
            sensitive_words: 自定义敏感词列表（词列表模式）。不传则使用默认占位词库。
            rules: 自定义正则规则列表（正则模式）。不传则使用 DEFAULT_SENSITIVE_RULES。
                   传入空列表 [] 可禁用正则模式。
        """
        self.sensitive_words = sensitive_words or list(DEFAULT_SENSITIVE_WORDS)
        if rules is None:
            # 默认启用正则模式（规则从 backend 迁入，成为单一来源）
            self._rules: List[Pattern[str]] = [
                re.compile(pattern, re.IGNORECASE) for pattern in DEFAULT_SENSITIVE_RULES
            ]
        elif rules:
            self._rules = [re.compile(pattern, re.IGNORECASE) for pattern in rules]
        else:
            # 显式传入空列表，禁用正则模式
            self._rules = []

    def add_words(self, words: List[str]) -> None:
        """追加敏感词（词列表模式）"""
        for w in words:
            if w not in self.sensitive_words:
                self.sensitive_words.append(w)

    def set_words(self, words: List[str]) -> None:
        """替换敏感词库（词列表模式）"""
        self.sensitive_words = list(words)

    def detect(self, content: str) -> Dict[str, Any]:
        """
        检测敏感词（双模式）

        Returns:
            {
                "has_sensitive": bool,
                "count": int,
                "words": List[str],           # 匹配到的敏感词
                "positions": List[Dict],      # 位置信息（仅词列表模式）
                "risk_level": str,            # "high" 或 "safe"
            }
        """
        if not content:
            return {
                "has_sensitive": False,
                "count": 0,
                "words": [],
                "positions": [],
                "risk_level": "safe",
            }

        found_words: List[str] = []
        positions: List[Dict] = []
        content_lower = content.lower()

        # ---- 词列表模式（原有逻辑，保持不变）----
        for word in self.sensitive_words:
            if word.lower() in content_lower:
                found_words.append(word)
                start = 0
                while True:
                    pos = content_lower.find(word.lower(), start)
                    if pos == -1:
                        break
                    positions.append({
                        "word": word,
                        "position": pos,
                        "context": content[
                            max(0, pos - 10): min(len(content), pos + len(word) + 10)
                        ],
                    })
                    start = pos + 1

        # ---- 正则模式（新增：从 backend content_filter.py 迁入）----
        for pattern in self._rules:
            for item in pattern.findall(content):
                if isinstance(item, tuple):
                    token = "".join([part for part in item if part])
                else:
                    token = item
                if token and token not in found_words:
                    found_words.append(token)

        return {
            "has_sensitive": len(found_words) > 0,
            "count": len(found_words),
            "words": list(set(found_words)),
            "positions": positions,
            "risk_level": "high" if found_words else "safe",
        }

    def filter_content(self, content: str) -> str:
        """将匹配到的敏感片段替换为 ***（双模式）"""
        if not content:
            return content

        filtered = content

        # 词列表模式替换
        for word in self.sensitive_words:
            filtered = re.sub(
                re.escape(word), "***", filtered, flags=re.IGNORECASE
            )

        # 正则模式替换
        for pattern in self._rules:
            filtered = pattern.sub("***", filtered)

        return filtered
