#!/usr/bin/env node

/**
 * 首屏传输量监控（Performance Monitoring / Performance Metrics job）。
 *
 * 预算口径唯一真值源：frontend/performance-budget.json。
 * 本脚本不含任何预算字面量，全部运行时读取；读取失败一律 fail-closed（exit 2），
 * 绝不静默回落到内置默认值——静默回落等于制造第四套口径。
 *
 * PERF-MONITOR-01（2026-11-07）修掉的三处监控盲区：
 *   ① 单一采样 URL → 多采样点（measurement.samplePoints），每个采样点用独立
 *      browser context（缓存隔离），互不串量；
 *   ② font 桶恒为 0 → 注入图标字形探针（measurement.iconProbe）强制浏览器下载
 *      @font-face 指向的图标字体，使「误链全量字体（+825 KB 级）」能被 font 桶打出；
 *   ③ 无目录级体积上限 → assetBudgets.fontsDirBytes 对 public/fonts/ 做目录级上限，
 *      超限进 violations（门禁判红），不是只告警。
 *
 * assetBudgets 的两个字体上限已于 2026-11-08 10:04 由用户正式签字，是**已签字的权威上限**
 * （不是建议值、不是待拍板项）。数值只存在于 performance-budget.json，本脚本运行时读取、不硬编码。
 */

import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'
import { chromium } from '@playwright/test'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const BUDGET_FILE = path.resolve(__dirname, '../performance-budget.json')
// 报告与 annotation 里用仓库相对路径，方便在 PR 上直接点开被指的文件
const BUDGET_FILE_LABEL = 'frontend/performance-budget.json'
const outputDir = path.resolve(__dirname, '../performance-reports')
// frontend/ 根目录：public/ 等资产目录都相对它解析
const frontendRoot = path.resolve(__dirname, '..')
const baseURL = process.env.BASE_URL || 'http://127.0.0.1:5173'

const OVERRIDE_ENV = 'PERF_BUDGET_TRANSFER_BYTES'
const CI_EVENTS_WITHOUT_OVERRIDE = ['push', 'schedule']

// 资源类型分桶：只按扩展名归类，不改变度量口径（transferSize 仍为全量资源求和）
const EXTENSION_BUCKET = {
  js: 'js',
  mjs: 'js',
  cjs: 'js',
  css: 'css',
  png: 'image',
  jpg: 'image',
  jpeg: 'image',
  gif: 'image',
  webp: 'image',
  avif: 'image',
  svg: 'image',
  ico: 'image',
  bmp: 'image',
  woff: 'font',
  woff2: 'font',
  ttf: 'font',
  otf: 'font',
  eot: 'font',
}

