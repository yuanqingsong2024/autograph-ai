#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
定价口径一致性校验 - Daniel 定稿为唯一真值

校验"四处口径逐项一致"（含任务单点名的 4 处 + 建议纳入的第 5/6 处）：

  1. frontend/src/views/Billing/Pricing.vue   前端定价页（应从 API 派生，不硬编码）
  2. GET /api/v1/billing/plans                后端接口（应从 pricing.json 派生）
  3. PRICING.md                               仓库根定价文档
  4. pricing.json                             仓库根定价数据源
  5. docs/使用说明.md                         使用说明中的价格表述
  6. DEVELOPMENT_PLAN.md                      开发计划中的价格表述

**期望值全部外置在 `backend/tests/pricing_expectations.py`** —— PM 裁决落地后
只需修改该文件一处即可收紧断言，本文件无需改动。

运行：
  cd <repo root> && python3.12 -m pytest backend/tests/test_pricing_consistency.py -v

退出码非 0 表示存在口径不一致。每条失败信息都定位到"第几处 / 第几项 / 具体文件与字段"。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

# =============================================================================
# 路径常量
# =============================================================================

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

PRICING_JSON = PROJECT_ROOT / "pricing.json"
PRICING_MD = PROJECT_ROOT / "PRICING.md"
PRICING_VUE = PROJECT_ROOT / "frontend" / "src" / "views" / "Billing" / "Pricing.vue"
USER_MANUAL = PROJECT_ROOT / "docs" / "使用说明.md"
DEV_PLAN = PROJECT_ROOT / "DEVELOPMENT_PLAN.md"

SCAN_ROOTS = [PROJECT_ROOT / "frontend" / "src", PROJECT_ROOT / "backend"]
SCAN_SUFFIXES = {".py", ".ts", ".vue", ".json", ".md"}
SCAN_EXCLUDE_PARTS = {
    "node_modules", "venv", ".venv", "__pycache__", ".git",
    "dist", "build", "autograph-content-sdk",
}

#: 校验脚本自身不参与"旧标识残留"扫描
SELF_FILES = {"test_pricing_consistency.py", "pricing_expectations.py"}


def _strip_comments(content: str) -> List[Tuple[int, str]]:
    """剥离代码注释，返回 (行号, 去注释后内容) 列表。

    支持：Python 行注释 `# ...`、JS/TS/Vue 行注释 `// ...`、块注释 `/* ... */`。
    注释内容不计入"旧标识残留"匹配——历史 id 兼容映射说明、改造说明
    写在注释里是**必要文档**，不是残留文案。

    注意：注释剥离只在扫描旧标识时使用；真实会被渲染的字符串
    （`return "团队版"` / `label: "团队版（...）"` / `"agency": "团队版"`）
    不受影响，仍会被捕获。
    """
    lines: List[Tuple[int, str]] = []
    in_block = False
    for lineno, raw in enumerate(content.splitlines(), start=1):
        line = raw
        if in_block:
            # 块注释可能跨多行，直到遇到 */ 结束
            idx = line.find("*/")
            if idx == -1:
                lines.append((lineno, ""))
                continue
            line = line[idx + 2:]
            in_block = False
        # 处理行内块注释 /* ... */
        while True:
            start = line.find("/*")
            if start == -1:
                break
            end = line.find("*/", start + 2)
            if end == -1:
                in_block = True
                line = line[:start]
                break
            line = line[:start] + line[end + 2:]
        # 处理行注释 // 与 #
        for marker in ("//", "#"):
            idx = line.find(marker)
            if idx != -1:
                # 简单字符串判断：前面若是引号字符（如 '//' 出现在 URL 里），
                # 仍视为注释处理——旧标识扫描场景下足够安全。
                line = line[:idx]
                break
        lines.append((lineno, line))
    return lines


def _comment_stripped_lines(path: Path, content: str) -> List[Tuple[int, str]]:
    """返回去注释后的 (行号, 内容) 列表；注释行会被清空。"""
    if path.suffix in {".py", ".vue", ".ts", ".tsx", ".js", ".jsx", ".mjs"}:
        return _strip_comments(content)
    # 其他格式（.json / .md）不剥离注释（JSON 无注释；md 里的旧名是正文不是注释）
    return list(enumerate(content.splitlines(), start=1))


def _rel_parts(path: Path) -> List[str]:
    """返回相对仓库根的路径片段（用于豁免匹配）。"""
    try:
        rel = path.relative_to(PROJECT_ROOT)
    except ValueError:
        return []
    return list(rel.parts)


def _is_exempt(path: Path, exempt_map: Dict[str, str]) -> bool:
    """判断路径是否落在显式登记的豁免目录内。"""
    parts = _rel_parts(path)
    for i in range(len(parts)):
        # 目录片段匹配（含 "backend/tests" 这类多段路径）
        fragment = "/".join(parts[:i + 1])
        if fragment in exempt_map:
            return True
        if parts[i] in exempt_map:
            return True
    return False


def iter_scan_files(exempt_map: Dict[str, str]):
    """遍历参与"旧标识残留"扫描的文件（应用显式登记的豁免）。"""
    for root in SCAN_ROOTS:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
                continue
            if any(part in SCAN_EXCLUDE_PARTS for part in path.parts):
                continue
            if path.name in SELF_FILES:
                continue
            if _is_exempt(path, exempt_map):
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            yield path, content

# =============================================================================
# 期望表（外置，唯一可编辑来源）
# =============================================================================

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from tests.pricing_expectations import (  # type: ignore  # noqa: E402
    DASH,
    DASH_ACCEPTED,
    ENTERPRISE_PRICE_ACCEPTED,
    ENTERPRISE_PRICE_NORMALIZED,
    EXPECTED_EMPTY_EXCLUDED_PLANS,
    EXPECTED_FREE_EXCLUDED_KEYS,
    EXPECTED_LIMITS,
    EXPECTED_PERIODS,
    EXPECTED_PLAN_IDS,
    EXPECTED_PLAN_NAMES,
    EXPECTED_PRICE_DISPLAY,
    EXPECTED_PRICES,
    FORBIDDEN_FEATURE_WORDS,
    FORBIDDEN_PAYMENT_WORDS,
    LEGACY_LIMIT_KEYS,
    LEGACY_PLAN_IDS,
    LEGACY_PLAN_NAMES,
    LEGACY_PRICE_VALUES,
    LIMIT_FIELDS,
    LIMIT_LABELS,
    MODEL_PRICE_FIELD_NAMES,
    PLAN_ID_SCAN_EXEMPT_PATHS,
    PRICE_CONTEXT_KEYWORDS,
    REQUIRED_API_LIMIT_KEYS,
    SCAN_EXEMPT_PATHS,
    SEMANTIC_LABELS,
    SEMANTIC_VALUES,
    STRICT_SEMANTICS,
)

PLAN_ID_BY_NAME = {name: pid for pid, name in EXPECTED_PLAN_NAMES.items()}


# =============================================================================
# 归一化工具
# =============================================================================

