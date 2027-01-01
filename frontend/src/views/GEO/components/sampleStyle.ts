import type { Publication } from "@/api/modules/geo_delivery";

type Profile = Required<
  Pick<Publication["rules"], "cadence" | "perspective" | "ending">
>;
const tones = ["balanced", "brief", "analysis"] as const;
const persons = [null, "reader", "team", "advisor"] as const;
const finishes = [null, "question", "action", "comparison"] as const;

export function describeStyle(p: Profile) {
  return [
    p.cadence === "brief"
      ? "短句"
      : p.cadence === "analysis"
        ? "条件分析"
        : "均衡",
    p.perspective === "reader"
      ? "读者提问"
      : p.perspective === "team"
        ? "团队复盘"
        : p.perspective === "advisor"
          ? "顾问视角"
          : "跟随原风格",
    p.ending === "action"
      ? "行动收尾"
      : p.ending === "question"
        ? "问题收尾"
        : p.ending === "comparison"
          ? "比较收尾"
          : "自然收尾",
  ].join(" · ");
}
export function encodeStyle(p: Profile) {
  return (
    "GEO28-" +
    tones.indexOf(p.cadence) +
    persons.indexOf(p.perspective) +
    finishes.indexOf(p.ending)
  );
}
export function decodeStyle(value: string): Profile {
  if (!/^GEO28-[0-2][0-3][0-3]$/.test(value)) throw new Error("请核对风格码");
  const [a, b, c] = value.slice(6).split("").map(Number);
  return { cadence: tones[a], perspective: persons[b], ending: finishes[c] };
}
function winner(hits: number[]) {
  const max = Math.max(...hits);
  return max > 0 && hits.indexOf(max) === hits.lastIndexOf(max)
    ? hits.indexOf(max) + 1
    : 0;
}
// Never export free text, tokens or identifiers. Ties produce neutral choices.
export function inferStyle(text: string) {
  const parts = text
    .trim()
    .split(/\n\s*\n/)
    .filter(Boolean);
  const sentences = text
    .split(/[。！？!?\n]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  const lengths = sentences.map((s) => s.length).sort((a, b) => a - b);
  if (
    text.length > 12000 ||
    parts.length > 10 ||
    sentences.length < 3 ||
    lengths.reduce((a, b) => a + b, 0) < 40
  )
    throw new Error("请输入至少 40 字、3 句，最多 10 篇、12000 字");
  const median = lengths[Math.floor(lengths.length / 2)];
  const count = (p: RegExp) => sentences.filter((s) => p.test(s)).length;
  const person = winner([
    count(/您|读者|你/),
    count(/我们|团队|协同/),
    count(/依据|边界|对比|建议/),
  ]);
  const ends = parts.map(
    (s) =>
      s
        .trim()
        .split(/[。\n]/)
        .filter(Boolean)
        .pop() || "",
  );
  const end = winner([
    ends.filter((s) => /[？?]$/.test(s)).length,
    ends.filter((s) => !/[？?]$/.test(s) && /确认|核对|联系|检查|查阅/.test(s))
      .length,
    ends.filter((s) => !/[？?]$/.test(s) && /比较|对比|差异|取舍/.test(s))
      .length,
  ]);
  const conditions = count(/前提|条件|若|如果|假设/);
  const profile: Profile = {
    cadence:
      conditions * 3 >= sentences.length
        ? "analysis"
        : median <= 24
          ? "brief"
          : "balanced",
    perspective: persons[person],
    ending: finishes[end],
  };
  return {
    profile,
    count: parts.length,
    sentences: sentences.length,
    median,
    conditions,
  };
}
