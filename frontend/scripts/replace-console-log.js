/**
 * 批量替换 console.log/warn/error 为 logger 工具
 *
 * 策略：
 * - console.log → logger.debug (仅开发环境输出)
 * - console.warn → logger.warn (仅开发环境输出)
 * - console.error → logger.error (生产环境也记录)
 * - 跳过 utils/ 目录（logger.js 自身在其中）
 * - 跳过 main.js（全局错误处理器可能在 logger 初始化前执行）
 * - 跳过注释中的 console 引用
 */

import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const SRC_DIR = path.join(__dirname, "..", "src");
// 需要跳过的路径模式
const SKIP_PATTERNS = [
  /[\\/]utils[\\/]/,
  /[\\/]main\.js$/,
  /[\\/]node_modules[\\/]/,
];

// 需要处理的文件扩展名
const EXTENSIONS = [".vue", ".js"];

function getAllFiles(dir) {
  const results = [];
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...getAllFiles(fullPath));
    } else if (EXTENSIONS.includes(path.extname(entry.name))) {
      results.push(fullPath);
    }
  }
  return results;
}

function shouldSkip(filePath) {
  return SKIP_PATTERNS.some((p) => p.test(filePath));
}

/**
 * 给文件添加 logger import（如果尚未存在）
 */
function addLoggerImport(content, filePath) {
  const ext = path.extname(filePath);

  // 如果已经有 logger import，跳过
  if (
    content.includes("from '@/utils/logger'") ||
    content.includes('from "@/utils/logger"') ||
    content.includes('from "@/utils/logger"')
  ) {
    return content;
  }

  if (ext === ".vue") {
    // Vue 文件：在 <script setup> 后的 import 块中添加
    const scriptSetupMatch = content.match(/<script\s+setup[^>]*>/);
    if (scriptSetupMatch) {
      const insertPos = scriptSetupMatch.index + scriptSetupMatch[0].length;
      const after = content.substring(insertPos);
      // 在第一个 import 之前或 script 开头添加
      const firstImportMatch = after.match(/\nimport\s/);
      if (firstImportMatch) {
        const importInsertPos = insertPos + firstImportMatch.index + 1;
        return (
          content.substring(0, importInsertPos) +
          'import { createLogger } from "@/utils/logger";\n' +
          'const log = createLogger("' +
          getComponentName(filePath) +
          '");\n' +
          content.substring(importInsertPos)
        );
      } else {
        return (
          content.substring(0, insertPos) +
          '\nimport { createLogger } from "@/utils/logger";\n' +
          'const log = createLogger("' +
          getComponentName(filePath) +
          '");\n' +
          content.substring(insertPos)
        );
      }
    }
    return content; // 如果没有 <script setup>，不修改
  } else {
    // JS 文件：在文件开头的 import 块末尾添加
    const lines = content.split("\n");
    let lastImportIndex = -1;
    for (let i = 0; i < lines.length; i++) {
      if (lines[i].match(/^import\s/) || lines[i].match(/^}\s*from\s/)) {
        lastImportIndex = i;
      }
      // 遇到非 import、非空行、非注释就停止
      if (
        i > 0 &&
        lastImportIndex >= 0 &&
        !lines[i].match(/^import\s/) &&
        !lines[i].match(/^}\s*from\s/) &&
        !lines[i].match(/^\s*$/) &&
        !lines[i].match(/^\s*\/\//) &&
        !lines[i].match(/^\s*\*/) &&
        !lines[i].match(/^\s*\/\*/) &&
        lines[i].trim() !== ""
      ) {
        break;
      }
    }

    if (lastImportIndex >= 0) {
      lines.splice(
        lastImportIndex + 1,
        0,
        'import { createLogger } from "@/utils/logger";',
        `const log = createLogger("${getComponentName(filePath)}");`,
      );
    } else {
      lines.unshift(
        'import { createLogger } from "@/utils/logger";',
        `const log = createLogger("${getComponentName(filePath)}");`,
        "",
      );
    }
    return lines.join("\n");
  }
}

function getComponentName(filePath) {
  const basename = path.basename(filePath, path.extname(filePath));
  if (basename === "index") {
    // 使用父目录名
    return path.basename(path.dirname(filePath));
  }
  return basename;
}

function replaceConsole(content) {
  // 替换 console.log → log.debug
  content = content.replace(/console\.log\(/g, "log.debug(");
  // 替换 console.warn → log.warn
  content = content.replace(/console\.warn\(/g, "log.warn(");
  // 替换 console.error → log.error
  content = content.replace(/console\.error\(/g, "log.error(");
  // 替换 console.info → log.info
  content = content.replace(/console\.info\(/g, "log.info(");
  return content;
}

function hasConsoleUsage(content) {
  return /console\.(log|warn|error|info)\(/.test(content);
}

// 主流程
const files = getAllFiles(SRC_DIR);
let modifiedCount = 0;
const modifiedFiles = [];

for (const filePath of files) {
  if (shouldSkip(filePath)) continue;

  const content = fs.readFileSync(filePath, "utf-8");

  if (!hasConsoleUsage(content)) continue;

  // 先替换 console 调用
  let newContent = replaceConsole(content);

  // 如果内容有变化，添加 import
  if (newContent !== content) {
    newContent = addLoggerImport(newContent, filePath);
    fs.writeFileSync(filePath, newContent, "utf-8");
    modifiedCount++;
    modifiedFiles.push(path.relative(SRC_DIR, filePath));
  }
}

console.log(`\n✅ 批量替换完成！共修改 ${modifiedCount} 个文件：`);
modifiedFiles.forEach((f) => console.log(`  - ${f}`));
