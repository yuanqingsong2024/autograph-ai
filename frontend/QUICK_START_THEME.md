# 主题系统快速启动指南

## 🚀 快速开始

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 启动开发服务器

```bash
npm run dev
```

### 3. 访问应用

打开浏览器访问: `http://localhost:5173`（或控制台显示的地址）

## 🎨 测试主题切换

### 方法 1: 使用导航栏按钮
1. 登录应用
2. 在右上角找到主题切换按钮（太阳/月亮图标）
3. 点击按钮切换主题
4. 观察页面颜色的平滑过渡

### 方法 2: 使用浏览器控制台
```javascript
// 打开浏览器控制台 (F12)

// 切换到深色主题
globalThemeSystemManager.switchTheme('dark')

// 切换到浅色主题
globalThemeSystemManager.switchTheme('light')

// 获取当前主题
console.log(globalThemeSystemManager.getCurrentTheme())
```

### 方法 3: 使用 ThemeSwitch 组件
在任何 Vue 组件中使用：

```vue
<template>
  <div>
    <!-- 简单按钮模式 -->
    <ThemeSwitch mode="simple" />
    
    <!-- 下拉菜单模式 -->
    <ThemeSwitch mode="dropdown" :show-label="true" />
    
    <!-- 分段控制器模式 -->
    <ThemeSwitch mode="segmented" />
    
    <!-- 卡片选择模式 -->
    <ThemeSwitch mode="cards" />
  </div>
</template>

<script setup>
import ThemeSwitch from '@/components/ThemeSwitch.vue'
</script>
```

## 📋 快速检查清单

### 基础功能
- [ ] 主题切换按钮可见
- [ ] 点击按钮可以切换主题
- [ ] 主题切换有平滑过渡效果
- [ ] 刷新页面后主题保持不变

### 视觉效果
- [ ] 浅色主题背景为乳白色
- [ ] 深色主题背景为深黑色
- [ ] 文本颜色对比度良好
- [ ] 所有卡片和组件正确适配主题

### 页面测试
- [ ] Publishing 页面主题正常
- [ ] 导航栏主题正常
- [ ] 侧边栏主题正常
- [ ] 表格和表单主题正常

## 🔧 常见问题

### Q: 主题切换后某些元素颜色没有变化？
**A**: 检查该元素是否使用了主题变量。应该使用 `var(--theme-bg-primary)` 而不是硬编码的颜色值。

### Q: 刷新页面后主题恢复到默认？
**A**: 检查浏览器的本地存储是否被禁用。主题偏好保存在 `localStorage` 中。

### Q: 主题切换很慢？
**A**: 正常的主题切换应该在 300ms 内完成。如果很慢，检查是否有大量的 DOM 元素或复杂的 CSS 规则。

### Q: 在某些浏览器上主题不工作？
**A**: 确保浏览器支持 CSS 变量。IE11 需要 polyfill。

## 🎯 测试场景

### 场景 1: 基本主题切换
1. 打开应用
2. 切换到深色主题
3. 浏览不同页面
4. 确认所有页面都是深色主题

### 场景 2: 主题持久化
1. 切换到深色主题
2. 刷新页面
3. 确认仍然是深色主题
4. 关闭浏览器重新打开
5. 确认主题保持不变

### 场景 3: 响应式测试
1. 切换到深色主题
2. 调整浏览器窗口大小
3. 测试移动端、平板端、桌面端
4. 确认所有尺寸下主题都正常

### 场景 4: 多标签页同步
1. 打开两个标签页
2. 在第一个标签页切换主题
3. 切换到第二个标签页
4. 刷新第二个标签页
5. 确认主题已同步

## 📊 性能测试

### 使用 Chrome DevTools
1. 打开 DevTools (F12)
2. 切换到 Performance 标签
3. 点击录制按钮
4. 切换主题
5. 停止录制
6. 查看主题切换耗时（应该 < 300ms）

### 使用 Lighthouse
1. 打开 DevTools (F12)
2. 切换到 Lighthouse 标签
3. 选择 Performance 和 Accessibility
4. 运行审计
5. 查看评分和建议

## 🐛 调试技巧

### 查看当前主题
```javascript
// 在浏览器控制台执行
console.log('当前主题:', globalThemeSystemManager.getCurrentTheme())
console.log('主题配置:', globalThemeSystemManager.getThemeConfig())
```

### 查看 CSS 变量
```javascript
// 获取根元素的 CSS 变量
const root = document.documentElement
const bgColor = getComputedStyle(root).getPropertyValue('--theme-bg-primary')
console.log('主背景色:', bgColor)
```

### 监听主题变化
```javascript
// 添加主题变化监听器
globalThemeSystemManager.addListener('themeChanged', (event, data) => {
  console.log('主题已切换:', data.theme)
})
```

### 强制刷新主题
```javascript
// 如果主题显示异常，可以强制刷新
import { refreshTheme } from '@/utils/theme-init.js'
refreshTheme()
```

## 📱 移动端测试

### 使用 Chrome 移动端模拟
1. 打开 DevTools (F12)
2. 点击设备工具栏图标（Ctrl+Shift+M）
3. 选择移动设备（如 iPhone 12）
4. 测试主题切换功能

### 使用真实设备
1. 确保移动设备和开发机在同一网络
2. 在移动设备浏览器中访问开发机 IP
3. 测试触摸交互和主题切换

## 🎨 自定义主题

### 添加新的主题颜色
编辑 `frontend/src/config/theme.js`:

```javascript
export const LIGHT_THEME = {
  // 修改现有颜色
  primary: '#your-color',
  
  // 或添加新颜色
  customColor: '#new-color'
}
```

### 使用自定义颜色
在组件中:

```vue
<style scoped>
.my-element {
  color: var(--theme-custom-color);
}
</style>
```

## 📚 更多资源

- [主题系统总结](./THEME_SYSTEM_SUMMARY.md)
- [测试指南](./THEME_TESTING_GUIDE.md)
- [完成报告](../.kiro/specs/publishing-ui-enhancement/COMPLETION_REPORT.md)

## 💡 提示

1. **开发时**: 使用浏览器的开发者工具实时调试 CSS 变量
2. **测试时**: 在不同浏览器和设备上测试
3. **部署前**: 运行完整的测试套件
4. **问题反馈**: 记录详细的复现步骤和环境信息

## 🎉 开始使用

现在你已经准备好测试主题系统了！如果遇到任何问题，请查看上面的常见问题部分或联系开发团队。

祝你使用愉快！ 🚀
