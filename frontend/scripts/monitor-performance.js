#!/usr/bin/env node

import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'
import { chromium } from '@playwright/test'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const baseURL = process.env.BASE_URL || 'http://127.0.0.1:5173'
const outputDir = path.resolve(__dirname, '../performance-reports')
const budgets = { loadTime: 3000, transferSize: 2 * 1024 * 1024 }

async function monitor() {
  fs.mkdirSync(outputDir, { recursive: true })
  const browser = await chromium.launch({ headless: true })
  try {
    const page = await browser.newPage()
    const startedAt = Date.now()
    await page.goto(baseURL, { waitUntil: 'networkidle', timeout: 120000 })
    const metrics = await page.evaluate(() => {
      const navigation = performance.getEntriesByType('navigation')[0]
      const resources = performance.getEntriesByType('resource')
      return {
        loadTime: navigation ? navigation.loadEventEnd - navigation.startTime : 0,
        transferSize: resources.reduce((total, resource) => total + (resource.transferSize || 0), 0),
        resourceCount: resources.length,
      }
    })
    const violations = []
    if (metrics.loadTime > budgets.loadTime) violations.push({ metric: 'loadTime', actual: metrics.loadTime, budget: budgets.loadTime })
    if (metrics.transferSize > budgets.transferSize) violations.push({ metric: 'transferSize', actual: metrics.transferSize, budget: budgets.transferSize })
    const result = { url: baseURL, duration: Date.now() - startedAt, metrics, budgets, violations }
    const reportPath = path.join(outputDir, 'performance-report.json')
    fs.writeFileSync(reportPath, JSON.stringify({ timestamp: new Date().toISOString(), results: [result] }, null, 2))
    const summary = [
      '## Performance Report', '',
      `- **URL**: ${baseURL}`,
      `- **Load time**: ${metrics.loadTime.toFixed(0)} ms (budget ${budgets.loadTime} ms)`,
      `- **Transfer size**: ${(metrics.transferSize / 1024).toFixed(2)} KB (budget ${(budgets.transferSize / 1024).toFixed(0)} KB)`,
      `- **Resources**: ${metrics.resourceCount}`,
      `- **Status**: ${violations.length ? 'Budget violations detected' : 'Within budgets'}`,
    ].join('\n') + '\n'
    fs.writeFileSync(path.join(outputDir, 'performance-summary.md'), summary)
    console.log(summary)
  } finally {
    await browser.close()
  }
}

monitor().catch((error) => { console.error(error); process.exitCode = 1 })