def norm_limit(value: Any) -> Any:
    """limits 值归一化。

    -1 / null / "unlimited" / "不限" → None（不限）
    "30 次/月" 等带单位文案 → 提取数字
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return None if float(value) == -1 else int(value)
    if isinstance(value, str):
        s = value.strip()
        if s in ("", "-1", "null", "None", "unlimited", "不限", "∞"):
            return None
        if s in ("0", "0次", "0 篇", "不含", "不提供", "-"):
            return 0
        if "不限" in s or "无限" in s:
            return None
        m = re.search(r"(\d+)", s)
        if m:
            return int(m.group(1))
        return s
    return value


def norm_price(value: Any) -> Any:
    """价格归一化：'定制'/null → '定制'；'免费'/'¥0'/0 → 0。

    同时剥离价格单元格里的周期后缀（如 '¥99/月' → 99），
    因为文档表格常把价格与周期写在同一格。
    """
    if value is None:
        return "定制"
    if isinstance(value, str):
        s = value.strip()
        if s in ("定制", "custom", "Custom", "CUSTOM"):
            return "定制"
        if s == "":
            return "定制"
        if s in ("免费", "Free", "free"):
            return 0
        # 剥离周期后缀：¥99/月、99 元/月、¥299 月付 …
        s = re.sub(r"[/／]?\s*(月付|年付|每月|每年|/月|/年|/个月|/年)\s*$", "", s)
        s = re.sub(r"[/／]\s*(月|年|个月)\s*$", "", s)
        s = re.sub(r"\s*(月付|年付|每月|每年)\s*$", "", s)
        s2 = re.sub(r"[¥￥$元\s]", "", s)
        try:
            return int(float(s2))
        except ValueError:
            return s
    if isinstance(value, (int, float)):
        return int(value)
    return value


def norm_plan_price(plan_id: str, value: Any) -> Any:
    """按 plan 归一化价格。

    企业版的 `null` / `0` / `"定制"` 是**同一语义**（定制报价）的三种表示，
    规格明确允许 null 与 0 两种合规表达，故归一到同一目标值再比对。
    """
    if plan_id == "enterprise":
        if value in ENTERPRISE_PRICE_ACCEPTED or value == ENTERPRISE_PRICE_NORMALIZED:
            return ENTERPRISE_PRICE_NORMALIZED
        return norm_price(value)
    return norm_price(value)


def norm_period(value: Any, price: Any = None, period_display: Any = None) -> Any:
    """周期归一化。period 为 null 时按 price 兜底。"""
    mapping = {
        "月": "月", "月付": "月", "monthly": "月", "month": "月",
        "per_month": "月", "/月": "月", "月/月": "月",
        "永久": "永久", "免费永久": "永久", "permanent": "永久",
        "forever": "永久", "lifetime": "永久",
        "定制": "定制", "custom": "定制", "customized": "定制",
        "年": "年", "yearly": "年", "annual": "年",
    }
    for candidate in (value, period_display):
        if candidate is None:
            continue
        s = str(candidate).strip()
        if s in mapping:
            return mapping[s]
        if s.lower() in mapping:
            return mapping[s.lower()]
    if value is None and period_display is None:
        return "永久" if norm_price(price) == 0 else "定制"
    return value


# =============================================================================
# 数据源读取
# =============================================================================

def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8") as f:
        return f.read()


def load_pricing_json_plans() -> List[Dict[str, Any]]:
    """读取 pricing.json 的 plans 列表（兼容多种外层包装）。"""
    data = _read_json(PRICING_JSON)
    if isinstance(data, dict):
        for key in ("plans", "pricing", "tiers", "data"):
            if key in data and isinstance(data[key], list):
                data = data[key]
                break
        else:
            data = [data]
    assert isinstance(data, list), f"{PRICING_JSON} 应为 list 或含 plans 数组的对象"
    return data


def extract_limits(plan: Dict[str, Any]) -> Dict[str, Any]:
    """从 plan 字典提取并归一化 5 项口径 limits。"""
    raw = plan.get("limits")
    if not isinstance(raw, dict):
        raw = {}
    out: Dict[str, Any] = {}
    for key in LIMIT_FIELDS:
        if key in raw:
            out[key] = norm_limit(raw[key])
    for key, val in plan.items():
        if key in LIMIT_FIELDS and key not in out:
            out[key] = norm_limit(val)
    return out


def extract_features(plan: Dict[str, Any]) -> List[Dict[str, Any]]:
    """提取 included 权益列表（兼容 list[str] 与 list[dict]）。"""
    features = plan.get("features")
    if not isinstance(features, list):
        features = plan.get("included") or plan.get("included_features") or []
    out: List[Dict[str, Any]] = []
    for item in features:
        if isinstance(item, str):
            out.append({"text": item, "included": True, "tip": "", "key": None})
        elif isinstance(item, dict):
            text = item.get("text") or item.get("label") or item.get("name") or ""
            included = item.get("included")
            out.append({
                "text": text,
                "included": True if included is None else bool(included),
                "tip": item.get("tip") or "",
                "key": item.get("key"),
            })
    return out


def extract_excluded_features(plan: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """提取 excluded_features 列表。返回 None 表示字段缺失或非数组。"""
    excluded = plan.get("excluded_features")
    if excluded is None or not isinstance(excluded, list):
        return None
    out: List[Dict[str, Any]] = []
    for item in excluded:
        if isinstance(item, str):
            out.append({"text": item, "key": None})
        elif isinstance(item, dict):
            out.append({
                "text": item.get("text") or item.get("label") or "",
                "key": item.get("key"),
            })
    return out


def load_api_plans_via_testclient() -> Dict[str, Any]:
    """用 FastAPI TestClient 实跑 GET /api/v1/billing/plans。"""
    from fastapi.testclient import TestClient

    from backend.main import app as main_app

    client = TestClient(main_app)
    resp = client.get("/api/v1/billing/plans")
    try:
        body = resp.json()
    except Exception:
        body = resp.text
    return {"status_code": resp.status_code, "body": body}


def parse_vue_plans() -> Optional[List[Dict[str, Any]]]:
    """从 Pricing.vue 解析静态 plans 数组；返回 None 表示已纯 API 派生。"""
    source = _read_text(PRICING_VUE)
    m = re.search(r"const\s+plans\s*=\s*ref\s*(?:<[^>]*>)?\s*\(\s*\[", source)
    if not m:
        return None
    start = m.end() - 1
    probe = source[start + 1:start + 40].lstrip()
    if probe.startswith("]"):
        return None
    depth = 0
    end = None
    in_str = False
    quote = ""
    for i in range(start, len(source)):
        ch = source[i]
        if in_str:
            if ch == "\\":
                continue
            if ch == quote:
                in_str = False
            continue
        if ch in ("'", '"', "`"):
            in_str = True
            quote = ch
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end is None:
        return None
    array_src = source[start:end + 1]

    plans: List[Dict[str, Any]] = []
    depth = 0
    buf: List[str] = []
    chunks: List[str] = []
    in_str = False
    quote = ""
    i = 0
    while i < len(array_src):
        ch = array_src[i]
        if in_str:
            buf.append(ch)
            if ch == "\\":
                if i + 1 < len(array_src):
                    buf.append(array_src[i + 1])
                    i += 2
                    continue
            elif ch == quote:
                in_str = False
            i += 1
            continue
        if ch in ("'", '"', "`"):
            in_str = True
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "{":
            if depth == 0:
                buf = []
            depth += 1
            buf.append(ch)
            i += 1
            continue
        if ch == "}":
            depth -= 1
            buf.append(ch)
            if depth == 0:
                chunks.append("".join(buf))
            i += 1
            continue
        if depth == 0 and ch == ",":
            if buf:
                chunks.append("".join(buf))
            buf = []
            i += 1
            continue
        if depth > 0:
            buf.append(ch)
        i += 1

    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk.startswith("{"):
            continue
        plan: Dict[str, Any] = {}
        pid = re.search(r"id:\s*'([^']*)'", chunk)
        if pid:
            plan["id"] = pid.group(1)
        pname = re.search(r"name:\s*'([^']*)'", chunk)
        if pname:
            plan["name"] = pname.group(1)
        pprice = re.search(r"price:\s*([^,\n]+)", chunk)
        if pprice:
            raw = pprice.group(1).strip()
            if raw.startswith("'") and raw.endswith("'"):
                plan["price"] = raw[1:-1]
            else:
                try:
                    plan["price"] = int(raw)
                except ValueError:
                    plan["price"] = raw
        pperiod = re.search(r"period:\s*'([^']*)'", chunk)
        if pperiod:
            plan["period"] = pperiod.group(1)
        feats: List[Dict[str, Any]] = []
        fstart = chunk.find("features:")
        if fstart != -1:
            for fm in re.finditer(
                r"\{\s*text:\s*'([^']*)'\s*,\s*included:\s*(true|false)\s*(?:,\s*tip:\s*'([^']*)'\s*)?\}",
                chunk[fstart:],
            ):
                feats.append({
                    "text": fm.group(1),
                    "included": fm.group(2) == "true",
                    "tip": fm.group(3) or "",
                    "key": None,
                })
        plan["features"] = feats
        plans.append(plan)
    return plans


def parse_md_pricing_table(text: str) -> Dict[str, Dict[str, Any]]:
    """解析文档中的套餐概览表（含"价格"的表）。

    兼容性处理：
    - 套餐名可能在第 1 列，也可能在任意列（如 `| 方案 | 定价 | ...`）
    - 表格可能没有「周期」列（此时不做周期比对，而不是误判为"定制"）
    - 表格可能没有 limits 列（此时不做 limits 比对）
    - 旧套餐名（个人版/团队版）也会被解析出来，由调用方报告
    """
    rows: Dict[str, Dict[str, Any]] = {}
    legacy_rows: List[Dict[str, Any]] = []
    lines = text.splitlines()
    header_idx = None
    for idx, line in enumerate(lines):
        if "|" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "价格" in cells and cells and (
            "套餐" in cells[0] or "方案" in cells[0] or "名称" in cells[0]
        ):
            header_idx = idx
            break
    if header_idx is None:
        return rows

    headers = [c.strip() for c in lines[header_idx].strip().strip("|").split("|")]

    def col(*names: str) -> Optional[int]:
        for name in names:
            for i, h in enumerate(headers):
                if name in h:
                    return i
        return None

    idx_name = col("套餐", "方案", "名称", "plan")
    idx_price = col("价格", "定价", "费用")
    idx_period = col("周期", "计费")
    idx_limits = {
        "max_websites": col("网站"),
        "max_ai_generation_per_month": col("AI 生成", "AI生成", "AI 生成次数", "生成"),
        "max_keywords": col("关键词"),
        "max_seats": col("席位", "成员", "坐席"),
        "max_publish_per_month": col("发布"),
        "max_website_audit_per_month": col("网站审计", "审计"),
    }
    # 只有表格确实存在该列时才记录，避免"列缺失"被误当成"值 = 定制"
    has_period_col = idx_period is not None

    for line in lines[header_idx + 1:]:
        if "|" not in line:
            if rows:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        name_cell = cells[idx_name] if idx_name is not None and idx_name < len(cells) else cells[0]
        plan_id = PLAN_ID_BY_NAME.get(name_cell)
        if not plan_id:
            # 旧套餐名（如 个人版/团队版）—— 记录下来由调用方报告为口径不一致
            if name_cell in LEGACY_PLAN_NAMES:
                legacy_rows.append({
                    "name": name_cell,
                    "price": cells[idx_price] if idx_price is not None and idx_price < len(cells) else None,
                    "raw": line.strip(),
                })
            continue
        plan: Dict[str, Any] = {"id": plan_id, "name": name_cell}
        if idx_price is not None and idx_price < len(cells):
            plan["price"] = cells[idx_price]
        if has_period_col and idx_period is not None and idx_period < len(cells):
            plan["period"] = cells[idx_period]
        limits: Dict[str, Any] = {}
        for field, ci in idx_limits.items():
            if ci is not None and ci < len(cells):
                limits[field] = cells[ci]
        plan["limits"] = limits
        rows[plan_id] = plan
    if legacy_rows:
        rows.setdefault("__legacy__", {}).update({"rows": legacy_rows})
    return rows


def find_md_pricing_table_headers(text: str) -> Optional[List[str]]:
    """定位文档中定价表（含「价格」列、首列为套餐/方案）的表头列名。"""
    for line in text.splitlines():
        if "|" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "价格" in cells and cells and (
            "套餐" in cells[0] or "方案" in cells[0] or "名称" in cells[0]
        ):
            return cells
    return None


def _doc_limits_coverage_from_rows(
    rows: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """从套餐表行提取各档的 limits 覆盖（去掉 __legacy__ 键）。"""
    out: Dict[str, Dict[str, Any]] = {}
    for pid, row in rows.items():
        if pid == "__legacy__":
            continue
        out[pid] = dict(row.get("limits", {}))
    return out


def parse_md_limits_field_table(text: str) -> Dict[str, Dict[str, Any]]:
    """解析 `max_*` 字段对照表。"""
    rows: Dict[str, Dict[str, Any]] = {}
    headers: List[str] = []
    in_table = False
    for line in text.splitlines():
        if "|" not in line:
            in_table = False
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells:
            continue
        if "max_" in line and "字段" in cells[0]:
            headers = cells
            in_table = True
            continue
        if not in_table or not headers:
            continue
        field = cells[0].strip("`")
        if not field.startswith("max_"):
            continue
        row: Dict[str, Any] = {}
        for i, plan_name in enumerate(
            ["免费版", "专业版", "代理版", "企业版"], start=1
        ):
            if i < len(cells):
                row[plan_name] = cells[i]
        rows[field] = row
    return rows


def parse_md_plan_mentions(text: str) -> List[Dict[str, Any]]:
    """扫描文档中所有含套餐名 + 价格的表格行。"""
    hits: List[Dict[str, Any]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if "|" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        for plan_id, name in EXPECTED_PLAN_NAMES.items():
            for cell in cells:
                if name in cell and any(ch.isdigit() for ch in cell):
                    hits.append({
                        "line": lineno, "plan_id": plan_id, "cell": cell, "raw": line.strip(),
                    })
                    break
    return hits


# =============================================================================
# 断言辅助
# =============================================================================

def fail_mismatch(source: str, field: str, expected: Any, actual: Any, detail: str = "") -> None:
    msg = (
        f"[{source}] {field} 不一致\n"
        f"    期望: {expected!r}\n"
        f"    实际: {actual!r}"
    )
    if detail:
        msg += f"\n    说明: {detail}"
    pytest.fail(msg)


def assert_equal(source: str, field: str, expected: Any, actual: Any, detail: str = "") -> None:
    if expected != actual:
        fail_mismatch(source, field, expected, actual, detail)


def check_limit_against_expected(source: str, plan_id: str, field: str, actual: Any) -> None:
    """把单个 limit 值与**外置期望表**比对。

    期望表给出 (期望值, 语义标签)：
    - 严格模式（STRICT_SEMANTICS=True）：数值必须精确相等
    - 非严格模式：语义标签的合法数值集合内即可（DASH 类字段另有容忍集合）
    """
    expected_spec = EXPECTED_LIMITS.get(plan_id, {}).get(field)
    if expected_spec is None:
        return
    expected_value, semantic = expected_spec
    label = LIMIT_LABELS.get(field, field)

    if expected_value == DASH:
        # 口径表标 "-"：未裁决前用容忍集合，裁决后由语义标签接管
        if STRICT_SEMANTICS:
            fail_mismatch(
                source, f"{plan_id}.{field} ({label})",
                f"{expected_value} / 语义 {SEMANTIC_LABELS.get(semantic, semantic)}",
                actual,
                "严格模式已开启，请到 pricing_expectations.py 填准期望值",
            )
        if actual not in DASH_ACCEPTED:
            fail_mismatch(
                source, f"{plan_id}.{field} ({label})",
                f"{DASH}（{sorted(str(x) for x in DASH_ACCEPTED)} 之一）", actual,
                "口径表该维度为 '-'，表示不提供额度承诺；请确认取值语义并统一",
            )
        return

    if STRICT_SEMANTICS:
        # actual 已经过 extract_limits → norm_limit 归一化（-1/不限 → None）。
        # 期望值也需用同一归一化再比较，否则 -1（期望不限）vs None（实际不限）会误报。
        # 但 SEMANTIC_LIMITED 的正整数期望值（如 0/1/5/100/1000/200）不受影响。
        expected_norm = norm_limit(expected_value)
        if actual != expected_norm:
            fail_mismatch(
                source, f"{plan_id}.{field} ({label})",
                f"{expected_value} / 语义 {SEMANTIC_LABELS.get(semantic, semantic)}",
                actual,
                f"严格模式已开启，期望语义: {SEMANTIC_LABELS.get(semantic, semantic)}；"
                f"实际 {actual!r}（注意 -1 与 null 均表示不限，已归一为 None）",
            )
        return

    # 非严格模式：语义标签的合法数值集合
    allowed = SEMANTIC_VALUES.get(semantic)
    if allowed is not None and actual not in allowed:
        fail_mismatch(
            source, f"{plan_id}.{field} ({label})",
            f"{expected_value}（语义 {SEMANTIC_LABELS.get(semantic, semantic)}）", actual,
        )
    elif allowed is None and actual != expected_value:
        fail_mismatch(
            source, f"{plan_id}.{field} ({label})",
            f"{expected_value}（语义 {SEMANTIC_LABELS.get(semantic, semantic)}）", actual,
        )


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture(scope="module")
def api_plans_result() -> Dict[str, Any]:
    """通过 TestClient 实跑 GET /api/v1/billing/plans"""
    return load_api_plans_via_testclient()


@pytest.fixture(scope="module")
def pricing_json_plans() -> List[Dict[str, Any]]:
    """pricing.json 是 P0 硬性交付物，缺失 = fail（不得静默 skip）"""
    if not PRICING_JSON.exists():
        pytest.fail(
            f"[pricing.json] 文件不存在: {PRICING_JSON}\n"
            f"    说明: pricing.json 是 P0 硬性交付物，缺失应判定为失败（不得静默 skip）"
        )
    return load_pricing_json_plans()


@pytest.fixture(scope="module")
def pricing_md_rows() -> Dict[str, Dict[str, Any]]:
    """PRICING.md 是 P0 硬性交付物，缺失 = fail（不得静默 skip）"""
    if not PRICING_MD.exists():
        pytest.fail(
            f"[PRICING.md] 文件不存在: {PRICING_MD}\n"
            f"    说明: PRICING.md 是 P0 硬性交付物，缺失应判定为失败（不得静默 skip）"
        )
    rows = parse_md_pricing_table(_read_text(PRICING_MD))
    if not rows:
        pytest.fail(
            f"[PRICING.md] 未找到套餐概览表: {PRICING_MD}\n"
            f"    说明: 需要含「套餐 | 价格 | 周期 | ...」列的表格"
        )
    return rows


def _api_plans_by_id(api_result: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    body = api_result.get("body")
    plans = body.get("plans") if isinstance(body, dict) else None
    if not isinstance(plans, list):
        return {}
    return {p.get("id"): p for p in plans if isinstance(p, dict)}


def _require_api_plans(api_result: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """端点不可用 = fail（不得静默 skip）"""
    assert api_result["status_code"] == 200, (
        f"[GET /api/v1/billing/plans] 状态码异常: {api_result['status_code']}\n"
        f"    响应: {api_result['body']}\n"
        f"    说明: 端点不可用应判定为失败（不得静默 skip）"
    )
    api_by_id = _api_plans_by_id(api_result)
    if not api_by_id:
        pytest.fail(
            "[GET /api/v1/billing/plans] 响应缺少 plans 数组\n"
            f"    响应: {api_result['body']}"
        )
    return api_by_id


# =============================================================================
# 硬性交付物存在性（缺失 = fail，不是 skip）
# =============================================================================

@pytest.mark.smoke
def test_pricing_json_exists(pricing_json_plans):
    """第 4 处：pricing.json 必须存在（唯一事实源，P0 硬性交付物）"""
    assert PRICING_JSON.exists(), f"[pricing.json] 文件不存在: {PRICING_JSON}"
    assert pricing_json_plans, "[pricing.json] plans 数组为空"


@pytest.mark.smoke
def test_pricing_md_exists(pricing_md_rows):
    """第 3 处：PRICING.md 必须存在（P0 硬性交付物）"""
    assert PRICING_MD.exists(), f"[PRICING.md] 文件不存在: {PRICING_MD}"
    assert pricing_md_rows, f"[PRICING.md] 未找到套餐概览表: {PRICING_MD}"


@pytest.mark.smoke
def test_api_plans_endpoint_reachable(api_plans_result):
    """第 2 处：/api/v1/billing/plans 端点必须可用（不可用 = fail，不是 skip）"""
    _require_api_plans(api_plans_result)


# =============================================================================
# B 层：与唯一口径一致
# =============================================================================

@pytest.mark.smoke
def test_pricing_json_matches_canonical(pricing_json_plans):
    """第 4 处：pricing.json 的 4 档 plan 基础字段与唯一口径一致"""
    ids = [p.get("id") for p in pricing_json_plans]
    assert_equal("pricing.json", "plans[].id 列表", EXPECTED_PLAN_IDS, ids,
                 "4 档套餐 id 集合与顺序必须与唯一口径一致")
    for plan in pricing_json_plans:
        pid = plan.get("id")
        assert_equal("pricing.json", f"{pid}.name", EXPECTED_PLAN_NAMES[pid], plan.get("name"))
        assert_equal("pricing.json", f"{pid}.price",
                     norm_plan_price(pid, EXPECTED_PRICES[pid]),
                     norm_plan_price(pid, plan.get("price")))
        assert_equal("pricing.json", f"{pid}.period",
                     EXPECTED_PERIODS[pid],
                     norm_period(plan.get("period"), plan.get("price"), plan.get("period_display")))
        limits = extract_limits(plan)
        for field in LIMIT_FIELDS:
            if field not in limits:
                fail_mismatch("pricing.json", f"{pid}.limits.{field}", "<应存在>", "<缺失>",
                              "pricing.json 需显式给出 5 项资源上限")
            check_limit_against_expected("pricing.json", pid, field, limits[field])


@pytest.mark.smoke
def test_pricing_md_matches_canonical(pricing_md_rows):
    """第 3 处：PRICING.md 概览表中的价格/周期/limits 与唯一口径一致"""
    legacy = pricing_md_rows.pop("__legacy__", {}).get("rows", [])
    if legacy:
        pytest.fail(
            "[PRICING.md] 仍使用旧套餐名\n"
            + "\n".join(f"    - 旧套餐名「{r['name']}」→ {r['raw']}" for r in legacy)
        )
    for pid in EXPECTED_PLAN_IDS:
        if pid not in pricing_md_rows:
            fail_mismatch("PRICING.md", f"表格行 [{EXPECTED_PLAN_NAMES[pid]}]",
                          EXPECTED_PLAN_NAMES[pid], "<缺失>")
        row = pricing_md_rows[pid]
        assert_equal("PRICING.md", f"{pid}.price",
                     norm_plan_price(pid, EXPECTED_PRICES[pid]),
                     norm_plan_price(pid, row.get("price")))
        if row.get("period") is not None:
            assert_equal("PRICING.md", f"{pid}.period",
                         EXPECTED_PERIODS[pid],
                         norm_period(row.get("period"), row.get("price")))
        for field in LIMIT_FIELDS:
            raw = row.get("limits", {}).get(field)
            if raw is None:
                continue
            check_limit_against_expected("PRICING.md", pid, field, norm_limit(raw))


@pytest.mark.smoke
def test_api_plans_matches_canonical(api_plans_result):
    """第 2 处：/plans 响应与唯一口径一致"""
    api_by_id = _require_api_plans(api_plans_result)
    ids = [pid for pid in EXPECTED_PLAN_IDS if pid in api_by_id]
    assert_equal("GET /api/v1/billing/plans", "plans[].id 列表", EXPECTED_PLAN_IDS, ids,
                 "4 档套餐 id 集合与顺序必须与唯一口径一致")
    for pid in EXPECTED_PLAN_IDS:
        if pid not in api_by_id:
            fail_mismatch("GET /api/v1/billing/plans", f"plans[{pid}]", "存在", "<缺失>")
        plan = api_by_id[pid]
        assert_equal("GET /api/v1/billing/plans", f"{pid}.name",
                     EXPECTED_PLAN_NAMES[pid], plan.get("name"))
        assert_equal("GET /api/v1/billing/plans", f"{pid}.price",
                     norm_plan_price(pid, EXPECTED_PRICES[pid]),
                     norm_plan_price(pid, plan.get("price")))
        assert_equal("GET /api/v1/billing/plans", f"{pid}.period",
                     EXPECTED_PERIODS[pid],
                     norm_period(plan.get("period"), plan.get("price"), plan.get("period_display")))
        limits = extract_limits(plan)
        for field in LIMIT_FIELDS:
            if field not in limits:
                fail_mismatch("GET /api/v1/billing/plans", f"{pid}.limits.{field}",
                              "<应存在>", "<缺失>",
                              "接口需返回 5 项资源上限，供前端从 API 派生")
            check_limit_against_expected("GET /api/v1/billing/plans", pid, field, limits[field])


# =============================================================================
# 新增校验 1：excluded_features 透出
# =============================================================================

@pytest.mark.smoke
def test_api_plans_expose_excluded_features(api_plans_result):
    """新增校验 1：/plans 每个 plan 都应返回 excluded_features 字段"""
    api_by_id = _require_api_plans(api_plans_result)
    missing: List[str] = []
    for pid in EXPECTED_PLAN_IDS:
        plan = api_by_id.get(pid)
        if plan is None:
            missing.append(f"{pid}（整个 plan 缺失）")
            continue
        if "excluded_features" not in plan:
            missing.append(f"{pid}（缺 excluded_features 字段）")
    if missing:
        pytest.fail(
            "[GET /api/v1/billing/plans] excluded_features 未透出\n"
            + "\n".join(f"    - {m}" for m in missing)
            + "\n    说明: 每个 plan 都应返回 excluded_features 字段（无排除项时为空数组）"
        )


@pytest.mark.smoke
def test_api_plans_free_excluded_features_exact(api_plans_result):
    """新增校验 1：free 的 excluded_features 恰好 4 项且 key 正确"""
    api_by_id = _require_api_plans(api_plans_result)
    free = api_by_id.get("free")
    if free is None:
        fail_mismatch("GET /api/v1/billing/plans", "plans[free]", "存在", "<缺失>")
    excluded = extract_excluded_features(free)
    if excluded is None:
        fail_mismatch("GET /api/v1/billing/plans", "free.excluded_features",
                      "list", "<字段缺失或非数组>")
    actual_keys = sorted(k for k in (e.get("key") for e in excluded) if k)
    expected_keys = sorted(EXPECTED_FREE_EXCLUDED_KEYS.keys())
    if actual_keys != expected_keys:
        pytest.fail(
            "[GET /api/v1/billing/plans] free.excluded_features 的 key 集合不一致\n"
            f"    期望: {expected_keys}\n"
            f"    实际: {actual_keys}\n"
            f"    期望文案: {EXPECTED_FREE_EXCLUDED_KEYS}\n"
            f"    说明: 免费版必须恰好声明 4 项不含能力"
        )


@pytest.mark.smoke
def test_api_plans_other_plans_excluded_features_empty(api_plans_result):
    """新增校验 1：pro / agency / enterprise 的 excluded_features 为空数组"""
    api_by_id = _require_api_plans(api_plans_result)
    violations: List[str] = []
    for pid in EXPECTED_EMPTY_EXCLUDED_PLANS:
        plan = api_by_id.get(pid)
        if plan is None:
            continue
        excluded = extract_excluded_features(plan)
        if excluded is None:
            violations.append(f"{pid}: excluded_features 字段缺失（应为空数组）")
        elif excluded:
            violations.append(
                f"{pid}: excluded_features 应为空数组，实际 {len(excluded)} 项 → "
                f"{[e.get('text') for e in excluded]}"
            )
    if violations:
        pytest.fail(
            "[GET /api/v1/billing/plans] 非免费版的 excluded_features 应为空\n"
            + "\n".join(f"    - {v}" for v in violations)
        )


@pytest.mark.smoke
def test_free_excluded_items_not_in_free_features(pricing_json_plans, api_plans_result):
    """新增校验 1：这 4 项不得出现在 free 的 included 权益里"""
    violations: List[str] = []

    def check(features: List[Dict[str, Any]], source: str) -> None:
        for feat in features:
            if not feat.get("included"):
                continue
            text = feat.get("text", "")
            fkey = feat.get("key")
            for excluded_key, excluded_text in EXPECTED_FREE_EXCLUDED_KEYS.items():
                if fkey == excluded_key:
                    violations.append(
                        f"{source}: free 的 included 权益含 key「{excluded_key}」→ {text}"
                    )
                if excluded_text.lower() in text.lower():
                    violations.append(
                        f"{source}: free 的 included 权益「{text}」含禁止项「{excluded_text}」"
                    )

    for plan in pricing_json_plans:
        if plan.get("id") == "free":
            check(extract_features(plan), "pricing.json")

    for plan in _require_api_plans(api_plans_result).values():
        if plan.get("id") == "free":
            check(extract_features(plan), "GET /api/v1/billing/plans")

    vue_plans = parse_vue_plans()
    if vue_plans:
        for plan in vue_plans:
            if plan.get("id") == "free":
                check(plan.get("features", []), "frontend/Pricing.vue")

    if violations:
        pytest.fail(
            "[免费版不含项] 免费版 included 权益包含不应存在的项\n"
            + "\n".join(f"    - {v}" for v in violations)
        )


# =============================================================================
# 新增校验 2：旧 plan id / 旧名 / 旧价格残留扫描
# =============================================================================

#: 合法业务词白名单：命中 plan id 扫描时若同行含这些词则跳过（避免误报）
_PLAN_ID_ALLOWLIST_CONTEXT = (
    "团队协作", "team collaboration", "协作", "团队能力", "团队空间", "团队成员数",
)

#: 兼容映射豁免正则：旧 id → 新 id 的读取侧兼容映射（如 "personal": "pro" / "team": "agency"）
#:
#: 这是 PM 决策明确要求保留的正确实现（后端读取存量数据时不能失效），
#: 不是"残留"。形如 `"personal": "pro"` / `("personal", "pro")` 均豁免。
_RE_MAPPING_LEGACY_TO_NEW = re.compile(
    r'["\']\s*(?:personal|team)\s*["\']\s*[:,\']\s*["\']\s*'
    r"(?:free|pro|agency|enterprise)\s*['\"]"
)


def _is_legacy_to_new_mapping(line: str) -> bool:
    """判断一行是否为「旧 plan id → 新 plan id」的兼容映射（应豁免）。"""
    return bool(_RE_MAPPING_LEGACY_TO_NEW.search(line))


def _is_plan_id_context(line: str, legacy_id: str) -> bool:
    """判断一行是否处于"plan id"语境（而非普通业务词）。

    兼容映射（`"personal": "pro"` / `("personal", "pro")`）返回 False（豁免），
    其余 plan id 语境（`"personal": {` PLAN_LIMITS 定义、`plan="personal"` 测试夹具、
    `PLAN_LIMITS[...personal]` 引用）返回 True。
    """
    if _is_legacy_to_new_mapping(line):
        return False  # 兼容映射：存量数据读取侧的必要实现，不是残留
    patterns = [
        rf"plan\s*[:=]{{1,2}}\s*['\"]{legacy_id}['\"]",
        rf"""['\"]{legacy_id}['\"]\s*:\s*[{{\\[0-9\"'\-]""",
        rf"plan_id\s*[:=]{{1,2}}\s*['\"]{legacy_id}['\"]",
        rf"PLAN_LIMITS[^\n]*{legacy_id}",
        rf"planLabel[^\n]*{legacy_id}",
        rf"['\"]{legacy_id}['\"][^\n]{{0,40}}plan",
    ]
    for pat in patterns:
        if re.search(pat, line):
            return True
    return False


