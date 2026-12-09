"""存储管理共用工具：把字节数格式化为带单位的可读大小。

为什么需要：存储管理页面文件列表原本返回裸字节（如 1462），
而汇总卡显示「0 MB」，二者难对应且大小列无单位。
统一用本函数生成 KB/MB/GB 带单位文案，文件清单与汇总同源可对账。
"""

from typing import Optional

_UNITS = ["B", "KB", "MB", "GB", "TB", "PB"]


def format_size(num_bytes: Optional[int]) -> str:
    """把字节数格式化为带单位大小（B/KB/MB/GB…），避免出现无单位裸数字。"""
    try:
        value = float(num_bytes or 0)
    except (TypeError, ValueError):
        value = 0.0
    if value < 0:
        value = 0.0
    size = value
    idx = 0
    while size >= 1024 and idx < len(_UNITS) - 1:
        size /= 1024.0
        idx += 1
    if idx == 0:
        return f"{int(size)} {_UNITS[0]}"
    return f"{size:.2f} {_UNITS[idx]}"
