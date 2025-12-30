/**
 * 主题管理器 - Theme Manager
 * 为样式系统重构提供简洁的主题切换功能
 * 
 * 功能:
 * - 主题切换 (toggleTheme)
 * - 主题初始化 (initTheme)
 * - localStorage持久化
 * - 系统主题偏好检测
 * - 主题切换过渡效果
 * - 集成ThemePerformanceOptimizer进行性能优化
 * 
 * 需求: 1.4, 3.4, 3.6
 */

// 主题常量
export const THEMES = {
  LIGHT: 'light',
  DARK: 'dark'
};

// 过渡类名常量
const TRANSITION_CLASS = 'theme-transitioning';

// 默认配置
const DEFAULT_CONFIG = {
  transitionDuration: 200, // 过渡时长(ms) - 需求1.1: 200ms内完成
  storageKey: 'theme',     // localStorage键名
  attribute: 'data-theme'  // HTML属性名
};

/**
 * 主题管理器类
 */
export class ThemeManager {
  constructor(config = {}) {
    this.config = { ...DEFAULT_CONFIG, ...config };
    this.currentTheme = null;
    this.listeners = new Set();
    this.isTransitioning = false;
  }

  /**
   * 初始化主题
   * 从localStorage加载保存的主题,或检测系统偏好
   */
  initTheme() {
    // 1. 尝试从localStorage加载
    const savedTheme = this.loadThemeFromStorage();
    
    // 2. 如果没有保存的主题,检测系统偏好
    const systemTheme = savedTheme || this.detectSystemTheme();
    
    // 3. 应用主题
    this.applyTheme(systemTheme, false); // 初始化时不需要过渡动画
    
    // 4. 监听系统主题变化
    this.setupSystemThemeListener();
    
    return systemTheme;
  }

  /**
   * 从localStorage加载主题
   * @returns {string|null} 保存的主题名称
   */
  loadThemeFromStorage() {
    try {
      const saved = localStorage.getItem(this.config.storageKey);
      if (saved && Object.values(THEMES).includes(saved)) {
        return saved;
      }
    } catch (error) {
      console.warn('Failed to load theme from localStorage:', error);
    }
    return null;
  }

  /**
   * 保存主题到localStorage
   * @param {string} theme - 主题名称
   */
  saveThemeToStorage(theme) {
    try {
      localStorage.setItem(this.config.storageKey, theme);
    } catch (error) {
      console.warn('Failed to save theme to localStorage:', error);
    }
  }

  /**
   * 检测系统主题偏好
   * @returns {string} 系统偏好的主题
   */
  detectSystemTheme() {
    if (typeof window === 'undefined') {
      return THEMES.LIGHT;
    }

    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    return prefersDark ? THEMES.DARK : THEMES.LIGHT;
  }

  /**
   * 设置系统主题监听器
   * 当系统主题偏好改变时自动更新
   */
  setupSystemThemeListener() {
    if (typeof window === 'undefined') {
      return;
    }

    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    
    const handleChange = (e) => {
      const systemTheme = e.matches ? THEMES.DARK : THEMES.LIGHT;
      
      // 只有在没有用户手动设置时才跟随系统
      const savedTheme = this.loadThemeFromStorage();
      if (!savedTheme) {
        this.applyTheme(systemTheme, true);
      }
      
      // 通知监听器系统主题变化
      this.notifyListeners('system-change', { systemTheme });
    };

    // 使用新的API或降级到旧API
    if (mediaQuery.addEventListener) {
      mediaQuery.addEventListener('change', handleChange);
    } else {
      mediaQuery.addListener(handleChange);
    }
  }

  /**
   * 应用主题
   * @param {string} theme - 主题名称
   * @param {boolean} withTransition - 是否使用过渡动画
   */
  applyTheme(theme, withTransition = true) {
    if (!Object.values(THEMES).includes(theme)) {
      console.warn(`Invalid theme: ${theme}`);
      return;
    }

    if (this.isTransitioning) {
      console.warn('Theme transition in progress');
      return;
    }

    const html = document.documentElement;
    const previousTheme = this.currentTheme;

    // 如果主题没有变化,不需要切换
    if (previousTheme === theme) {
      return;
    }

    this.isTransitioning = true;

    // 添加过渡效果
    if (withTransition) {
      this.addTransitionEffect();
    }

    // 设置data-theme属性
    html.setAttribute(this.config.attribute, theme);

    // 更新body类名(兼容旧系统)
    this.updateBodyClasses(theme);

    // 更新当前主题
    this.currentTheme = theme;

    // 保存到localStorage
    this.saveThemeToStorage(theme);

    // 通知监听器
    this.notifyListeners('theme-change', {
      from: previousTheme,
      to: theme
    });

    // 移除过渡效果
    if (withTransition) {
      setTimeout(() => {
        this.removeTransitionEffect();
        this.isTransitioning = false;
        this.notifyListeners('transition-complete', { theme });
      }, this.config.transitionDuration);
    } else {
      this.isTransitioning = false;
    }
  }

