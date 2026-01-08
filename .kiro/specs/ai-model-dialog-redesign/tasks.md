# Implementation Plan

## AI Model Dialog Redesign

- [x] 1. 重构弹窗布局为紧凑多列设计





  - [x] 1.1 修改弹窗配置（宽度、高度、位置）


    - 设置 width="680px", top="8vh"
    - 移除固定高度，使用 max-height: 84vh
    - _Requirements: 1.1, 1.2_

  - [x] 1.2 重构基本信息区域为 2 列布局





    - Provider 和 Model Name 并排
    - Display Name 单独一行

    - _Requirements: 1.3_
  - [x] 1.3 重构 API 配置区域





    - API Key 和 Base URL 紧凑排列

    - Secret Key 条件显示（仅文心一言）
    - _Requirements: 1.3_



  - [x] 1.4 重构模型参数区域为 3 列布局



    - Model Type、Max Tokens、Temperature 并排
    - _Requirements: 1.3_
  - [x] 1.5 实现高级选项折叠功能

    - 使用 el-collapse 组件
    - 包含成本配置和平台信息面板
    - 默认折叠状态
    - _Requirements: 1.4, 5.1, 5.2_


  - [x] 1.6 重构选项区域为 2 列布局



    - 启用和默认复选框并排
    - _Requirements: 1.3_



- [x] 2. 修复主题一致性问题




  - [x] 2.1 审查并替换所有硬编码颜色值

    - 检查所有 CSS 样式
    - 将硬编码颜色替换为 CSS 变量
    - _Requirements: 2.3_

  - [x] 2.2 修复弹窗背景主题适配

    - 确保 dialog header/body/footer 使用主题变量
    - _Requirements: 2.1, 2.2, 2.4_

  - [x] 2.3 修复表单元素主题适配

    - 输入框、选择器、复选框等
    - _Requirements: 2.1, 2.2_
  - [x] 2.4 修复分组标题和分隔线主题适配


    - section-title 和 border 颜色
    - _Requirements: 2.4_
  - [x]* 2.5 编写属性测试验证主题一致性






    - **Property 2: Theme Color Consistency**
    - **Validates: Requirements 2.1, 2.2, 2.3, 2.4**




- [x] 3. 优化表单交互和验证



  - [x] 3.1 确保提供商选择自动填充功能正常

    - 选择提供商后自动填充 model_type
    - 自动生成 display_name
    - _Requirements: 3.3_

  - [x] 3.2 优化表单验证和错误显示

    - 错误信息显示在字段下方








    - 提交时验证所有必填字段
    - _Requirements: 3.4, 4.2_

  - [x]* 3.3 编写属性测试验证自动填充



    - **Property 3: Provider Auto-Population**
    - **Validates: Requirements 3.3**


  - [x]* 3.4 编写属性测试验证表单验证




    - **Property 4: Required Field Validation**
    - **Validates: Requirements 3.4**




- [x] 4. 优化平台信息面板



  - [x] 4.1 创建紧凑版平台信息面板样式

    - 限制最大高度 80px
    - 使用内联紧凑布局
    - _Requirements: 5.1, 5.2_

  - [x] 4.2 确保链接可点击并在新标签页打开

    - 添加 target="_blank" 属性




    - _Requirements: 5.3_
  - [x]* 4.3 编写属性测试验证面板高度


    - **Property 6: Platform Info Panel Height Constraint**
    - **Validates: Requirements 5.2**



- [x] 5. 视觉优化和细节完善




  - [x] 5.1 优化分组视觉分隔

    - 清晰的 section 边框和间距
    - _Requirements: 4.1_

  - [x] 5.2 添加帮助提示图标和 tooltip

    - 为复杂字段添加帮助说明
    - _Requirements: 4.3_

  - [x] 5.3 确保操作按钮位置一致

    - Footer 按钮对齐和间距
    - _Requirements: 4.4_




- [x] 6. Checkpoint - 确保所有测试通过


  - Ensure all tests pass, ask the user if questions arise.