// 字体类资源判定（等待 @font-face 请求出现在 resource entries 里）
const FONT_RESOURCE_PATTERN = /\.(woff2?|ttf|otf|eot)(\?|#|$)/i

/**
 * fail-closed：任何“预算读不到”的情形都必须硬退出，且不产出看起来通过的报告。
 * @param {string} reason 人类可读的失败原因
 * @returns {never}
 */
function failClosed(reason) {
  console.error(`::error file=${BUDGET_FILE_LABEL}::性能预算读取失败：${reason}`)
  console.error(
    `[monitor-performance] 无法取得唯一真值源 ${BUDGET_FILE}（${reason}）。` +
      '按 fail-closed 策略退出，不使用内置默认值。'
  )
  process.exit(2)
}

/**
 * 读取并校验 performance-budget.json。
 * @returns {{schemaVersion: number, updatedAt?: string, budgets: {loadTimeMs: number, transferSizeBytes: number, warnAtBytes: number}, ratchet: {targetBytes: number, deadline: string, blockedBy?: string}, reviewBy?: string, assetBudgets: {fontsDir: string, fontsDirBytes: number, fontBucketBytes: number}, measurement: {samplePoints: Array<{name: string, path: string, requireFont?: boolean}>, iconProbe: {className: string, fontFamily: string, codepoints: string[]}}}}
 */
function loadBudget() {
  let raw
  try {
    raw = fs.readFileSync(BUDGET_FILE, 'utf8')
  } catch (error) {
    failClosed(`文件缺失或不可读（${error && error.code ? error.code : error}）`)
  }

  let parsed
  try {
    parsed = JSON.parse(raw)
  } catch (error) {
    failClosed(`JSON 解析失败（${error && error.message ? error.message : error}）`)
  }

  const isPositiveInteger = (value) => typeof value === 'number' && Number.isInteger(value) && value > 0

  if (!parsed || typeof parsed !== 'object') failClosed('顶层不是 JSON 对象')
  if (!isPositiveInteger(parsed.budgets && parsed.budgets.transferSizeBytes)) {
    failClosed('缺少 budgets.transferSizeBytes（或不是正整数）')
  }
  if (!isPositiveInteger(parsed.budgets.loadTimeMs)) {
    failClosed('缺少 budgets.loadTimeMs（或不是正整数）')
  }
  if (!isPositiveInteger(parsed.budgets.warnAtBytes)) {
    failClosed('缺少 budgets.warnAtBytes（或不是正整数）')
  }
  if (!parsed.ratchet || !isPositiveInteger(parsed.ratchet.targetBytes)) {
    failClosed('缺少 ratchet.targetBytes（或不是正整数）')
  }
  if (!parsed.ratchet.deadline || typeof parsed.ratchet.deadline !== 'string') {
    failClosed('缺少 ratchet.deadline（临时放宽的到期日，缺失即视为无到期约束）')
  }

  // 多采样点：缺失即视为口径不可执行，必须 fail-closed（否则退回单点 ⇒ 盲区复发）
  const samplePoints = parsed.measurement && parsed.measurement.samplePoints
  if (!Array.isArray(samplePoints) || samplePoints.length === 0) {
    failClosed('缺少 measurement.samplePoints（至少一个采样点；缺失即退回单点采样 ⇒ 监控盲区复发）')
  }
  samplePoints.forEach((point, index) => {
    if (!point || typeof point.name !== 'string' || !point.name) {
      failClosed(`measurement.samplePoints[${index}] 缺少 name`)
    }
    if (typeof point.path !== 'string' || !point.path.startsWith('/')) {
      failClosed(`measurement.samplePoints[${index}]（${point && point.name}）的 path 必须是以 / 开头的字符串`)
    }
  })

  // 图标字形探针：没有它 font 桶恒为 0，字体回退全量打不出来
  const iconProbe = parsed.measurement && parsed.measurement.iconProbe
  if (!iconProbe || typeof iconProbe.className !== 'string' || !iconProbe.className) {
    failClosed('缺少 measurement.iconProbe.className（图标字形探针；缺失则 font 桶恒为 0）')
  }
  if (typeof iconProbe.fontFamily !== 'string' || !iconProbe.fontFamily) {
    failClosed('缺少 measurement.iconProbe.fontFamily（图标字形探针；缺失则无法强制加载 @font-face）')
  }
  const codepoints = iconProbe.codepoints
  if (!Array.isArray(codepoints) || codepoints.length === 0) {
    failClosed('缺少 measurement.iconProbe.codepoints（至少一个十六进制码位）')
  }
  codepoints.forEach((codepoint, index) => {
    const parsedCode = typeof codepoint === 'string' ? parseInt(codepoint, 16) : NaN
    if (!Number.isInteger(parsedCode) || parsedCode <= 0) {
      failClosed(`measurement.iconProbe.codepoints[${index}] 不是合法十六进制码位：${codepoint}`)
    }
  })

  // 资产级（目录/分桶）体积上限：缺失即视为没有这层门禁，必须 fail-closed
  const assetBudgets = parsed.assetBudgets
  if (!assetBudgets || typeof assetBudgets !== 'object') {
    failClosed('缺少 assetBudgets（目录/分桶体积上限；缺失即失去字体回退的目录级拦截）')
  }
  if (!isPositiveInteger(assetBudgets.fontsDirBytes)) {
    failClosed('缺少 assetBudgets.fontsDirBytes（或不是正整数）')
  }
  if (!isPositiveInteger(assetBudgets.fontBucketBytes)) {
    failClosed('缺少 assetBudgets.fontBucketBytes（或不是正整数）')
  }
  if (typeof assetBudgets.fontsDir !== 'string' || !assetBudgets.fontsDir) {
    failClosed('缺少 assetBudgets.fontsDir（相对 frontend/ 的目录路径）')
  }

  return parsed
}

/**
 * 解析 PERF_BUDGET_TRANSFER_BYTES 覆盖（PM 裁决 5：只允许上调，CI 内禁用）。
 * @param {number} defaultLimit 真值源里的硬上限
 * @returns {{limit: number, override: null | {from: number, to: number, by: 'env'}, violation: null | object}}
 */
function resolveEffectiveLimit(defaultLimit) {
  const rawValue = process.env[OVERRIDE_ENV]
  if (rawValue === undefined || rawValue.trim() === '') {
    return { limit: defaultLimit, override: null, violation: null }
  }

  const parsedValue = Number(rawValue.trim())
  if (!Number.isInteger(parsedValue) || parsedValue <= 0) {
    failClosed(`${OVERRIDE_ENV} 不是合法正整数：${rawValue}`)
  }
  // 只允许放宽；调紧会让门禁在无人记得回收的情况下“莫名其妙红”
  if (parsedValue < defaultLimit) {
    failClosed(
      `${OVERRIDE_ENV}=${parsedValue} 低于真值源硬上限 ${defaultLimit}，覆盖只允许上调（放宽），已拒绝`
    )
  }

  const eventName = process.env.GITHUB_EVENT_NAME || ''
  const override = { from: defaultLimit, to: parsedValue, by: 'env' }
  const violation = CI_EVENTS_WITHOUT_OVERRIDE.includes(eventName)
    ? {
        metric: 'overrideNotAllowedInCI',
        actual: parsedValue,
        budget: defaultLimit,
        detail: `GITHUB_EVENT_NAME=${eventName} 场景下禁止用 ${OVERRIDE_ENV} 覆盖预算口径（绕过只能改 workflow 文件并入人审）`,
      }
    : null

  console.log(
    `::warning::预算被环境变量覆盖为 ${parsedValue} B（${(parsedValue / 1024).toFixed(0)} KB），` +
      `真值源默认 ${defaultLimit} B（${(defaultLimit / 1024).toFixed(0)} KB）`
  )

  return { limit: parsedValue, override, violation }
}

/**
 * 资源名 → 分桶名。仅用于报告的可读性，不参与任何判定。
 * @param {string} resourceName
 * @returns {'js'|'css'|'image'|'font'|'other'}
 */
function categorize(resourceName) {
  let pathname = resourceName
  try {
    pathname = new URL(resourceName).pathname
  } catch {
    // 相对路径（如 /login-bg.png）交给下面的字符串处理
  }
  const clean = pathname.split('?')[0].split('#')[0]
  const dotIndex = clean.lastIndexOf('.')
  if (dotIndex === -1) return 'other'
  const extension = clean.slice(dotIndex + 1).toLowerCase()
  return EXTENSION_BUCKET[extension] || 'other'
}

/**
 * 判定 ratchet / reviewBy 是否已过期（到期日当天不算过期，便于团队在当天收紧）。
 * @param {{deadline: string, targetBytes: number}} ratchet
 * @param {string|undefined} reviewBy
 * @returns {{reviewDate: string, isOverdue: boolean}}
 */
function evaluateReviewDeadline(ratchet, reviewBy) {
  const candidates = [ratchet.deadline, reviewBy].filter((value) => typeof value === 'string' && value)
  const reviewDate = candidates.sort().at(-1)
  const today = new Date().toISOString().slice(0, 10)
  return { reviewDate, isOverdue: today > reviewDate }
}

/**
 * 拼接采样 URL：base origin 来自 BASE_URL，采样路径来自真值源。
 * @param {string} base
 * @param {string} samplePath
 * @returns {string}
 */
function resolveSampleUrl(base, samplePath) {
  const origin = base.replace(/\/+$/, '')
  return origin + (samplePath.startsWith('/') ? samplePath : `/${samplePath}`)
}

/**
 * 统计目录内所有文件的字节总数（递归）。
 * @param {string} dirPath
 * @returns {{exists: boolean, bytes: number, files: Array<{name: string, bytes: number}>}}
 */
function sumDirectoryBytes(dirPath) {
  if (!fs.existsSync(dirPath)) {
    return { exists: false, bytes: 0, files: [] }
  }
  const files = []
  const walk = (current) => {
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name)
      if (entry.isDirectory()) {
        walk(full)
      } else if (entry.isFile()) {
        files.push({ name: path.relative(dirPath, full), bytes: fs.statSync(full).size })
      }
    }
  }
  walk(dirPath)
  const bytes = files.reduce((total, file) => total + file.bytes, 0)
  return { exists: true, bytes, files }
}

