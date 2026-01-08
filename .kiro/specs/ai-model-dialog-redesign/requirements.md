# Requirements Document

## Introduction

本需求文档描述了 AI 模型管理器弹窗的重新设计优化。当前的添加/编辑 AI 模型弹窗存在内容过长、需要滚动、以及浅色主题下部分区域显示为深色的问题。本次优化旨在将弹窗重新设计为更适合桌面应用的紧凑布局，同时修复主题一致性问题。

## Glossary

- **AIModelManager**: AI 模型管理器组件，用于管理 AI 模型的增删改查
- **Dialog**: Element Plus 的弹窗组件 (el-dialog)
- **Provider**: AI 服务提供商，如通义千问、文心一言、OpenAI 等
- **Model Config**: 模型配置，包括 API 密钥、端点、参数等
- **Theme**: 主题，包括浅色主题 (light) 和暗色主题 (dark)
- **Compact Layout**: 紧凑布局，通过合理的空间利用减少垂直高度

## Requirements

### Requirement 1

**User Story:** As a user, I want the AI model dialog to fit within the visible viewport without scrolling, so that I can see all configuration options at once and complete the setup more efficiently.

#### Acceptance Criteria

1. WHEN the dialog opens THEN the AIModelManager SHALL display all form fields within the visible viewport without requiring vertical scrolling
2. WHEN the dialog is displayed on a standard desktop screen (1080p or higher) THEN the AIModelManager SHALL ensure the dialog height does not exceed 80% of the viewport height
3. WHEN form fields are arranged THEN the AIModelManager SHALL use a multi-column layout to reduce vertical space usage
4. WHEN optional fields are present THEN the AIModelManager SHALL group them in collapsible sections to reduce initial visual complexity

### Requirement 2

**User Story:** As a user, I want the dialog to have consistent theming in both light and dark modes, so that the interface looks professional and doesn't have visual inconsistencies.

#### Acceptance Criteria

1. WHEN the light theme is active THEN the AIModelManager dialog SHALL display all elements with light theme colors
2. WHEN the dark theme is active THEN the AIModelManager dialog SHALL display all elements with dark theme colors
3. WHEN theme variables are used THEN the AIModelManager SHALL use CSS custom properties (var()) for all color values
4. WHEN form sections have backgrounds THEN the AIModelManager SHALL ensure backgrounds adapt to the current theme

### Requirement 3

**User Story:** As a user, I want a streamlined form layout that prioritizes essential fields, so that I can quickly configure a new AI model without being overwhelmed by options.

#### Acceptance Criteria

1. WHEN the dialog opens THEN the AIModelManager SHALL display essential fields (provider, model name, API key) prominently
2. WHEN advanced options exist THEN the AIModelManager SHALL place them in a collapsible "Advanced Settings" section
3. WHEN the provider is selected THEN the AIModelManager SHALL auto-populate default values for model type and display name
4. WHEN the form is submitted THEN the AIModelManager SHALL validate all required fields before submission

### Requirement 4

**User Story:** As a user, I want visual feedback and clear section organization, so that I can understand the form structure and complete it efficiently.

#### Acceptance Criteria

1. WHEN form sections are displayed THEN the AIModelManager SHALL use clear visual separators between logical groups
2. WHEN a field has an error THEN the AIModelManager SHALL display the error message immediately below the field
3. WHEN the user hovers over help icons THEN the AIModelManager SHALL display helpful tooltips
4. WHEN the dialog footer is displayed THEN the AIModelManager SHALL show action buttons (Cancel, Test, Save) in a consistent position

### Requirement 5

**User Story:** As a user, I want the Platform Info Panel to be integrated without adding excessive height, so that I can see provider information without the dialog becoming too tall.

#### Acceptance Criteria

1. WHEN a provider is selected THEN the AIModelManager SHALL display platform info in a compact inline format
2. WHEN platform info is shown THEN the AIModelManager SHALL limit the info panel height to a maximum of 80 pixels
3. WHEN platform info contains links THEN the AIModelManager SHALL make links clickable and open in a new tab
4. IF the platform info panel would cause the dialog to exceed viewport height THEN the AIModelManager SHALL collapse the panel by default