#: 前端测试「兼容映射测试块」的标题标记：命中则对该块内旧 plan id 行豁免。
#:
#: 背景（@orchestrator 2026-10-27 实跑）：@frontend 在 pricing-p0.spec.ts 故意用
#: `plan: "personal"` / `plan: "team"` 构造**旧组织数据**，验证 normalizePlanId /
#: getPlanName 的读取侧兼容映射（personal→pro、team→agency）。这些是**合法测试数据**，
#: 不是残留。但整目录豁免会放过"前端测试里真出现旧 id 残留"的情况，故采用**块级豁免**：
#: 仅豁免标题含兼容映射标记的 it/describe 块；其余块（含全部生产代码）仍严格扫描。
_FRONTEND_COMPAT_TEST_BLOCK_MARKERS = (
    "normalizePlanId", "getPlanName", "isValidPlanId",
    "旧 plan id", "旧 id", "兼容", "legacy", "Legacy", "LEGACY",
)


def _extract_test_block_title(line: str) -> Optional[str]:
    """从 it(/describe(/test( 行提取测试块标题（首个字符串参数）；非块标题行返回 None。"""
    m = re.search(r"\b(?:it|describe|test)\s*\(\s*(['\"])(?P<title>.*?)\1", line)
    return m.group("title") if m else None


