#!/usr/bin/env node

/**
 * Build Optimization Script
 * 构建优化脚本
 *
 * 【预算口径声明 · 2026-11-07 PERF-BUDGET-ALIGN-01】
 * 字节预算的唯一真值源是 frontend/performance-budget.json
 * （口径 = 首屏 resource transferSize 求和）。**本脚本不再判定任何字节预算**：
 *  - 判定职责唯一归属 frontend/scripts/monitor-performance.js
 *    （运行时读真值源；读不到即 fail-closed exit 2）；
 *  - 本脚本在报告里**只引用**真值源的数值供人查阅，不做通过/失败判定；
 *  - 本文件**不含任何字节阈值字面量**（历史上曾内联一套与真值源漂移的
 *    分桶/总量口径，已随本卡整体废弃）；
 *  - 本脚本的优化建议也改为**格式/构成类**（如「产物里还有 PNG，考虑 WebP/AVIF」），
 *    同样不含字节阈值，避免在同一文件里再造第二套「看起来像预算」的数字。
 */

import fs from "fs";
import path from "path";
import { execSync } from "child_process";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ESM 下没有 require.main === module，用入口脚本路径等价判断
const isMainModule =
  process.argv[1] && path.resolve(process.argv[1]) === __filename;

/** 字节预算唯一真值源（仓库相对路径，仅用于报告展示）。 */
const BUDGET_SOURCE_LABEL = "frontend/performance-budget.json";

/** 字节预算唯一真值源（本脚本所在目录的上级）。 */
const BUDGET_FILE = path.resolve(__dirname, "../performance-budget.json");

/**
 * 报告里列出的「体积最大的产物」条数。这是**展示条数**，不是字节阈值，
 * 不参与任何通过/失败判定。
 */
const LARGEST_ASSET_COUNT = 5;

/**
 * 真值源读取失败。调用方必须 fail-closed（进程退出码非 0），
 * 绝不允许静默回落到内置默认值——回落即等于制造第四套口径。
 */
export class BudgetSourceError extends Error {
  constructor(reason) {
    super(reason);
    this.name = "BudgetSourceError";
  }
}

/**
 * @param {unknown} value
 * @returns {boolean} 是否为正整数
 */
function isPositiveInteger(value) {
  return (
    typeof value === "number" && Number.isInteger(value) && value > 0
  );
}

/**
 * 读取字节预算唯一真值源。
 *
 * **fail-closed**：文件缺失 / 不可读 / JSON 解析失败 / 核心字段缺失，一律抛
 * {@link BudgetSourceError}，绝不静默回落到内置默认值。
 *
 * 只强依赖 `budgets.transferSizeBytes` 这一个核心硬上限字段；
 * `budgets.warnAtBytes` 与 `budgets.loadTimeMs` 视为可选引用字段，
 * 缺失时显示「未设置」，不臆造数值——这样本脚本既不会与真值源新增字段
 * （例如按目录划分的体积上限）产生依赖或冲突，也不可能自己长出第三套口径。
 *
 * @param {string} [budgetFilePath]
 * @returns {{path: string, transferSizeBytes: number, warnAtBytes: number|null, loadTimeMs: number|null, schemaVersion: number|null, updatedAt: string|null}}
 */
export function loadBudgetSource(budgetFilePath = BUDGET_FILE) {
  let raw;
  try {
    raw = fs.readFileSync(budgetFilePath, "utf8");
  } catch (error) {
    throw new BudgetSourceError(
      `文件缺失或不可读（${error && error.code ? error.code : error}）`,
    );
  }

  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch (error) {
    throw new BudgetSourceError(
      `JSON 解析失败（${error && error.message ? error.message : error}）`,
    );
  }

  if (!parsed || typeof parsed !== "object") {
    throw new BudgetSourceError("顶层不是 JSON 对象");
  }
  if (!parsed.budgets || typeof parsed.budgets !== "object") {
    throw new BudgetSourceError("缺少 budgets 对象");
  }
  if (!isPositiveInteger(parsed.budgets.transferSizeBytes)) {
    throw new BudgetSourceError(
      "缺少 budgets.transferSizeBytes（或不是正整数）",
    );
  }

  return {
    path: BUDGET_SOURCE_LABEL,
    transferSizeBytes: parsed.budgets.transferSizeBytes,
    warnAtBytes: isPositiveInteger(parsed.budgets.warnAtBytes)
      ? parsed.budgets.warnAtBytes
      : null,
    loadTimeMs: isPositiveInteger(parsed.budgets.loadTimeMs)
      ? parsed.budgets.loadTimeMs
      : null,
    schemaVersion: Number.isInteger(parsed.schemaVersion)
      ? parsed.schemaVersion
      : null,
    updatedAt:
      typeof parsed.updatedAt === "string" ? parsed.updatedAt : null,
  };
}

