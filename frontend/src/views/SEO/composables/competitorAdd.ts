/**
 * B-S4 / N9：竞品添加结果判定（纯函数，无 Vue 依赖，便于单测）。
 *
 * 走查缺陷：同 URL 添加被后端按 (user_id, domain) **静默合并**进原行、自定义名称被丢弃，
 * 前端却**无条件** `ElMessage.success('竞品已添加')` —— 用户以为新建了，刷新后列表没变。
 *
 * BE-R2b 契约（已交付）：
 *  - 新建 → HTTP 201 + `data.created = true`
 *  - 同 URL 未确认覆盖 → HTTP 409 + `error_code = COMPETITOR_ALREADY_EXISTS` + `data` 回带既有行，**不写库**
 *  - overwrite=true 覆盖 → HTTP 200 + `data.updated = true`
 *
 * ⛔ 本模块只做「读后端状态标 → 给出前端该报什么」的映射。
 * 前端**不得**自己按 URL 比对本地列表来判断「已存在」（本地列表可能被分页/搜索裁剪，
 * 判断会漏），也不得在状态标缺失时报成功。
 */

export type CompetitorAddOutcome =
  /** 后端明确 data.created === true */
  | "created"
  /** 后端明确 data.updated === true */
  | "updated"
  /** 成功响应但没有任何状态标：⛔ 不能报「已添加」 */
  | "unknown";

export interface CompetitorAddResult {
  outcome: CompetitorAddOutcome;
  /** 后端回传的名称（覆盖后为新名称） */
  name: string;
  domain: string;
}

export interface CompetitorExistsInfo {
  /** 既有行的当前名称 */
  name: string;
  domain: string;
  id: number | null;
  /** 后端给出的可读原因（原样展示，不在前端另写文案） */
  message: string;
}

function readData(payload: unknown): Record<string, unknown> | null {
  if (!payload || typeof payload !== "object") return null;
  const envelope = payload as Record<string, unknown>;
  const data = envelope.data;
  if (data && typeof data === "object") return data as Record<string, unknown>;
  return null;
}

function asString(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

/** 成功响应 → 结果状态（只认后端状态标，不猜） */
export function readCompetitorAddResult(
  response: unknown,
): CompetitorAddResult {
  const data = readData(response);
  if (!data) return { outcome: "unknown", name: "", domain: "" };
  const name = asString(data.name);
  const domain = asString(data.domain);
  if (data.created === true) return { outcome: "created", name, domain };
  if (data.updated === true) return { outcome: "updated", name, domain };
  return { outcome: "unknown", name, domain };
}

/**
 * 409 判定：只认后端 error_code（HTTP 409 也可能来自别的业务冲突，
 * 不能只凭状态码就当成「竞品已存在」）。
 */
export function isCompetitorAlreadyExistsError(error: unknown): boolean {
  const err = error as {
    response?: { status?: number; data?: Record<string, unknown> };
  } | null;
  if (!err?.response) return false;
  if (err.response.status !== 409) return false;
  return err.response.data?.error_code === "COMPETITOR_ALREADY_EXISTS";
}

/** 从 409 响应里取既有行信息，供「已存在 → 覆盖/取消」提示使用 */
export function readCompetitorExistsInfo(error: unknown): CompetitorExistsInfo {
  const err = error as {
    response?: { data?: { message?: string; data?: Record<string, unknown> } };
  } | null;
  const body = err?.response?.data;
  const data = body?.data;
  const id = typeof data?.id === "number" ? data.id : null;
  return {
    name: asString(data?.name),
    domain: asString(data?.domain),
    id,
    message: asString(body?.message),
  };
}

/**
 * 列表一致性：后端 `/list` 的 `total` 与本次返回行数同源（不受分页影响）。
 * - `consistent`：total 存在且等于行数
 * - `mismatch`：total 存在但不等于行数 ⇒ 必须如实提示
 * - `unknown`：后端没给 total ⇒ 无法校验，⛔ 不得当成「一致」也不得报成「不一致」
 */
export function checkListConsistency(
  total: unknown,
  rowCount: number,
): { status: "consistent" | "mismatch" | "unknown"; total: number | null } {
  const parsed =
    typeof total === "number" && Number.isFinite(total) ? total : null;
  if (parsed === null) return { status: "unknown", total: null };
  return {
    status: parsed === rowCount ? "consistent" : "mismatch",
    total: parsed,
  };
}