/**
 * 注入图标字形探针：强制浏览器下载 @font-face 指向的图标字体。
 * 这是 PERF-MONITOR-01 修掉的「font 桶恒为 0」盲区的关键动作——
 * 页面自身可能一个 ti-* 图标都没有，但字体一旦被误链成全量包，
 * 探针仍会把那份全量字体拉下来，font 桶随之爆表。
 * @param {import('@playwright/test').Page} page
 * @param {{className: string, fontFamily: string, codepoints: string[]}} iconProbe
 * @returns {Promise<boolean>} 是否观察到字体资源请求
 */
async function injectIconProbe(page, iconProbe) {
  const text = iconProbe.codepoints.map((codepoint) => String.fromCodePoint(parseInt(codepoint, 16))).join('')

  await page.evaluate(
    ({ className, fontFamily, probeText }) => {
      const probe = document.createElement('span')
      probe.setAttribute('data-perf-icon-probe', '')
      probe.className = className
      // 放到视口外但仍然参与布局/绘制 —— 字体仍会被下载；
      // 若用 display:none / visibility:hidden，浏览器会跳过字体加载。
      probe.style.cssText = 'position:absolute;left:-9999px;top:0;font-size:16px;line-height:1;'
      probe.textContent = probeText
      document.body.appendChild(probe)
      if (document.fonts && typeof document.fonts.load === 'function') {
        // 显式请求字体族，触发 @font-face 的网络下载（不等字符是否落在 cmap 内）
        document.fonts.load(`16px "${fontFamily}"`, probeText).catch(() => {})
      }
    },
    { className: iconProbe.className, fontFamily: iconProbe.fontFamily, probeText: text }
  )

  try {
    await page.waitForFunction(
      (pattern) =>
        performance
          .getEntriesByType('resource')
          .some((resource) => new RegExp(pattern, 'i').test(resource.name)),
      FONT_RESOURCE_PATTERN.source,
      { timeout: 10000 }
    )
    return true
  } catch {
    // 没观察到字体请求：不中断流程，交给上层按 font 桶判定（0 ⇒ fontBucketEmpty 违规）
    return false
  }
}

