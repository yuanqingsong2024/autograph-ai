"""内容安全过滤服务"""

from __future__ import annotations

import re
from typing import List, Optional, Pattern, Tuple


class ContentFilter:
    """内容安全过滤器"""

    def __init__(self):
        self._patterns: List[Pattern[str]] = self._build_patterns()

    def _build_patterns(self) -> List[Pattern[str]]:
        """构建并编译敏感词正则，提高匹配性能"""
        regex_groups = [
            # 政治敏感（使用通用占位模式，避免硬编码具体词）
            r"政治敏感(?:词|内容|信息|话题)",
            r"(?:国家|政府|政党|机构).{0,6}(?:颠覆|推翻|分裂|煽动)",
            r"(?:领导人|公职人员).{0,4}(?:侮辱|诽谤|攻击)",
            r"(?:非法集会|暴乱|颠覆政权|分裂国家)",
            # 色情低俗
            r"(?:约炮|嫖娼|援交|一夜情|乱伦|迷奸|强奸)",
            r"(?:成人视频|裸聊|色情网|成人视频|黄片|色图|成人视频)",
            r"(?:下药|迷药|催情|性服务|特殊服务)",
            # 赌博诈骗
            r"(?:博彩|赌球|六合彩|澳门赌场|线上赌场|网赌平台)",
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

        return [re.compile(pattern, re.IGNORECASE) for pattern in regex_groups]

    def check_content(self, content: str) -> Tuple[bool, List[str]]:
        """
        检查内容安全性

        Returns:
            (is_safe, matched_words)
        """
        if not content:
            return True, []

        matched: List[str] = []
        for pattern in self._patterns:
            for item in pattern.findall(content):
                if isinstance(item, tuple):
                    token = "".join([part for part in item if part])
                else:
                    token = item
                if token and token not in matched:
                    matched.append(token)

        return len(matched) == 0, matched

    def filter_content(self, content: str) -> str:
        """将匹配到的敏感片段替换为 ***"""
        if not content:
            return content

        filtered = content
        for pattern in self._patterns:
            filtered = pattern.sub("***", filtered)
        return filtered


_content_filter_instance: Optional[ContentFilter] = None


def get_content_filter() -> ContentFilter:
    """获取内容过滤器单例"""
    global _content_filter_instance
    if _content_filter_instance is None:
        _content_filter_instance = ContentFilter()
    return _content_filter_instance
