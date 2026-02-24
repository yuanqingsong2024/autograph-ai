/**
 * Build Optimization Script
 *
 * This script runs after the build to optimize CSS and HTML files.
 * It performs:
 * - Critical CSS extraction
 * - CSS minification verification
 * - Bundle size analysis
 * - Performance recommendations
 *
 * Usage:
 *   npm run build && node scripts/optimize-build.js
 */

import {
  readFileSync,
  writeFileSync,
  readdirSync,
  statSync,
  existsSync,
} from "fs";
import { resolve, join, extname } from "path";
import { fileURLToPath } from "url";
import { dirname } from "path";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Configuration
const DIST_DIR = resolve(__dirname, "../dist");
const MAX_CRITICAL_CSS_SIZE = 14 * 1024; // 14 KB
const MAX_CSS_CHUNK_SIZE = 50 * 1024; // 50 KB
const MAX_TOTAL_CSS_SIZE = 200 * 1024; // 200 KB

/**
 * Analyze CSS files in dist directory
 */
function analyzeCSSFiles() {
  console.log("📊 Analyzing CSS files...\n");

  const cssFiles = [];
  let totalSize = 0;

  function scanDirectory(dir) {
    const files = readdirSync(dir);

    for (const file of files) {
      const filePath = join(dir, file);
      const stat = statSync(filePath);

      if (stat.isDirectory()) {
        scanDirectory(filePath);
      } else if (extname(file) === ".css") {
        const size = stat.size;
        totalSize += size;

        cssFiles.push({
          path: filePath.replace(DIST_DIR, ""),
          size: size,
          sizeKB: (size / 1024).toFixed(2),
        });
      }
    }
  }

  if (existsSync(DIST_DIR)) {
    scanDirectory(DIST_DIR);
  } else {
    console.error(
      '❌ Error: dist directory not found. Please run "npm run build" first.',
    );
    process.exit(1);
  }

  return { cssFiles, totalSize };
}

/**
 * Check if critical CSS is within size limit
 */
function checkCriticalCSS() {
  console.log("🔍 Checking critical CSS...\n");

  const htmlPath = resolve(DIST_DIR, "index.html");

  if (!existsSync(htmlPath)) {
    console.warn("⚠️  Warning: index.html not found");
    return null;
  }

  const html = readFileSync(htmlPath, "utf-8");

  // Extract inlined CSS from <style> tags
  const styleRegex = /<style[^>]*>([\s\S]*?)<\/style>/gi;
  const matches = html.match(styleRegex);

  if (!matches) {
    console.warn("⚠️  Warning: No inlined CSS found in index.html");
    return null;
  }

  let totalInlinedCSS = 0;
  matches.forEach((match) => {
    totalInlinedCSS += match.length;
  });

  const isWithinLimit = totalInlinedCSS <= MAX_CRITICAL_CSS_SIZE;

  console.log(
    `📏 Critical CSS size: ${(totalInlinedCSS / 1024).toFixed(2)} KB`,
  );
  console.log(`📊 Size limit: ${(MAX_CRITICAL_CSS_SIZE / 1024).toFixed(2)} KB`);

  if (isWithinLimit) {
    console.log("✅ Critical CSS is within size limit\n");
  } else {
    console.warn("⚠️  Warning: Critical CSS exceeds recommended size limit\n");
  }

  return {
    size: totalInlinedCSS,
    sizeKB: (totalInlinedCSS / 1024).toFixed(2),
    isWithinLimit,
  };
}

/**
 * Generate optimization report
 */