/**
 * 采集单个采样点的指标。
 * @param {import('@playwright/test').Browser} browser
 * @param {{name: string, path: string, requireFont?: boolean}} samplePoint
 * @param {{baseUrl: string, iconProbe: object}} options
 * @returns {Promise<{url: string, duration: number, metrics: object, budgetBreakdown: object, fontProbeLoaded: boolean}>}
 */
async function measureSamplePoint(browser, samplePoint, options) {
  const url = resolveSampleUrl(options.baseUrl, samplePoint.path)
  // 每个采样点独立 context ⇒ HTTP 缓存隔离，采样点之间互不串量
  const context = await browser.newContext()
  try {
    const page = await context.newPage()
    const startedAt = Date.now()
    await page.goto(url, { waitUntil: 'networkidle', timeout: 120000 })

    let fontProbeLoaded = false
    if (samplePoint.requireFont) {
      fontProbeLoaded = await injectIconProbe(page, options.iconProbe)
    }

    const collected = await page.evaluate(() => {
      const navigation = performance.getEntriesByType('navigation')[0]
      const resources = performance.getEntriesByType('resource')
      return {
        loadTime: navigation ? navigation.loadEventEnd - navigation.startTime : 0,
        transferSize: resources.reduce((total, resource) => total + (resource.transferSize || 0), 0),
        resourceCount: resources.length,
        resourceNames: resources.map((resource) => resource.name),
        resourceTransferSizes: resources.map((resource) => resource.transferSize || 0),
      }
    })

    const budgetBreakdown = { js: 0, css: 0, image: 0, font: 0, other: 0 }
    collected.resourceNames.forEach((name, index) => {
      budgetBreakdown[categorize(name)] += collected.resourceTransferSizes[index]
    })

    return {
      url,
      duration: Date.now() - startedAt,
      metrics: {
        loadTime: collected.loadTime,
        transferSize: collected.transferSize,
        resourceCount: collected.resourceCount,
      },
      budgetBreakdown,
      fontProbeLoaded,
    }
  } finally {
    await context.close()
  }
}

