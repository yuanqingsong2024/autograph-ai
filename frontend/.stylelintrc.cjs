// Stylelint configuration for style system refactoring
// Enforces CSS variables, BEM naming, and property ordering

module.exports = {
  extends: [
    'stylelint-config-standard',
    'stylelint-config-recess-order'
  ],
  plugins: [
    'stylelint-order',
    'stylelint-scss'
  ],
  rules: {
    // ===== 强制使用CSS变量 =====
    // Disallow color functions - use CSS variables instead
    'function-disallowed-list': [
      ['rgb', 'rgba', 'hsl', 'hsla'],
      {
        message: 'Use CSS variables instead of color functions (e.g., var(--color-primary-500))'
      }
    ],
    
    // ===== 禁止硬编码颜色 =====
    // Disallow hex colors - use CSS variables instead
    'color-no-hex': [
      true,
      {
        message: 'Use CSS variables instead of hex colors (e.g., var(--color-primary-500))'
      }
    ],
    
    // ===== 强制BEM命名 =====
    // Enforce BEM naming convention for class selectors
    'selector-class-pattern': [
      '^[a-z]([a-z0-9-]+)?(__([a-z0-9]+-?)+)?(--([a-z0-9]+-?)+){0,2}$',
      {
        message: 'Use BEM naming convention: .block__element--modifier'
      }
    ],
    
    // ===== 属性顺序规则 =====
    // Enforce consistent property ordering
    'order/properties-order': [
      // Positioning
      'position',
      'top',
      'right',
      'bottom',
      'left',
      'z-index',
      
      // Display & Box Model
      'display',
      'flex',
      'flex-direction',
      'flex-wrap',
      'flex-flow',
      'flex-grow',
      'flex-shrink',
      'flex-basis',
      'justify-content',
      'align-items',
      'align-content',
      'align-self',
      'order',
      'grid',
      'grid-template',
      'grid-template-rows',
      'grid-template-columns',
      'grid-template-areas',
      'grid-auto-rows',
      'grid-auto-columns',
      'grid-auto-flow',
      'grid-gap',
      'grid-row',
      'grid-column',
      'gap',
      'row-gap',
      'column-gap',
      
      // Box Model
      'box-sizing',
      'width',
      'min-width',
      'max-width',
      'height',
      'min-height',
      'max-height',
      'margin',
      'margin-top',
      'margin-right',
      'margin-bottom',
      'margin-left',
      'padding',
      'padding-top',
      'padding-right',
      'padding-bottom',
      'padding-left',
      
      // Typography
      'font',
      'font-family',
      'font-size',
      'font-weight',
      'font-style',
      'font-variant',
      'line-height',
      'letter-spacing',
      'word-spacing',
      'text-align',
      'text-decoration',
      'text-indent',
      'text-transform',
      'text-shadow',
      'white-space',
      'word-break',
      'word-wrap',
      'overflow-wrap',
      
      // Visual
      'color',
      'background',
      'background-color',
      'background-image',
      'background-position',
      'background-size',
      'background-repeat',
      'background-attachment',
      'background-clip',
      'background-origin',
      'border',
      'border-width',
      'border-style',
      'border-color',
      'border-top',
      'border-right',
      'border-bottom',
      'border-left',
      'border-radius',
      'border-top-left-radius',
      'border-top-right-radius',
      'border-bottom-right-radius',
      'border-bottom-left-radius',
      'box-shadow',
      'outline',
      'outline-width',
      'outline-style',
      'outline-color',
      'outline-offset',
      'opacity',
      'visibility',
      
      // Transforms & Animations
      'transform',
      'transform-origin',
      'transform-style',
      'perspective',
      'perspective-origin',
      'backface-visibility',
      'transition',
      'transition-property',
      'transition-duration',
      'transition-timing-function',
      'transition-delay',
      'animation',
      'animation-name',
      'animation-duration',
      'animation-timing-function',
      'animation-delay',
      'animation-iteration-count',
      'animation-direction',
      'animation-fill-mode',
      'animation-play-state',
      
      // Misc
      'overflow',
      'overflow-x',
      'overflow-y',
      'cursor',
      'pointer-events',
      'user-select',
      'resize',
      'content',
      'quotes',
      'counter-reset',
      'counter-increment',
      'will-change'
    ],
    
    // ===== 其他最佳实践规则 =====
    // Allow empty sources (for files that only import other files)
    'no-empty-source': null,
    
    // Disallow unknown at-rules (but allow @layer, @container, etc.)
    'at-rule-no-unknown': [
      true,
      {
        ignoreAtRules: [
          'tailwind',
          'apply',
          'variants',
          'responsive',
          'screen',
          'layer',
          'container'
        ]
      }
    ],
    
    // Allow vendor prefixes (autoprefixer will handle this)
    'property-no-vendor-prefix': null,
    'value-no-vendor-prefix': null,
    
    // Disallow !important
    'declaration-no-important': [
      true,
      {
        message: 'Avoid using !important. Use more specific selectors instead.'
      }
    ],
    
    // Limit nesting depth
    'max-nesting-depth': [
      3,
      {
        message: 'Avoid deep nesting. Maximum nesting depth is 3 levels.'
      }
    ],
    
    // Disallow unknown properties
    'property-no-unknown': [
      true,
      {
        ignoreProperties: [
          'composes',
          // Add any custom properties here
        ]
      }
    ]
  },
  
  // Ignore certain files and patterns
  ignoreFiles: [
    'node_modules/**',
    'dist/**',
    'dist-electron/**',
    'build/**',
    '**/*.min.css',
    // Allow legacy files to have old patterns during migration
    'src/styles-old/**',
    'src/styles/legacy/**'
  ],
  
  // Override rules for specific file patterns
  overrides: [
    {
      // Allow hex colors and color functions in token files
      files: ['**/tokens/colors.css', '**/tokens/*.css'],
      rules: {
        'color-no-hex': null,
        'function-disallowed-list': null
      }
    },
    {
      // Allow hex colors in theme files (they define the variables)
      files: ['**/themes/*.css'],
      rules: {
        'color-no-hex': null,
        'function-disallowed-list': null
      }
    },
    {
      // Relax rules for legacy compatibility files
      files: ['**/legacy/*.css', '**/compatibility.css'],
      rules: {
        'color-no-hex': null,
        'function-disallowed-list': null,
        'selector-class-pattern': null,
        'declaration-no-important': null
      }
    }
  ]
};