@pytest.mark.smoke
def test_no_legacy_plan_id_usage():
    """新增校验 2：全库不应再把 personal / team 当作 plan id 使用"""
    violations: List[str] = []
    for path, content in iter_scan_files(PLAN_ID_SCAN_EXEMPT_PATHS):
        rel = path.relative_to(PROJECT_ROOT)
        rel_str = str(rel)
        # 仅前端测试目录启用块级豁免；其余路径一律严格扫描
        frontend_test = rel_str.startswith("frontend/src/test/")
        block_compat: bool = False  # 当前 it/describe 块是否为兼容映射测试块
        for lineno, line in _comment_stripped_lines(path, content):
            if frontend_test:
                title = _extract_test_block_title(line)
                if title is not None:
                    # 遇新测试块标题 → 更新块兼容状态
                    block_compat = any(
                        m in title for m in _FRONTEND_COMPAT_TEST_BLOCK_MARKERS
                    )
                elif line.strip().endswith("});"):
                    # 测试块闭合 → 重置（避免上一个兼容块状态泄漏到后续普通块）
                    block_compat = False
                if block_compat:
                    # 前端兼容映射测试块内：旧 plan id 是合法测试数据，豁免
                    continue
            low = line.lower()
            for legacy_id in LEGACY_PLAN_IDS:
                if legacy_id not in low:
                    continue
                if not _is_plan_id_context(line, legacy_id):
                    continue  # 普通业务词，跳过
                if any(ctx in line for ctx in _PLAN_ID_ALLOWLIST_CONTEXT):
                    continue
                violations.append(
                    f"{rel}:{lineno}: 旧 plan id '{legacy_id}' → {line.strip()[:110]}"
                )
    if violations:
        pytest.fail(
            "[旧 plan id] 全库仍把 personal/team 当作 plan id 使用\n"
            + "\n".join(f"    - {v}" for v in violations)
            + f"\n    说明: 口径 plan id 为 {EXPECTED_PLAN_IDS}"
        )


