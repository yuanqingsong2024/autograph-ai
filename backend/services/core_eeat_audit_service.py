"""CORE-EEAT 发布审计服务（content-quality-auditor v20.2.0 钉死副本）。

契约来源：`workspace/t_99b14441/architecture-core-eeat-接入方案.md` §4-§9。

硬约束（ADR-004 / 验收 B，测试固化）：
1. **唯一分数来源** = vendored `rubric-score.py` 子进程 stdout 的 JSON；本模块
   不存在任何默认分、兜底分或启发式分。`score_state` 原样透传，不由本系统推导。
2. 缺 scorer / 缺 runtime / 子进程超时或非零退出 / 输出非 JSON ⇒ 只产出
   `score_state=NOT_SCORED`、`status=BLOCKED`、`verdict=UNDECIDED`，**不出现**
   `raw_score` / `final_score` 键，并带 `runtime_error`。
3. scorer 正常但覆盖不完整 ⇒ 透传 scorer 的 `NOT_SCORED`（`NEEDS_INPUT/UNDECIDED`
   或 `DONE/BLOCK`）；此时同样不出现分数键。
4. 原四门 `gates` 概不修改；`core_eeat` 作为**独立字段**并入 `quality_report`。
   只有 `verdict == "BLOCK"` 才联动 `overall_passed=false`（§7.1 判定表）。

判定口径（代码即文档，测试固化）：
- 原四门任一失败 ⇒ `overall_passed=false`，CORE-EEAT=SHIP 也不得放行；
- CORE-EEAT=BLOCK（已核实 ≥2 个否决）⇒ `overall_passed=false` +
  `error_code=GEO_CORE_EEAT_BLOCKED`；
- CORE-EEAT=FIX（需修改或仅 1 个否决；一票封顶 final=min(raw,59)）⇒ **不**置
  `overall_passed=false`（允许送审），但必须带修复项，且不得自动批准/发布；
- CORE-EEAT=UNDECIDED / 证据缺失 ⇒ **不算失败**、不出分、**不得当 SHIP**：
  不置 `overall_passed=false`，送审默认放行，但无任何「通过」断言。
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Protocol

logger = logging.getLogger(__name__)

# 钉死上游版本与许可证（与 vendored MANIFEST.sha256 同源，不随运行时变化）
UPSTREAM_VERSION = "20.2.0"
LICENSE_ID = "Apache-2.0"
CATALOG_VERSION = "20.2.0"
SCHEMA_VERSION = "3.0"
FRAMEWORK = "CORE-EEAT"

VENDOR_DIR_NAME = "aaron-marketing-skills-v20.2.0"
SCORER_TIMEOUT_SECONDS = 30

# 否决项白名单（上游 framework-catalog.json veto_items + T04 conditional veto）
VETO_ITEM_IDS = ("C01", "R10", "T04")
# veto 全称前缀（对外字段限定 CORE-EEAT-C01 / CORE-EEAT-R10 / CORE-EEAT-T04）
VETO_ID_PREFIX = "CORE-EEAT-"

# 8 维度 × 10 项 = 80 项（上游 catalog dimensions 的 item_prefix/item_count）
DIMENSION_SPECS = (
    ("C", "Content", 10),
    ("O", "Organization", 10),
    ("R", "Research", 10),
    ("E", "Exclusivity", 10),
    ("Exp", "Experience", 10),
    ("Ept", "Expertise", 10),
    ("A", "Authority", 10),
    ("T", "Trust", 10),
)

# content_type → profile（上游 catalog profiles.context_equals）；无法安全推断时
# 落 blog-post（方案 §9.2：不得「挑分高的 profile」）
DEFAULT_PROFILE = "blog-post"
PROFILE_BY_CONTENT_TYPE = {
    "product-review": "product-review",
    "how-to-guide": "how-to-guide",
    "comparison": "comparison",
    "landing-page": "landing-page",
    "blog-post": "blog-post",
    "faq-page": "faq-page",
    "alternative": "alternative",
    "best-of": "best-of",
    "testimonial": "testimonial",
}

VALID_VERDICTS = {"SHIP", "FIX", "BLOCK", "UNDECIDED"}
VALID_STATUSES = {"DONE", "DONE_WITH_CONCERNS", "NEEDS_INPUT", "BLOCKED"}
VALID_SCORE_STATES = {"SCORED", "NOT_SCORED"}

# runtime 可用性探测的必需文件（前两项是 runbook §7 fail-closed 最低要求）
REQUIRED_VENDOR_FILES = (
    "scripts/rubric-score.py",
    "references/framework-catalog.json",
    "references/audit-run.schema.json",
    "LICENSE",
    "seo-geo/tune/content-quality-auditor/SKILL.md",
)


class CoreEeaTRuntimeUnavailable(RuntimeError):
    """审计运行时不可用（缺 scorer / 缺 vendor / 子进程异常 / 观察层不可用）。

    语义等同方案 §5.2 情形 #3：审计**根本没执行**，不得扣配额、不得编造分数。
    """


class CoreEeaTObservationProvider(Protocol):
    """80 项观察提供者协议（生产为 LLM 适配器，测试可注入 fake）。"""

    def observe(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        """返回 80 项观察 `[{id, state, reason, evidence?}]`。"""
        ...


def all_item_ids() -> list[str]:
    """返回 CORE-EEAT 全部 80 项 ID（C01..C10 / O01..O10 / ... / T01..T10）。"""
    ids: list[str] = []
    for prefix, _name, count in DIMENSION_SPECS:
        ids.extend(f"{prefix}{index:02d}" for index in range(1, count + 1))
    return ids


def resolve_vendor_root(explicit_root: str | Path | None = None) -> Path:
    """解析 vendored 副本根目录（运行时只读仓库内副本，禁止拉可变远端）。

    优先级：显式参数 > 环境变量 `CORE_EEAT_VENDOR_ROOT` > 以 `backend/services/`
    为锚的默认路径 `<repo>/backend/vendor/aaron-marketing-skills-v20.2.0`。
    """
    if explicit_root:
        return Path(explicit_root).expanduser().resolve()
    env_root = os.getenv("CORE_EEAT_VENDOR_ROOT", "").strip()
    if env_root:
        return Path(env_root).expanduser().resolve()
    return (Path(__file__).resolve().parents[1] / "vendor" / VENDOR_DIR_NAME).resolve()


def check_runtime(vendor_root: Path | None = None) -> str | None:
    """探测审计运行时可用性；返回 None 表示可用，否则返回错误描述。"""
    root = vendor_root or resolve_vendor_root()
    if not root.is_dir():
        return f"vendored 副本目录不存在: {root}"
    missing = [relative for relative in REQUIRED_VENDOR_FILES if not (root / relative).is_file()]
    if missing:
        return "vendored 副本缺文件: " + ", ".join(missing)
    return None


def _python_executable() -> str:
    """scorer 解释器：默认当前解释器（纯 stdlib 脚本）；可用环境变量显式覆盖。"""
    return os.getenv("CORE_EEAT_PYTHON", "").strip() or sys.executable or "python3"


def run_scorer(run: dict[str, Any], vendor_root: Path | None = None) -> dict[str, Any]:
    """以子进程执行 vendored `rubric-score.py score <run.json>` 并解析输出。

    Raises:
        CoreEeaTRuntimeUnavailable: 缺文件、超时、非零退出或输出非 JSON。
    """
    root = vendor_root or resolve_vendor_root()
    runtime_error = check_runtime(root)
    if runtime_error:
        raise CoreEeaTRuntimeUnavailable(runtime_error)

    script = root / "scripts" / "rubric-score.py"
    run_path = ""
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", prefix="core-eeat-run-",
            encoding="utf-8", delete=False,
        ) as handle:
            json.dump(run, handle, ensure_ascii=False)
            run_path = handle.name
        completed = subprocess.run(
            [_python_executable(), str(script), "score", run_path],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=SCORER_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CoreEeaTRuntimeUnavailable(
            f"scorer 超时（>{SCORER_TIMEOUT_SECONDS}s）"
        ) from exc
    except OSError as exc:
        raise CoreEeaTRuntimeUnavailable(f"scorer 无法启动: {exc}") from exc
    finally:
        if run_path:
            try:
                os.unlink(run_path)
            except OSError:  # pragma: no cover — 临时文件清理失败不阻断
                pass

    if completed.returncode != 0:
        stderr = (completed.stderr or "").strip()[:300]
        raise CoreEeaTRuntimeUnavailable(
            f"scorer 非零退出（exit={completed.returncode}）: {stderr}"
        )
    try:
        output = json.loads(completed.stdout)
    except (TypeError, ValueError) as exc:
        raise CoreEeaTRuntimeUnavailable(
            f"scorer 输出不是合法 JSON: {str(exc)[:200]}"
        ) from exc
    if not isinstance(output, dict) or output.get("score_state") not in VALID_SCORE_STATES:
        raise CoreEeaTRuntimeUnavailable("scorer 输出缺少合法 score_state")
    return output


def resolve_profile(content_type: str | None, profile: str | None) -> str:
    """解析审计 profile：显式 profile > content_type 映射 > blog-post 安全默认。"""
    if profile and profile in PROFILE_BY_CONTENT_TYPE:
        return profile
    if content_type and content_type in PROFILE_BY_CONTENT_TYPE:
        return PROFILE_BY_CONTENT_TYPE[content_type]
    return DEFAULT_PROFILE


def assemble_run(
    *,
    target: str,
    content_type: str,
    market: str,
    observed_at: str,
    publication_state: str,
    profile: str,
    items: list[dict[str, Any]],
) -> dict[str, Any]:
    """装配符合 `references/audit-run.schema.json` 的 run 输入。"""
    return {
        "framework": FRAMEWORK,
        "profile": profile,
        "target": target,
        "observed_at": observed_at,
        "context": {
            "content_type": content_type,
            "market": market,
            "publication_state": publication_state,
        },
        "items": items,
    }


def _full_veto_id(item_id: str) -> str:
    """短 ID（C01）→ 对外全称（CORE-EEAT-C01）。"""
    return f"{VETO_ID_PREFIX}{item_id}"


def derive_fix_items(run: dict[str, Any]) -> list[dict[str, Any]]:
    """从 run.items 派生修复项（state ∈ {fail, partial}，含否决项）。

    这是本系统派生字段（非上游 scorer 字段），供审核页展示。
    """
    fixes: list[dict[str, Any]] = []
    for item in run.get("items", []):
        state = item.get("state")
        if state not in {"fail", "partial"}:
            continue
        entry: dict[str, Any] = {
            "id": _full_veto_id(str(item.get("id", ""))),
            "state": state,
            "reason": str(item.get("reason", "")),
        }
        evidence = item.get("evidence")
        if isinstance(evidence, dict) and evidence.get("source"):
            entry["source"] = str(evidence["source"])
        fixes.append(entry)
    return fixes


def build_core_eeat(
    run: dict[str, Any],
    scorer_output: dict[str, Any],
    *,
    skip_confirmations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """按方案 §6.1 契约组装 `quality_report.core_eeat`。

    `raw_score` / `final_score` 只在 scorer 输出同名键时出现（**禁止 0 冒充**）。
    """
    verdict = str(scorer_output.get("verdict", ""))
    status = str(scorer_output.get("status", ""))
    score_state = str(scorer_output.get("score_state", ""))
    if verdict not in VALID_VERDICTS or status not in VALID_STATUSES or score_state not in VALID_SCORE_STATES:
        raise CoreEeaTRuntimeUnavailable(
            f"scorer 输出枚举非法: verdict={verdict!r} status={status!r} score_state={score_state!r}"
        )

    raw_vetoes = [str(item) for item in scorer_output.get("veto_items_failed", [])]
    vetoes = [_full_veto_id(item) for item in raw_vetoes if item in VETO_ITEM_IDS]
    if len(vetoes) != len(raw_vetoes):  # 上游契约外的否决 ID 不得进入对外字段
        logger.warning("CORE-EEAT scorer 返回未知否决项，已过滤: %s", raw_vetoes)

    core: dict[str, Any] = {
        "verdict": verdict,
        "status": status,
        "score_state": score_state,
        "cap_applied": bool(scorer_output.get("cap_applied", False)),
        "veto_items_failed": vetoes,
        "veto_count": len(vetoes),
        "fix_items": derive_fix_items(run),
        "coverage": int(scorer_output.get("evidence_coverage", 0)),
        "score_confidence": str(scorer_output.get("score_confidence", "not_scored")),
        "profile": run["profile"],
        "content_type": run["context"]["content_type"],
        "market": run["context"]["market"],
        "target": run["target"],
        "observed_at": run["observed_at"],
        "run": run,
        "scorer_output": scorer_output,
        "upstream_version": UPSTREAM_VERSION,
        "license": LICENSE_ID,
        "catalog_version": CATALOG_VERSION,
        "schema_version": SCHEMA_VERSION,
    }
    _attach_optional_scores(core, scorer_output)
    return core


def _attach_optional_scores(core: dict[str, Any], scorer_output: dict[str, Any]) -> None:
    """挂载可选字段；分数键仅在 scorer 实际输出时出现（缺省即缺省）。"""
    if "raw_overall_score" in scorer_output:
        core["raw_score"] = scorer_output["raw_overall_score"]
    if "final_overall_score" in scorer_output:
        core["final_score"] = scorer_output["final_overall_score"]
    for source_key, target_key in (
        ("score_interval", "score_interval"),
        ("dimension_coverage", "dimension_coverage"),
        ("dimension_scores", "dimension_scores"),
        ("gaps", "gaps"),
        ("confidence_caveat", "confidence_caveat"),
    ):
        if source_key in scorer_output:
            core[target_key] = scorer_output[source_key]
    if core["status"] == "BLOCKED" and "runtime_error" not in core:
        core["runtime_error"] = "审计运行时不可用"


def runtime_unavailable_core_eeat(reason: str) -> dict[str, Any]:
    """构造 runtime 不可用（#3）的最小 `core_eeat`：无分数、无门禁结论。"""
    return {
        "verdict": "UNDECIDED",
        "status": "BLOCKED",
        "score_state": "NOT_SCORED",
        "cap_applied": False,
        "veto_items_failed": [],
        "veto_count": 0,
        "fix_items": [],
        "coverage": 0,
        "score_confidence": "not_scored",
        "upstream_version": UPSTREAM_VERSION,
        "license": LICENSE_ID,
        "catalog_version": CATALOG_VERSION,
        "schema_version": SCHEMA_VERSION,
        "runtime_error": reason,
    }


