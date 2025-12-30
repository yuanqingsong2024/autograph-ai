/**
 * useDataCollectionToolbar - 数据采集页面浮动工具栏状态管理 composable
 * 
 * 管理浮动工具栏的面板切换、响应式处理和交互逻辑
 * 
 * Requirements: 1.1, 1.5, 4.1
 */

import { ref, computed, onMounted, onUnmounted } from 'vue'

// 响应式断点
const MOBILE_BREAKPOINT = 768

/**
 * 数据采集页面浮动工具栏状态管理
 * @returns {Object} 工具栏状态和方法
 */
export function useDataCollectionToolbar() {
  // 状态
  const activePanel = ref(null) // 'topics' | 'settings' | 'help' | null
  const isMobile = ref(false)
  const mobileSheetOpen = ref(false)
  const windowWidth = ref(typeof window !== 'undefined' ? window.innerWidth : 1200)
  
  // 面板容器和工具栏的引用（用于点击外部检测）
  const panelRef = ref(null)
  const toolbarRef = ref(null)
  
  // 计算属性
  const isPanelOpen = computed(() => activePanel.value !== null)
  
  /**
   * 切换面板显示状态
   * @param {string} panelId - 面板ID ('topics' | 'settings' | 'help')
   */
  const togglePanel = (panelId) => {
    if (activePanel.value === panelId) {
      // 点击同一个按钮，关闭面板
      activePanel.value = null
    } else {
      // 点击不同按钮，切换到新面板
      activePanel.value = panelId
    }
  }
  
  /**
   * 关闭当前面板
   */
  const closePanel = () => {
    activePanel.value = null
  }
  
  /**
   * 打开移动端底部弹出层
   */
  const openMobileSheet = () => {
    mobileSheetOpen.value = true
  }
  
  /**
   * 关闭移动端底部弹出层
   */
  const closeMobileSheet = () => {
    mobileSheetOpen.value = false
    activePanel.value = null
  }
  
  /**
   * 检查点击是否在面板和工具栏外部
   * @param {MouseEvent} event - 点击事件
   * @returns {boolean} 是否在外部
   */
  const isClickOutside = (event) => {
    const target = event.target
    
    // 检查是否点击在面板内
    if (panelRef.value && panelRef.value.contains(target)) {
      return false
    }
    
    // 检查是否点击在工具栏内
    if (toolbarRef.value && toolbarRef.value.contains(target)) {
      return false
    }
    
    return true
  }
  
  /**
   * 处理点击外部关闭面板
   * @param {MouseEvent} event - 点击事件
   */
  const handleClickOutside = (event) => {
    if (isPanelOpen.value && isClickOutside(event)) {
      closePanel()
    }
  }
  
  /**
   * 处理 Escape 键关闭面板
   * @param {KeyboardEvent} event - 键盘事件
   */
  const handleEscapeKey = (event) => {
    if (event.key === 'Escape') {
      if (mobileSheetOpen.value) {
        closeMobileSheet()
      } else if (isPanelOpen.value) {
        closePanel()
      }
    }
  }
  
  /**
   * 处理窗口大小变化
   */
  const handleResize = () => {
    windowWidth.value = window.innerWidth
    const wasMobile = isMobile.value
    isMobile.value = windowWidth.value < MOBILE_BREAKPOINT
    
    // 从桌面切换到移动端时，关闭面板
    if (!wasMobile && isMobile.value) {
      closePanel()
    }
    
    // 从移动端切换到桌面时，关闭底部弹出层
    if (wasMobile && !isMobile.value) {
      closeMobileSheet()
    }
  }
  
  /**
   * 设置面板引用（用于点击外部检测）
   * @param {HTMLElement} el - 面板元素
   */
  const setPanelRef = (el) => {
    panelRef.value = el
  }
  
  /**
   * 设置工具栏引用（用于点击外部检测）
   * @param {HTMLElement} el - 工具栏元素
   */
  const setToolbarRef = (el) => {
    toolbarRef.value = el
  }
  
  // 生命周期
  onMounted(() => {
    // 初始化移动端检测
    handleResize()
    
    // 监听窗口大小变化
    window.addEventListener('resize', handleResize)
    
    // 监听点击外部
    document.addEventListener('click', handleClickOutside)
    
    // 监听 Escape 键
    document.addEventListener('keydown', handleEscapeKey)
  })
  
  onUnmounted(() => {
    window.removeEventListener('resize', handleResize)
    document.removeEventListener('click', handleClickOutside)
    document.removeEventListener('keydown', handleEscapeKey)
  })
  
  return {
    // 状态
    activePanel,
    isMobile,
    mobileSheetOpen,
    
    // 计算属性
    isPanelOpen,
    
    // 方法
    togglePanel,
    closePanel,
    openMobileSheet,
    closeMobileSheet,
    
    // 引用设置方法
    setPanelRef,
    setToolbarRef,
    
    // 事件处理方法（暴露用于测试）
    handleClickOutside,
    handleEscapeKey,
    isClickOutside
  }
}

export default useDataCollectionToolbar
