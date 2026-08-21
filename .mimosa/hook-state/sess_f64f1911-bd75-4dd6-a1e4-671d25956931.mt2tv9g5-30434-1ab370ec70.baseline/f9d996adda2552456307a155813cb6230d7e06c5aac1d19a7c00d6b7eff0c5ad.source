/**
 * useRipple - 按钮涟漪效果 Hook
 * 
 * 为按钮添加 Material Design 风格的涟漪点击效果
 * 提升用户交互体验
 * 
 * @returns {Object} { addRipple, removeRipple, rippleDirective }
 * 
 * @example
 * // 在组件中使用
 * import { useRipple } from '@/composables/useRipple'
 * 
 * const { addRipple } = useRipple()
 * 
 * <button @click="addRipple($event)">点击我</button>
 * 
 * @example
 * // 使用指令方式
 * import { useRipple } from '@/composables/useRipple'
 * 
 * const { rippleDirective } = useRipple()
 * 
 * <button v-ripple>点击我</button>
 */

import { ref } from 'vue'

export interface RippleOptions {
  color?: string
  duration?: number
  enabled?: boolean
  respectMotionPreference?: boolean
}

declare module 'vue' {
  // eslint-disable-next-line @typescript-eslint/no-empty-object-type
  interface HTMLElement {
    _rippleHandler?: (event: MouseEvent) => void
  }
}

export function useRipple(options: RippleOptions = {}) {
  const {
    // 涟漪颜色
    color = 'rgba(255, 255, 255, 0.6)',
    // 涟漪持续时间（毫秒）
    duration = 600,
    // 是否启用涟漪效果
    enabled = true,
    // 是否检测用户动效偏好
    respectMotionPreference = true,
  } = options

  // 检测用户是否禁用了动效
  const isMotionReduced = ref(false)
  
  if (respectMotionPreference && typeof window !== 'undefined') {
    const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
    isMotionReduced.value = mediaQuery.matches
    
    // 监听用户偏好变化
    mediaQuery.addEventListener('change', (e) => {
      isMotionReduced.value = e.matches
    })
  }

  /**
   * 创建涟漪效果
   * @param {MouseEvent} event - 鼠标点击事件
   * @param {HTMLElement} target - 目标元素（可选，默认使用 event.currentTarget）
   */
  const createRipple = (event: MouseEvent, target: HTMLElement | null = null): void => {
    // 检查是否应该显示涟漪
    if (!enabled || isMotionReduced.value) {
      return
    }

    const button = target || (event.currentTarget as HTMLElement)
    
    if (!button) return

    // 确保按钮有相对定位
    const position = window.getComputedStyle(button).position
    if (position !== 'relative' && position !== 'absolute' && position !== 'fixed') {
      button.style.position = 'relative'
    }

    // 确保按钮有 overflow: hidden
    if (window.getComputedStyle(button).overflow !== 'hidden') {
      button.style.overflow = 'hidden'
    }

    // 创建涟漪元素
    const ripple = document.createElement('span')
    ripple.classList.add('ripple')

    // 计算涟漪大小和位置
    const rect = button.getBoundingClientRect()
    const diameter = Math.max(rect.width, rect.height)
    const radius = diameter / 2

    // 设置涟漪样式
    ripple.style.width = ripple.style.height = `${diameter}px`
    ripple.style.left = `${event.clientX - rect.left - radius}px`
    ripple.style.top = `${event.clientY - rect.top - radius}px`
    ripple.style.backgroundColor = color

    // 移除旧的涟漪（如果存在）
    const existingRipple = button.querySelector('.ripple')
    if (existingRipple) {
      existingRipple.remove()
    }

    // 添加涟漪到按钮
    button.appendChild(ripple)

    // 自动移除涟漪
    setTimeout(() => {
      ripple.remove()
    }, duration)
  }

  /**
   * 移除所有涟漪效果
   * @param {HTMLElement} element - 目标元素
   */
  const removeRipple = (element: HTMLElement | null): void => {
    if (!element) return
    
    const ripples = element.querySelectorAll('.ripple')
    ripples.forEach(ripple => ripple.remove())
  }

  /**
   * 为元素添加涟漪容器类
   * @param {HTMLElement} element - 目标元素
   */
  const addRippleContainer = (element: HTMLElement | null): void => {
    if (!element) return
    
    if (!element.classList.contains('ripple-container')) {
      element.classList.add('ripple-container')
    }
  }

  /**
   * Vue 指令形式的涟漪效果
   */
  const rippleDirective = {
    mounted(el: HTMLElement, binding: { value?: Partial<RippleOptions> }) {
      // 添加涟漪容器类
      addRippleContainer(el)
      
      // 获取自定义配置
      const customColor = binding.value?.color || color
      const customDuration = binding.value?.duration || duration
      
      // 绑定点击事件
      const handleClick = (event: MouseEvent) => {
        createRipple(event, el)
      }
      
      ;(el as HTMLElement & { _rippleHandler?: (event: MouseEvent) => void })._rippleHandler = handleClick
      el.addEventListener('click', handleClick)
    },
    
    unmounted(el: HTMLElement) {
      const elEx = el as HTMLElement & { _rippleHandler?: (event: MouseEvent) => void }
      // 清理事件监听
      if (elEx._rippleHandler) {
        el.removeEventListener('click', elEx._rippleHandler)
        delete elEx._rippleHandler
      }
      
      // 移除所有涟漪
      removeRipple(el)
    },
  }

  return {
    // 方法
    addRipple: createRipple,
    removeRipple,
    addRippleContainer,
    
    // 指令
    rippleDirective,
    
    // 状态
    isMotionReduced,
    isEnabled: enabled && !isMotionReduced.value,
  }
}

/**
 * 自动为所有按钮添加涟漪效果
 * @param {string} selector - 按钮选择器，默认 'button, .el-button'
 */
export function useAutoRipple(selector = 'button, .el-button') {
  const { addRipple, addRippleContainer } = useRipple()
  
  // 使用 MutationObserver 监听 DOM 变化
  if (typeof window !== 'undefined') {
    const observer = new MutationObserver((mutations) => {
      mutations.forEach((mutation) => {
        mutation.addedNodes.forEach((node) => {
          if (node.nodeType === 1) { // Element node
            const el = node as HTMLElement
            // 检查节点本身是否是按钮
            if (el.matches && el.matches(selector)) {
              addRippleContainer(el)
              el.addEventListener('click', (e) => addRipple(e as MouseEvent))
            }
            
            // 检查子节点中的按钮
            const buttons = (el as Element).querySelectorAll?.(selector)
            buttons?.forEach((button) => {
              addRippleContainer(button as HTMLElement)
              button.addEventListener('click', (e) => addRipple(e as MouseEvent))
            })
          }
        })
      })
    })
    
    observer.observe(document.body, {
      childList: true,
      subtree: true,
    })
    
    // 为现有按钮添加涟漪效果
    const existingButtons = document.querySelectorAll(selector)
    existingButtons.forEach((button) => {
      addRippleContainer(button as HTMLElement)
      button.addEventListener('click', (e) => addRipple(e as MouseEvent))
    })
  }
}