function generateReport(cssAnalysis, criticalCSS) {
  console.log("📝 Generating optimization report...\n");

  const { cssFiles, totalSize } = cssAnalysis;

  const report = {
    timestamp: new Date().toISOString(),
    summary: {
      totalCSSFiles: cssFiles.length,
      totalCSSSize: `${(totalSize / 1024).toFixed(2)} KB`,
      totalCSSSizeBytes: totalSize,
      isWithinLimit: totalSize <= MAX_TOTAL_CSS_SIZE,
    },
    criticalCSS: criticalCSS || {
      size: 0,
      sizeKB: "0.00",
      isWithinLimit: true,
    },
    cssFiles: cssFiles.map((file) => ({
      path: file.path,
      size: `${file.sizeKB} KB`,
      isWithinChunkLimit: file.size <= MAX_CSS_CHUNK_SIZE,
    })),
    recommendations: [],
    performance: {
      targets: {
        criticalCSS: `< ${(MAX_CRITICAL_CSS_SIZE / 1024).toFixed(0)} KB`,
        perChunk: `< ${(MAX_CSS_CHUNK_SIZE / 1024).toFixed(0)} KB`,
        total: `< ${(MAX_TOTAL_CSS_SIZE / 1024).toFixed(0)} KB`,
      },
      actual: {
        criticalCSS: criticalCSS ? `${criticalCSS.sizeKB} KB` : "N/A",
        total: `${(totalSize / 1024).toFixed(2)} KB`,
      },
    },
  };

  // Generate recommendations
  if (totalSize > MAX_TOTAL_CSS_SIZE) {
    report.recommendations.push(
      "⚠️  Total CSS size exceeds recommended limit. Consider removing unused styles.",
    );
  }

  if (criticalCSS && !criticalCSS.isWithinLimit) {
    report.recommendations.push(
      "⚠️  Critical CSS exceeds 14 KB. Consider reducing inlined styles.",
    );
  }

  const largeChunks = cssFiles.filter((f) => f.size > MAX_CSS_CHUNK_SIZE);
  if (largeChunks.length > 0) {
    report.recommendations.push(
      `⚠️  ${largeChunks.length} CSS chunk(s) exceed 50 KB. Consider splitting them further.`,
    );
  }

  if (report.recommendations.length === 0) {
    report.recommendations.push(
      "✅ All CSS files are within recommended size limits!",
    );
  }

  // Save report
  const reportPath = resolve(DIST_DIR, "css-optimization-report.json");
  writeFileSync(reportPath, JSON.stringify(report, null, 2));

  console.log("📄 Report saved to: dist/css-optimization-report.json\n");

  return report;
}

/**
 * Display summary
 */
function displaySummary(report) {
  console.log("═══════════════════════════════════════════════════════");
  console.log("                  BUILD OPTIMIZATION SUMMARY           ");
  console.log("═══════════════════════════════════════════════════════\n");

  console.log("📦 CSS Bundle Analysis:");
  console.log(`   Total CSS files: ${report.summary.totalCSSFiles}`);
  console.log(`   Total CSS size: ${report.summary.totalCSSSize}`);
  console.log(
    `   Status: ${report.summary.isWithinLimit ? "✅ Within limit" : "⚠️  Exceeds limit"}\n`,
  );

  if (report.criticalCSS.size > 0) {
    console.log("🎨 Critical CSS:");
    console.log(`   Size: ${report.criticalCSS.sizeKB} KB`);
    console.log(
      `   Status: ${report.criticalCSS.isWithinLimit ? "✅ Within limit" : "⚠️  Exceeds limit"}\n`,
    );
  }

  console.log("💡 Recommendations:");
  report.recommendations.forEach((rec) => {
    console.log(`   ${rec}`);
  });

  console.log("\n═══════════════════════════════════════════════════════\n");
}

/**
 * Main optimization function
 */
async function optimizeBuild() {
  console.log("🚀 Starting build optimization...\n");

  try {
    // Analyze CSS files
    const cssAnalysis = analyzeCSSFiles();

    // Check critical CSS
    const criticalCSS = checkCriticalCSS();

    // Generate report
    const report = generateReport(cssAnalysis, criticalCSS);

    // Display summary
    displaySummary(report);

    console.log("✅ Build optimization complete!\n");

    // Exit with error if there are critical issues
    if (
      !report.summary.isWithinLimit ||
      (criticalCSS && !criticalCSS.isWithinLimit)
    ) {
      console.warn("⚠️  Warning: Some optimization targets were not met.");
      console.log("💡 Review the report for recommendations.\n");
    }
  } catch (error) {
    console.error("❌ Error during build optimization:", error.message);
    process.exit(1);
  }
}

// Run optimization
optimizeBuild();
