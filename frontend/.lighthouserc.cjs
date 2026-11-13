module.exports = {
  ci: {
    collect: {
      url: ['http://127.0.0.1:4173/'],
      // PERF-LH-FLAKY-01：单次测量受 CI runner CPU 抖动影响（TBT/speed-index 波动可
      // 达 10 倍量级），此前 score=49↔78 两 run 同 bundle 即由此造成。提升为 3 次，
      // 判定口径在 .github/workflows/performance-monitoring.yml 按【中位数】比较。
      numberOfRuns: 3,
      startServerCommand: 'npm run preview -- --host 127.0.0.1 --port 4173',
      startServerReadyPattern: 'Local:',
      startServerReadyTimeout: 60000,
    },
    upload: {
      target: 'filesystem',
      outputDir: './lighthouse-reports',
      reportFilenamePattern: 'lighthouse.report.json',
    },
  },
}