  /**
   * 添加主题切换过渡效果
   * 需求1.4: 在主题切换开始时添加过渡类
   * 
   * 过渡样式现在由theme-transition.css提供，
   * 这里只需要添加触发类即可
   */
  addTransitionEffect() {
    const html = document.documentElement;
    
    // 添加过渡类 - 触发theme-transition.css中定义的过渡效果
    html.classList.add(TRANSITION_CLASS);
    
    // 通知监听器过渡开始
    this.notifyListeners('transition-start', { 
      theme: this.currentTheme,
      duration: this.config.transitionDuration 
    });
  }

  /**
   * 移除主题切换过渡效果
   * 需求1.4: 在主题切换完成后移除过渡类以避免影响后续交互性能
   */
  removeTransitionEffect() {
    const html = document.documentElement;
    
    // 移除过渡类
    html.classList.remove(TRANSITION_CLASS);
    
    // 移除旧版本可能遗留的内联样式元素
    const oldStyle = document.getElementById('theme-transition-style');
    if (oldStyle) {
      oldStyle.remove();
    }
  }

  /**
   * 更新body类名(兼容性)
   * @param {string} theme - 主题名称
   */
  updateBodyClasses(theme) {
    const body = document.body;

    // 移除所有主题类
    Object.values(THEMES).forEach(t => {
      body.classList.remove(`theme-${t}`);
    });

    // 添加当前主题类
    body.classList.add(`theme-${theme}`);

    // 添加/移除dark类(兼容旧系统)
    if (theme === THEMES.DARK) {
      body.classList.add('dark');
    } else {
      body.classList.remove('dark');
    }
  }

  /**
   * 切换主题
   * 在light和dark之间切换
   */
  toggleTheme() {
    const newTheme = this.currentTheme === THEMES.LIGHT 
      ? THEMES.DARK 
      : THEMES.LIGHT;
    
    this.applyTheme(newTheme, true);
    return newTheme;
  }

  /**
   * 设置主题
   * @param {string} theme - 主题名称
   */
  setTheme(theme) {
    this.applyTheme(theme, true);
  }

  /**
   * 获取当前主题
   * @returns {string} 当前主题名称
   */
  getCurrentTheme() {
    return this.currentTheme;
  }

  /**
   * 是否为深色主题
   * @returns {boolean}
   */
  isDarkTheme() {
    return this.currentTheme === THEMES.DARK;
  }

  /**
   * 是否为浅色主题
   * @returns {boolean}
   */
  isLightTheme() {
    return this.currentTheme === THEMES.LIGHT;
  }

  /**
   * 添加主题变化监听器
   * @param {Function} callback - 回调函数
   * @returns {Function} 取消监听的函数
   */
  addListener(callback) {
    if (typeof callback !== 'function') {
      console.warn('Listener must be a function');
      return () => {};
    }

    this.listeners.add(callback);
    
    // 返回取消监听的函数
    return () => this.removeListener(callback);
  }

  /**
   * 移除监听器
   * @param {Function} callback - 回调函数
   */
  removeListener(callback) {
    this.listeners.delete(callback);
  }

  /**
   * 通知所有监听器
   * @param {string} event - 事件名称
   * @param {Object} data - 事件数据
   */
  notifyListeners(event, data) {
    this.listeners.forEach(callback => {
      try {
        callback(event, data);
      } catch (error) {
        console.error('Theme listener error:', error);
      }
    });
  }

  /**
   * 设置过渡时长
   * @param {number} duration - 时长(ms)
   */
  setTransitionDuration(duration) {
    this.config.transitionDuration = Math.max(0, Math.min(1000, duration));
  }

  /**
   * 获取过渡时长
   * @returns {number} 时长(ms)
   */
  getTransitionDuration() {
    return this.config.transitionDuration;
  }
}

// 创建全局实例
export const themeManager = new ThemeManager();

// 便捷函数
export const initTheme = () => themeManager.initTheme();
export const toggleTheme = () => themeManager.toggleTheme();
export const setTheme = (theme) => themeManager.setTheme(theme);
export const getCurrentTheme = () => themeManager.getCurrentTheme();
export const isDarkTheme = () => themeManager.isDarkTheme();
export const isLightTheme = () => themeManager.isLightTheme();
export const addThemeListener = (callback) => themeManager.addListener(callback);
export const removeThemeListener = (callback) => themeManager.removeListener(callback);

// 默认导出
export default themeManager;
