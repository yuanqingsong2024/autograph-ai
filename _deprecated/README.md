# 弃用文件归档目录

**创建日期**: 2025-12-10
**最后更新**: 2025-12-30
**迁移完成**: 是

## 概述

本目录用于存放项目中已弃用但暂时保留的文件。这些文件不再被项目主代码使用，但保留以供参考或在需要时恢复。

## 目录结构

```
_deprecated/
├── frontend/           # 前端弃用文件
│   ├── components/     # 弃用的组件
│   └── views/          # 弃用的视图
├── backend/            # 后端弃用文件
│   └── routers/        # 弃用的路由
└── README.md           # 本说明文件
```

## 弃用文件清单

### Frontend 弃用文件

| 文件 | 原路径 | 弃用原因 | 迁移日期 |
|-----|-------|---------|---------|
| APIConfig.vue.backup | frontend/src/components/ | 备份文件，已有新版本 | 2025-12-10 |
| index.vue.backup | frontend/src/components/APIConfigNew/ | 备份文件，已有新版本 | 2025-12-10 |
| index-temp.txt | frontend/src/components/APIConfigNew/ | 临时文件 | 2025-12-10 |
| ConfigStatsPanel.vue | frontend/src/views/CreationCenter/components/ | 功能已整合到 FloatingToolbar | 2025-12-10 |
| PipelineIndicator.vue | frontend/src/views/CreationCenter/components/ | 与 PageHeader 统计重复 | 2025-12-10 |
| QuickActionBar.vue | frontend/src/views/CreationCenter/components/ | 与标签页内操作重复 | 2025-12-10 |

### Backend 弃用文件

| 文件 | 原路径 | 弃用原因 | 迁移日期 |
|-----|-------|---------|---------|
| (暂无) | - | - | - |

**注意**: Backend 的完整版路由文件（如 `publishing.py`、`ai_generation.py` 等）经评估后决定保留在原位置，因为可能包含未来需要的功能。

## 使用说明

### 恢复弃用文件

如需恢复某个弃用文件，请：

1. 将文件从 `_deprecated/` 目录复制回原位置
2. 更新相关的 import 语句
3. 从本 README 中移除该文件的记录
4. 测试功能是否正常

### 永久删除

当确认弃用文件不再需要时，可以安全删除整个 `_deprecated/` 目录或其中的特定文件。

## 相关文档

- [创作中心工作流整合需求文档](.kiro/specs/creation-center-workflow-consolidation/requirements.md)

## 清理记录

### 2025-12-30 清理
- 删除 `frontend/src/views/_legacy/` 目录（已超过建议保留期）
- 删除 `.kiro/specs/dailyhot-api-integration/` 重复目录
- 清理 `.hypothesis/tmp/` 和 `backend/.hypothesis/tmp/` 临时文件
- 删除 `frontend/test_output.txt` 测试输出文件
- 清理 spec 文件夹中的临时实现文档（IMPLEMENTATION_SUMMARY、VERIFICATION、FIX_APPLIED 等）

## 维护说明

- 迁移新的弃用文件时，请更新本 README 中的文件清单
- 保持目录结构与原项目结构一致，便于追溯
- 记录每个文件的弃用原因和迁移日期
