# SEO Keywords 测试修复报告

## 问题描述

`backend/tests/test_seo_keywords.py` 2个测试失败：

1. `test_track_keywords_are_persisted_and_user_scoped`
   - 错误：`assert 'https://a.test' == 'alpha'`
   - 原因：API 路由参数签名与测试调用不匹配

2. `test_remove_tracked_keyword_only_removes_owned_row`
   - 错误：`AttributeError: 'str' object has no attribute 'get'`
   - 原因：测试直接调用 API 路由函数，参数被错误解析

## 根因分析

原 `add_tracked_keyword` 是 FastAPI 路由函数，依赖 FastAPI 的依赖注入系统：
```python
async def add_tracked_keyword(
    request: Dict[str, Any] = {},  # 来自 body
    keyword: Optional[str] = Query(None),  # 来自 query
    current_user: dict = Depends(get_current_user),  # 依赖注入
    db: Session = Depends(get_db)  # 依赖注入
):
```

测试直接调用时传入了错误的参数顺序和类型，导致：
- `target_url` 被当作 `request`
- `keyword` 被当作 `current_user`
- 函数内部 `request.get("keyword")` 失败

## 修复方案

**重构代码**：将核心逻辑提取为独立的可测试辅助函数

新增辅助函数：
```python
async def _add_tracked_keyword(keyword: str, user_id: int, db: Session) -> Dict[str, Any]
async def _get_tracked_keywords(user_id: int, db: Session) -> Dict[str, List]
async def _remove_tracked_keyword(keyword_id: int, user_id: int, db: Session) -> bool
```

API 路由调用辅助函数，测试直接调用辅助函数。

## 修改文件

| 文件 | 修改内容 |
|------|----------|
| `routers/seo_keywords.py` | 新增 3 个辅助函数，重构 API 路由 |
| `tests/test_seo_keywords.py` | 更新测试使用新的辅助函数 |

## 验收结果

```
tests/test_seo_keywords.py::test_track_keywords_are_persisted_and_user_scoped PASSED
tests/test_seo_keywords.py::test_remove_tracked_keyword_only_removes_owned_row PASSED
tests/test_seo_keywords.py::test_provider_routes_return_explicit_empty_data PASSED

3 passed in 2.37s
```

完整 pytest 结果：
```
784 passed, 3 failed (历史遗留问题), 33 skipped, 2 xfailed
```

## 遗留问题（与本次修复无关）

3 个失败是 `test_add_citation_verification_v1.py` 测试，原因是：
- 缺少迁移文件 `backend/alembic/versions/2026_10_01_add_citation_verification_v1.py`
- 这是历史遗留问题，需要创建缺失的迁移文件或修复测试

## 修复时间

2026-10-08