async function monitor() {
  const budgetFile = loadBudget()
  const { budgets, ratchet } = budgetFile
  const { limit, override, violation: overrideViolation } = resolveEffectiveLimit(budgets.transferSizeBytes)
  const { assetBudgets, measurement } = budgetFile
  const samplePoints = measurement.samplePoints
  const iconProbe = measurement.iconProbe

  const effectiveBudgets = {
    loadTimeMs: budgets.loadTimeMs,
    transferSizeBytes: limit,
    warnAtBytes: budgets.warnAtBytes,
  }

  fs.mkdirSync(outputDir, { recursive: true })
  const browser = await chromium.launch({ headless: true })
  try {
    const results = []
    const globalViolations = []
    let warned = false

    for (const samplePoint of samplePoints) {
      const measured = await measureSamplePoint(browser, samplePoint, {
        baseUrl: baseURL,
        iconProbe,
      })

      const { metrics, budgetBreakdown } = measured
      const violations = []

      if (metrics.loadTime > effectiveBudgets.loadTimeMs) {
        violations.push({
          metric: 'loadTime',
          actual: metrics.loadTime,
          budget: effectiveBudgets.loadTimeMs,
          detail: `采样点 ${samplePoint.name}`,
        })
      }

      if (metrics.transferSize > effectiveBudgets.warnAtBytes && metrics.transferSize <= limit) {
        warned = true
        console.log(
          `::warning file=${BUDGET_FILE_LABEL}::transferSize ${metrics.transferSize} B ` +
            `已超预警线 ${(effectiveBudgets.warnAtBytes / 1024).toFixed(0)} KB` +
            `（硬上限 ${(limit / 1024).toFixed(0)} KB，采样点 ${samplePoint.name}）`
        )
      }
      if (metrics.transferSize > limit) {
        // 脚本本身不判红：由 gate step 依据 violations 判定，保证 artifact 一定被上传
        violations.push({
          metric: 'transferSize',
          actual: metrics.transferSize,
          budget: limit,
          detail: `采样点 ${samplePoint.name}`,
        })
      }

      // font 桶上限：拦截「误链全量字体」（+825 KB 级）
      if (budgetBreakdown.font > assetBudgets.fontBucketBytes) {
        violations.push({
          metric: 'fontBucket',
          actual: budgetBreakdown.font,
          budget: assetBudgets.fontBucketBytes,
          detail:
            `采样点 ${samplePoint.name} 的字体传输量 ${budgetBreakdown.font} B 超上限 ` +
            `${assetBudgets.fontBucketBytes} B（疑似误链全量图标字体）`,
        })
      }

      // font 桶为 0 本身就是盲区复发：要求有字体的采样点却一个字体字节都没拉到
      if (samplePoint.requireFont && budgetBreakdown.font <= 0) {
        violations.push({
          metric: 'fontBucketEmpty',
          actual: budgetBreakdown.font,
          budget: assetBudgets.fontBucketBytes,
          detail:
            `采样点 ${samplePoint.name} 要求测量图标字体（requireFont=true），但 font 桶为 0 B —— ` +
            '要么 @font-face 没被加载/已丢失，要么图标字形探针失效；此状态下字体回退全量将无法被门禁发现',
        })
      }

      results.push({
        samplePoint: samplePoint.name,
        path: samplePoint.path,
        url: measured.url,
        duration: measured.duration,
        metrics,
        budgets: effectiveBudgets,
        budgetBreakdown,
        fontProbeLoaded: measured.fontProbeLoaded,
        warned: metrics.transferSize > effectiveBudgets.warnAtBytes,
        violations,
      })
    }

    // —— 全局（与采样点无关）的违规项，统一挂在第一个采样点上 ——
    // 原因：workflow 的 gate 表达式只统计 .results[]，顶层 violations 会被漏掉。
    const fontsDirPath = path.resolve(frontendRoot, assetBudgets.fontsDir)
    const fontsDir = sumDirectoryBytes(fontsDirPath)
    if (!fontsDir.exists) {
      globalViolations.push({
        metric: 'fontsDirMissing',
        actual: 0,
        budget: assetBudgets.fontsDirBytes,
        detail: `字体目录 ${assetBudgets.fontsDir} 不存在（前端相对路径：${fontsDirPath}）`,
      })
    } else if (fontsDir.bytes > assetBudgets.fontsDirBytes) {
      globalViolations.push({
        metric: 'fontsDirBytes',
        actual: fontsDir.bytes,
        budget: assetBudgets.fontsDirBytes,
        detail:
          `${assetBudgets.fontsDir} 目录体积 ${fontsDir.bytes} B 超上限 ${assetBudgets.fontsDirBytes} B；` +
          `文件明细：${fontsDir.files.map((file) => `${file.name}=${file.bytes}B`).join(', ')}`,
      })
    }

    const { reviewDate, isOverdue } = evaluateReviewDeadline(ratchet, budgetFile.reviewBy)
    if (isOverdue && limit > ratchet.targetBytes) {
      globalViolations.push({
        metric: 'budgetReviewOverdue',
        actual: limit,
        budget: ratchet.targetBytes,
        detail:
          `临时放宽已于 ${reviewDate} 到期，生效上限 ${limit} B 仍高于 ratchet 目标 ${ratchet.targetBytes} B` +
          (ratchet.blockedBy ? `（解锁条件 ${ratchet.blockedBy} 未完成）` : ''),
      })
    }

    if (overrideViolation) {
      console.log(
        `::error::检测到 ${OVERRIDE_ENV} 在 ${process.env.GITHUB_EVENT_NAME} 事件中被使用，判 overrideNotAllowedInCI 违规`
      )
      globalViolations.push(overrideViolation)
    }

    if (results.length > 0) {
      results[0].violations.push(...globalViolations)
    }

    const budgetSource = {
      path: BUDGET_FILE_LABEL,
      schemaVersion: budgetFile.schemaVersion === undefined ? null : budgetFile.schemaVersion,
      updatedAt: budgetFile.updatedAt || null,
      reviewDate,
    }

    const assetSizes = {
      fontsDir: {
        path: assetBudgets.fontsDir,
        bytes: fontsDir.bytes,
        budget: assetBudgets.fontsDirBytes,
        exists: fontsDir.exists,
        files: fontsDir.files,
      },
      fontBucket: {
        bytes: results.length ? Math.max(...results.map((result) => result.budgetBreakdown.font)) : 0,
        budget: assetBudgets.fontBucketBytes,
      },
    }

    const report = {
      timestamp: new Date().toISOString(),
      baseURL,
      budgets: effectiveBudgets,
      budgetSource,
      assetSizes,
      override,
      results,
    }
    const reportPath = path.join(outputDir, 'performance-report.json')
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2))

    const allViolations = results.flatMap((result) => result.violations)
    const statusLine = allViolations.length
      ? `Budget violations detected (${allViolations.map((violation) => violation.metric).join(', ')})`
      : warned
        ? 'Within hard budget, above warning line'
        : 'Within budgets'

    const summaryLines = [
      '## Performance Report',
      '',
      `- **Base URL**: ${baseURL}`,
      `- **Budget source**: ${budgetSource.path} (schemaVersion ${budgetSource.schemaVersion})`,
      `- **Sample points**: ${results.map((result) => result.samplePoint).join(', ')}`,
      `- **Fonts dir**: ${assetSizes.fontsDir.path} = ${assetSizes.fontsDir.bytes} B (limit ${assetSizes.fontsDir.budget} B)`,
      `- **Font bucket**: ${assetSizes.fontBucket.bytes} B (limit ${assetSizes.fontBucket.budget} B)`,
      `- **Override**: ${override ? `${override.to} B by ${override.by} (from ${override.from} B)` : 'none'}`,
      `- **Status**: ${statusLine}`,
      '',
      '| Sample point | Load time | Transfer size | js | css | image | font | other | Violations |',
      '|---|---|---|---|---|---|---|---|---|',
    ]
    for (const result of results) {
      const breakdown = result.budgetBreakdown
      summaryLines.push(
        `| ${result.samplePoint} | ${result.metrics.loadTime.toFixed(0)} ms | ` +
          `${(result.metrics.transferSize / 1024).toFixed(2)} KB | ${breakdown.js} | ${breakdown.css} | ` +
          `${breakdown.image} | ${breakdown.font} | ${breakdown.other} | ${result.violations.length} |`
      )
    }
    summaryLines.push('')

    fs.writeFileSync(path.join(outputDir, 'performance-summary.md'), `${summaryLines.join('\n')}\n`)
    console.log(summaryLines.join('\n'))
  } finally {
    await browser.close()
  }
}

monitor().catch((error) => {
  console.error(error)
  process.exitCode = 1
})