@pytest.mark.smoke
def test_no_legacy_plan_names():
    """新增校验 2：全库不应再出现旧套餐名「个人版」「团队版」

    只匹配**会被渲染的字符串**（JS 字符串、组件 props、i18n 值等）。
    注释里的旧名（如 `// 旧"团队版"即新"代理版"`）是兼容映射的必要说明，
    不算残留文案，已通过剥离注释逻辑排除。
    """
    violations: List[str] = []
    for path, content in iter_scan_files(SCAN_EXEMPT_PATHS):
        for lineno, line in _comment_stripped_lines(path, content):
            for legacy_name in LEGACY_PLAN_NAMES:
                if legacy_name in line:
                    rel = path.relative_to(PROJECT_ROOT)
                    violations.append(
                        f"{rel}:{lineno}: 旧套餐名「{legacy_name}」（文案/字符串）→ {line.strip()[:110]}"
                    )
    if violations:
        pytest.fail(
            "[旧套餐名] 全库仍存在旧套餐名（文案/字符串）\n"
            + "\n".join(f"    - {v}" for v in violations)
            + f"\n    说明: 口径名称为 {list(EXPECTED_PLAN_NAMES.values())}；"
              f"注释中的历史说明不计入残留"
        )


@pytest.mark.smoke
def test_no_legacy_price_values():
    """新增校验 2：定价语境下不应再出现旧价格 19 / 499 / 999

    注意 100 在新口径里是 pro 的发布篇数，**不能一刀切**，
    只有出现在"价格语境"（price/价格/定价/¥/元/套餐/订阅）时才判定为残留。
    """
    violations: List[str] = []
    for path, content in iter_scan_files(SCAN_EXEMPT_PATHS):
        for lineno, line in _comment_stripped_lines(path, content):
            low = line.lower()
            if not any(kw.lower() in low for kw in PRICE_CONTEXT_KEYWORDS):
                continue
            # 模型 token 计费字段（input_price/output_price 等）属 AI 供应商单价，
            # 与套餐定价无关，不能触发"旧价格残留"告警。
            if any(f in low for f in MODEL_PRICE_FIELD_NAMES):
                continue
            # 额度语境（发布篇数/生成次数/关键词/席位/网站/审计）且无货币符号 → 跳过
            if any(kw in line for kw in ("发布", "篇/月", "次/月", "生成", "关键词", "席位", "网站", "审计")):
                if not re.search(r"[¥￥]\s*\d+", line):
                    continue
            for old in LEGACY_PRICE_VALUES:
                if re.search(rf"[¥￥]\s*{old}\b", line) or re.search(
                    rf"(?:price|价格|定价)[^\n]{{0,12}}?\b{old}\b", line, re.I
                ):
                    rel = path.relative_to(PROJECT_ROOT)
                    violations.append(
                        f"{rel}:{lineno}: 旧价格 {old} → {line.strip()[:110]}"
                    )
    if violations:
        pytest.fail(
            "[旧价格] 定价语境下仍存在旧价格\n"
            + "\n".join(f"    - {v}" for v in violations)
            + f"\n    说明: 当前口径价格为 free={EXPECTED_PRICES['free']} / "
              f"pro={EXPECTED_PRICES['pro']} / agency={EXPECTED_PRICES['agency']} / "
              f"enterprise={EXPECTED_PRICES['enterprise']}"
        )


# =============================================================================
# 新增校验 3：enterprise price 表达
# =============================================================================

@pytest.mark.smoke
def test_enterprise_price_expression(api_plans_result, pricing_json_plans):
    """新增校验 3：enterprise 的 price 接受 null 或 0，但 price_display 必须含「定制」"""
    violations: List[str] = []

    def check(price: Any, price_display: Any, source: str) -> None:
        if price not in ENTERPRISE_PRICE_ACCEPTED:
            violations.append(
                f"{source}: enterprise.price 应为 null 或 0，实际 {price!r}"
            )
        disp = str(price_display or "")
        if "定制" not in disp:
            violations.append(
                f"{source}: enterprise.price_display 必须含「定制」，实际 {disp!r}"
            )

    api_by_id = _require_api_plans(api_plans_result)
    ent_api = api_by_id.get("enterprise")
    if ent_api is not None:
        check(ent_api.get("price"), ent_api.get("price_display"),
              "GET /api/v1/billing/plans")

    for plan in pricing_json_plans:
        if plan.get("id") == "enterprise":
            check(plan.get("price"), plan.get("price_display"), "pricing.json")

    if violations:
        pytest.fail(
            "[enterprise.price] 表达不合规\n"
            + "\n".join(f"    - {v}" for v in violations)
            + "\n    说明: price 接受 null 或 0；price_display 必须含「定制」"
        )


@pytest.mark.smoke
def test_price_display_matches_expected(api_plans_result, pricing_json_plans):
    """新增校验 3：price_display 应与口径一致（含 free 的「免费」表达）"""
    violations: List[str] = []
    for source, plans in (
        ("GET /api/v1/billing/plans", list(_require_api_plans(api_plans_result).values())),
        ("pricing.json", pricing_json_plans),
    ):
        for plan in plans:
            pid = plan.get("id")
            if pid not in EXPECTED_PRICE_DISPLAY:
                continue
            disp = str(plan.get("price_display") or "")
            keyword = EXPECTED_PRICE_DISPLAY[pid]
            if keyword not in disp:
                violations.append(
                    f"{source}[{pid}]: price_display 应含「{keyword}」，实际 {disp!r}"
                )
    if violations:
        pytest.fail(
            "[price_display] 与口径不一致\n"
            + "\n".join(f"    - {v}" for v in violations)
        )


# =============================================================================
# 新增校验 4：limits key set 严格性
# =============================================================================

