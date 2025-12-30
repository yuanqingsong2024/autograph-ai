/**
 * CSS Code Splitting Configuration
 * 
 * This module provides configuration for CSS code splitting in Vite.
 * It helps organize CSS into logical chunks for better caching and loading performance.
 */

/**
 * CSS chunk configuration
 * 
 * Defines how CSS should be split into separate files
 */
export const cssChunkConfig = {
  // Core styles (tokens, themes, base) - loaded first
  core: {
    test: /\/(tokens|themes|base)\//,
    priority: 100,
    name: 'core-styles'
  },
  
  // Layout styles - loaded early
  layout: {
    test: /\/layout\//,
    priority: 90,
    name: 'layout-styles'
  },
  
  // Component styles - loaded as needed
  components: {
    test: /\/components\//,
    priority: 80,
    name: 'component-styles'
  },
  
  // Utility styles - loaded as needed
  utilities: {
    test: /\/utilities\//,
    priority: 70,
    name: 'utility-styles'
  },
  
  // Page-specific styles - lazy loaded
  pages: {
    test: /\/pages\//,
    priority: 60,
    name: 'page-styles'
  },
  
  // Legacy compatibility - loaded last
  legacy: {
    test: /\/legacy\//,
    priority: 50,
    name: 'legacy-styles'
  }
};

/**
 * Generate manual chunks configuration for Vite
 * 
 * @returns {Function} Manual chunks function for Vite config
 */
export function generateCSSChunks() {
  return (id) => {
    // Only process CSS files
    if (!id.includes('.css')) {
      return;
    }
    
    // Check each chunk configuration
    for (const [key, config] of Object.entries(cssChunkConfig)) {
      if (config.test.test(id)) {
        return config.name;
      }
    }
    
    // Default chunk for other CSS
    return 'other-styles';
  };
}

/**
 * CSS loading strategy
 * 
 * Defines how CSS should be loaded in the application
 */
export const cssLoadingStrategy = {
  // Critical CSS (inlined in HTML)
  critical: [
    'tokens/colors.css',
    'tokens/typography.css',
    'tokens/spacing.css',
    'themes/theme-base.css',
    'themes/light.css',
    'base/reset.css',
    'base/normalize.css'
  ],
  
  // Preload CSS (loaded immediately but non-blocking)
  preload: [
    'themes/dark.css',
    'layout/grid.css',
    'layout/container.css',
    'components/buttons.css',
    'components/cards.css',
    'components/forms.css'
  ],
  
  // Lazy load CSS (loaded on demand)
  lazy: [
    'pages/dashboard.css',
    'pages/profile.css',
    'pages/publishing.css',
    'pages/settings.css',
    'pages/data-collection.css',
    'legacy/compatibility.css'
  ]
};

/**
 * Generate preload links for CSS
 * 
 * @param {Array<string>} files - CSS files to preload
 * @returns {string} HTML preload links
 */
export function generatePreloadLinks(files) {
  return files
    .map(file => `<link rel="preload" href="/styles/${file}" as="style">`)
    .join('\n');
}

/**
 * Generate async CSS loading script
 * 
 * @param {Array<string>} files - CSS files to load asynchronously
 * @returns {string} JavaScript code for async CSS loading
 */
export function generateAsyncCSSLoader(files) {
  return `
<script>
  // Async CSS loader
  (function() {
    const cssFiles = ${JSON.stringify(files)};
    
    function loadCSS(href) {
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.href = '/styles/' + href;
      link.media = 'print';
      link.onload = function() {
        this.media = 'all';
      };
      document.head.appendChild(link);
    }
    
    // Load CSS files
    cssFiles.forEach(loadCSS);
  })();
</script>
  `.trim();
}

/**
 * CSS optimization recommendations
 */
export const optimizationRecommendations = {
  // File size targets
  targets: {
    critical: '< 14 KB',
    perChunk: '< 50 KB',
    total: '< 200 KB'
  },
  
  // Best practices
  practices: [
    'Keep critical CSS under 14 KB for optimal performance',
    'Split CSS by route for better caching',
    'Use CSS variables for theme switching',
    'Minimize use of @import in CSS files',
    'Leverage browser caching with content hashing',
    'Monitor CSS bundle size in CI/CD',
    'Use PurgeCSS to remove unused styles',
    'Compress CSS with cssnano in production'
  ],
  
  // Performance metrics to monitor
  metrics: [
    'First Contentful Paint (FCP)',
    'Largest Contentful Paint (LCP)',
    'Cumulative Layout Shift (CLS)',
    'Time to Interactive (TTI)',
    'CSS bundle size',
    'Number of CSS requests'
  ]
};

export default {
  cssChunkConfig,
  generateCSSChunks,
  cssLoadingStrategy,
  generatePreloadLinks,
  generateAsyncCSSLoader,
  optimizationRecommendations
};