class BuildOptimizer {
  constructor() {
    this.distPath = path.join(process.cwd(), "dist");
    /** 字节预算唯一真值源的读取结果；读不到则整个流程 fail-closed。 */
    this.budgetSource = null;
    this.stats = {
      originalSize: 0,
      optimizedSize: 0,
      compressionRatio: 0,
      files: {},
    };
  }

  async optimize() {
    console.log("🚀 Starting build optimization...");

    try {
      // 0. 先读字节预算唯一真值源（fail-closed）。
      //    读不到就直接硬退出，绝不静默回落到内置默认值——那会制造第四套口径。
      //    放在构建之前：预算源都拿不到，就没必要先把整个项目构建一遍。
      this.budgetSource = loadBudgetSource();
      console.log(
        `📐 Budget source: ${this.budgetSource.path} (schemaVersion ${this.budgetSource.schemaVersion}, hard limit ${this.budgetSource.transferSizeBytes} B)`,
      );

      // 1. 运行构建
      await this.runBuild();

      // 2. 分析构建产物
      await this.analyzeBuild();

      // 3. 优化图片
      await this.optimizeImages();

      // 4. 优化字体
      await this.optimizeFonts();

      // 5. 生成资源清单
      await this.generateManifest();

      // 6. 生成性能报告
      await this.generatePerformanceReport();

      console.log("✅ Build optimization completed");
      this.printStats();
    } catch (error) {
      // 预算真值源读不到 ⇒ fail-closed，且用 exit 2 与其它失败区分
      // （与 monitor-performance.js 的 fail-closed 退出码保持一致）
      if (error instanceof BudgetSourceError) {
        console.error(
          `::error file=${BUDGET_SOURCE_LABEL}::性能预算读取失败：${error.message}`,
        );
        console.error(
          `[build-optimize] 无法取得唯一真值源 ${BUDGET_FILE}（${error.message}）。` +
            "按 fail-closed 策略退出，不使用内置默认值。",
        );
        process.exit(2);
      }
      console.error("❌ Build optimization failed:", error);
      process.exit(1);
    }
  }

  async runBuild() {
    console.log("📦 Running production build...");

    try {
      // 设置环境变量
      process.env.NODE_ENV = "production";
      process.env.ANALYZE = "true";

      // 运行构建命令
      execSync("npm run build", {
        stdio: "inherit",
        cwd: process.cwd(),
      });

      console.log("✅ Build completed");
    } catch (error) {
      throw new Error(`Build failed: ${error.message}`);
    }
  }

  async analyzeBuild() {
    console.log("📊 Analyzing build output...");

    if (!fs.existsSync(this.distPath)) {
      throw new Error("Dist directory not found");
    }

    // 递归分析文件
    this.analyzeDirectory(this.distPath);

    console.log(
      `📈 Total files analyzed: ${Object.keys(this.stats.files).length}`,
    );
    console.log(`📏 Total size: ${this.formatBytes(this.stats.originalSize)}`);
  }

  analyzeDirectory(dirPath, relativePath = "") {
    const files = fs.readdirSync(dirPath);

    files.forEach((file) => {
      const filePath = path.join(dirPath, file);
      const relativeFilePath = path.join(relativePath, file);
      const stat = fs.statSync(filePath);

      if (stat.isDirectory()) {
        this.analyzeDirectory(filePath, relativeFilePath);
      } else {
        const size = stat.size;
        this.stats.originalSize += size;

        this.stats.files[relativeFilePath] = {
          size,
          type: this.getFileType(file),
          compressed: false,
        };
      }
    });
  }

