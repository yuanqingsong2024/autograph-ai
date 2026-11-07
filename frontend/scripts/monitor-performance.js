#!/usr/bin/env node

/**
 * 首屏传输量监控（Performance Monitoring / Performance Metrics job）。
 *
 * 预算口径唯一真值源：frontend/performance-budget.json。
 * 本脚本不含任何预算字面量，全部运行时读取；读取失败一律 fail-closed（exit 2），
 * 绝不静默回落到内置默认值——静默回落等于制造第四套口径。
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
 * @returns {{schemaVersion: number, updatedAt?: string, budgets: {loadTimeMs: number, transferSizeBytes: number, warnAtBytes: number}, ratchet: {targetBytes: number, deadline: string, blockedBy?: string}, reviewBy?: string}}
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

async function monitor() {
  const budgetFile = loadBudget()
  const { budgets, ratchet } = budgetFile
  const { limit, override, violation: overrideViolation } = resolveEffectiveLimit(budgets.transferSizeBytes)

  const effectiveBudgets = {
    loadTimeMs: budgets.loadTimeMs,
    transferSizeBytes: limit,
    warnAtBytes: budgets.warnAtBytes,
  }

  fs.mkdirSync(outputDir, { recursive: true })
  const browser = await chromium.launch({ headless: true })
  try {
    const page = await browser.newPage()
    const startedAt = Date.now()
    await page.goto(baseURL, { waitUntil: 'networkidle', timeout: 120000 })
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

    const metrics = {
      loadTime: collected.loadTime,
      transferSize: collected.transferSize,
      resourceCount: collected.resourceCount,
    }

    const violations = []
    if (metrics.loadTime > effectiveBudgets.loadTimeMs) {
      violations.push({ metric: 'loadTime', actual: metrics.loadTime, budget: effectiveBudgets.loadTimeMs })
    }

    let warned = false
    if (metrics.transferSize > effectiveBudgets.warnAtBytes && metrics.transferSize <= limit) {
      warned = true
      console.log(
        `::warning file=${BUDGET_FILE_LABEL}::transferSize ${metrics.transferSize} B ` +
          `已超预警线 ${(effectiveBudgets.warnAtBytes / 1024).toFixed(0)} KB` +
          `（硬上限 ${(limit / 1024).toFixed(0)} KB）`
      )
    }
    if (metrics.transferSize > limit) {
      // 脚本本身不判红：由 gate step 依据 violations 判定，保证 artifact 一定被上传
      violations.push({ metric: 'transferSize', actual: metrics.transferSize, budget: limit })
    }

    const { reviewDate, isOverdue } = evaluateReviewDeadline(ratchet, budgetFile.reviewBy)
    if (isOverdue && limit > ratchet.targetBytes) {
      violations.push({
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
      violations.push(overrideViolation)
    }

    const budgetSource = {
      path: BUDGET_FILE_LABEL,
      schemaVersion: budgetFile.schemaVersion === undefined ? null : budgetFile.schemaVersion,
      updatedAt: budgetFile.updatedAt || null,
      reviewDate,
    }

    const result = {
      url: baseURL,
      duration: Date.now() - startedAt,
      metrics,
      budgets: effectiveBudgets,
      budgetSource,
      budgetBreakdown,
      warned,
      override,
      violations,
    }

    const reportPath = path.join(outputDir, 'performance-report.json')
    fs.writeFileSync(reportPath, JSON.stringify({ timestamp: new Date().toISOString(), results: [result] }, null, 2))

    const statusLine = violations.length
      ? `Budget violations detected (${violations.map((violation) => violation.metric).join(', ')})`
      : warned
        ? 'Within hard budget, above warning line'
        : 'Within budgets'

    const summary = [
      '## Performance Report',
      '',
      `- **URL**: ${baseURL}`,
      `- **Load time**: ${metrics.loadTime.toFixed(0)} ms (budget ${effectiveBudgets.loadTimeMs} ms)`,
      `- **Transfer size**: ${(metrics.transferSize / 1024).toFixed(2)} KB (hard ${(effectiveBudgets.transferSizeBytes / 1024).toFixed(0)} KB, warn ${(effectiveBudgets.warnAtBytes / 1024).toFixed(0)} KB)`,
      `- **Budget source**: ${budgetSource.path} (schemaVersion ${budgetSource.schemaVersion})`,
      `- **Breakdown (B)**: js ${budgetBreakdown.js} / css ${budgetBreakdown.css} / image ${budgetBreakdown.image} / font ${budgetBreakdown.font} / other ${budgetBreakdown.other}`,
      `- **Resources**: ${metrics.resourceCount}`,
      `- **Override**: ${override ? `${override.to} B by ${override.by} (from ${override.from} B)` : 'none'}`,
      `- **Status**: ${statusLine}`,
    ].join('\n') + '\n'

    fs.writeFileSync(path.join(outputDir, 'performance-summary.md'), summary)
    console.log(summary)
  } finally {
    await browser.close()
  }
}

monitor().catch((error) => {
  console.error(error)
  process.exitCode = 1
})
