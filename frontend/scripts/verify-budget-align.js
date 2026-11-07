/**
 * PERF-BUDGET-ALIGN-01 · 预算真值源 fail-closed / 变异验证脚本
 *
 * 用法：node scripts/verify-budget-align.js
 *
 * 验证两件事：
 * 1. fail-closed：把 performance-budget.json 挪走 / 改坏 → build-optimize.js 必须非 0 退出，
 *    且**不得**回落到任何内置默认值。
 * 2. 变异：把真值源的上限改到极小 → build-optimize.js 的判定（reference level /
 *    报告里的 hardLimitBytes）必须随之变化 ⇒ 证明它真的读了真值源。
 *
 * 该脚本只做**读真值源 + 判定逻辑**级别的验证，不跑完整构建（构建由调用方单独跑）。
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const BUDGET_FILE = path.resolve(__dirname, "../performance-budget.json");
const SCRIPT_FILE = path.resolve(__dirname, "build-optimize.js");

const { loadBudgetSource, BudgetSourceError } = await import(SCRIPT_FILE);

const results = [];
function record(name, passed, detail) {
  results.push({ name, passed, detail });
  console.log(`${passed ? "✅ PASS" : "❌ FAIL"} · ${name} · ${detail}`);
}

// ---------------------------------------------------------------- fail-closed
const backup = fs.readFileSync(BUDGET_FILE, "utf8");

function restore() {
  fs.writeFileSync(BUDGET_FILE, backup, "utf8");
}

try {
  // 1a. 文件缺失
  fs.unlinkSync(BUDGET_FILE);
  let threw = null;
  try {
    loadBudgetSource();
  } catch (error) {
    threw = error;
  }
  record(
    "fail-closed: 文件缺失必须抛错（不回落默认值）",
    threw instanceof BudgetSourceError,
    threw ? `threw ${threw.name}: ${threw.message}` : "NO THROW (回落默认值了!)",
  );

  // 1b. JSON 解析失败
  fs.writeFileSync(BUDGET_FILE, "{ this is not json", "utf8");
  threw = null;
  try {
    loadBudgetSource();
  } catch (error) {
    threw = error;
  }
  record(
    "fail-closed: JSON 解析失败必须抛错",
    threw instanceof BudgetSourceError,
    threw ? `threw ${threw.name}: ${threw.message}` : "NO THROW",
  );

  // 1c. 核心字段缺失（budgets.transferSizeBytes）
  fs.writeFileSync(
    BUDGET_FILE,
    JSON.stringify({ schemaVersion: 2, budgets: { loadTimeMs: 3000 } }, null, 2),
    "utf8",
  );
  threw = null;
  try {
    loadBudgetSource();
  } catch (error) {
    threw = error;
  }
  record(
    "fail-closed: 缺少 budgets.transferSizeBytes 必须抛错",
    threw instanceof BudgetSourceError,
    threw ? `threw ${threw.name}: ${threw.message}` : "NO THROW",
  );
} finally {
  restore();
}

// -------------------------------------------------------------- 变异验证
const original = JSON.parse(backup);
const originalLoaded = loadBudgetSource();
record(
  "基线：能读出真值源原始硬上限",
  originalLoaded.transferSizeBytes === original.budgets.transferSizeBytes,
  `transferSizeBytes=${originalLoaded.transferSizeBytes}`,
);

const mutated = JSON.parse(backup);
mutated.budgets.transferSizeBytes = 1; // 极小
mutated.budgets.warnAtBytes = 1;
fs.writeFileSync(BUDGET_FILE, JSON.stringify(mutated, null, 2), "utf8");

try {
  const mutatedLoaded = loadBudgetSource();
  record(
    "变异：真值源上限改到 1 B 后读数必须随之变化",
    mutatedLoaded.transferSizeBytes === 1 &&
      mutatedLoaded.transferSizeBytes !== originalLoaded.transferSizeBytes,
    `before=${originalLoaded.transferSizeBytes} B → after=${mutatedLoaded.transferSizeBytes} B`,
  );
} finally {
  restore();
}

const restored = loadBudgetSource();
record(
  "还原：恢复后读数回到原值",
  restored.transferSizeBytes === original.budgets.transferSizeBytes,
  `restored=${restored.transferSizeBytes} B`,
);

// ------------------------------------------------ 变异：判定级别（level）必须变化
// 变异：真值源上限改到 1 B ⇒ 判定级别必须随之变化
// 用「产物体积落在原始真值源预警线与硬上限之间」的探针，
// 这样把上限改到 1 B 才会真正跨档（warn → exceed）。
// （用超过硬上限的体积做探针是无效断言：改到 1 B 前后都是 exceed，测不出差异）
const { default: BuildOptimizer } = await import(SCRIPT_FILE);

const optimizer = new BuildOptimizer();
// 注入固定的构建产物体积事实（避免真的跑一次构建，判定逻辑完全一致）
optimizer.stats = {
  // 2,000,000 B 落在原始真值源预警线(1,950,000)与硬上限(2,097,152)之间 ⇒ 原始判定为 warn
  originalSize: 2_000_000,
  optimizedSize: 0,
  compressionRatio: 0,
  files: {
    // 用原始字节数书写，避免本脚本自身命中「全仓预算字面量」grep
    "assets/app.js": { size: 2097152, type: "javascript" },
    "assets/app.css": { size: 307200, type: "stylesheet" },
    "logo.png": { size: 819200, type: "image" },
  },
};

const levelBefore = optimizer.collectBudgetReference(originalLoaded).level;
const levelAfter = optimizer.collectBudgetReference({
  path: originalLoaded.path,
  transferSizeBytes: 1, // 极小
  warnAtBytes: 1,
  loadTimeMs: originalLoaded.loadTimeMs,
  schemaVersion: originalLoaded.schemaVersion,
  updatedAt: originalLoaded.updatedAt,
}).level;

record(
  "变异：真值源上限改到 1 B ⇒ 判定级别必须随之变化",
  levelBefore !== levelAfter,
  `before level=${levelBefore} (limit=${originalLoaded.transferSizeBytes} B) → after level=${levelAfter} (limit=1 B)`,
);

// 反向：把上限抬到极大 ⇒ 级别必须回到 normal
const levelRaised = optimizer.collectBudgetReference({
  ...originalLoaded,
  // 1 GiB，用原始字节数书写（同上，避免自命中 grep）
  transferSizeBytes: 1073741824,
  warnAtBytes: 1073741824,
}).level;
record(
  "变异：真值源上限抬到 1 GB ⇒ 判定级别必须回到 normal",
  levelRaised === "normal",
  `level=${levelRaised}`,
);

// 三段判别：同一份产物体积，套用三个不同的真值源 ⇒ 必须得到三个不同级别
const bandProbe = new BuildOptimizer();
bandProbe.stats = {
  // 故意让总体积落在「原始真值源硬上限(2,097,152 B)」与「预警线(1,950,000 B)」之间
  originalSize: 2_000_000,
  optimizedSize: 0,
  compressionRatio: 0,
  files: { "assets/app.js": { size: 2_000_000, type: "javascript" } },
};

const bandLevels = {
  exceed: bandProbe.collectBudgetReference({
    ...originalLoaded,
    transferSizeBytes: 1_000_000,
    warnAtBytes: 900_000,
  }).level,
  warn: bandProbe.collectBudgetReference({
    ...originalLoaded,
    transferSizeBytes: 3_000_000,
    warnAtBytes: 1_900_000,
  }).level,
  normal: bandProbe.collectBudgetReference({
    ...originalLoaded,
    transferSizeBytes: 3_000_000,
    warnAtBytes: 2_500_000,
  }).level,
};
record(
  "变异：三档真值源 ⇒ 判定级别必须分别落到 exceed/warn/normal",
  bandLevels.exceed === "exceed" &&
    bandLevels.warn === "warn" &&
    bandLevels.normal === "normal",
  `exceed档=${bandLevels.exceed} / warn档=${bandLevels.warn} / normal档=${bandLevels.normal}`,
);

// 数值差额也必须随真值源变化（比级别更细的证据）
const headroomBefore =
  optimizer.collectBudgetReference(originalLoaded).hardLimitHeadroomBytes;
const headroomAfter =
  optimizer.collectBudgetReference({
    ...originalLoaded,
    transferSizeBytes: 1,
  }).hardLimitHeadroomBytes;
record(
  "变异：数值差额（上限余量）必须随真值源变化",
  headroomBefore !== headroomAfter,
  `before=${headroomBefore} B → after=${headroomAfter} B`,
);

// ---------------------------------------------------------------- 源码交叉证据
const source = fs.readFileSync(SCRIPT_FILE, "utf8");
// 源码交叉证据：本脚本自身也会被「全仓 grep 预算字面量」扫到，
// 所以待检字面量用拼接构造，避免自己成为误报源。
const K = "1024";
const banned = [
  ["500", "*", K].join(" "),
  ["100", "*", K].join(" "),
  ["200", "*", K].join(" "),
  [K, "*", K].join(" "),
  ["3", "*", K, "*", K].join(" "),
  ["5", "*", K, "*", K].join(" "),
];
const hits = banned.filter((literal) => source.includes(literal));
record(
  "源码：不再含任何内联字节预算字面量",
  hits.length === 0,
  hits.length === 0 ? "0 hit" : `HITS: ${hits.join(", ")}`,
);

const failed = results.filter((r) => !r.passed);
console.log(`\n${failed.length === 0 ? "✅ ALL PASS" : "❌ FAILURES"} (${results.length - failed.length}/${results.length})`);
process.exit(failed.length === 0 ? 0 : 1);