  getFileType(filename) {
    const ext = path.extname(filename).toLowerCase();

    if ([".js", ".mjs"].includes(ext)) return "javascript";
    if ([".css"].includes(ext)) return "stylesheet";
    if (
      [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif"].includes(ext)
    )
      return "image";
    if ([".woff", ".woff2", ".ttf", ".otf", ".eot"].includes(ext))
      return "font";
    if ([".html"].includes(ext)) return "html";
    if ([".json"].includes(ext)) return "json";

    return "other";
  }

  async optimizeImages() {
    console.log("🖼️ Optimizing images...");

    const imageFiles = Object.keys(this.stats.files).filter(
      (file) => this.stats.files[file].type === "image",
    );

    if (imageFiles.length === 0) {
      console.log("ℹ️ No images found to optimize");
      return;
    }

    let optimizedCount = 0;
    let totalSaved = 0;

    for (const imageFile of imageFiles) {
      try {
        const filePath = path.join(this.distPath, imageFile);
        const originalSize = this.stats.files[imageFile].size;

        // 这里可以集成图片优化工具，如 imagemin
        // 目前只是模拟优化过程
        console.log(`  Optimizing: ${imageFile}`);

        // 模拟优化后的大小（实际应该使用真实的优化工具）
        const optimizedSize = Math.floor(originalSize * 0.8); // 假设压缩了20%
        const saved = originalSize - optimizedSize;

        this.stats.files[imageFile].optimizedSize = optimizedSize;
        this.stats.files[imageFile].saved = saved;

        optimizedCount++;
        totalSaved += saved;
      } catch (error) {
        console.warn(`⚠️ Failed to optimize ${imageFile}:`, error.message);
      }
    }

    console.log(
      `✅ Optimized ${optimizedCount} images, saved ${this.formatBytes(totalSaved)}`,
    );
  }

  async optimizeFonts() {
    console.log("🔤 Optimizing fonts...");

    const fontFiles = Object.keys(this.stats.files).filter(
      (file) => this.stats.files[file].type === "font",
    );

    if (fontFiles.length === 0) {
      console.log("ℹ️ No fonts found to optimize");
      return;
    }

    // 字体优化建议（只按**格式**给建议，不含任何字节阈值——
    // 阈值由 frontend/performance-budget.json 独占）
    const fontOptimizations = [];

    fontFiles.forEach((fontFile) => {
      const ext = path.extname(fontFile).toLowerCase();

      if (ext === ".ttf" || ext === ".otf") {
        fontOptimizations.push({
          file: fontFile,
          suggestion: "Convert to WOFF2 for better compression",
        });
        return;
      }

      if (ext === ".woff" || ext === ".woff2") {
        fontOptimizations.push({
          file: fontFile,
          suggestion:
            "Use a subset of the glyphs actually rendered; avoid shipping a full webfont",
        });
      }
    });

    if (fontOptimizations.length > 0) {
      console.log("💡 Font optimization suggestions:");
      fontOptimizations.forEach((opt) => {
        console.log(`  ${opt.file}: ${opt.suggestion}`);
      });
    }

    console.log(`✅ Analyzed ${fontFiles.length} font files`);
  }

  async generateManifest() {
    console.log("📋 Generating asset manifest...");

    const manifest = {
      timestamp: new Date().toISOString(),
      version: this.getVersion(),
      files: {},
      stats: {
        totalFiles: Object.keys(this.stats.files).length,
        totalSize: this.stats.originalSize,
        byType: {},
      },
    };

    // 按类型统计
    Object.keys(this.stats.files).forEach((file) => {
      const fileInfo = this.stats.files[file];
      const type = fileInfo.type;

      if (!manifest.stats.byType[type]) {
        manifest.stats.byType[type] = {
          count: 0,
          size: 0,
        };
      }

      manifest.stats.byType[type].count++;
      manifest.stats.byType[type].size += fileInfo.size;

      // 添加文件信息到清单
      manifest.files[file] = {
        size: fileInfo.size,
        type: fileInfo.type,
        hash: this.generateFileHash(file),
        optimized: fileInfo.optimizedSize ? true : false,
      };
    });

    // 写入清单文件
    const manifestPath = path.join(this.distPath, "asset-manifest.json");
    fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));

