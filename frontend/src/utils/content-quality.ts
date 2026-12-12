/**
 * A-S5 / A-G6：内容质量分必须来自接口真实字段
 *
 * 缺陷：工作台「处理结果」里的「内容质量分 85」对 4 段全文和 1 行短文本**恒定 85**，
 * 是写死常量（`score: 85`），不是任何真实打分结果。
 *
 * 契约：
 *  - 分数只取后端审核接口（POST /workspace/audit → content_audit.audit_content 的真实规则打分）
 *  - 接口没有分数 / 分数非法 ⇒ 返回 null，**绝不回落成任何常量**（宁可不显示，也不伪造）
 *  - 前端不得自行实现打分算法（那不是修缺陷，是把假分换个地方放）
 */

export interface QualityIssue {
  id: number;
  priority: string;
  message: string;
}

export interface ContentQuality {
  /** 真实分数；无有效值时为 null（页面据此隐藏分数而不是显示占位常量） */
  score: number | null;
  issues: QualityIssue[];
}

function asRecord(v: unknown): Record<string, unknown> | null {
  return v && typeof v === "object" ? (v as Record<string, unknown>) : null;
}

/** 兼容 BaseResponse 信封（{ data: {...} }）与裸响应 */
function unwrap(raw: unknown): Record<string, unknown> | null {
  const obj = asRecord(raw);
  if (!obj) return null;
  const inner = asRecord(obj.data);
  if (inner && ("score" in inner || "issues" in inner)) return inner;
  return obj;
}

export function mapAuditResponseToQuality(raw: unknown): ContentQuality {
  const obj = unwrap(raw);
  if (!obj) return { score: null, issues: [] };

  const rawScore = obj.score;
  let score: number | null = null;
  if (typeof rawScore === "number" && Number.isFinite(rawScore)) {
    // 后端契约 0-100；越界值视为脏数据，不静默裁剪成看似合理的分数
    if (rawScore >= 0 && rawScore <= 100) score = Math.round(rawScore);
  }

  const issues: QualityIssue[] = Array.isArray(obj.issues)
    ? (obj.issues as unknown[])
        .map((item, index) => {
          const it = asRecord(item);
          if (!it) return null;
          const message = typeof it.message === "string" ? it.message : "";
          if (!message) return null;
          return {
            id: typeof it.id === "number" ? it.id : index + 1,
            priority: typeof it.priority === "string" ? it.priority : "low",
            message,
          };
        })
        .filter((x): x is QualityIssue => x !== null)
    : [];

  return { score, issues };
}

/** 分数展示文案：无有效分数时给「待审核接口返回」，不编数字 */
export function qualityScoreText(score: number | null): string {
  return score === null ? "待审核接口返回" : String(score);
}