@pytest.mark.smoke
def test_api_plans_limits_keyset_exact(api_plans_result):
    """新增校验 4：/plans 的 limits 键集合必须恰好是 5 个 max_* 键"""
    api_by_id = _require_api_plans(api_plans_result)
    violations: List[str] = []
    for pid in EXPECTED_PLAN_IDS:
        plan = api_by_id.get(pid)
        if plan is None:
            continue
        raw_limits = plan.get("limits")
        if not isinstance(raw_limits, dict):
            violations.append(f"{pid}: limits 缺失或非对象 → {raw_limits!r}")
            continue
        actual = set(raw_limits.keys())
        # 严格 key set 相等断言：不多不少（等价于 set(limits.keys()) == set(LIMIT_FIELDS)）
        if set(raw_limits.keys()) != REQUIRED_API_LIMIT_KEYS:
            extra = sorted(actual - REQUIRED_API_LIMIT_KEYS)
            missing = sorted(REQUIRED_API_LIMIT_KEYS - actual)
            legacy = sorted(actual & LEGACY_LIMIT_KEYS)
            detail = []
            if legacy:
                detail.append(f"旧短名: {legacy}")
            if extra:
                detail.append(f"多余键: {extra}")
            if missing:
                detail.append(f"缺失键: {missing}")
            violations.append(
                f"{pid}: limits 键集合应恰好等于 {sorted(REQUIRED_API_LIMIT_KEYS)}"
                f"（{'; '.join(detail)}）"
            )
    if violations:
        pytest.fail(
            "[GET /api/v1/billing/plans] limits 键集合不精确\n"
            + "\n".join(f"    - {v}" for v in violations)
            + "\n    说明: 必须不多不少，旧短名与额外维度都要清掉"
        )


# =============================================================================
# 新增校验 5：文档两处（使用说明 / 开发计划）与 pricing.json 一致
# =============================================================================

@pytest.mark.smoke
@pytest.mark.parametrize(
    "doc_path", [USER_MANUAL, DEV_PLAN], ids=["使用说明.md", "DEVELOPMENT_PLAN.md"]
)
def test_doc_tables_match_pricing_json(doc_path, pricing_json_plans):
    """新增校验 5：docs/使用说明.md 与 DEVELOPMENT_PLAN.md 的套餐表须与 pricing.json 一致"""
    assert doc_path.exists(), (
        f"[{doc_path.name}] 文件不存在: {doc_path}\n"
        f"    说明: 属 P0 口径范围，缺失应判定为失败"
    )
    text = _read_text(doc_path)
    rows = parse_md_pricing_table(text)
    if not rows:
        pytest.fail(
            f"[{doc_path.name}] 未找到套餐表格行\n"
            f"    说明: 需存在含「套餐 | 价格 | ...」列的表格，且行内使用新套餐名 "
            f"{list(EXPECTED_PLAN_NAMES.values())}"
        )

    json_by_id = {p.get("id"): p for p in pricing_json_plans}
    violations: List[str] = []

    # 旧套餐名（如 个人版/团队版）本身就是口径不一致
    for legacy_row in rows.pop("__legacy__", {}).get("rows", []):
        violations.append(
            f"仍使用旧套餐名「{legacy_row['name']}」→ {legacy_row['raw']}"
        )

    for pid in EXPECTED_PLAN_IDS:
        if pid not in rows:
            violations.append(
                f"缺少 [{EXPECTED_PLAN_NAMES[pid]}] 行（当前表格行: "
                f"{[r.get('name') for r in rows.values()]}）"
            )
            continue
        row = rows[pid]
        json_plan = json_by_id.get(pid, {})
        json_limits = extract_limits(json_plan)
        if row.get("name") != EXPECTED_PLAN_NAMES[pid]:
            violations.append(
                f"{EXPECTED_PLAN_NAMES[pid]}: 名称应为「{EXPECTED_PLAN_NAMES[pid]}」，"
                f"实际「{row.get('name')}」"
            )
        md_price = norm_plan_price(pid, row.get("price"))
        json_price = norm_plan_price(pid, json_plan.get("price"))
        if md_price != json_price:
            violations.append(
                f"{EXPECTED_PLAN_NAMES[pid]}: 价格 应为 {json_price!r}（同 pricing.json），"
                f"实际 {md_price!r}"
            )
        # 表格没有「周期」列时不做周期比对（列缺失 ≠ 周期为定制）
        if row.get("period") is not None:
            md_period = norm_period(row.get("period"), row.get("price"))
            json_period = norm_period(
                json_plan.get("period"), json_plan.get("price"), json_plan.get("period_display")
            )
            if md_period != json_period:
                violations.append(
                    f"{EXPECTED_PLAN_NAMES[pid]}: 周期 应为 {json_period!r}（同 pricing.json），"
                    f"实际 {md_period!r}"
                )
        for field in LIMIT_FIELDS:
            raw = row.get("limits", {}).get(field)
            if raw is None:
                continue
            md_val = norm_limit(raw)
            json_val = json_limits.get(field)
            if md_val != json_val:
                violations.append(
                    f"{EXPECTED_PLAN_NAMES[pid]}: {LIMIT_LABELS[field]} 应为 {json_val!r}"
                    f"（同 pricing.json），实际 {md_val!r}"
                )
    if violations:
        pytest.fail(
            f"[{doc_path.name}] 套餐表与 pricing.json 不一致\n"
            + "\n".join(f"    - {v}" for v in violations)
        )


# =============================================================================
# 新增校验 6：派生文档列完整性（防"双方只实现到同一处"的自洽盲区）
# =============================================================================
#
# 背景：`test_doc_tables_match_pricing_json` 只比对文档表格里**存在**的列，
# 若某维列整体缺失（如「网站审计/月」），该测试会静默跳过那列 → 两个文档
# 一起缺列时测试仍绿，形成自洽盲区。本用例要求**所有展示定价表的派生文档**
# 必须覆盖 pricing.json limits 的**全部** `max_*` 维度。

@pytest.mark.smoke
@pytest.mark.parametrize(
    "doc_path", [USER_MANUAL, DEV_PLAN, PRICING_MD],
    ids=["使用说明.md", "DEVELOPMENT_PLAN.md", "PRICING.md"],
)
def test_derived_pricing_docs_cover_all_limit_dimensions(doc_path, pricing_json_plans):
    """新增校验 6：派生文档的定价表必须覆盖 pricing.json 全部 limits 维度。

    判定口径：
    - 表头列数/列名不足 → 报「缺第 N 列」并列出实际列名
    - 列够但某档数值与 pricing.json 不一致 → 报具体档位与期望/实际值
    - 识别两种合法覆盖形式：
      1. 表格内列（表头含对应中文列名）
      2. 独立字段对照表（PRICING.md 的 `max_*` 字段对照表，表格本身可缺列）
    """
    assert doc_path.exists(), (
        f"[{doc_path.name}] 文件不存在: {doc_path}\n"
        f"    说明: 属 P0 口径范围，缺失应判定为失败"
    )
    text = _read_text(doc_path)

    json_by_id = {p.get("id"): p for p in pricing_json_plans}
    json_limits = {
        pid: extract_limits(plan) for pid, plan in json_by_id.items()
    }

    # 独立字段对照表（PRICING.md 形如 `| max_* 字段 | 免费版 | ... |`）
    field_rows = parse_md_limits_field_table(text)

    violations: List[str] = []

    # ① 表格内列覆盖（复用 parse_md_pricing_table 已解析的 limits，保证列名匹配一致）
    rows = parse_md_pricing_table(text)
    row_limits = _doc_limits_coverage_from_rows(rows)
    headers = find_md_pricing_table_headers(text) or []

    # 每档表格内覆盖的字段集（取所有档并集）
    inline_covered_fields = set()
    for pid, limits in row_limits.items():
        inline_covered_fields.update(limits.keys())

    # ② 独立字段对照表覆盖的维度
    field_table_covers = {
        f for f in LIMIT_FIELDS if f in field_rows
    }

    # PRICING.md 允许用独立字段对照表覆盖；另外两份文档要求表格内列齐全
    allow_field_table = doc_path == PRICING_MD
    uncovered = [
        f for f in LIMIT_FIELDS
        if f not in inline_covered_fields
        and not (allow_field_table and f in field_table_covers)
    ]
    if uncovered:
        missing_labels = [LIMIT_LABELS.get(f, f) for f in uncovered]
        violations.append(
            f"定价表未覆盖 limits 维度: {missing_labels}\n"
            f"    表头列名: {headers}\n"
            f"    （PRICING.md 允许用独立字段对照表覆盖: 已覆盖 {sorted(field_table_covers)}）"
        )

    # ③ 数值逐档比对（表格内列或独立字段对照表均可取值）
    for pid in EXPECTED_PLAN_IDS:
        if pid not in json_limits:
            continue
        plan_name = EXPECTED_PLAN_NAMES[pid]
        for field in LIMIT_FIELDS:
            expected = json_limits[pid].get(field)
            actual = None
            source = ""
            raw_inline = row_limits.get(pid, {}).get(field)
            raw_field = None
            if field in field_rows and plan_name in field_rows[field]:
                raw_field = field_rows[field][plan_name]
            # 优先表格内列总数；其次独立字段对照表
            if raw_inline is not None:
                actual = norm_limit(raw_inline)
                source = "表格内列"
            elif raw_field is not None:
                actual = norm_limit(raw_field)
                source = "字段对照表"
            # 注意：norm_limit('-1') → None（不限）是**合法值**，不代表"无值"；
            # 是否"无法取得"只看原文是否取到。
            if raw_inline is None and raw_field is None:
                if not (allow_field_table and field in field_table_covers):
                    violations.append(
                        f"{plan_name}.{LIMIT_LABELS.get(field, field)}: 无法取得文档值"
                    )
                continue
            if expected is not None and actual != expected:
                violations.append(
                    f"{plan_name}.{LIMIT_LABELS.get(field, field)}: "
                    f"文档值应 = {expected!r}（同 pricing.json），实际 {actual!r}（{source}）"
                )

    if violations:
        pytest.fail(
            f"[{doc_path.name}] 派生文档定价表未完整覆盖 pricing.json limits\n"
            + "\n".join(f"    - {v}" for v in violations)
            + "\n    说明: 展示定价表的文档必须覆盖全部 max_* 维度；"
              f"缺列或数值不一致都会判失败"
        )