def apply_core_eeat_to_report(report: dict[str, Any], core: dict[str, Any]) -> dict[str, Any]:
    """把 `core_eeat` 并入 quality_report 并执行 §7.1 的 overall_passed 联动。

    只有 BLOCK 才会改变 overall_passed；FIX / UNDECIDED / NOT_SCORED 一律保持
    原四门评估结果（不算失败，也不得被当成 SHIP）。
    """
    report["core_eeat"] = core
    if core.get("verdict") == "BLOCK":
        report["overall_passed"] = False
        report["status"] = "quality_failed"
        report["error_code"] = "GEO_CORE_EEAT_BLOCKED"
    return report


class CoreEeaTAuditService:
    """执行 CORE-EEAT 审计：装配 run → 调用 vendored scorer → 落库与联动。"""

    def __init__(
        self,
        db: Any,
        *,
        vendor_root: str | Path | None = None,
        observation_provider: CoreEeaTObservationProvider | None = None,
    ) -> None:
        self.db = db
        self.vendor_root = resolve_vendor_root(vendor_root)
        self.observation_provider = observation_provider

    def check_runtime(self) -> str | None:
        """探测 runtime 可用性（缺 vendor/scorer ⇒ 返回错误描述）。"""
        return check_runtime(self.vendor_root)

    def build_observation_context(
        self,
        version: Any,
        *,
        content_type: str,
        market: str,
        observed_at: str,
        target: str,
    ) -> dict[str, Any]:
        """组装观察层输入上下文（正文 + 结构化字段 + 审计元数据）。"""
        structured_fields = {}
        report = version.quality_report or {}
        if isinstance(report.get("structured_fields"), dict):
            structured_fields = report["structured_fields"]
        return {
            "target": target,
            "title": str(getattr(version, "title", "") or ""),
            "content": str(getattr(version, "content", "") or ""),
            "structured_fields": structured_fields,
            "content_type": content_type,
            "market": market,
            "observed_at": observed_at,
            "item_ids": all_item_ids(),
            "profile": resolve_profile(content_type, None),
        }

    def audit(
        self,
        version: Any,
        *,
        profile: str | None = None,
        content_type: str | None = None,
        market: str = "us",
        observed_at: str | None = None,
        items: list[dict[str, Any]] | None = None,
        skip_confirmations: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """执行一次审计并返回 `core_eeat`（不落库）。

        Raises:
            CoreEeaTRuntimeUnavailable: runtime/scorer/观察层不可用（#3，不扣费）。
        """
        runtime_error = self.check_runtime()
        if runtime_error:
            raise CoreEeaTRuntimeUnavailable(runtime_error)

        observed_date = observed_at or date.today().isoformat()
        resolved_content_type = content_type or "blog-post"
        resolved_profile = resolve_profile(resolved_content_type, profile)
        target = f"{getattr(version, 'title', '') or 'asset-version'}#v{getattr(version, 'version', '')}"
        observed_items = items if items is not None else self._observe(
            version,
            content_type=resolved_content_type,
            market=market,
            observed_at=observed_date,
            target=target,
        )
        run = assemble_run(
            target=target,
            content_type=resolved_content_type,
            market=market,
            observed_at=observed_date,
            publication_state=str(getattr(version, "approval_status", "draft") or "draft"),
            profile=resolved_profile,
            items=observed_items,
        )
        scorer_output = run_scorer(run, self.vendor_root)
        core = build_core_eeat(run, scorer_output)
        if skip_confirmations:
            core["skip_confirmations"] = skip_confirmations
        return core

    def _observe(
        self,
        version: Any,
        *,
        content_type: str,
        market: str,
        observed_at: str,
        target: str,
    ) -> list[dict[str, Any]]:
        """通过观察提供者产出 80 项观察；未配置 ⇒ runtime 不可用（#3）。"""
        if self.observation_provider is None:
            raise CoreEeaTRuntimeUnavailable("未配置 CORE-EEAT 观察提供者（模型判定层不可用）")
        context = self.build_observation_context(
            version,
            content_type=content_type,
            market=market,
            observed_at=observed_at,
            target=target,
        )
        items = self.observation_provider.observe(context)
        if not isinstance(items, list) or not items:
            raise CoreEeaTRuntimeUnavailable("观察提供者未返回 80 项观察")
        return items

    def persist(self, version: Any, core: dict[str, Any]) -> dict[str, Any]:
        """把 `core_eeat` 落库到 `version.quality_report` 并执行 BLOCK 联动。"""
        report = dict(version.quality_report or {})
        apply_core_eeat_to_report(report, core)
        version.quality_report = report
        self.db.commit()
        return report