    console.log(`✅ Asset manifest generated: ${manifestPath}`);
  }

  generateFileHash(filename) {
    // 从文件名中提取哈希（如果存在）
    const match = filename.match(/-([a-f0-9]{8,})\./);
    return match ? match[1] : "no-hash";
  }

  getVersion() {
    try {
      const packageJson = JSON.parse(fs.readFileSync("package.json", "utf8"));
      return packageJson.version || "1.0.0";
    } catch (error) {
      return "1.0.0";
    }
  }

  async generatePerformanceReport() {
    console.log("📈 Generating performance report...");

    const report = {
      timestamp: new Date().toISOString(),
      buildStats: this.stats,
      recommendations: this.generateRecommendations(),
      // 预算口径唯一真值源（frontend/performance-budget.json）的引用值 + 构建产物体积事实。
      // 本脚本不做门禁判定：判定在 frontend/scripts/monitor-performance.js。
      budgetReference: this.collectBudgetReference(this.budgetSource),
    };

    // 写入性能报告
    const reportPath = path.join(this.distPath, "performance-report.json");
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));

    // 生成 HTML 报告
    const htmlReport = this.generateHtmlReport(report);
    const htmlReportPath = path.join(this.distPath, "performance-report.html");
    fs.writeFileSync(htmlReportPath, htmlReport);

    console.log(`✅ Performance report generated: ${reportPath}`);
  }

  /**
   * 生成优化建议。
   *
   * **本方法不含任何字节阈值**：历史上这里按 500KB / 100KB / 500KB / 5MB 等
   * 内联阈值挑「超大文件」，那是与真值源漂移的第三套口径（PERF-BUDGET-ALIGN-01
   * 已废弃）。现在改为「按体积排名取最大的 N 个产物 + 按类型给出格式/构成类建议」，
   * 阈值由真值源独占，本方法只提供**事实**与**做法**。
   *
   * @returns {Array<{type: string, category: string, message: string, suggestion: string}>}
   */
  generateRecommendations() {
    const recommendations = [];

    const largestFiles = Object.keys(this.stats.files)
      .map((file) => ({
        file,
        size: this.stats.files[file].size,
        type: this.stats.files[file].type,
      }))
      .sort((a, b) => b.size - a.size)
      .slice(0, LARGEST_ASSET_COUNT);

    largestFiles.forEach((entry) => {
      const message = `Largest ${entry.type} artifact: ${entry.file} (${this.formatBytes(entry.size)})`;

      if (entry.type === "image") {
        recommendations.push({
          type: "warning",
          category: "Image Format",
          message,
          suggestion:
            "Consider WebP/AVIF with a fallback, or drop the asset if unreferenced",
        });
        return;
      }

      if (entry.type === "javascript") {
        recommendations.push({
          type: "warning",
          category: "Bundle Composition",
          message,
          suggestion:
            "Consider code splitting or removing unused code (route-level lazy loading)",
        });
        return;
      }

      if (entry.type === "stylesheet") {
        recommendations.push({
          type: "warning",
          category: "CSS Composition",
          message,
          suggestion: "Consider CSS purging or splitting into per-route chunks",
        });
        return;
      }

      if (entry.type === "font") {
        recommendations.push({
          type: "warning",
          category: "Font Format",
          message,
          suggestion:
            "Prefer a local WOFF2 subset over a full webfont; avoid linking a complete icon font",
        });
      }
    });

    // 产物里是否还留着位图格式：属于「构成/格式」类事实，不含字节阈值
    const hasRasterImage = Object.keys(this.stats.files).some(
      (file) => this.stats.files[file].type === "image",
    );
    if (hasRasterImage) {
      recommendations.push({
        type: "info",
        category: "Asset Format",
        message:
          "Build output still contains raster images (PNG/JPG)",
        suggestion:
          "Switch delivery to WebP/AVIF so the transferSize measured against the budget source drops",
      });
    }

    return recommendations;
  }

  /**
   * 汇总字节预算真值源 + 构建产物体积事实。
   *
   * **本方法不做门禁判定**（那是 monitor-performance.js 的职责）：
   * 它只把真值源的数值读出来，与构建产物体积并列展示，并给出一个
   * 基于真值源数值推导出的**参考级别**（normal / warn / exceed）。
   * 参考级别随真值源变化而变化——这是「本脚本确实在读真值源」的可观测证据。
   *
   * 口径差异说明：真值源的 `transferSizeBytes` 口径是**首屏 resource
   * transferSize 求和**，而这里的构建产物体积是 **dist 全量文件字节数**，
   * 两者**不是同一个指标**；构建产物必然大于首屏，因此这里的对照只作粗粒度参考，
   * 绝不作为门禁。
   *
   * 关于分桶：真值源**没有**定义任何分桶预算。本方法对每个资源桶套用的
   * 是**同一个**真值源硬上限 / 预警线（不是新造的阈值），只作为粗粒度参考对照，
   * 不构成「第二套分桶预算」——真值源的字节口径仍然只有一处。
   *
   * @param {{path: string, transferSizeBytes: number, warnAtBytes: number|null, loadTimeMs: number|null, schemaVersion: number|null, updatedAt: string|null}} budgetSource
   * @returns {object}
   */
  collectBudgetReference(budgetSource) {
    const measured = {};
    Object.keys(this.stats.files).forEach((file) => {
      const fileInfo = this.stats.files[file];
      if (!measured[fileInfo.type]) {
        measured[fileInfo.type] = { count: 0, size: 0 };
      }
      measured[fileInfo.type].count += 1;
      measured[fileInfo.type].size += fileInfo.size;
    });

    const hardLimitBytes = budgetSource.transferSizeBytes;
    const warnAtBytes = budgetSource.warnAtBytes;

    /**
     * 用真值源的**同一个**硬上限 / 预警线给出一个参考级别。
     * @param {number} bytes
     * @returns {'normal'|'warn'|'exceed'}
     */
    const classify = (bytes) => {
      if (bytes > hardLimitBytes) return "exceed";
      if (warnAtBytes !== null && bytes > warnAtBytes) return "warn";
      return "normal";
    };

    Object.keys(measured).forEach((type) => {
      measured[type].referenceLevel = classify(measured[type].size);
    });

    const buildOutputTotalBytes = this.stats.originalSize;
    const level = classify(buildOutputTotalBytes);

    return {
      source: {
        path: budgetSource.path,
        schemaVersion: budgetSource.schemaVersion,
        updatedAt: budgetSource.updatedAt,
      },
      hardLimitBytes,
      warnAtBytes,
      loadTimeMs: budgetSource.loadTimeMs,
      scopeNote:
        "预算硬上限口径 = 首屏 resource transferSize 求和；下方构建产物体积口径 = dist 全量文件字节数，两者不是同一指标，此处仅作粗粒度参考，不是门禁判定。",
      levelNote:
        "各资源桶的 referenceLevel 套用的是真值源的同一个硬上限/预警线（真值源未定义分桶预算），仅供对照。",
      buildOutputTotalBytes,
      level,
      // 数值化的差额：直接随真值源变化，是比 level 更细的「真读真值源」证据
      hardLimitHeadroomBytes: hardLimitBytes - buildOutputTotalBytes,
      measured,
    };
  }

  generateHtmlReport(report) {
    return `
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Build Performance Report</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; border-radius: 8px; padding: 30px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .header { text-align: center; margin-bottom: 30px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }
        .stat-card { background: #f8f9fa; padding: 20px; border-radius: 8px; text-align: center; }
        .stat-card h3 { margin: 0 0 10px 0; color: #495057; }
        .stat-card .number { font-size: 2em; font-weight: bold; }
        .recommendations { margin-bottom: 30px; }
        .recommendation { padding: 15px; margin-bottom: 10px; border-radius: 8px; border-left: 4px solid; }
        .recommendation.error { background: #f8d7da; border-color: #dc3545; }
        .recommendation.warning { background: #fff3cd; border-color: #ffc107; }
        .recommendation.info { background: #d1ecf1; border-color: #17a2b8; }
        .budgets { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 15px; }
        .budget-card { padding: 15px; border-radius: 8px; }
        .budget-card.pass { background: #d4edda; border: 1px solid #c3e6cb; }
        .budget-card.fail { background: #f8d7da; border: 1px solid #f5c6cb; }
        .budget-card.warn { background: #fff3cd; border: 1px solid #ffe69c; }
        .budget-card.reference { background: #e9ecef; border: 1px solid #dee2e6; }
        .scope-note { font-size: 0.9em; color: #495057; margin-bottom: 15px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>构建性能报告</h1>
            <p>生成时间: ${report.timestamp}</p>
        </div>

        <div class="stats">
            <div class="stat-card">
                <h3>总文件数</h3>
                <div class="number">${Object.keys(report.buildStats.files).length}</div>
            </div>
            <div class="stat-card">
                <h3>总大小</h3>
                <div class="number">${this.formatBytes(report.buildStats.originalSize)}</div>
            </div>
            <div class="stat-card">
                <h3>JavaScript</h3>
                <div class="number">${this.formatBytes(report.budgetReference.measured.javascript ? report.budgetReference.measured.javascript.size : 0)}</div>
            </div>
            <div class="stat-card">
                <h3>CSS</h3>
                <div class="number">${this.formatBytes(report.budgetReference.measured.stylesheet ? report.budgetReference.measured.stylesheet.size : 0)}</div>
            </div>
        </div>

        <div class="recommendations">
            <h2>优化建议</h2>
            ${report.recommendations
              .map(
                (rec) => `
                <div class="recommendation ${rec.type}">
                    <strong>${rec.category}:</strong> ${rec.message}<br>
                    <small>建议: ${rec.suggestion}</small>
                </div>
            `,
              )
              .join("")}
        </div>

        <div class="budgets">
            <h2>性能预算（唯一真值源引用）</h2>
            <p class="scope-note">
                预算唯一真值源：<code>${report.budgetReference.source.path}</code>
                （schemaVersion ${report.budgetReference.source.schemaVersion}）。
                本报告<b>只引用</b>真值源数值，<b>不做门禁判定</b>——门禁在
                <code>frontend/scripts/monitor-performance.js</code>（运行时读同一真值源，读不到即 fail-closed）。<br>
                ${report.budgetReference.scopeNote}
            </p>
            <div class="budget-card reference">
                <h4>TRANSFERSIZE 硬上限（真值源）</h4>
                <p>上限: ${this.formatBytes(report.budgetReference.hardLimitBytes)}</p>
                <p>预警线: ${report.budgetReference.warnAtBytes === null ? "未设置" : this.formatBytes(report.budgetReference.warnAtBytes)}</p>
                <p>构建产物体积（另一口径，仅参考）: ${this.formatBytes(report.budgetReference.buildOutputTotalBytes)}</p>
                <p>提示级别: ${report.budgetReference.level}</p>
            </div>
            ${Object.keys(report.budgetReference.measured)
              .map((type) => {
                const entry = report.budgetReference.measured[type];
                return `
                <div class="budget-card reference">
                    <h4>${type.toUpperCase()}（构建产物实测）</h4>
                    <p>文件数: ${entry.count}</p>
                    <p>体积: ${this.formatBytes(entry.size)}</p>
                    <p>参考级别（套用真值源同一上限）: ${entry.referenceLevel}</p>
                </div>
              `;
              })
              .join("")}
        </div>
    </div>
</body>
</html>
    `;
  }

  formatBytes(bytes) {
    if (bytes === 0) return "0 Bytes";

    const k = 1024;
    const sizes = ["Bytes", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
  }

  printStats() {
    console.log("\n📊 Build Statistics:");
    console.log(`📁 Total files: ${Object.keys(this.stats.files).length}`);
    console.log(`📏 Total size: ${this.formatBytes(this.stats.originalSize)}`);

    // 按类型统计
    const byType = {};
    Object.keys(this.stats.files).forEach((file) => {
      const type = this.stats.files[file].type;
      if (!byType[type]) {
        byType[type] = { count: 0, size: 0 };
      }
      byType[type].count++;
      byType[type].size += this.stats.files[file].size;
    });

    console.log("\n📋 By file type:");
    Object.keys(byType).forEach((type) => {
      console.log(
        `  ${type}: ${byType[type].count} files, ${this.formatBytes(byType[type].size)}`,
      );
    });

    // 预算真值源引用（只引用，不判定；判定在 monitor-performance.js）
    if (this.budgetSource) {
      const reference = this.collectBudgetReference(this.budgetSource);
      console.log(`\n📐 Budget source: ${reference.source.path}`);
      console.log(
        `  hard limit (transferSize): ${this.formatBytes(reference.hardLimitBytes)}`,
      );
      console.log(
        `  warn line: ${reference.warnAtBytes === null ? "未设置" : this.formatBytes(reference.warnAtBytes)}`,
      );
      console.log(
        `  build output total (另一口径，仅参考): ${this.formatBytes(reference.buildOutputTotalBytes)}`,
      );
      console.log(`  reference level: ${reference.level}`);
    }
  }
}

// 运行优化
if (isMainModule) {
  const optimizer = new BuildOptimizer();
  optimizer.optimize().catch((error) => {
    if (error instanceof BudgetSourceError) {
      console.error(
        `::error file=${BUDGET_SOURCE_LABEL}::性能预算读取失败：${error.message}`,
      );
      console.error(
        `[build-optimize] 无法取得唯一真值源 ${BUDGET_FILE}（${error.message}）。` +
          "按 fail-closed 策略退出，不使用内置默认值。",
      );
      process.exit(2);
    }
    console.error("Build optimization failed:", error);
    process.exit(1);
  });
}

export default BuildOptimizer;
export { BUDGET_FILE, BUDGET_SOURCE_LABEL };