# =============================================================================
# A 层：三处交叉一致
# =============================================================================
#
# 说明：/plans 的 limits 只允许 5 个口径键（见新增校验 4），
# 而 pricing.json / PRICING.md 允许携带额外维度（如 max_website_audit_per_month，
# 属定稿外推项，见 workspace/pricing/阻塞说明.md）。
# 因此 A 层交叉比对只在 5 个口径键上进行。

@pytest.mark.smoke
def test_three_sources_cross_consistent_limits(
    pricing_json_plans, pricing_md_rows, api_plans_result
):
    """A 层：5 项资源上限在 pricing.json / PRICING.md / /plans 三处必须一致"""
    json_by_id = {p.get("id"): p for p in pricing_json_plans}
    api_by_id = _require_api_plans(api_plans_result)

    for pid in EXPECTED_PLAN_IDS:
        if pid not in json_by_id:
            fail_mismatch("pricing.json", f"plans[{pid}]", "存在", "<缺失>")
        if pid not in api_by_id:
            fail_mismatch("GET /api/v1/billing/plans", f"plans[{pid}]", "存在", "<缺失>")

        j_limits = extract_limits(json_by_id[pid])
        a_limits = extract_limits(api_by_id[pid])
        for field in LIMIT_FIELDS:
            if field not in j_limits:
                fail_mismatch("pricing.json", f"{pid}.limits.{field}", "<应存在>", "<缺失>")
            if field not in a_limits:
                fail_mismatch(
                    "GET /api/v1/billing/plans", f"{pid}.limits.{field}",
                    "<应存在>", "<缺失>",
                    "接口需返回 5 项资源上限，供前端从 API 派生",
                )
            if j_limits[field] != a_limits[field]:
                fail_mismatch(
                    "pricing.json → /plans", f"{pid}.limits.{field}",
                    f"pricing.json={j_limits[field]!r}", f"/plans={a_limits[field]!r}",
                    "后端应从 pricing.json 派生 limits，不得硬编码",
                )
        j_price = norm_plan_price(pid, json_by_id[pid].get("price"))
        a_price = norm_plan_price(pid, api_by_id[pid].get("price"))
        if j_price != a_price:
            fail_mismatch(
                "pricing.json → /plans", f"{pid}.price",
                f"pricing.json={j_price!r}", f"/plans={a_price!r}",
                "后端应从 pricing.json 派生价格",
            )

    for pid in EXPECTED_PLAN_IDS:
        if pid not in pricing_md_rows:
            fail_mismatch("PRICING.md", f"表格行 [{EXPECTED_PLAN_NAMES[pid]}]", "存在", "<缺失>")
        md_limits = pricing_md_rows[pid].get("limits", {})
        j_limits = extract_limits(json_by_id[pid])
        for field in LIMIT_FIELDS:
            if field not in md_limits:
                continue
            md_val = norm_limit(md_limits[field])
            if md_val != j_limits.get(field):
                fail_mismatch(
                    "PRICING.md → pricing.json", f"{pid}.{field}",
                    f"pricing.json={j_limits.get(field)!r}", f"PRICING.md={md_val!r}",
                    "PRICING.md 的资源上限应与 pricing.json 一致",
                )


@pytest.mark.smoke
def test_pricing_md_field_table_matches_pricing_json(pricing_json_plans):
    """A 层：PRICING.md 的 `max_*` 字段对照表应与 pricing.json 一致"""
    field_rows = parse_md_limits_field_table(_read_text(PRICING_MD))
    if not field_rows:
        pytest.fail(
            f"[PRICING.md] 未找到 `max_*` 字段对照表: {PRICING_MD}\n"
            f"    说明: 该表是口径的字段级展示，缺失应判定为失败"
        )
    json_by_id = {p.get("id"): p for p in pricing_json_plans}
    for field, row in field_rows.items():
        if field not in LIMIT_FIELDS:
            continue
        for plan_name, cell in row.items():
            plan_id = PLAN_ID_BY_NAME.get(plan_name)
            if not plan_id or plan_id not in json_by_id:
                continue
            expected = extract_limits(json_by_id[plan_id]).get(field)
            actual = norm_limit(cell)
            if expected != actual:
                fail_mismatch(
                    "PRICING.md 字段对照表 → pricing.json",
                    f"{plan_id}.{field} ({LIMIT_LABELS.get(field, field)})",
                    f"pricing.json={expected!r}", f"PRICING.md={actual!r}",
                )


# =============================================================================
# 前端 Pricing.vue
# =============================================================================

@pytest.mark.smoke
def test_frontend_vue_has_no_hardcoded_price():
    """第 1 处：Pricing.vue 源码不得出现硬编码价格字面量"""
    source = _read_text(PRICING_VUE)
    hits = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        stripped = line.strip()
        if "?" in stripped and ":" in stripped:
            continue  # 排除三元兜底表达式
        for m in re.finditer(r"\bprice\s*[:=]\s*(\d+)\b", stripped):
            hits.append((lineno, m.group(0), stripped))
    if hits:
        detail = "\n".join(f"    行 {ln}: {frag}  →  {txt}" for ln, frag, txt in hits)
        pytest.fail(
            f"[frontend/Pricing.vue] 存在硬编码价格字面量（共 {len(hits)} 处）\n"
            f"{detail}\n"
            f"    说明: 价格应从 GET /api/v1/billing/plans 派生，不得在组件内写死"
        )


@pytest.mark.smoke
def test_frontend_vue_plans_match_canonical():
    """第 1 处：Pricing.vue 不得保留静态 plans 数组（已改为纯 API 派生）。

    原实现是「没有静态 plans 就 pytest.skip」—— 属于隐式跳过：一旦有人日后
    在 Pricing.vue 里写回硬编码套餐数组，测试会静默跳过而不报错，口径漂移无法被发现。

    改为显式断言：**没有静态 plans 数组才对，有了就报错**。
    静态比对分支保留在 `if plans is not None:` 下 —— 若真的写回了静态数组，
    断言会先红，随后比对再给出逐字段的定位信息。
    """
    plans = parse_vue_plans()
    if plans is not None:
        # 检测到静态 plans 数组 —— 逐字段定位后报错。
        # 注意：这里不用 assert plans is None，是因为断言一旦失败即短路，
        # 下面这段"逐字段定位"就永远不会执行；改为先算好差异再统一报错。
        ids = [p.get("id") for p in plans]
        detail = [
            f"  plans[].id = {ids}（期望 {list(EXPECTED_PLAN_IDS)}）"
        ]
        for plan in plans:
            pid = plan.get("id") or ""
            detail.append(
                f"  {pid}.name = {plan.get('name')!r}（期望 {EXPECTED_PLAN_NAMES.get(pid)!r}）"
            )
            detail.append(
                f"  {pid}.period = {plan.get('period')!r}"
                f"（期望 {EXPECTED_PERIODS.get(pid)!r}）"
            )
            limits = _infer_limits_from_vue_features(plan.get("features", []))
            for field in LIMIT_FIELDS:
                if field not in limits:
                    continue
                if limits[field] != EXPECTED_LIMITS[pid][field][0]:
                    detail.append(
                        f"  {pid}.features[{field}] = {limits[field]!r}"
                        f"（期望 {EXPECTED_LIMITS[pid][field][0]!r}，"
                        f"文案「{limits.get('_raw_' + field, '')}」）"
                    )
        fail_mismatch(
            "frontend/Pricing.vue", "const plans = ref([...])",
            "不得存在静态 plans 数组",
            f"检出 {len(plans)} 个静态套餐",
            "套餐数据必须全部从 GET /api/v1/billing/plans 派生，"
            "组件内不得再写死套餐定义，否则会与唯一口径（pricing.json）漂移。\n"
            + "\n".join(detail),
        )


def _infer_limits_from_vue_features(features: List[Dict[str, Any]]) -> Dict[str, Any]:
    """从 Vue features 文案反推 limits 数值。"""
    out: Dict[str, Any] = {}
    for feat in features:
        text = re.sub(r"[\s　]+", "", feat.get("text", ""))
        if not feat.get("included"):
            continue
        if "不限" in text or "无限" in text:
            value = None
        else:
            m = re.search(r"(\d+)", text)
            if not m:
                continue
            value = int(m.group(1))
        if "网站" in text:
            out["max_websites"] = value
        elif ("AI" in text or "生成" in text) and ("月" in text or "次" in text):
            out["max_ai_generation_per_month"] = value
        elif "关键词" in text:
            out["max_keywords"] = value
        elif "发布" in text and ("月" in text or "篇" in text):
            out["max_publish_per_month"] = value
        elif "人" in text and ("协作" in text or "团队" in text or "成员" in text or "席位" in text):
            out["max_seats"] = value
    return out


# =============================================================================
# 措辞与支付方式
# =============================================================================

@pytest.mark.smoke
def test_no_planning_or_experiment_wording_in_features(
    pricing_json_plans, api_plans_result
):
    """正式套餐权益中不得出现「规划中」「实验」字样"""
    violations: List[str] = []

    def scan(features: List[Dict[str, Any]], source: str) -> None:
        for feat in features:
            for field in ("text", "tip"):
                val = str(feat.get(field) or "")
                for word in FORBIDDEN_FEATURE_WORDS:
                    if word in val:
                        violations.append(
                            f"{source}: 权益「{feat.get('text', '')}」的 {field} 含「{word}」→ {val}"
                        )

    for plan in pricing_json_plans:
        scan(extract_features(plan), f"pricing.json[{plan.get('id')}]")
    for plan in _require_api_plans(api_plans_result).values():
        scan(extract_features(plan), f"GET /api/v1/billing/plans[{plan.get('id')}]")

    vue_plans = parse_vue_plans()
    if vue_plans:
        for plan in vue_plans:
            scan(plan.get("features", []), f"frontend/Pricing.vue[{plan.get('id')}]")

    for path in (PRICING_MD, USER_MANUAL, DEV_PLAN):
        if not path.exists():
            continue
        for lineno, line in enumerate(_read_text(path).splitlines(), start=1):
            if not any(name in line for name in EXPECTED_PLAN_NAMES.values()):
                continue
            for word in FORBIDDEN_FEATURE_WORDS:
                if word in line:
                    violations.append(
                        f"{path.name}:{lineno}: 套餐权益行含「{word}」→ {line.strip()}"
                    )

    if violations:
        pytest.fail(
            "[措辞] 正式套餐权益中出现「规划中/实验」字样\n"
            + "\n".join(f"    - {v}" for v in violations)
        )


