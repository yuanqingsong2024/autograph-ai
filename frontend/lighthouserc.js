/**
 * Lighthouse CI Configuration
 * 
 * This configuration sets up Lighthouse CI for automated performance monitoring
 * of the style system refactoring project.
 * 
 * Requirements: 7.3, 7.5
 */

module.exports = {
  ci: {
    collect: {
      // URLs to test
      url: [
        'http://localhost:5173/',
        'http://localhost:5173/dashboard',
        'http://localhost:5173/profile',
        'http://localhost:5173/publishing',
        'http://localhost:5173/settings',
        'http://localhost:5173/data-collection',
        'http://localhost:5173/ai-generation'
      ],
      // Number of runs per URL
      numberOfRuns: 3,
      // Start server before collecting
      startServerCommand: 'npm run preview',
      startServerReadyPattern: 'Local:',
      startServerReadyTimeout: 30000,
      // Settings
      settings: {
        // Emulate mobile device
        preset: 'desktop',
        // Throttling settings
        throttling: {
          rttMs: 40,
          throughputKbps: 10240,
          cpuSlowdownMultiplier: 1
        },
        // Screen emulation
        screenEmulation: {
          mobile: false,
          width: 1350,
          height: 940,
          deviceScaleFactor: 1,
          disabled: false
        }
      }
    },
    assert: {
      // Performance budgets
      assertions: {
        // Performance metrics
        'categories:performance': ['error', { minScore: 0.9 }],
        'categories:accessibility': ['warn', { minScore: 0.9 }],
        'categories:best-practices': ['warn', { minScore: 0.9 }],
        'categories:seo': ['warn', { minScore: 0.9 }],
        
        // Core Web Vitals
        'first-contentful-paint': ['warn', { maxNumericValue: 2000 }],
        'largest-contentful-paint': ['error', { maxNumericValue: 2500 }],
        'cumulative-layout-shift': ['error', { maxNumericValue: 0.1 }],
        'total-blocking-time': ['warn', { maxNumericValue: 300 }],
        'speed-index': ['warn', { maxNumericValue: 3000 }],
        
        // Resource budgets
        'resource-summary:stylesheet:size': ['error', { maxNumericValue: 150000 }], // 150KB max CSS
        'resource-summary:script:size': ['warn', { maxNumericValue: 500000 }], // 500KB max JS
        'resource-summary:image:size': ['warn', { maxNumericValue: 1000000 }], // 1MB max images
        'resource-summary:font:size': ['warn', { maxNumericValue: 200000 }], // 200KB max fonts
        'resource-summary:total:size': ['warn', { maxNumericValue: 2000000 }], // 2MB total
        
        // Network requests
        'resource-summary:stylesheet:count': ['warn', { maxNumericValue: 5 }],
        'resource-summary:script:count': ['warn', { maxNumericValue: 10 }],
        'resource-summary:third-party:count': ['warn', { maxNumericValue: 5 }],
        
        // Specific audits
        'unused-css-rules': ['warn', { maxLength: 1 }],
        'unused-javascript': ['warn', { maxLength: 1 }],
        'modern-image-formats': ['warn', { maxLength: 0 }],
        'uses-optimized-images': ['warn', { maxLength: 0 }],
        'uses-text-compression': ['warn', { maxLength: 0 }],
        'uses-responsive-images': ['warn', { maxLength: 0 }],
        'offscreen-images': ['warn', { maxLength: 0 }],
        'render-blocking-resources': ['warn', { maxLength: 1 }],
        'unminified-css': ['error', { maxLength: 0 }],
        'unminified-javascript': ['error', { maxLength: 0 }],
        'efficient-animated-content': ['warn', { maxLength: 0 }],
        'duplicated-javascript': ['warn', { maxLength: 0 }],
        'legacy-javascript': ['warn', { maxLength: 0 }],
        'dom-size': ['warn', { maxNumericValue: 1500 }],
        'critical-request-chains': ['warn', { maxLength: 2 }],
        'mainthread-work-breakdown': ['warn', { maxNumericValue: 4000 }],
        'bootup-time': ['warn', { maxNumericValue: 3500 }],
        'uses-long-cache-ttl': ['warn', { minScore: 0.75 }],
        'total-byte-weight': ['warn', { maxNumericValue: 2000000 }]
      }
    },
    upload: {
      // Store results locally
      target: 'filesystem',
      outputDir: './lighthouse-reports',
      reportFilenamePattern: '%%PATHNAME%%-%%DATETIME%%.report.%%EXTENSION%%'
    },
    server: {
      // Optional: Configure LHCI server if you want to store results
      // target: 'lhci',
      // serverBaseUrl: 'http://localhost:9001',
      // token: 'your-build-token'
    }
  }
};
