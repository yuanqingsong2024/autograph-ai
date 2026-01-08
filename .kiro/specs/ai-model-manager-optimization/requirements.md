# Requirements Document

## Introduction

本需求文档描述了 AI 模型管理器的优化功能，主要解决以下问题：
1. 数据获取和显示问题（之前存了两条数据但显示异常）
2. 模型定位调整（以中国国内可用模型为主）
3. 浅色主题下弹窗样式问题（部分区域仍显示深色）

## Glossary

- **AI_Model_Manager**: AI 模型管理组件，负责 AI 模型配置的增删改查、测试连接和默认模型设置
- **Provider**: AI 服务提供商，如通义千问、文心一言、DeepSeek 等
- **Light_Theme**: 浅色主题模式
- **Dark_Theme**: 深色主题模式
- **Model_Dialog**: 添加/编辑模型的弹窗组件

## Requirements

### Requirement 1

**User Story:** 作为用户，我希望 AI 模型列表能正确显示所有已配置的模型，以便我能管理我的 AI 模型配置。

#### Acceptance Criteria

1. WHEN 用户访问 AI 模型配置页面 THEN AI_Model_Manager SHALL 从数据库获取所有模型配置并正确显示在列表中
2. WHEN 数据库中存在多条模型记录 THEN AI_Model_Manager SHALL 显示所有记录而不遗漏
3. WHEN 用户添加新模型后 THEN AI_Model_Manager SHALL 立即刷新列表并显示新添加的模型
4. WHEN 用户删除模型后 THEN AI_Model_Manager SHALL 立即从列表中移除该模型

### Requirement 2

**User Story:** 作为中国用户，我希望 AI 模型提供商列表优先显示国内可用的模型，以便我能快速选择适合的服务商。

#### Acceptance Criteria

1. WHEN 用户打开添加模型弹窗 THEN AI_Model_Manager SHALL 将国内主流提供商（通义千问、文心一言、智谱AI、DeepSeek、月之暗面、百川智能、MiniMax）显示在列表顶部
2. WHEN 用户选择提供商 THEN AI_Model_Manager SHALL 自动填充该提供商的默认模型类型
3. WHEN 用户选择国内提供商 THEN AI_Model_Manager SHALL 显示对应的 API 申请链接和配置说明

### Requirement 3

**User Story:** 作为用户，我希望在浅色主题下，添加/编辑模型的弹窗能完全使用浅色样式，以保持界面一致性。

#### Acceptance Criteria

1. WHEN 系统处于浅色主题模式 THEN Model_Dialog SHALL 使用浅色背景和边框样式
2. WHEN 系统处于浅色主题模式 THEN Model_Dialog 的表单区域 SHALL 使用浅色背景
3. WHEN 系统处于浅色主题模式 THEN Model_Dialog 的分组标题 SHALL 使用浅色文字颜色
4. WHEN 系统处于浅色主题模式 THEN Model_Dialog 的输入框 SHALL 使用浅色边框和背景
5. WHEN 用户切换主题 THEN Model_Dialog SHALL 立即响应并更新为对应主题的样式

### Requirement 4

**User Story:** 作为用户，我希望能够测试 AI 模型的连接状态，以确认配置是否正确。

#### Acceptance Criteria

1. WHEN 用户点击测试连接按钮 THEN AI_Model_Manager SHALL 向对应提供商的 API 发送测试请求
2. WHEN 测试连接成功 THEN AI_Model_Manager SHALL 显示成功消息和响应时间
3. WHEN 测试连接失败 THEN AI_Model_Manager SHALL 显示具体的错误原因
4. IF API 密钥无效 THEN AI_Model_Manager SHALL 提示"API密钥无效"

### Requirement 5

**User Story:** 作为用户，我希望能够设置默认 AI 模型，以便在其他功能中自动使用该模型。

#### Acceptance Criteria

1. WHEN 用户设置某模型为默认 THEN AI_Model_Manager SHALL 取消其他模型的默认状态
2. WHEN 用户设置默认模型成功 THEN AI_Model_Manager SHALL 在列表中用星标图标标识默认模型
3. WHEN 用户尝试删除默认模型 THEN AI_Model_Manager SHALL 阻止删除并提示用户先设置其他模型为默认