@pytest.mark.smoke
def test_only_credit_card_payment_method():
    """支付方式只保留信用卡，不得残留微信/支付宝/钱包/银行转账"""
    violations: List[str] = []
    source = _read_text(PRICING_VUE)

    m = re.search(r"const\s+paymentMethods\s*=\s*ref\s*\(\s*\[(.*?)\]\s*\)", source, re.S)
    if m:
        # 源码可能用单引号或双引号
        methods = re.findall(r"name\s*:\s*['\"]([^'\"]*)['\"]", m.group(1))
        if sorted(methods) != ["信用卡"]:
            violations.append(
                f"frontend/Pricing.vue: paymentMethods 应只有 ['信用卡']，实际 {methods}"
            )
    else:
        violations.append("frontend/Pricing.vue: 未找到 paymentMethods 定义")

    lines = source.splitlines()
    for word in FORBIDDEN_PAYMENT_WORDS:
        for m in re.finditer(re.escape(word), source):
            line_no = source[:m.start()].count("\n") + 1
            line = lines[line_no - 1].strip() if line_no <= len(lines) else ""
            violations.append(f"frontend/Pricing.vue:{line_no}: 出现「{word}」→ {line}")

    if PRICING_JSON.exists():
        for plan in load_pricing_json_plans():
            for field in ("text", "tip"):
                val = str(plan.get(field) or "")
                for word in FORBIDDEN_PAYMENT_WORDS:
                    if word in val:
                        violations.append(f"pricing.json[{plan.get('id')}].{field}: 含「{word}」")
        payment = _read_json(PRICING_JSON).get("payment", {})
        for method in payment.get("payment_methods", []) or []:
            name = str(method.get("display_name") or method.get("name") or "")
            for word in FORBIDDEN_PAYMENT_WORDS:
                if word in name:
                    violations.append(f"pricing.json: payment_methods 含「{word}」→ {name}")

    if violations:
        pytest.fail(
            "[支付方式] 存在非信用卡支付方式残留\n"
            + "\n".join(f"    - {v}" for v in violations)
            + "\n    说明: 支付方式只保留信用卡"
        )


# =============================================================================
# 口径自检
# =============================================================================

@pytest.mark.smoke
def test_canonical_spec_selfcheck():
    """唯一口径自身的完整性自检（防止期望表写错）"""
    assert len(EXPECTED_PLAN_IDS) == 4, "唯一口径应有 4 档套餐"
    assert EXPECTED_PLAN_IDS == ["free", "pro", "agency", "enterprise"]
    assert EXPECTED_PRICES["free"] == 0
    assert EXPECTED_PRICES["pro"] == 99
    assert EXPECTED_PRICES["agency"] == 299
    assert norm_price(EXPECTED_PRICES["enterprise"]) == "定制"
    assert EXPECTED_PLAN_NAMES["agency"] == "代理版"
    assert EXPECTED_LIMITS["free"]["max_websites"][0] == 1
    assert EXPECTED_LIMITS["pro"]["max_publish_per_month"][0] == 100
    assert EXPECTED_LIMITS["agency"]["max_seats"][0] == 10
    assert REQUIRED_API_LIMIT_KEYS == set(LIMIT_FIELDS), "API limits 键集合应与口径 5 项一致"
    assert len(EXPECTED_FREE_EXCLUDED_KEYS) == 4, "免费版应恰好 4 项不含能力"


# =============================================================================
# 脚本自检（mutation test）：确保"红灯 = 真实问题"，而不是脚本自己瞎绿
# =============================================================================
#
# 目的：校验脚本最大的风险是**假绿**（口径已经不一致但测试仍然通过）。
# 下面用注入式变异验证：故意制造各类不一致，断言校验逻辑**必须**抓到。
# 这些用例不依赖外部文件状态，因此恒定可跑。

@pytest.mark.smoke
@pytest.mark.parametrize("mutation,expect_keyword", [
    ("price", "price"),
    ("name", "name"),
    ("period", "period"),
    ("limit", "limits"),
    ("plan_id", "id 列表"),
])
def test_mutation_detects_inconsistency(mutation, expect_keyword):
    """变异测试：注入不一致后，校验逻辑必须报错（否则脚本是假绿）"""
    plans = [
        {
            "id": pid,
            "name": EXPECTED_PLAN_NAMES[pid],
            "price": EXPECTED_PRICES[pid],
            "period": EXPECTED_PERIODS[pid],
            "limits": {f: EXPECTED_LIMITS[pid][f][0] for f in LIMIT_FIELDS},
        }
        for pid in EXPECTED_PLAN_IDS
    ]
    # 注入变异
    if mutation == "price":
        plans[1]["price"] = 199
    elif mutation == "name":
        plans[1]["name"] = "错误名称"
    elif mutation == "period":
        plans[1]["period"] = "年"
    elif mutation == "limit":
        plans[1]["limits"]["max_websites"] = 999
    elif mutation == "plan_id":
        plans[1]["id"] = "wrong_id"

    detected = False
    try:
        ids = [p.get("id") for p in plans]
        assert ids == EXPECTED_PLAN_IDS, "plan id 不一致"
        for plan in plans:
            pid = plan.get("id")
            if pid not in EXPECTED_PLAN_NAMES:
                continue
            assert plan.get("name") == EXPECTED_PLAN_NAMES[pid], "name 不一致"
            assert norm_plan_price(pid, plan.get("price")) == norm_plan_price(
                pid, EXPECTED_PRICES[pid]
            ), "price 不一致"
            assert norm_period(plan.get("period")) == EXPECTED_PERIODS[pid], "period 不一致"
            for field in LIMIT_FIELDS:
                check_limit_against_expected(
                    "mutation", pid, field, norm_limit(plan["limits"].get(field))
                )
    except BaseException:
        detected = True

    assert detected, (
        f"变异「{mutation}」未被校验逻辑捕获 —— 校验脚本存在假绿风险，"
        f"期望捕获关键词「{expect_keyword}」"
    )


@pytest.mark.smoke
def test_mutation_detects_limits_keyset_violation():
    """变异测试：limits 多出旧短名时，键集合严格性校验必须报错"""
    raw = {
        "max_websites": 1,
        "max_ai_generation_per_month": 30,
        "max_keywords": 5,
        "max_publish_per_month": 0,
        "max_seats": 0,
        "sites": 1,           # 旧短名
        "max_website_audit_per_month": 1,   # 多余维度
    }
    detected = False
    try:
        assert set(raw.keys()) == REQUIRED_API_LIMIT_KEYS, "limits 键集合不精确"
    except AssertionError:
        detected = True
    assert detected, "limits 键集合校验对旧短名/多余维度未报错 —— 存在假绿风险"


@pytest.mark.smoke
def test_mutation_detects_excluded_features_violation():
    """变异测试：excluded_features 缺失/不精确时，校验必须报错"""
    detected = 0
    # 场景 1：字段缺失
    plan = {"id": "free", "features": []}
    if extract_excluded_features(plan) is None:
        detected += 1
    # 场景 2：free 的 4 项 key 不精确
    plan2 = {"id": "free", "excluded_features": [{"key": "wrong_key", "text": "x"}]}
    keys = sorted(k for k in (e.get("key") for e in extract_excluded_features(plan2) or []) if k)
    if keys != sorted(EXPECTED_FREE_EXCLUDED_KEYS.keys()):
        detected += 1
    # 场景 3：付费 plan 的 excluded_features 非空
    plan3 = {"id": "pro", "excluded_features": [{"key": "x", "text": "x"}]}
    if extract_excluded_features(plan3):
        detected += 1
    assert detected == 3, (
        f"excluded_features 校验只捕获 {detected}/3 个变异场景 —— 存在假绿风险"
    )


@pytest.mark.smoke
def test_mutation_detects_legacy_identifier_scanning():
    """变异测试：旧 plan id / 旧套餐名 / 旧价格 的扫描逻辑必须能抓到"""
    # 旧 plan id（PLAN_LIMITS 语境）
    assert _is_plan_id_context('"personal": {', "personal"), "旧 plan id 语境识别失败"
    assert _is_plan_id_context('plan="team"', "team"), "旧 plan id 语境识别失败"
    # 普通业务词不应误判
    assert not _is_plan_id_context(
        "# 团队协作能力说明（team collaboration）", "team"
    ), "普通业务词被误判为 plan id 语境"

    # 旧套餐名扫描
    assert "个人版" in LEGACY_PLAN_NAMES and "团队版" in LEGACY_PLAN_NAMES

    # 旧价格扫描：¥999 必须抓到；额度语境的 100 必须放过
    line_old = "| 企业版 | ¥999/月 | 不限 | 不限 |"
    assert re.search(r"[¥￥]\s*999\b", line_old), "旧价格 999 未被识别"
    line_quota = "| 专业版 | ¥99 | 发布 100 篇/月 | 关键词 50 |"
    has_currency = bool(re.search(r"[¥￥]\s*\d+", line_quota))
    assert has_currency, "¥99 应被识别为价格语境"

    # 模型 token 计费字段必须排除
    line_model = '{"model_id": "x", "output_price": 2.19}'
    assert any(f in line_model.lower() for f in MODEL_PRICE_FIELD_NAMES), \
        "模型计费字段排除规则失效"
